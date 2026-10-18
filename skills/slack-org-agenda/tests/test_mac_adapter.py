"""Opt-in actual emacsclient/daemon smoke test. Only temporary Org copies.

VOICE_ORG_RUN_MAC_INTEGRATION=1 python3 -m unittest discover -s tests -p test_mac_adapter.py -v
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import uuid

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL/"scripts"))
import voice_org as v


@unittest.skipUnless(sys.platform == "darwin" and os.environ.get("VOICE_ORG_RUN_MAC_INTEGRATION") == "1",
                     "opt-in isolated Mac daemon test")
class MacAdapter(unittest.TestCase):
    def test_actual_adapter_cli_roundtrip_and_dirty_buffer_refusal(self):
        emacs = shutil.which("emacs") or str(Path.home()/".local/bin/emacs")
        client = shutil.which("emacsclient") or str(Path.home()/".local/bin/emacsclient")
        with tempfile.TemporaryDirectory(prefix="voice-org-mac-smoke-") as temp:
            root = Path(temp).resolve()
            agenda, other = root/"agenda.org", root/"other.org"
            for filename in (agenda, other):
                filename.write_bytes((SKILL/"tests/fixtures"/filename.name).read_bytes())
            original = agenda.read_bytes()
            request = root/"request.json"
            request.write_bytes((SKILL/"tests/fixtures/two-tasks.request.json").read_bytes())
            plan_file = root/"plan.json"
            socket = "voice-org-test-" + uuid.uuid4().hex[:12]
            setup = f"(progn (require 'org-agenda) (setq org-agenda-files (list {v.canonical(str(agenda))} {v.canonical(str(other))})))"
            with (root/"emacs.log").open("w+") as log:
                # Export actual running user template/ID hooks read-only, never its buffers.
                live = v.LocalMacStorage(client)
                contract = live.call('(voice-org-capture-contract)')
                contract_file=root/'actual-capture-contract.json'
                contract_file.write_text(json.dumps(contract,ensure_ascii=False))
                setup_file=root/'setup.el'
                setup_file.write_text(
                    f'(load {v.canonical(str(SKILL/"scripts/emacs_bridge.el"))} nil t)\n'
                    "(require 'org-capture)\n"
                    f'(let ((c (voice-org--read-json {v.canonical(str(contract_file))}))) '
                    '(dolist (d (alist-get \'functions c)) (defalias (intern (alist-get \'name d)) (read (alist-get \'definition d)))) '
                    '(setq org-capture-before-finalize-hook (mapcar #\'intern (alist-get \'hooks c))) '
                    '(setq org-capture-templates (list (append (list "is" "Work Sub-task" \'plain (list \'file "/not-used") (alist-get \'body c)) (read (alist-get \'options c))))))\n'
                    + setup)
                process = subprocess.Popen([emacs, "--quick", f"--fg-daemon={socket}", "--load",str(setup_file)], stdout=log, stderr=log)
                storage = v.LocalMacStorage(client, socket, root/'audit')
                try:
                    deadline = time.monotonic() + 20
                    while True:
                        try:
                            if set(storage.inspect([])["agenda_files"]) == {str(agenda), str(other)}:
                                break
                        except v.Refusal:
                            pass
                        if process.poll() is not None or time.monotonic() > deadline:
                            log.seek(0)
                            self.fail("Isolated Emacs did not become ready: " + log.read())
                        time.sleep(0.2)
                    command = [sys.executable, str(SKILL/"scripts/voice_org.py"), "--emacsclient", client, "--socket", socket,'--audit-dir',str(root/'audit')]
                    def cli(*args):
                        result = subprocess.run(command + list(args), capture_output=True, text=True, timeout=30)
                        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                        return json.loads(result.stdout)
                    preview = cli("preview", "--request", str(request), "--plan", str(plan_file))
                    self.assertEqual(original, agenda.read_bytes())
                    receipt = cli("apply", "--plan", str(plan_file), "--confirm-plan-id", preview["plan_id"])
                    self.assertEqual("saved_verified", receipt["status"])
                    self.assertEqual(original, Path(receipt["backup"]).read_bytes())
                    self.assertEqual(2, len(receipt["tasks"]))
                    doc=v.Org(agenda.read_text())
                    for task in receipt['tasks']:
                        h=next(h for h in doc.headings if h.props.get('TASK_ID')==task['task_id'])
                        self.assertIn('ADDED-DATE',h.props)
                        self.assertNotIn('ID',h.props)
                        self.assertIn('@work',h.tags)
                        self.assertEqual('Atlas NPU 合作',h.parent.title)
                    self.assertNotIn('voice-org-event:',agenda.read_text())
                    self.assertEqual("saved_verified", cli("verify", "--plan", str(plan_file))["status"])
                    self.assertEqual("already_applied", cli("apply", "--plan", str(plan_file), "--confirm-plan-id", preview["plan_id"])["status"])
                    dated_request = json.loads(request.read_text())
                    dated_request["source"]["id"] += ":explicit-date-test"
                    dated_request["source"]["text"] = "测试：明确要求在 2026-10-19 安排验证明确日程。"
                    dated_request["actions"] = [{"op":"add_task", "title":"验证明确日程", "scheduled":{"date":"2026-10-19", "timezone":"Asia/Shanghai"}}]
                    request.write_text(json.dumps(dated_request,ensure_ascii=False))
                    dated_plan = root/"dated-plan.json"
                    dated_preview = cli("preview","--request",str(request),"--plan",str(dated_plan))
                    dated_receipt = cli("apply","--plan",str(dated_plan),"--confirm-plan-id",dated_preview["plan_id"])
                    self.assertEqual("2026-10-19",dated_receipt["tasks"][0]["scheduled_date"])
                    self.assertIn(b"SCHEDULED: <2026-10-19 Mon>",agenda.read_bytes())
                    dirty = f"(progn (with-current-buffer (find-file-noselect {v.canonical(str(agenda))}) (goto-char (point-max)) (insert \"Unsaved test edit.\\n\")) (json-encode '((status . \"dirty\"))))"
                    storage.call(dirty)
                    with self.assertRaises(v.Refusal) as error:
                        v.make_plan(storage, json.loads(request.read_text()))
                    self.assertEqual("emacs_conflict", error.exception.code)
                    self.assertNotIn(b"Unsaved test edit", agenda.read_bytes())
                finally:
                    # The named server is ours and has opened only temporary fixture copies.
                    subprocess.run([client, "--socket-name", socket, "--eval", "(progn (dolist (b (buffer-list)) (with-current-buffer b (set-buffer-modified-p nil))) (kill-emacs))"], capture_output=True, timeout=10)
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.terminate()
                        process.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
