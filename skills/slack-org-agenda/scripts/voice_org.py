#!/usr/bin/env python3
"""Targeted voice-to-Org plans. Standard library only; production writes use Emacs.

Interpretation belongs to the skill. This program accepts a small, explicit intent
schema, resolves targets, and owns identity, preservation and storage preconditions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from audit_store import AuditStore, AuditConflict
from dataclasses import dataclass, field
from typing import Protocol

STATES = ("TODO", "NEXT", "STARTED", "DOING", "WAIT", "WAITING", "HOLD",
          "SOMEDAY", "PROJ", "STRT", "LOOP", "DONE", "CANCELLED", "CANCELED", "KILL")
NS = uuid.UUID("28b6c92a-6d47-493c-a426-44d6a60a9520")
EVENT_PREFIX = "voice-org-event: "


class Refusal(Exception):
    def __init__(self, code, message, **details):
        self.code, self.details = code, details
        super().__init__(message)


def refuse(code, message, **details):
    raise Refusal(code, message, **details)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def path(value):
    return Path(value).expanduser().resolve(strict=True)


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def normalized(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"\[\[[^\]]+\]\[([^\]]+)\]\]", r"\1", value)
    return re.sub(r"[\s，,。；;：:、_\-]+", "", value)


def project_key(value):
    value = normalized(value)
    # Narrow, reversible alias rule: only these generic trailing words differ.
    return re.sub(r"(?:(?:项目|支持|合作))+$", "", value)


def string(value, name, single_line=False):
    if not isinstance(value, str) or not value.strip():
        refuse("invalid_request", f"{name} must be a nonempty string")
    if "\x00" in value or (single_line and ("\n" in value or "\r" in value)):
        refuse("invalid_request", f"{name} contains structural characters")
    return value.strip()


def only_keys(value, allowed, name):
    if not isinstance(value, dict) or set(value) - set(allowed):
        refuse("invalid_request", f"Invalid {name} fields", allowed=list(allowed))


def validate_request(req):
    only_keys(req, ("source", "project", "actions", "create_in"), "request")
    source = req.get("source", {})
    only_keys(source, ("id", "text", "reference", "time"), "source")
    string(source.get("id"), "source.id", True)
    string(source.get("text"), "source.text")
    for key in ("reference", "time"):
        if source.get(key) is not None:
            string(source[key], f"source.{key}", True)
    project = req.get("project", {})
    only_keys(project, ("query", "create_if_missing", "select"), "project")
    string(project.get("query"), "project.query", True)
    if type(project.get("create_if_missing", False)) is not bool:
        refuse("invalid_request", "create_if_missing must be boolean")
    if "select" in project:
        only_keys(project["select"], ("file", "line"), "project.select")
        string(project["select"].get("file"), "project.select.file", True)
        if type(project["select"].get("line")) is not int:
            refuse("invalid_request", "project.select.line must be an integer")
    actions = req.get("actions")
    if not isinstance(actions, list) or not actions:
        refuse("invalid_request", "actions must be a nonempty list")
    for action in actions:
        op = action.get("op") if isinstance(action, dict) else None
        if op == "add_task":
            only_keys(action, ("op", "title", "description", "scheduled", "checklist"), op)
            string(action.get("title"), "title", True)
            if action.get("description") is not None:
                string(action["description"], "description")
            if "checklist" in action:
                if not isinstance(action["checklist"], list) or not action["checklist"]:
                    refuse("invalid_request", "checklist must be a nonempty list")
                for item in action["checklist"]:
                    string(item, "checklist item", True)
            if "scheduled" in action:
                schedule = action["scheduled"]
                only_keys(schedule, ("date", "timezone"), "scheduled")
                date = string(schedule.get("date"), "scheduled.date", True)
                timezone = string(schedule.get("timezone"), "scheduled.timezone", True)
                try:
                    if dt.date.fromisoformat(date).isoformat() != date:
                        raise ValueError("Use YYYY-MM-DD")
                    ZoneInfo(timezone)
                except (ValueError, ZoneInfoNotFoundError):
                    refuse("invalid_request", "Explicit schedule needs YYYY-MM-DD and a valid IANA timezone")
        elif op == "append":
            only_keys(action, ("op", "target", "text"), op)
            string(action.get("text"), "text")
        elif op == "set_state":
            only_keys(action, ("op", "target", "state"), op)
            string(action.get("state"), "state", True)
            if not action.get("target"):
                refuse("invalid_request", "set_state requires an explicit task target")
        else:
            refuse("invalid_request", "Supported operations: add_task, append, set_state")
        if "target" in action:
            only_keys(action["target"], ("task_id", "title"), "target")
            if len(action["target"]) != 1:
                refuse("invalid_request", "target needs exactly one task_id or title")
            for key, val in action["target"].items():
                string(val, f"target.{key}", True)


@dataclass
class Heading:
    start: int
    body: int
    end: int
    direct_end: int
    level: int
    line: int
    raw: str
    title: str
    state: str | None
    props: dict = field(default_factory=dict)
    parent: Heading | None = None
    tags: tuple = ()
    scheduled_date: str | None = None


class Org:
    """Parse heading boundaries without serializing unrelated Org content."""
    def __init__(self, text, states=STATES):
        self.text, self.states, self.headings, self.events = text, states, [], []
        self.nl = "\r\n" if "\r\n" in text else "\n"
        offset, block, drawer = 0, None, False
        for line_no, line in enumerate(text.splitlines(keepends=True), 1):
            stripped = line.strip()
            begin = re.match(r"^\s*#\+begin_(\S+)", line, re.I)
            end = re.match(r"^\s*#\+end_(\S+)", line, re.I)
            if block:
                if block == "comment" and line.startswith(EVENT_PREFIX):
                    try:
                        self.events.append(json.loads(line[len(EVENT_PREFIX):]))
                    except (ValueError, TypeError):
                        refuse("invalid_event", "Malformed voice-org source record")
                if end and end[1].lower() == block:
                    block = None
            elif begin:
                block = begin[1].lower()
            elif re.match(r"^\s*:[A-Za-z0-9_@#%+-]+:\s*$", line):
                drawer = stripped.upper() != ":END:"
            elif not drawer and (match := re.match(r"^(\*+) (.*?)(?:\r?\n)?$", line)):
                raw = match[2]
                title = re.sub(r"\s+:[\w@#%:]+:\s*$", "", raw).strip()
                state = next((s for s in states if title.startswith(s + " ")), None)
                if state:
                    title = title[len(state):].lstrip()
                title = re.sub(r"^\[#[^\]]+\]\s*", "", title)
                title = re.sub(r"\s*\[(?:\d+/\d+|\d+%)\]\s*", " ", title).strip()
                self.headings.append(Heading(offset, offset + len(line), len(text),
                                             len(text), len(match[1]), line_no, raw, title, state))
                tags = re.search(r"\s+(:[\w@#%:]+:)\s*$", raw)
                if tags:
                    self.headings[-1].tags = tuple(t for t in tags[1].split(":") if t)
            offset += len(line)
        if block or drawer:
            refuse("unsupported_org", "Unclosed Org block/drawer; repair it before applying")
        stack = []
        for heading in self.headings:
            while stack and stack[-1].level >= heading.level:
                stack.pop().end = heading.start
            heading.parent = stack[-1] if stack else None
            stack.append(heading)
        for i, heading in enumerate(self.headings):
            heading.direct_end = self.headings[i + 1].start if i + 1 < len(self.headings) else len(text)
            body = text[heading.body:heading.direct_end]
            schedule = re.search(r"(?m)^[ \t]*(?:[^\n]*?\b)?SCHEDULED:[ \t]*<(\d{4}-\d{2}-\d{2})(?: [^>]*)?>", body)
            if schedule:
                heading.scheduled_date = schedule[1]
            prop = re.search(r"(?mi)^[ \t]*:PROPERTIES:[ \t]*\r?\n(.*?)^[ \t]*:END:[ \t]*(?:\r?\n|$)", body, re.S)
            if prop:
                for key, val in re.findall(r"^[ \t]*:([\w-]+):[ \t]*(.*)$", prop[1], re.M):
                    key = key.upper()
                    if key in heading.props:
                        refuse("invalid_properties", "Duplicate heading property", line=heading.line, key=key)
                    heading.props[key] = val.strip()

    def projects(self):
        def task_ancestor(h):
            while h:
                if h.state:
                    return True
                h = h.parent
            return False
        return [h for h in self.headings if not h.state and not task_ancestor(h.parent)]

    def project_by_id(self, value):
        found = [h for h in self.projects() if h.props.get("VOICE_ORG_PROJECT_ID") == value]
        if len(found) != 1:
            refuse("ambiguous_project", "Project identity is missing or duplicated")
        return found[0]

    def task(self, project, selector):
        candidates = [h for h in self.headings if project.body <= h.start < project.end and h.state]
        key, val = next(iter(selector.items()))
        found = [h for h in candidates if (h.props.get("TASK_ID") == val if key == "task_id"
                                          else normalized(h.title) == normalized(val))]
        if len(found) != 1:
            refuse("ambiguous_task" if found else "task_not_found",
                   "Select one task using its TASK_ID; no changes made",
                   candidates=[describe(h) for h in found or candidates])
        return found[0]

    def property(self, heading, key, value):
        if key in heading.props:
            return self.text
        body = self.text[heading.body:heading.direct_end]
        prop = re.search(r"(?mi)^[ \t]*:PROPERTIES:[ \t]*\r?\n", body)
        if prop:
            at = heading.body + prop.end()
            return self.text[:at] + f":{key}: {value}{self.nl}" + self.text[at:]
        # Org property drawers follow any existing planning line(s).
        planning = re.match(r"(?:(?:[ \t]*(?:SCHEDULED:|DEADLINE:|CLOSED:)[^\n]*)(?:\n|$))*", body)
        at = heading.body + planning.end()
        prefix = "" if at == 0 or self.text[at - 1:at] == "\n" else self.nl
        return (self.text[:at] + prefix + f":PROPERTIES:{self.nl}:{key}: {value}{self.nl}:END:{self.nl}"
                + self.text[at:])


def describe(h, filename=None):
    result = {"title": h.title, "line": h.line, "state": h.state,
              "task_id": h.props.get("TASK_ID"), "project_id": h.props.get("VOICE_ORG_PROJECT_ID"),
              "tags": list(h.tags), "scheduled_date": h.scheduled_date}
    if filename is not None:
        result["file"] = str(filename)
    return result


def version(filename):
    before = filename.stat()
    data = filename.read_bytes()
    after = filename.stat()
    if (before.st_ino, before.st_mtime_ns, before.st_size) != (after.st_ino, after.st_mtime_ns, after.st_size):
        refuse("version_conflict", "File changed during read", file=str(filename))
    return data, {"file": str(filename), "sha256": digest(data), "size": after.st_size,
                  "inode": after.st_ino, "mtime_ns": after.st_mtime_ns}


class Storage(Protocol):
    """Adapter boundary for a future cloud implementation; no cloud auth here."""
    adapter_id: str
    def inspect(self, files: list[Path]) -> dict: ...
    def snapshot(self, filename: Path) -> tuple[bytes, dict]: ...
    def commit(self, expected: list[dict], target: Path, data: bytes) -> dict: ...


class LocalMacStorage:
    adapter_id = "local-mac"

    def __init__(self, emacsclient=None, socket=None, audit_dir=None):
        self.client = emacsclient or shutil.which("emacsclient") or str(Path.home()/".local/bin/emacsclient")
        self.socket = socket
        self.bridge = Path(__file__).with_name("emacs_bridge.el").resolve()
        self.audit = AuditStore(audit_dir or Path.home()/".local/state/slack-org-agenda")
        self.capture_contract = None

    def call(self, expression):
        cmd = [self.client, "--alternate-editor=false"]
        if self.socket:
            cmd += ["--socket-name", self.socket]
        cmd += ["--eval", f"(progn (load {canonical(str(self.bridge))} nil t) {expression})"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as exc:
            refuse("emacs_unavailable", "Cannot inspect the configured Emacs server; no write attempted", reason=str(exc))
        if result.returncode:
            refuse("emacs_unavailable", "Emacs bridge failed; inspect before retrying", reason=result.stderr.strip())
        try:
            return json.loads(json.loads(result.stdout.strip()))
        except (ValueError, TypeError):
            refuse("emacs_protocol", "Unexpected Emacs reply; inspect before retrying", reply=result.stdout[:500])

    def inspect(self, files):
        args = " ".join(canonical(str(f)) for f in files)
        return self.call(f"(voice-org-inspect (list {args}))")

    def snapshot(self, filename):
        return version(filename)

    def capture(self, text, project_id, title):
        """The actual user hooks run only in a fresh batch Emacs on a temp copy."""
        if self.capture_contract is None:
            self.capture_contract = self.call("(voice-org-capture-contract)")
        emacs = shutil.which("emacs") or str(Path.home()/".local/bin/emacs")
        with tempfile.TemporaryDirectory(prefix="voice-org-capture-") as temp:
            root = Path(temp)
            stage = root/"stage.org"
            stage.write_bytes(text.encode("utf-8"))
            metadata = root/"capture.json"
            metadata.write_text(canonical({"contract": self.capture_contract, "stage": str(stage),
                                            "project_id": project_id, "title": title}))
            os.chmod(metadata, 0o600)
            script = self.bridge.with_name("capture_stage.el")
            result = subprocess.run([emacs, "--batch", "-Q", "--eval",
                                     f"(setq user-emacs-directory {canonical(str(root)+'/')})",
                                     "--load", str(script), "--eval",
                                     f"(voice-org-stage-capture {canonical(str(metadata))})"],
                                    capture_output=True, text=True, timeout=30)
            if result.returncode:
                refuse("capture_failed", "Isolated actual org-capture failed; no live write attempted",
                       reason=result.stderr[-2500:])
            try:
                reply = json.loads(result.stdout)
            except ValueError:
                refuse("capture_failed", "Invalid isolated capture reply", reply=result.stdout[:500])
            output = reply["text"]
            if "\r\n" in text:
                if re.search(r"(?<!\r)\n",text):
                    refuse("capture_failed", "Mixed newline styles require manual reconciliation before capture")
                output = output.replace("\r\n","\n").replace("\n","\r\n")
            original_project = Org(text).project_by_id(project_id)
            prefix, suffix = text[:original_project.end].rstrip("\r\n"), text[original_project.end:]
            if not output.startswith(prefix) or (suffix and not output.endswith(suffix)):
                refuse("capture_failed", "Capture changed pre-existing project/file contents")
            return output

    def commit(self, expected, target, data):
        if sys.platform != "darwin":
            refuse("unsupported_platform", "Only the local Mac adapter is implemented")
        with tempfile.TemporaryDirectory(prefix="voice-org-") as temp:
            payload = Path(temp)/"payload.org"
            payload.write_bytes(data)
            meta = Path(temp)/"commit.json"
            meta.write_text(canonical({"expected": expected, "target": str(target),
                                       "payload": str(payload), "output_sha256": digest(data)}))
            return self.call(f"(voice-org-commit {canonical(str(meta))})")


def ensure_clean(status, files):
    expected = {str(f) for f in files}
    bad = [b for b in status.get("buffers", []) if b["file"] in expected and
           (b.get("modified") or b.get("stale"))]
    locks = [f for f in status.get("locked", []) if f in expected]
    if bad or locks:
        refuse("emacs_conflict", "Save/reconcile the indicated Emacs buffer or lock, then regenerate preview",
               buffers=bad, locked=locks)


def load_scope(storage, files=None):
    discovered = storage.inspect([])
    files = sorted({path(f) for f in (files or discovered.get("agenda_files", []))}, key=str)
    if not files:
        refuse("empty_scope", "No agenda files discovered; supply explicit --file paths")
    status = storage.inspect(files)
    ensure_clean(status, files)
    states = tuple(dict.fromkeys(STATES + tuple(discovered.get("todo_states", []))))
    snapshots, docs = [], {}
    ids = {}
    for filename in files:
        data, snapshot = storage.snapshot(filename)
        try:
            docs[filename] = Org(data.decode("utf-8"), states)
        except UnicodeDecodeError:
            refuse("unsupported_encoding", "Only UTF-8 Org files are supported", file=str(filename))
        snapshots.append(snapshot)
        for heading in docs[filename].headings:
            for key in ("TASK_ID", "VOICE_ORG_PROJECT_ID"):
                if value := heading.props.get(key):
                    if (key, value) in ids:
                        refuse("duplicate_id", "Identity is duplicated in agenda scope; resolve it before writing",
                               key=key, value=value, files=[ids[key, value], str(filename)])
                    ids[key, value] = str(filename)
    return files, snapshots, docs, states, ids


def source_hash(source):
    return digest(canonical(source).encode())


def previous_event(docs, source, audit=None):
    if audit:
        try:
            record = audit.get(source)
        except AuditConflict as exc:
            refuse("source_conflict", str(exc))
        if record:
            if record["state"] != "committed":
                refuse("pending_audit", "An earlier attempt is prepared; apply its original plan to reconcile, do not recapture",
                       audit=str(audit.filename(source["id"])))
            return {"status":"already_applied", "file":record["file"], "source_id":source["id"],
                    "effects":record["event"]["effects"], "audit":str(audit.filename(source["id"]))}
    found = [(filename, e) for filename, doc in docs.items() for e in doc.events if e.get("source", {}).get("id") == source["id"]]
    if len(found) > 1:
        refuse("duplicate_event", "Source record occurs more than once; inspect before retrying")
    if found:
        filename, event = found[0]
        if event.get("source_hash") != source_hash(source):
            refuse("source_conflict", "This source ID was already applied with different content; do not replay an edited message")
        return {"status": "already_applied", "file": str(filename), "source_id": source["id"],
                "effects": event.get("effects", []), "message": "Source record exists; no new write"}


def select_project(docs, request, default_file=None):
    query = request["project"]["query"]
    all_projects = [(f, h) for f, doc in docs.items() for h in doc.projects()]
    resolution = "exact"
    if selection := request["project"].get("select"):
        resolution = "selected"
        selected_file = path(selection["file"])
        found = [(f, h) for f, h in all_projects if f == selected_file and h.line == selection["line"]]
    else:
        found = [(f, h) for f, h in all_projects if normalized(h.title) == normalized(query)]
        if not found:
            resolution = "alias"
            found = [(f, h) for f, h in all_projects if project_key(query) and project_key(h.title) == project_key(query)]
        if not found:
            resolution = "tag"
            found = [(f, h) for f, h in all_projects if normalized(query) in {normalized(tag) for tag in h.tags}]
    if len(found) > 1:
        refuse("ambiguous_project", "Which existing project should receive this update?",
               candidates=[describe(h, f) for f, h in found])
    if found:
        return *found[0], resolution
    if request["project"].get("select"):
        refuse("project_not_found", "Selected heading no longer exists")
    if not request["project"].get("create_if_missing", False):
        refuse("project_not_found", "No unambiguous project match; ask before creating",
               candidates=[describe(h, f) for f, h in all_projects])
    destination_value = request.get("create_in") or default_file
    if not destination_value:
        refuse("creation_target_unknown", "Discover the current work inbox or provide explicit create_in; no remembered path fallback")
    destination = path(destination_value)
    if destination not in docs:
        refuse("outside_scope", "Creation file must be included in searched agenda scope")
    return destination, None, "create"


def short_id(seed, occupied):
    for attempt in range(100):
        h = uuid.uuid5(NS, f"{seed}:{attempt}").hex
        candidate = f"{h[:8]}-{h[8:11]}"
        if candidate not in occupied:
            occupied.add(candidate)
            return candidate
    refuse("id_collision", "Cannot allocate unique TASK_ID")


def append_body(doc, heading, content):
    at = heading.direct_end
    prefix = "" if doc.text[:at].endswith(doc.nl + doc.nl) else doc.nl
    if at and not doc.text[:at].endswith(doc.nl):
        prefix += doc.nl
    return doc.text[:at] + prefix + content + doc.nl + doc.text[at:]


def note(text, source, nl):
    # Indentation keeps dictated newlines from creating Org structure/directives.
    lines = text.strip().splitlines()
    stamp = f"（来源时间 {source['time']}）" if source.get("time") else ""
    return "- " + lines[0] + stamp + "".join(nl + "  " + s for s in lines[1:]) + nl


def render(request, docs, states, ids, captured_at, storage):
    filename, project, resolution = select_project(docs, request, storage.inspect([]).get("work_inbox"))
    original = docs[filename]
    text, nl = original.text, original.nl
    project_id = (project.props.get("VOICE_ORG_PROJECT_ID") if project else None) or str(uuid.uuid5(NS, request["source"]["id"] + ":project"))
    if project is None:
        text += ("" if text.endswith(nl + nl) else nl + nl) + "* " + request["project"]["query"].strip() + nl
        project = Org(text, states).headings[-1]
    text = Org(text, states).property(project, "VOICE_ORG_PROJECT_ID", project_id)
    effects = [{"op": "create_project" if resolution == "create" else "reuse_project",
                "title": project.title, "project_id": project_id, "resolution": resolution}]
    occupied = {v for (k, v) in ids if k == "TASK_ID"}
    for i, action in enumerate(request["actions"]):
        doc = Org(text, states)
        project = doc.project_by_id(project_id)
        op = action["op"]
        if op == "add_task":
            title = action["title"].strip()
            existing = [h for h in doc.headings if project.body <= h.start < project.end and h.state and normalized(h.title) == normalized(title)]
            if existing:
                refuse("existing_task", "A task with this title already exists; choose append or confirm a distinct title",
                       candidates=[describe(h, filename) for h in existing])
            previous_ids = {h.props.get("TASK_ID") for h in doc.headings if h.props.get("TASK_ID")}
            text = storage.capture(text, project_id, title)
            captured_doc = Org(text, states)
            created = [h for h in captured_doc.headings if h.props.get("TASK_ID")
                       and h.props["TASK_ID"] not in previous_ids]
            if len(created) != 1:
                refuse("capture_failed", "Capture must create exactly one identified task")
            target = created[0]
            task_id = target.props["TASK_ID"]
            if task_id in occupied or "ID" in target.props or "ADDED-DATE" not in target.props:
                refuse("capture_failed", "Capture identity collision or unexpected properties")
            occupied.add(task_id)
            if target.title != title or target.level != project.level + 1:
                refuse("capture_failed", "Capture title or project hierarchy differs")
            if action.get("scheduled"):
                date = action["scheduled"]["date"]
                planning = f"SCHEDULED: <{date} {('Mon','Tue','Wed','Thu','Fri','Sat','Sun')[dt.date.fromisoformat(date).weekday()]}>{nl}"
                text = text[:target.body] + planning + text[target.body:]
            captured_doc = Org(text, states)
            project = captured_doc.project_by_id(project_id)
            target = captured_doc.task(project, {"task_id":task_id})
            body = ""
            if action.get("description"):
                body += note(action["description"], {}, nl)
            for item in action.get("checklist", []):
                body += "- [ ] " + item.strip() + nl
            if body:
                text = append_body(captured_doc, target, body)
            effects.append({"op": op, "title": title, "task_id": task_id,
                            "description": action.get("description"), "scheduled": action.get("scheduled"),
                            "checklist": action.get("checklist"), "capture_template":"is"})
            continue
        target = doc.task(project, action["target"]) if action.get("target") else project
        task_id = target.props.get("TASK_ID") if target.state else None
        if target.state and not task_id:
            task_id = short_id(request["source"]["id"] + f":existing:{target.start}", occupied)
            text = doc.property(target, "TASK_ID", task_id)
            doc = Org(text, states)
            project = doc.project_by_id(project_id)
            target = doc.task(project, {"task_id": task_id})
        if op == "append":
            text = append_body(doc, target, note(action["text"], request["source"], nl))
            effects.append({"op": op, "title": target.title, "task_id": task_id, "text": action["text"]})
        elif op == "set_state":
            state = action["state"]
            if state not in states:
                refuse("unknown_state", "Requested TODO state is not configured", state=state)
            old = text[target.start:target.body]
            new = re.sub(r"^(\*+ )" + re.escape(target.state) + r"(?= )", lambda m: m[1] + state, old, count=1)
            text = text[:target.start] + new + text[target.body:]
            effects.append({"op": op, "title": target.title, "task_id": task_id,
                            "before": target.state, "after": state})
    return filename, text.encode("utf-8"), effects


def make_plan(storage, request, files=None, captured_at=None):
    validate_request(request)
    files, snapshots, docs, states, ids = load_scope(storage, files)
    if previous := previous_event(docs, request["source"], storage.audit):
        return previous
    captured_at = captured_at or now()
    filename, data, effects = render(request, docs, states, ids, captured_at, storage)
    difference = "".join(difflib.unified_diff(docs[filename].text.splitlines(keepends=True),
                                             data.decode().splitlines(keepends=True),
                                             fromfile=str(filename), tofile=str(filename)))
    plan = {"schema": 2, "adapter": storage.adapter_id, "status": "preview", "captured_at": captured_at,
            "request": request, "scope": snapshots, "file": str(filename),
            "output_sha256": digest(data), "output_text":data.decode("utf-8"),
            "audit_dir":str(storage.audit.root), "effects": effects, "diff": difference}
    plan["plan_id"] = digest(canonical(plan).encode())
    return plan


def verify(storage, plan):
    target = path(plan["file"])
    data, _ = storage.snapshot(target)
    ensure_clean(storage.inspect([target]), [target])
    if digest(data) != plan["output_sha256"]:
        refuse("readback_conflict", "Current file does not match the approved output", file=str(target))
    record = storage.audit.get(plan["request"]["source"])
    if not record or record["output_sha256"] != plan["output_sha256"]:
        refuse("readback_conflict", "Expected external source journal missing or mismatched")
    doc = Org(data.decode())
    task_ids = {effect["task_id"] for effect in plan["effects"] if effect.get("task_id")}
    headings = [h for h in doc.headings if h.props.get("TASK_ID") in task_ids]
    if len(headings) != len(task_ids):
        refuse("readback_conflict", "Expected TASK_ID is missing or duplicated")
    if plan.get("kind") == "legacy_cleanup" and any(e["source"]["id"] == plan["request"]["source"]["id"] for e in doc.events):
        refuse("readback_conflict", "Migrated source event is still present in Org body")
    return {"status":"saved_verified", "plan_id":plan["plan_id"], "file":str(target),
            "source_id":plan["request"]["source"]["id"], "sha256":digest(data),
            "tasks":[describe(h,target) for h in headings], "effects":plan["effects"],
            "audit":str(storage.audit.filename(plan["request"]["source"]["id"])),
            "audit_backup":record["backup"]}


def apply_plan(storage, plan, confirmed_id):
    if plan.get("status") != "preview" or confirmed_id != plan.get("plan_id"):
        refuse("confirmation_mismatch", "Apply requires the exact reviewed preview plan_id")
    if digest(canonical({k:v for k,v in plan.items() if k != "plan_id"}).encode()) != confirmed_id:
        refuse("plan_changed", "Plan changed since preview; regenerate it")
    if plan.get("schema") != 2 or plan.get("adapter") != storage.adapter_id:
        refuse("adapter_mismatch", "Regenerate legacy plans with the current storage adapter")
    if plan.get("audit_dir") != str(storage.audit.root):
        refuse("audit_mismatch", "Use the same audit directory as the reviewed plan")
    validate_request(plan["request"])
    source = plan["request"]["source"]
    target, data = path(plan["file"]), plan["output_text"].encode("utf-8")
    if digest(data) != plan["output_sha256"]:
        refuse("plan_changed", "Approved output hash differs")
    with storage.audit.locked():
        files = [item["file"] for item in plan["scope"]]
        _, snapshots, docs, _, _ = load_scope(storage, files)
        record = storage.audit.get(source)
        if record:
            if record["state"] == "committed":
                return previous_event(docs, source, storage.audit)
            if record["plan_id"] != plan["plan_id"]:
                refuse("pending_audit", "Reconcile the original prepared plan; do not recapture")
            current, _ = storage.snapshot(target)
            if digest(current) == record["output_sha256"]:
                receipt = verify(storage, plan)
                storage.audit.complete(source, record)
                receipt["recovered"] = True
                return receipt
            if digest(current) != record["before_sha256"]:
                refuse("uncertain_outcome", "Prepared capture target changed; inspect its TASK_IDs before retrying")
        elif plan.get("kind") != "legacy_cleanup":
            if previous := previous_event(docs, source):
                return previous
        if snapshots != plan["scope"]:
            refuse("version_conflict", "An agenda file changed since preview; regenerate and review")
        if not record:
            record = storage.audit.prepare(plan, docs[target].text.encode("utf-8"))
        try:
            result = storage.commit(snapshots, target, data)
            if result.get("status") != "committed":
                refuse(result.get("code","commit_refused"),result.get("message","Commit refused"))
        except (Refusal,OSError) as exc:
            try:
                receipt = verify(storage, plan)
            except Refusal:
                current, _ = storage.snapshot(target)
                if digest(current) != record["before_sha256"]:
                    refuse("uncertain_outcome", "Commit reply failed and target changed; keep original plan/journal", reason=str(exc))
                raise exc
            storage.audit.complete(source, record)
            receipt["warning"] = "Commit reply failed; exact saved output was recovered by readback"
            return receipt
        try:
            receipt = verify(storage, plan)
        except Refusal as exc:
            refuse("uncertain_outcome", "Commit completed but readback failed; retain prepared audit and original plan", reason=str(exc))
        storage.audit.complete(source, record, result.get("backup"))
        receipt.update({k:result[k] for k in ("backup","buffer_refresh_warnings") if k in result})
        return receipt


def make_cleanup_plan(storage, source_id, task_id, title, checklist, files=None):
    """Narrow migration: preserve all properties and unrelated text; no recapture."""
    files,snapshots,docs,states,_ = load_scope(storage,files)
    found = [(f,e) for f,d in docs.items() for e in d.events if e.get("source",{}).get("id") == source_id]
    if len(found) != 1:
        refuse("legacy_event_not_unique", "Expected exactly one generated legacy source event")
    filename,event = found[0]
    if not any(e.get("task_id") == task_id for e in event["effects"]):
        refuse("legacy_mismatch", "Legacy source does not identify this task")
    doc = docs[filename]
    tasks = [h for h in doc.headings if h.props.get("TASK_ID") == task_id]
    if len(tasks) != 1:
        refuse("ambiguous_task", "Legacy task must be unique")
    task = tasks[0]
    if task.state != "TODO":
        refuse("intervening_edit", "Task state changed; preserve it and reconcile before cleanup")
    project = task.parent
    if not project or project.state:
        refuse("intervening_edit", "Task is no longer directly under an unambiguous project")
    # Remove only a comment containing precisely the generated event line.
    block_pattern = re.compile(r"(?mi)^#\+begin_comment[ \t]*\r?\n(" + re.escape(EVENT_PREFIX) + r"[^\n]*)\r?\n#\+end_comment[ \t]*(?:\r?\n|$)")
    blocks = [m for m in block_pattern.finditer(doc.text)
              if json.loads(m[1][len(EVENT_PREFIX):]) == event]
    if len(blocks) != 1:
        refuse("legacy_mismatch", "Source comment has additional/changed content; do not remove it automatically")
    block = blocks[0]
    text = doc.text[:block.start()] + doc.text[block.end():]
    doc = Org(text,states)
    task = next(h for h in doc.headings if h.props.get("TASK_ID") == task_id)
    tags = tuple(dict.fromkeys(task.tags + ("@work",)))
    heading = "*"*task.level + " TODO " + string(title,"title",True) + " :" + ":".join(tags) + ":" + doc.nl
    text = text[:task.start] + heading + text[task.body:]
    doc = Org(text,states)
    task = next(h for h in doc.headings if h.props.get("TASK_ID") == task_id)
    body = text[task.body:task.direct_end]
    old_description = next((e.get("description") for e in event["effects"] if e.get("task_id") == task_id),None)
    if old_description:
        old_line = "- " + old_description + doc.nl
        if body.count(old_line) != 1:
            refuse("intervening_edit", "Original generated description changed; preserve it for manual reconciliation")
        replacement = "".join("- [ ] " + string(item,"checklist",True) + doc.nl for item in checklist)
        body = body.replace(old_line,replacement,1)
    else:
        refuse("legacy_mismatch", "No known generated description to replace")
    text = text[:task.body] + body + text[task.direct_end:]
    effects = [{"op":"cleanup_existing_task","task_id":task_id,"title":title,
                "checklist":checklist,"preserved_scheduled_date":task.scheduled_date}]
    request = {"source":event["source"],"project":{"query":project.title},
               "actions":[{"op":"append","text":"User-approved in-place legacy formatting cleanup"}]}
    plan = {"schema":2,"kind":"legacy_cleanup","adapter":storage.adapter_id,"status":"preview",
            "captured_at":now(),"request":request,"scope":snapshots,"file":str(filename),
            "output_text":text,"output_sha256":digest(text.encode()),"audit_dir":str(storage.audit.root),
            "effects":effects,"legacy_event":event,"legacy_block":block[0],
            "diff":"".join(difflib.unified_diff(docs[filename].text.splitlines(True),text.splitlines(True),fromfile=str(filename),tofile=str(filename)))}
    plan["plan_id"] = digest(canonical(plan).encode())
    return plan


def write_json(filename, value):
    # Plans contain source text. Never silently replace an existing reviewed plan.
    with open(filename, "x", encoding="utf-8") as stream:
        os.chmod(filename, 0o600)
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emacsclient")
    parser.add_argument("--socket", help="One configured Emacs server; unreachable means refuse")
    parser.add_argument("--audit-dir", help="Private durable external audit root; keep consistent across retries")
    sub = parser.add_subparsers(dest="command", required=True)
    inspect_parser = sub.add_parser("inspect", help="Read-only agenda discovery and heading inventory")
    inspect_parser.add_argument("--file", action="append")
    inspect_parser.add_argument("--query", help="Filter returned heading titles; all scope files are still inspected")
    inspect_parser.add_argument("--runtime", action="store_true", help="Read-only current Emacs agenda/inbox/template metadata without reading Org files")
    preview = sub.add_parser("preview", help="Resolve an interpreted request and produce a reviewable plan")
    preview.add_argument("--request", required=True)
    preview.add_argument("--file", action="append")
    preview.add_argument("--plan", required=True)
    apply = sub.add_parser("apply", help="Apply only an explicitly authorized reviewed plan")
    apply.add_argument("--plan", required=True)
    apply.add_argument("--confirm-plan-id", required=True)
    readback = sub.add_parser("verify", help="Exact saved-file readback, without mutation")
    readback.add_argument("--plan", required=True)
    cleanup = sub.add_parser("preview-cleanup", help="Preview approved migration of one generated legacy comment and existing task")
    cleanup.add_argument("--source-id", required=True)
    cleanup.add_argument("--task-id", required=True)
    cleanup.add_argument("--title", required=True)
    cleanup.add_argument("--checklist", action="append", required=True)
    cleanup.add_argument("--file", action="append")
    cleanup.add_argument("--plan", required=True)
    args = parser.parse_args()
    storage = LocalMacStorage(args.emacsclient, args.socket, args.audit_dir)
    try:
        if args.command == "inspect":
            if args.runtime:
                result = {"status":"read_only_runtime", **storage.inspect([]), "audit_dir":str(storage.audit.root)}
            else:
                files, versions, docs, states, _ = load_scope(storage, args.file)
                result = {"status": "read_only", "files": versions, "todo_states": states,
                          "headings": [describe(h, f) for f, doc in docs.items() for h in doc.headings
                                       if not args.query or normalized(args.query) in normalized(h.title)]}
        elif args.command == "preview":
            result = make_plan(storage, json.loads(Path(args.request).read_text()), args.file)
            write_json(args.plan, result)
        elif args.command == "preview-cleanup":
            result = make_cleanup_plan(storage,args.source_id,args.task_id,args.title,args.checklist,args.file)
            write_json(args.plan,result)
        else:
            plan = json.loads(Path(args.plan).read_text())
            result = apply_plan(storage, plan, args.confirm_plan_id) if args.command == "apply" else verify(storage, plan)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (Refusal, OSError, ValueError, AuditConflict, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "refused", "code": getattr(exc, "code", "input_error"),
                          "message": str(exc), **getattr(exc, "details", {})}, ensure_ascii=False, indent=2))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
