import json

import pytest

from jarvis.memory import MEMORY, remember
from jarvis.tools import REGISTRY, productivity, system
from jarvis.tools.productivity import safe_eval


def test_registry_builds_schemas_from_type_hints():
    schema = REGISTRY["set_reminder"].schema()["function"]
    assert schema["parameters"]["properties"]["minutes"]["type"] == "number"
    assert schema["parameters"]["required"] == ["message", "minutes"]
    assert REGISTRY["list_notes"].schema()["function"]["parameters"]["required"] == []
    assert {"web_search", "wikipedia", "weather", "open_app", "remember", "calculate"} <= set(REGISTRY)


@pytest.mark.parametrize("expr,expected", [("2+3*4", 14), ("2^10", 1024), ("sqrt(144)+1", 13), ("0.15*2400", 360), ("-(3-5)", 2)])
def test_safe_eval(expr, expected):
    assert safe_eval(expr) == pytest.approx(expected)


@pytest.mark.parametrize("expr", ["__import__('os').system('ls')", "open('x')", "2**99999", "a+1"])
def test_safe_eval_rejects_code(expr):
    out = json.loads(REGISTRY["calculate"].run({"expression": expr}))
    assert "error" in out


def test_notes_persist(isolated_data_dir):
    REGISTRY["add_note"].run({"text": "Buy milk"})
    REGISTRY["add_note"].run({"text": "Revise DSA graphs"})
    assert [n["text"] for n in json.loads(REGISTRY["list_notes"].run({"keyword": "dsa"}))] == ["Revise DSA graphs"]
    assert (isolated_data_dir / "notes.json").exists()


def test_reminder_fires(monkeypatch):
    fired = []
    monkeypatch.setattr(productivity, "REMINDER_CALLBACK", fired.append)
    out = productivity.set_reminder("stretch", 0.001)  # 60 ms
    assert out["set"]
    import time

    time.sleep(0.3)
    assert fired == ["Reminder: stretch"]
    assert productivity.set_reminder("x", 0)["error"]


def test_memory_remember_and_forget():
    remember("Aayan prefers Python")
    remember("Aayan prefers Python")  # no duplicates
    assert MEMORY.facts() == ["Aayan prefers Python"]
    assert MEMORY.forget("python") == 1 and MEMORY.facts() == []


def test_open_app_is_allow_listed(monkeypatch):
    launched = []
    monkeypatch.setattr(system.subprocess, "Popen", lambda cmd, **kw: launched.append(cmd))
    monkeypatch.setattr(system, "SYSTEM", "Windows")
    assert system.open_app("Notepad") == {"opened": "Notepad"}
    assert "error" in system.open_app("rm -rf /")
    assert launched == [["notepad"]]


def test_open_website_resolves_names(monkeypatch):
    opened = []
    monkeypatch.setattr(system.webbrowser, "open", opened.append)
    system.open_website("LeetCode")
    system.open_website("example.com")
    system.play_on_youtube("lofi beats")
    assert opened == ["https://leetcode.com", "https://example.com", "https://www.youtube.com/results?search_query=lofi+beats"]


def test_system_status_has_core_fields():
    s = system.system_status()
    assert {"cpu_percent", "memory_percent", "disk_percent"} <= set(s)
