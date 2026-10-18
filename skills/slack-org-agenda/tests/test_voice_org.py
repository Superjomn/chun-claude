"""Isolated behavior tests. FakeStorage is explicitly NOT live Emacs verification."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import voice_org as v


class FakeStorage:
    """Storage contract test double restricted to this test's temporary root."""
    adapter_id = "test-local"
    def __init__(self, root, files):
        self.root, self.files = root, files
        self.buffers, self.locked, self.writes = [], [], 0
        self.before_commit = None
        self.lose_reply = False
        self.audit = v.AuditStore(root/"audit")
        self.capture_count = 0

    def inspect(self, files):
        return {"agenda_files": [str(f) for f in self.files], "todo_states": ["CUSTOM"],
                "buffers": self.buffers, "locked": self.locked, "work_inbox":str(self.files[0])}

    def snapshot(self, filename):
        assert filename.is_relative_to(self.root)
        return v.version(filename)

    def capture(self,text,project_id,title):
        """Explicit test double; actual hooks are covered by Mac integration."""
        self.capture_count += 1
        doc=v.Org(text)
        project=doc.project_by_id(project_id)
        task_id=v.short_id(title,{h.props.get('TASK_ID') for h in doc.headings})
        block=(f"** TODO {title} :@work:{doc.nl}:PROPERTIES:{doc.nl}"
               f":ADDED-DATE: [2026-10-17 Sat 08:01]{doc.nl}:TASK_ID: {task_id}{doc.nl}:END:{doc.nl}")
        return text[:project.end]+doc.nl+block+doc.nl+text[project.end:]

    def commit(self, expected, target, data):
        assert target.is_relative_to(self.root)
        if self.before_commit:
            self.before_commit()
        v.ensure_clean(self.inspect([]), [Path(s["file"]) for s in expected])
        if [v.version(Path(s["file"]))[1] for s in expected] != expected:
            v.refuse("version_conflict", "Changed immediately before commit")
        backup = target.with_suffix(".org.bak")
        backup.write_bytes(target.read_bytes())
        target.write_bytes(data)
        self.writes += 1
        if self.lose_reply:
            v.refuse("emacs_unavailable", "Simulated lost reply after rename")
        return {"status": "committed", "backup": str(backup)}


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="voice-org-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.files = []
        for name in ("agenda.org", "other.org"):
            destination = self.root / name
            destination.write_bytes((SKILL / "tests/fixtures" / name).read_bytes())
            self.files.append(destination)
        self.agenda, self.other = self.files
        self.original = self.agenda.read_bytes()
        self.storage = FakeStorage(self.root, self.files)
        self.req = json.loads((SKILL/"tests/fixtures/two-tasks.request.json").read_text())

    def plan(self, req=None):
        return v.make_plan(self.storage, req or self.req, captured_at="2026-10-17T08:01:00+00:00")

    def apply(self, req=None):
        plan = self.plan(req)
        return plan, v.apply_plan(self.storage, plan, plan["plan_id"])

    def assertRefused(self, code, fn):
        with self.assertRaises(v.Refusal) as error:
            fn()
        self.assertEqual(code, error.exception.code)

    def actions(self, actions):
        req = copy.deepcopy(self.req)
        req["actions"] = actions
        return req

    def test_alias_reuses_project_and_creates_two_tasks(self):
        plan, receipt = self.apply()
        self.assertEqual("reuse_project", plan["effects"][0]["op"])
        self.assertEqual("Atlas NPU 合作", plan["effects"][0]["title"])
        self.assertEqual(["梳理现状", "梳理 Q4 任务列表"], [t["title"] for t in receipt["tasks"]])
        self.assertEqual("saved_verified", receipt["status"])
        text = self.agenda.read_text()
        self.assertEqual(1, text.count("* Atlas NPU 合作 :work:"))
        self.assertEqual(0, text.count("* Atlas NPU 支持"))
        self.assertEqual(self.original, Path(receipt["backup"]).read_bytes())
        self.assertNotIn("SCHEDULED:", text[text.index("** TODO 梳理现状"):text.index("* Personal")])

    def test_create_project_only_when_missing_and_authorized(self):
        self.req["project"]["query"] = "新硬件探索"
        self.req["create_in"] = str(self.agenda)
        plan, receipt = self.apply()
        self.assertEqual("create_project", plan["effects"][0]["op"])
        self.assertIn("* 新硬件探索\n:PROPERTIES:", self.agenda.read_text())
        self.assertEqual(2, len(receipt["tasks"]))

    def test_later_message_reuses_new_project_without_recreating_it(self):
        self.req["project"]["query"] = "新硬件探索"
        self.req["create_in"] = str(self.agenda)
        first, _ = self.apply()
        self.req["source"]["id"] = "test:another-message"
        self.req["source"]["text"] = "新硬件探索项目，增加验证兼容性任务。"
        self.req["actions"] = [{"op":"add_task", "title":"验证兼容性"}]
        second, _ = self.apply()
        self.assertEqual("exact", second["effects"][0]["resolution"])
        self.assertEqual(first["effects"][0]["project_id"],second["effects"][0]["project_id"])
        self.assertEqual(1,self.agenda.read_text().count("* 新硬件探索\n"))
        self.assertEqual(2,len(list(self.storage.audit.root.glob('*.json'))))
        self.assertNotIn('voice-org-event:',self.agenda.read_text())

    def test_missing_project_does_not_create_implicitly(self):
        self.req["project"] = {"query": "不存在的项目"}
        self.assertRefused("project_not_found", self.plan)
        self.assertEqual(self.original, self.agenda.read_bytes())

    def test_new_project_uses_rediscovered_inbox_not_historical_path(self):
        self.req['project']['query']='New generic project'
        self.storage.files=[self.other,self.agenda]
        plan=self.plan()
        self.assertEqual(str(self.other),plan['file'])
        self.assertEqual(self.original,self.agenda.read_bytes())

    def test_missing_runtime_inbox_requires_explicit_destination(self):
        self.req['project']['query']='New generic project'
        inspect=self.storage.inspect
        self.storage.inspect=lambda files:dict(inspect(files),work_inbox=None)
        self.assertRefused('creation_target_unknown',self.plan)
        self.req['create_in']=str(self.other)
        self.assertEqual(str(self.other),self.plan()['file'])

    def test_unique_existing_management_tag_reuses_project(self):
        self.agenda.write_text(self.agenda.read_text().replace("* Atlas NPU 合作 :work:", "* Team :team:management:"))
        self.req["project"]["query"] = "management"
        plan, receipt = self.apply()
        self.assertEqual("Team", plan["effects"][0]["title"])
        self.assertEqual("tag", plan["effects"][0]["resolution"])
        self.assertNotIn("* management", self.agenda.read_text())

    def test_ambiguous_management_tags_refuse(self):
        self.agenda.write_text(self.agenda.read_text().replace("* Atlas NPU 合作 :work:", "* Team :management:"))
        self.other.write_text(self.other.read_text()+"\n* Another team :management:\n")
        self.req["project"]["query"] = "management"
        self.assertRefused("ambiguous_project", self.plan)

    def test_only_explicit_schedule_writes_date_without_time_or_deadline(self):
        self.req["actions"][0]["scheduled"] = {"date": "2026-10-19", "timezone": "Asia/Shanghai"}
        plan, receipt = self.apply()
        task = next(h for h in receipt["tasks"] if h["title"] == "梳理现状")
        self.assertEqual("2026-10-19", task["scheduled_date"])
        segment = self.agenda.read_text().split("** TODO 梳理现状",1)[1].split("** TODO 梳理 Q4",1)[0]
        self.assertIn("SCHEDULED: <2026-10-19 Mon>\n:PROPERTIES:", segment)
        self.assertNotIn("DEADLINE:",segment)
        self.assertNotRegex(segment, r"2026-10-19 Mon \d\d:")

    def test_invalid_schedule_rejected(self):
        for scheduled in ({"date":"2026-02-30","timezone":"Asia/Shanghai"},
                          {"date":"2026-10-19","timezone":"Unknown/Zone"},
                          {"date":"2026-10-19","timezone":"Asia/Shanghai","time":"09:00"}):
            self.req["actions"][0]["scheduled"] = scheduled
            self.assertRefused("invalid_request",self.plan)

    def test_append_description_to_existing_task(self):
        req = self.actions([{"op": "append", "target": {"task_id": "bbbbbbbb-222"}, "text": "接口可能受版本限制，待确认。"}])
        plan, receipt = self.apply(req)
        text = self.agenda.read_text()
        self.assertIn("Initial task description.", text)
        self.assertIn("接口可能受版本限制，待确认。", text)
        self.assertLess(text.index("接口可能"), text.index("*** Notes"))
        self.assertEqual(["bbbbbbbb-222"], [t["task_id"] for t in receipt["tasks"]])

    def test_append_without_task_updates_project_context(self):
        _, receipt = self.apply(self.actions([{"op": "append", "text": "目前尚未确认支持范围。"}]))
        text = self.agenda.read_text()
        self.assertLess(text.index("目前尚未确认"), text.index("** TODO 调研接口"))
        self.assertEqual([], receipt["tasks"])

    def test_missing_id_allocated_only_to_touched_task(self):
        _, receipt = self.apply(self.actions([{"op": "append", "target": {"title": "整理会议记录"}, "text": "补充现状。"}]))
        self.assertRegex(receipt["tasks"][0]["task_id"], r"^[a-f0-9]{8}-[a-f0-9]{3}$")
        self.assertIn("DEADLINE: <2026-10-22 Thu>\n:PROPERTIES:\n:TASK_ID:", self.agenda.read_text())
        self.assertEqual(self.original.count(b":TASK_ID:") + 1, self.agenda.read_bytes().count(b":TASK_ID:"))

    def test_explicit_state_update_preserves_planning_and_other_tasks(self):
        _, receipt = self.apply(self.actions([{"op": "set_state", "target": {"task_id": "bbbbbbbb-222"}, "state": "DONE"}]))
        self.assertIn("** DONE 调研接口 :@work:", self.agenda.read_text())
        self.assertIn("** TODO 整理会议记录", self.agenda.read_text())
        self.assertNotIn("CLOSED:", self.agenda.read_text())
        self.assertEqual("DONE", receipt["tasks"][0]["state"])

    def test_multiple_updates_to_same_task_keep_one_id(self):
        req = self.actions([{"op": "append", "target": {"title": "整理会议记录"}, "text": "已补充。"},
                            {"op": "set_state", "target": {"title": "整理会议记录"}, "state": "DONE"}])
        plan, receipt = self.apply(req)
        self.assertEqual(plan["effects"][1]["task_id"], plan["effects"][2]["task_id"])
        self.assertEqual(1, len(receipt["tasks"]))

    def test_ambiguous_projects_across_all_agendas(self):
        self.other.write_text(self.other.read_text() + "\n* Atlas NPU 合作\n")
        self.assertRefused("ambiguous_project", self.plan)
        self.assertEqual(0, self.storage.writes)

    def test_ambiguous_aliases_and_explicit_disambiguation(self):
        self.other.write_text(self.other.read_text() + "\n* Atlas NPU 项目\n")
        self.assertRefused("ambiguous_project", self.plan)
        line = next(h.line for h in v.Org(self.agenda.read_text()).projects() if h.title == "Atlas NPU 合作")
        self.req["project"]["select"] = {"file": str(self.agenda), "line": line}
        self.assertEqual(str(self.agenda), self.plan()["file"])

    def test_ambiguous_task_titles_refuse(self):
        self.agenda.write_text(self.agenda.read_text().replace("** TODO 整理会议记录", "** TODO 调研接口"))
        self.assertRefused("ambiguous_task", lambda: self.plan(self.actions([{"op": "append", "target": {"title": "调研接口"}, "text": "补充。"}])))

    def test_duplicate_source_and_retry_do_not_write_twice(self):
        plan, _ = self.apply()
        final = self.agenda.read_bytes()
        self.assertEqual("already_applied", self.plan()["status"])
        self.assertEqual("already_applied", v.apply_plan(self.storage, plan, plan["plan_id"])["status"])
        self.assertEqual(1, self.storage.writes)
        self.assertEqual(final, self.agenda.read_bytes())

    def test_same_source_with_edited_text_is_conflict(self):
        self.apply()
        self.req["source"]["text"] += "编辑后的内容"
        self.assertRefused("source_conflict", self.plan)

    def test_source_reference_time_and_verbatim_transcript_preserved(self):
        self.apply()
        event = self.storage.audit.get(self.req['source'])['event']
        self.assertEqual(self.req["source"], event["source"])
        self.assertEqual("2026-10-17T08:01:00+00:00", event["captured_at"])

    def test_preserves_unrelated_bytes_and_other_file(self):
        other = self.other.read_bytes()
        self.apply()
        split = self.original.index("* Atlas NPU 合作".encode())
        tail = self.original.index(b"* Personal")
        self.assertTrue(self.agenda.read_bytes().startswith(self.original[:split]))
        self.assertTrue(self.agenda.read_bytes().endswith(self.original[tail:]))
        self.assertEqual(other, self.other.read_bytes())

    def test_scope_file_version_conflicts_refuse(self):
        for filename in self.files:
            with self.subTest(file=filename):
                plan = self.plan()
                original = filename.read_bytes()
                filename.write_bytes(original + b"\nConcurrent change\n")
                self.assertRefused("version_conflict", lambda: v.apply_plan(self.storage, plan, plan["plan_id"]))
                filename.write_bytes(original)
        self.assertEqual(0, self.storage.writes)

    def test_conflict_at_commit_is_rechecked(self):
        plan = self.plan()
        self.storage.before_commit = lambda: self.other.write_text(self.other.read_text() + "Race\n")
        self.assertRefused("version_conflict", lambda: v.apply_plan(self.storage, plan, plan["plan_id"]))
        self.assertEqual(self.original, self.agenda.read_bytes())

    def test_modified_stale_buffer_and_locks_block_preview_and_apply(self):
        for key in ("modified", "stale", "locked"):
            with self.subTest(key=key):
                plan = self.plan()
                if key == "locked":
                    self.storage.locked = [str(self.agenda)]
                else:
                    self.storage.buffers = [{"file": str(self.agenda), key: True}]
                self.assertRefused("emacs_conflict", self.plan)
                self.assertRefused("emacs_conflict", lambda: v.apply_plan(self.storage, plan, plan["plan_id"]))
                self.storage.buffers, self.storage.locked = [], []
        self.assertEqual(0, self.storage.writes)

    def test_unrelated_dirty_buffer_does_not_block(self):
        self.storage.buffers = [{"file": "/unrelated.org", "modified": True}]
        self.assertEqual("preview", self.plan()["status"])

    def test_readonly_plan_does_not_add_ids_or_write(self):
        plan = self.plan()
        self.assertEqual("preview", plan["status"])
        self.assertEqual(0, self.storage.writes)
        self.assertEqual(self.original, self.agenda.read_bytes())
        self.assertEqual(2, len([h for h in v.Org(self.agenda.read_text()).projects() if h.title in ("Work", "Atlas NPU 合作")]))
        self.assertFalse(any(h.title.startswith("Fake") for h in v.Org(self.agenda.read_text()).headings))

    def test_stable_task_ids_across_previews(self):
        first = self.plan()
        second = v.make_plan(self.storage, self.req, captured_at="2026-10-18T08:00:00Z")
        self.assertEqual(first["effects"], second["effects"])

    def test_duplicate_task_ids_are_refused(self):
        self.other.write_text(self.other.read_text().replace("dddddddd-444", "bbbbbbbb-222"))
        self.assertRefused("duplicate_id", self.plan)

    def test_existing_same_title_does_not_duplicate(self):
        self.assertRefused("existing_task", lambda: self.plan(self.actions([{"op": "add_task", "title": "调研接口"}])))

    def test_plan_tampering_or_wrong_confirmation_refused(self):
        plan = self.plan()
        self.assertRefused("confirmation_mismatch", lambda: v.apply_plan(self.storage, plan, "wrong"))
        plan["request"]["actions"][0]["title"] = "changed"
        self.assertRefused("plan_changed", lambda: v.apply_plan(self.storage, plan, plan["plan_id"]))

    def test_lost_commit_reply_recovers_by_exact_readback(self):
        self.storage.lose_reply = True
        _, receipt = self.apply()
        self.assertEqual("saved_verified", receipt["status"])
        self.assertIn("warning", receipt)
        self.assertEqual("already_applied", self.plan()["status"])

    def test_readback_detects_later_external_changes(self):
        plan, _ = self.apply()
        self.agenda.write_text(self.agenda.read_text() + "External\n")
        self.assertRefused("readback_conflict", lambda: v.verify(self.storage, plan))

    def test_crlf_and_no_eof_newline(self):
        self.agenda.write_bytes(self.original.replace(b"\n", b"\r\n").rstrip(b"\r\n"))
        self.apply(self.actions([{"op": "append", "target": {"title": "整理会议记录"}, "text": "补充。"}]))
        output = self.agenda.read_bytes()
        self.assertNotIn(b"\n", output.replace(b"\r\n", b""))
        self.assertTrue(output.endswith(b"Never alter this tail."))

    def test_rejects_structure_in_titles_scheduling_and_unknown_states(self):
        self.assertRefused("invalid_request", lambda: self.plan(self.actions([{"op": "add_task", "title": "One\n* injected"}])))
        self.assertRefused("invalid_request", lambda: self.plan(self.actions([{"op": "schedule", "date": "tomorrow"}])))
        self.assertRefused("unknown_state", lambda: self.plan(self.actions([{"op": "set_state", "target": {"task_id": "bbbbbbbb-222"}, "state": "UNCONFIGURED"}])))

    def test_cli_failure_does_not_fallback_without_emacs(self):
        result = subprocess.run([sys.executable, str(SKILL/"scripts/voice_org.py"), "--emacsclient", "/no/such/client", "inspect"], capture_output=True, text=True)
        self.assertEqual(2, result.returncode)
        self.assertEqual("emacs_unavailable", json.loads(result.stdout)["code"])

    def test_apply_uses_captured_preview_without_recapture(self):
        plan=self.plan()
        calls=self.storage.capture_count
        v.apply_plan(self.storage,plan,plan['plan_id'])
        self.assertEqual(calls,self.storage.capture_count)
        self.assertNotIn('voice-org-event:',self.agenda.read_text())

    def test_crash_after_file_commit_reconciles_same_plan(self):
        plan=self.plan()
        complete=self.storage.audit.complete
        self.storage.audit.complete=lambda *a,**k: (_ for _ in ()).throw(OSError('simulated audit completion crash'))
        with self.assertRaises(OSError): v.apply_plan(self.storage,plan,plan['plan_id'])
        self.assertEqual('prepared',self.storage.audit.get(self.req['source'])['state'])
        self.assertRefused('pending_audit',self.plan)
        self.storage.audit.complete=complete
        result=v.apply_plan(self.storage,plan,plan['plan_id'])
        self.assertTrue(result['recovered'])
        self.assertEqual(1,self.storage.writes)
        self.assertEqual('committed',self.storage.audit.get(self.req['source'])['state'])

    def test_crash_before_file_write_resumes_without_recapture(self):
        plan=self.plan()
        commit=self.storage.commit
        calls=self.storage.capture_count
        self.storage.commit=lambda *a,**k: (_ for _ in ()).throw(OSError('simulated prewrite crash'))
        with self.assertRaises(OSError): v.apply_plan(self.storage,plan,plan['plan_id'])
        self.assertEqual(self.original,self.agenda.read_bytes())
        self.storage.commit=commit
        v.apply_plan(self.storage,plan,plan['plan_id'])
        self.assertEqual(calls,self.storage.capture_count)
        self.assertEqual(1,self.storage.writes)

    def test_prepared_journal_external_drift_refuses_recapture(self):
        plan=self.plan()
        with self.storage.audit.locked(): self.storage.audit.prepare(plan,self.agenda.read_bytes())
        self.agenda.write_bytes(self.original+b'External drift\n')
        self.assertRefused('uncertain_outcome',lambda:v.apply_plan(self.storage,plan,plan['plan_id']))
        self.assertEqual(0,self.storage.writes)

    def legacy_fixture(self, added_date=False):
        source=self.req['source']
        event={'source':source,'source_hash':v.source_hash(source), 'effects':[
            {'op':'add_task','task_id':'eeeeeeee-555','description':'先与项目负责人确认项目现状，再将确认结果更新给评审人。'}]}
        block='#+begin_comment\n'+v.EVENT_PREFIX+v.canonical(event)+'\n#+end_comment\n'
        text=('* Team :team:management:example:\n'+block+
              '#+begin_comment\nUser comment must remain.\n#+end_comment\n'+
              '** TODO 与项目负责人确认项目现状，并将结果更新给评审人\nSCHEDULED: <2026-10-19 Mon>\n'+
              ':PROPERTIES:\n:TASK_ID: eeeeeeee-555\n:ID: genuine-existing-id\n:CUSTOM: keep\n'+
              (':ADDED-DATE: [2026-10-17 Sat 21:04]\n' if added_date else '')+
              ':END:\n- 先与项目负责人确认项目现状，再将确认结果更新给评审人。\n'+
              'User-added note must remain.\n* Another\nUntouched tail.\n')
        self.agenda.write_text(text)
        return text,event,block

    def test_legacy_cleanup_preserves_properties_and_unrelated_comments(self):
        for added in (False,True):
            with self.subTest(added_date=added):
                # Independent audit namespace per case.
                self.storage.audit=v.AuditStore(self.root/('audit-'+str(added)))
                before,event,block=self.legacy_fixture(added)
                plan=v.make_cleanup_plan(self.storage,self.req['source']['id'],'eeeeeeee-555',
                    '确认项目现状并向评审人同步',['与项目负责人确认项目现状','将确认结果同步给评审人'])
                result=v.apply_plan(self.storage,plan,plan['plan_id'])
                text=self.agenda.read_text()
                self.assertEqual(1,text.count(':TASK_ID: eeeeeeee-555'))
                self.assertIn('** TODO 确认项目现状并向评审人同步 :@work:',text)
                self.assertIn('- [ ] 与项目负责人确认项目现状\n- [ ] 将确认结果同步给评审人',text)
                self.assertIn(':ID: genuine-existing-id\n:CUSTOM: keep',text)
                self.assertEqual(added,':ADDED-DATE:' in text)
                self.assertIn('User comment must remain.',text)
                self.assertIn('User-added note must remain.',text)
                self.assertNotIn(v.EVENT_PREFIX,text)
                audit=self.storage.audit.get(self.req['source'])
                self.assertEqual(block,audit['event']['original_org_block'])
                self.assertEqual(before,Path(result['audit_backup']).read_text())
                self.assertEqual(0,self.storage.capture_count)
                self.assertEqual('already_applied',self.plan()['status'])

    def test_legacy_cleanup_refuses_intervening_description_change(self):
        self.legacy_fixture()
        self.agenda.write_text(self.agenda.read_text().replace('- 先与项目负责人确认项目现状，再将确认结果更新给评审人。','User edited this sentence.'))
        before=self.agenda.read_bytes()
        self.assertRefused('intervening_edit',lambda:v.make_cleanup_plan(self.storage,self.req['source']['id'],
            'eeeeeeee-555','确认项目现状并向评审人同步',['与项目负责人确认项目现状','将确认结果同步给评审人']))
        self.assertEqual(before,self.agenda.read_bytes())


if __name__ == "__main__":
    unittest.main()
