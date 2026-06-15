from __future__ import annotations

from backend.app.opencode.events import is_auth_error, parse_line


def test_blank_line_ignored():
    assert parse_line("\n") is None
    assert parse_line("   ") is None


def test_plain_log():
    ev = parse_line("doing some work")
    assert ev is not None and ev.type == "log" and ev.text == "doing some work"


def test_auth_error_detected():
    ev = parse_line("Error: unauthorized - token expired")
    assert ev is not None and ev.type == "error"
    assert is_auth_error(ev)


def test_json_event_mapped():
    ev = parse_line('{"type": "tool", "text": "read(a.py)"}')
    assert ev is not None and ev.type == "tool_call"
    assert ev.text == "read(a.py)"


def test_json_diff_event():
    ev = parse_line('{"type": "diff", "text": "@@ -1 +1 @@"}')
    assert ev is not None and ev.type == "diff"
