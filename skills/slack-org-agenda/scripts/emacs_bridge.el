;;; emacs_bridge.el --- Local voice-to-Org storage guard -*- lexical-binding: t; -*-

(require 'json)
(require 'cl-lib)
(require 'org-agenda)

(defun voice-org-capture-contract ()
  "Export just the current user is template and ID hooks, without invoking them."
  (let* ((template (assoc "is" org-capture-templates))
         (names '(chun-agenda--existing-task-ids chun-agenda--generate-task-id
                  chun-agenda--capture-add-task-id chun-dashboard-dep--add-task-id)))
    (unless (and template (eq (nth 2 template) 'plain)
                 (equal org-capture-before-finalize-hook
                        '(chun-dashboard-dep--add-task-id chun-agenda--capture-add-task-id))
                 (not (string-match-p "%[({^]" (nth 4 template))))
      (error "Capture configuration differs from inspected is/ID hooks; inspect before continuing"))
    (json-encode
     `((key . "is") (type . "plain") (body . ,(nth 4 template))
       (options . ,(prin1-to-string (nthcdr 5 template)))
       (hooks . ,(vconcat (mapcar #'symbol-name org-capture-before-finalize-hook)))
       (functions . ,(vconcat
                      (mapcar (lambda (name)
                                (unless (fboundp name) (error "Missing capture hook: %s" name))
                                `((name . ,(symbol-name name))
                                  (source . ,(or (symbol-file name) :null))
                                  (definition . ,(prin1-to-string (symbol-function name)))))
                              names)))))))

(defun voice-org--canonical (filename)
  (file-truename (expand-file-name filename)))

(defun voice-org--buffers (files)
  "Inspect all visiting buffers, including indirect buffers; never open a file."
  (let ((canonical (mapcar #'voice-org--canonical files)) result)
    (dolist (buffer (buffer-list))
      (with-current-buffer buffer
        (let* ((base (or (buffer-base-buffer) buffer))
               (filename (buffer-local-value 'buffer-file-name base)))
          (when (and filename (member (voice-org--canonical filename) canonical))
            (push `((file . ,(voice-org--canonical filename))
                    (buffer . ,(buffer-name buffer))
                    (modified . ,(if (or (buffer-modified-p buffer)
                                         (buffer-modified-p base)) t :json-false))
                    (stale . ,(if (verify-visited-file-modtime base) :json-false t)))
                  result)))))
    (nreverse result)))

(defun voice-org--locks (files)
  (cl-remove-if-not
   (lambda (filename)
     (let ((lock (expand-file-name (concat ".#" (file-name-nondirectory filename))
                                   (file-name-directory filename))))
       (or (file-exists-p lock) (file-symlink-p lock) (file-locked-p filename))))
   files))

(defun voice-org-inspect (files)
  "Return read-only discovery and buffer/lock state as JSON."
  (json-encode
   `((agenda_files . ,(vconcat (mapcar #'voice-org--canonical (org-agenda-files))))
     (work_inbox . ,(if (and (boundp 'chun-work-inbox-path) (stringp chun-work-inbox-path))
                       (voice-org--canonical chun-work-inbox-path) :null))
     (capture_templates . ,(vconcat
                           (delq nil
                                 (mapcar (lambda (entry)
                                           (when (nth 2 entry)
                                             `((key . ,(car entry)) (label . ,(nth 1 entry))
                                               (type . ,(symbol-name (nth 2 entry))))))
                                         (and (boundp 'org-capture-templates) org-capture-templates)))))
     (todo_states . ,(vconcat org-todo-keywords-1))
     (buffers . ,(vconcat (voice-org--buffers files)))
     (locked . ,(vconcat (voice-org--locks files))))))

(defun voice-org--hash (filename)
  (with-temp-buffer
    (set-buffer-multibyte nil)
    (insert-file-contents-literally filename)
    (secure-hash 'sha256 (current-buffer))))

(defun voice-org--guard (expected)
  (let* ((files (mapcar (lambda (entry) (alist-get 'file entry)) expected))
         (buffers (voice-org--buffers files)))
    (when (cl-some (lambda (b) (or (eq t (alist-get 'modified b))
                                  (eq t (alist-get 'stale b)))) buffers)
      (error "emacs_conflict: modified or stale visiting buffer"))
    (when (voice-org--locks files)
      (error "emacs_conflict: Org lock exists"))
    (dolist (entry expected)
      (let* ((filename (alist-get 'file entry))
             (attrs (file-attributes filename 'integer)))
        (unless (and attrs
                     (equal filename (voice-org--canonical filename))
                     (null (file-attribute-type attrs))
                     (= (file-attribute-size attrs) (alist-get 'size entry))
                     (= (file-attribute-inode-number attrs) (alist-get 'inode entry))
                     (equal (voice-org--hash filename) (alist-get 'sha256 entry)))
          (error "version_conflict: agenda scope changed: %s" filename))))))

(defun voice-org--read-json (filename)
  (let ((json-object-type 'alist) (json-array-type 'list)
        (json-key-type 'symbol) (json-false nil) (json-null nil))
    (with-temp-buffer
      (insert-file-contents filename)
      (json-read))))

(defun voice-org-commit (metadata-file)
  "Guard, back up, replace ONE file, refresh clean buffers, and return JSON.
No save-all, capture hooks, org-ID creation, task-title search, or org-todo hooks.
The Emacs event loop serializes buffer checks and rename against edits in this server.
External writers must still honor locking; final hash checks detect observed changes."
  (let* ((metadata (voice-org--read-json metadata-file))
         (expected (alist-get 'expected metadata))
         (target (alist-get 'target metadata))
         (payload (alist-get 'payload metadata))
         (output-hash (alist-get 'output_sha256 metadata))
         (directory (file-name-directory target))
         (basename (file-name-nondirectory target))
         (lock (expand-file-name (concat "." basename ".voice-org.lock") directory))
         stage backup owns-lock renamed warnings result)
    (condition-case failure
        (unwind-protect
            (let ((inhibit-quit t) (coding-system-for-write 'no-conversion))
              (unless (cl-find target expected :key (lambda (e) (alist-get 'file e)) :test #'equal)
                (error "outside_scope: target is not in expected snapshots"))
              (voice-org--guard expected)
              ;; Exclusive creation coordinates concurrent invocations of this adapter.
              (write-region (format "%s\n" (emacs-pid)) nil lock nil 'silent nil 'excl)
              (setq owns-lock t)
              (unless (equal output-hash (voice-org--hash payload))
                (error "invalid_payload: output hash differs"))
              (setq stage (make-temp-file (expand-file-name (concat "." basename ".voice-org-") directory)))
              (set-file-modes stage (file-modes target))
              (with-temp-buffer
                (set-buffer-multibyte nil)
                (insert-file-contents-literally payload)
                (write-region (point-min) (point-max) stage nil 'silent))
              (setq backup (concat stage ".bak"))
              (copy-file target backup nil t nil t)
              ;; Recheck all searched files after staging/backing up, directly before rename.
              (voice-org--guard expected)
              (unless (equal output-hash (voice-org--hash stage))
                (error "invalid_payload: stage changed"))
              (rename-file stage target t)
              (setq renamed t stage nil)
              (unless (equal output-hash (voice-org--hash target))
                (error "uncertain_outcome: target changed after rename; backup: %s" backup))
              ;; Every matching base buffer was clean at the last guard.
              (let (seen)
                (dolist (entry (voice-org--buffers (list target)))
                  (let* ((buffer (get-buffer (alist-get 'buffer entry)))
                         (base (or (buffer-base-buffer buffer) buffer)))
                    (unless (memq base seen)
                      (push base seen)
                      (condition-case refresh-error
                          (with-current-buffer base (revert-buffer t t t))
                        (error (push (error-message-string refresh-error) warnings)))))))
              (setq result `((status . "committed") (backup . ,backup)
                             (buffer_refresh_warnings . ,(vconcat warnings)))))
          (when (and stage (file-exists-p stage)) (delete-file stage))
          (when owns-lock (delete-file lock)))
      (error
       (setq result `((status . "refused")
                      (code . ,(if renamed "uncertain_outcome" "commit_refused"))
                      (message . ,(error-message-string failure))
                      (backup . ,(or backup :null))))))
    (json-encode result)))

(provide 'voice-org-bridge)
;;; emacs_bridge.el ends here
