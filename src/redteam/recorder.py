"""Red team response recorder with JSONL persistence."""
import hashlib
import hmac
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.redteam.playbook import ResponseRecord


class ResponseRecorder:
    """Records response actions with JSONL persistence and tamper detection."""

    def __init__(self, log_path: str) -> None:
        """Initialize recorder.

        Args:
            log_path: Path to the JSONL log file.
        """
        self.log_path = log_path
        self.records: list[ResponseRecord] = []
        self._hmac_secret: Optional[bytes] = None

        log_file = Path(log_path)
        log_file.parent.mkdir(parents=True, exist_ok=True)

    def set_hmac_secret(self, secret: str) -> None:
        """Set HMAC secret for tamper detection.

        Args:
            secret: The HMAC secret key.
        """
        self._hmac_secret = secret.encode()

    def record(self, response: ResponseRecord) -> str:
        """Record a response and write to JSONL.

        Args:
            response: The response record to store.

        Returns:
            The record ID.
        """
        record_id = str(uuid.uuid4())

        entry = {
            "record_id": record_id,
            "step_id": response.step_id,
            "responder_id": response.responder_id,
            "action_taken": response.action_taken,
            "at": response.at.isoformat(),
            "approved": response.approved,
        }

        if self._hmac_secret:
            content = json.dumps(entry, sort_keys=True)
            sig = hmac.new(self._hmac_secret, content.encode(), hashlib.sha256).hexdigest()
            entry["_hmac"] = sig

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

        self.records.append(response)
        return record_id

    def load_records(self, playbook_id: Optional[str] = None) -> list[ResponseRecord]:
        """Load records from JSONL file.

        Args:
            playbook_id: If provided, filter by playbook ID (stored in record metadata).

        Returns:
            List of response records.
        """
        if not os.path.exists(self.log_path):
            return []

        loaded: list[ResponseRecord] = []
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    record = ResponseRecord(
                        step_id=entry["step_id"],
                        responder_id=entry["responder_id"],
                        action_taken=entry["action_taken"],
                        at=datetime.fromisoformat(entry["at"]),
                        approved=entry.get("approved", False),
                    )
                    loaded.append(record)
                except (json.JSONDecodeError, KeyError):
                    continue

        self.records = loaded
        return loaded

    def append_comment(self, step_id: str, comment: str) -> str:
        """Append a human comment to an existing record.

        Args:
            step_id: The step ID to attach comment to.
            comment: The comment text.

        Returns:
            The comment entry ID.
        """
        comment_id = str(uuid.uuid4())
        entry = {
            "type": "comment",
            "comment_id": comment_id,
            "step_id": step_id,
            "comment": comment,
            "at": datetime.utcnow().isoformat(),
        }

        if self._hmac_secret:
            content = json.dumps(entry, sort_keys=True)
            sig = hmac.new(self._hmac_secret, content.encode(), hashlib.sha256).hexdigest()
            entry["_hmac"] = sig

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

        return comment_id

    def export_to_jsonl(self, output_path: str) -> bool:
        """Export records to a new JSONL file.

        Args:
            output_path: Path to export to.

        Returns:
            True if successful.
        """
        if not self.records:
            return False

        entries = []
        for record in self.records:
            entries.append({
                "step_id": record.step_id,
                "responder_id": record.responder_id,
                "action_taken": record.action_taken,
                "at": record.at.isoformat(),
                "approved": record.approved,
            })

        with open(output_path, "w", encoding="utf-8") as f:
            for entry in entries:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")

        return True

    def verify_entry(self, entry: dict) -> bool:
        """Verify HMAC signature of an entry.

        Args:
            entry: The JSON entry to verify.

        Returns:
            True if valid HMAC or no HMAC set, False if tampered.
        """
        if "_hmac" not in entry or not self._hmac_secret:
            return True

        stored_sig = entry["_hmac"]
        entry_copy = {k: v for k, v in entry.items() if k != "_hmac"}
        content = json.dumps(entry_copy, sort_keys=True)
        computed_sig = hmac.new(
            self._hmac_secret, content.encode(), hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(stored_sig, computed_sig)

    def get_log_path(self) -> str:
        """Get the log file path.

        Returns:
            Path to the JSONL log file.
        """
        return self.log_path