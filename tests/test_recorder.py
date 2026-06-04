"""Tests for red team response recorder."""
import json
import os
import tempfile
from datetime import datetime

import pytest

from src.redteam.playbook import ResponseRecord
from src.redteam.recorder import ResponseRecorder


class TestResponseRecorder:
    """Tests for ResponseRecorder class."""

    def test_record_response(self):
        """Test recording a response."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            record = ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Activated fallback",
            )
            record_id = recorder.record(record)

            assert record_id is not None
            assert len(recorder.records) == 1

            with open(log_path, "r") as f:
                lines = f.readlines()
            assert len(lines) == 1
            entry = json.loads(lines[0])
            assert entry["step_id"] == "step-001"
            assert entry["action_taken"] == "Activated fallback"
        finally:
            os.unlink(log_path)

    def test_record_with_hmac(self):
        """Test recording with HMAC."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            recorder.set_hmac_secret("test-secret")
            record = ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Test action",
            )
            recorder.record(record)

            with open(log_path, "r") as f:
                entry = json.loads(f.readline())
            assert "_hmac" in entry
            assert recorder.verify_entry(entry) is True
        finally:
            os.unlink(log_path)

    def test_verify_tampered_entry(self):
        """Test detection of tampered entry."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            recorder.set_hmac_secret("test-secret")
            record = ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Test action",
            )
            recorder.record(record)

            with open(log_path, "r") as f:
                entry = json.loads(f.readline())

            entry["action_taken"] = "TAMPERED"
            assert recorder.verify_entry(entry) is False
        finally:
            os.unlink(log_path)

    def test_load_records(self):
        """Test loading records from file."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl", mode="w") as f:
            f.write(
                json.dumps({
                    "step_id": "step-001",
                    "responder_id": "op-001",
                    "action_taken": "Action 1",
                    "at": datetime.utcnow().isoformat(),
                    "approved": False,
                }) + "\n"
            )
            f.write(
                json.dumps({
                    "step_id": "step-002",
                    "responder_id": "op-002",
                    "action_taken": "Action 2",
                    "at": datetime.utcnow().isoformat(),
                    "approved": True,
                }) + "\n"
            )
            log_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            records = recorder.load_records()

            assert len(records) == 2
            assert records[0].step_id == "step-001"
            assert records[1].approved is True
        finally:
            os.unlink(log_path)

    def test_load_empty_file(self):
        """Test loading from non-existent file returns empty list."""
        recorder = ResponseRecorder("/nonexistent/path.jsonl")
        records = recorder.load_records()
        assert records == []

    def test_append_comment(self):
        """Test appending a comment."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            comment_id = recorder.append_comment("step-001", "Need to verify this")

            assert comment_id is not None

            with open(log_path, "r") as f:
                entry = json.loads(f.readline())
            assert entry["type"] == "comment"
            assert entry["step_id"] == "step-001"
            assert entry["comment"] == "Need to verify this"
        finally:
            os.unlink(log_path)

    def test_export_to_jsonl(self):
        """Test exporting records to JSONL."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            export_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            recorder.record(ResponseRecord(
                step_id="step-001",
                responder_id="op-001",
                action_taken="Action 1",
            ))
            recorder.record(ResponseRecord(
                step_id="step-002",
                responder_id="op-002",
                action_taken="Action 2",
            ))

            result = recorder.export_to_jsonl(export_path)

            assert result is True
            assert os.path.exists(export_path)

            with open(export_path, "r") as f:
                lines = f.readlines()
            assert len(lines) == 2
        finally:
            os.unlink(log_path)
            os.unlink(export_path)

    def test_export_empty_records(self):
        """Test exporting empty records returns False."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            log_path = f.name
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jsonl") as f:
            export_path = f.name

        try:
            recorder = ResponseRecorder(log_path)
            result = recorder.export_to_jsonl(export_path)
            assert result is False
        finally:
            os.unlink(log_path)
            os.unlink(export_path)

    def test_get_log_path(self):
        """Test getting log path."""
        recorder = ResponseRecorder("/path/to/log.jsonl")
        assert recorder.get_log_path() == "/path/to/log.jsonl"