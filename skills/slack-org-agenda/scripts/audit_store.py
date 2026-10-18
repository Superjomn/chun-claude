"""Private, recoverable source-message journal outside Org text (stdlib only)."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile


class AuditConflict(Exception):
    pass


class AuditStore:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()

    def filename(self, source_id):
        key = hashlib.sha256(source_id.encode()).hexdigest()
        return self.root / (key + ".json")

    def get(self, source):
        filename = self.filename(source["id"])
        if not filename.exists():
            return None
        value = json.loads(filename.read_text())
        if value["event"]["source"] != source:
            raise AuditConflict("Source ID already has different content or metadata")
        return value

    def _write(self, filename, value):
        fd, temp = tempfile.mkstemp(prefix=".audit-", dir=self.root)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                os.fchmod(stream.fileno(), 0o600)
                json.dump(value, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, filename)
            directory = os.open(self.root, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)

    @contextmanager
    def locked(self):
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.stat().st_mode & 0o077:
            raise AuditConflict("Audit directory must be private (0700); refusing to change its permissions silently")
        fd = os.open(self.root / ".lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise AuditConflict("Another capture owns the audit lock; retry the same plan later") from exc
            yield
        finally:
            os.close(fd)

    def prepare(self, plan, before):
        """Caller holds lock; durable original copy and journal precede live writes."""
        filename = self.filename(plan["request"]["source"]["id"])
        if filename.exists():
            raise AuditConflict("Source journal already exists; reconcile its outcome first")
        backup = filename.with_suffix(".before.org")
        if backup.exists():
            if backup.read_bytes() != before:
                raise AuditConflict("Orphan precommit backup differs; retain it for reconciliation")
        else:
            with backup.open("xb") as stream:
                os.chmod(backup, 0o600)
                stream.write(before)
                stream.flush()
                os.fsync(stream.fileno())
        event = {"source": plan["request"]["source"], "effects": plan["effects"],
                 "captured_at": plan["captured_at"]}
        if plan.get("legacy_event"):
            event["legacy_event"] = plan["legacy_event"]
            event["original_org_block"] = plan["legacy_block"]
        record = {"schema": 2, "state": "prepared", "plan_id": plan["plan_id"],
                  "file": plan["file"], "before_sha256": hashlib.sha256(before).hexdigest(),
                  "output_sha256": plan["output_sha256"], "backup": str(backup), "event": event}
        self._write(filename, record)
        return record

    def complete(self, source, record, storage_backup=None):
        record = dict(record, state="committed")
        if storage_backup:
            record["storage_backup"] = storage_backup
        self._write(self.filename(source["id"]), record)
        return record
