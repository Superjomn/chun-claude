;;; test_emacs_bridge.el --- Isolated real Emacs storage tests -*- lexical-binding: t; -*-
(require 'ert)
(require 'cl-lib)
(load (expand-file-name "../scripts/emacs_bridge.el"
                        (file-name-directory (or load-file-name buffer-file-name))) nil t)

(defun voice-org-test--write (filename text)
  (let ((coding-system-for-write 'utf-8-unix))
    (write-region text nil filename nil 'silent)))

(defun voice-org-test--read (filename)
  (with-temp-buffer (insert-file-contents-literally filename) (buffer-string)))

(defun voice-org-test--snapshot (filename)
  `((file . ,filename) (sha256 . ,(voice-org--hash filename))
    (size . ,(file-attribute-size (file-attributes filename)))
    (inode . ,(file-attribute-inode-number (file-attributes filename)))))

(defun voice-org-test--result (metadata)
  (let ((json-object-type 'alist) (json-key-type 'symbol) (json-array-type 'list))
    (json-read-from-string (voice-org-commit metadata))))

(defmacro voice-org-test--isolated (&rest body)
  (declare (indent 0) (debug t))
  `(let* ((root (file-truename (make-temp-file "voice-org-emacs-test-" t)))
          (target (expand-file-name "agenda.org" root))
          (other (expand-file-name "other.org" root))
          (payload (expand-file-name "payload.org" root))
          (metadata (expand-file-name "commit.json" root))
          (org-agenda-files (list target other))
          (original "#+title: Isolated\n* Project\n** TODO Old\nOriginal body.\n")
          (output "#+title: Isolated\n* Project\n** DONE Old\nOriginal body.\n")
          expected)
     (unwind-protect
         (progn
           (voice-org-test--write target original)
           (voice-org-test--write other "* Other\nUnchanged.\n")
           (voice-org-test--write payload output)
           (setq expected (list (voice-org-test--snapshot target) (voice-org-test--snapshot other)))
           (voice-org-test--write metadata
                                  (json-encode `((expected . ,(vconcat expected))
                                                 (target . ,target) (payload . ,payload)
                                                 (output_sha256 . ,(voice-org--hash payload)))))
           ,@body)
       (dolist (buffer (buffer-list))
         (when (buffer-live-p buffer)
          (with-current-buffer buffer
           (let* ((base (or (buffer-base-buffer) buffer))
                  (filename (buffer-local-value 'buffer-file-name base)))
             (when (and filename (string-prefix-p root (voice-org--canonical filename)))
               (set-buffer-modified-p nil)
               (kill-buffer buffer))))))
       (delete-directory root t))))

(ert-deftest voice-org-bridge-readonly-inspect ()
  (voice-org-test--isolated
    (let ((before (buffer-list)))
      (should (string-match-p "agenda_files" (voice-org-inspect (list target))))
      (should (equal before (buffer-list)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-commit-backup-and-refresh ()
  (voice-org-test--isolated
    (let* ((buffer (find-file-noselect target))
           (result (voice-org-test--result metadata)))
      (should (equal "committed" (alist-get 'status result)))
      (should (equal original (voice-org-test--read (alist-get 'backup result))))
      (should (equal output (voice-org-test--read target)))
      (with-current-buffer buffer
        (should-not (buffer-modified-p))
        (should (verify-visited-file-modtime buffer))
        (should (equal output (buffer-string))))
      (should-not (file-exists-p (expand-file-name ".agenda.org.voice-org.lock" root))))))

(ert-deftest voice-org-bridge-refuses-unsaved-buffer ()
  (voice-org-test--isolated
    (with-current-buffer (find-file-noselect target)
      (goto-char (point-max)) (insert "Unsaved user edit.\n"))
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (string-match-p "emacs_conflict" (alist-get 'message result)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-refuses-stale-buffer ()
  (voice-org-test--isolated
    (find-file-noselect target)
    (voice-org-test--write target (concat original "External edit.\n"))
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (string-match-p "emacs_conflict" (alist-get 'message result)))
      (should (string-match-p "External edit" (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-refuses-version-conflict ()
  (voice-org-test--isolated
    (voice-org-test--write other "* Changed externally\n")
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (string-match-p "version_conflict" (alist-get 'message result)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-final-guard-refuses-buffer-change ()
  (voice-org-test--isolated
    (let ((buffer (find-file-noselect target))
          (real-copy (symbol-function 'copy-file)))
      (cl-letf (((symbol-function 'copy-file)
                 (lambda (&rest args)
                   (apply real-copy args)
                   (with-current-buffer buffer (goto-char (point-max)) (insert "Late unsaved edit.\n")))))
        (let ((result (voice-org-test--result metadata)))
          (should (equal "refused" (alist-get 'status result)))
          (should (equal original (voice-org-test--read target))))))))

(ert-deftest voice-org-bridge-final-guard-preserves-external-change ()
  (voice-org-test--isolated
    (let ((real-copy (symbol-function 'copy-file)))
      (cl-letf (((symbol-function 'copy-file)
                 (lambda (&rest args)
                   (apply real-copy args)
                   (voice-org-test--write target (concat original "Late OneDrive edit.\n")))))
        (let ((result (voice-org-test--result metadata)))
          (should (equal "refused" (alist-get 'status result)))
          (should (string-match-p "version_conflict" (alist-get 'message result)))
          (should (equal (concat original "Late OneDrive edit.\n") (voice-org-test--read target))))))))

(ert-deftest voice-org-bridge-detects-indirect-unsaved-buffer ()
  (voice-org-test--isolated
    (let ((base (find-file-noselect target)))
      (with-current-buffer (make-indirect-buffer base "voice-org-test-indirect" t)
        (goto-char (point-max)) (insert "Indirect unsaved edit.\n")))
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-refuses-org-lock ()
  (voice-org-test--isolated
    (make-symbolic-link "someone@otherhost.12345" (expand-file-name ".#agenda.org" root))
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (string-match-p "lock" (alist-get 'message result)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-refuses-adapter-lock ()
  (voice-org-test--isolated
    (voice-org-test--write (expand-file-name ".agenda.org.voice-org.lock" root) "another writer")
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (equal original (voice-org-test--read target)))
      (should (equal "another writer" (voice-org-test--read (expand-file-name ".agenda.org.voice-org.lock" root)))))))

(ert-deftest voice-org-bridge-refuses-changed-payload ()
  (voice-org-test--isolated
    (voice-org-test--write payload "Unreviewed content\n")
    (let ((result (voice-org-test--result metadata)))
      (should (equal "refused" (alist-get 'status result)))
      (should (string-match-p "invalid_payload" (alist-get 'message result)))
      (should (equal original (voice-org-test--read target))))))

(ert-deftest voice-org-bridge-does-not-save-unrelated-buffer ()
  (voice-org-test--isolated
    (let ((unrelated (expand-file-name "not-an-agenda.org" root)))
      (voice-org-test--write unrelated "* Unrelated\n")
      (with-current-buffer (find-file-noselect unrelated)
        (goto-char (point-max)) (insert "Keep unsaved.\n"))
      (should (equal "committed" (alist-get 'status (voice-org-test--result metadata))))
      (should (equal "* Unrelated\n" (voice-org-test--read unrelated)))
      (should (buffer-modified-p (get-file-buffer unrelated))))))

;;; Run with emacs --batch -Q -l this-file -f ert-run-tests-batch-and-exit
