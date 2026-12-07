"""Notes, reminders and a safe calculator."""
from __future__ import annotations

import ast
import json
import math
import operator
import threading
from datetime import datetime, timedelta

from .. import config
from .registry import tool

# ---------- calculator (no eval: walks the AST and allows only maths) ----------
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
        ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {n: getattr(math, n) for n in ("sqrt", "sin", "cos", "tan", "log", "log10", "exp", "factorial", "floor", "ceil")}
_FUNCS.update(abs=abs, round=round)
_CONSTS = {"pi": math.pi, "e": math.e}


def safe_eval(expr: str) -> float:
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("exponent too large")
            return _OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Name) and node.id in _CONSTS:
            return _CONSTS[node.id]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError(f"unsupported expression: {ast.dump(node)[:40]}")

    return ev(ast.parse(expr.replace("^", "**"), mode="eval"))


@tool("Evaluate a maths expression exactly, e.g. '15% of 2400' as '0.15*2400', or 'sqrt(144)+2^5'.",
      expression="arithmetic expression")
def calculate(expression: str) -> dict:
    try:
        return {"expression": expression, "result": safe_eval(expression)}
    except (ValueError, SyntaxError, ZeroDivisionError, TypeError, OverflowError) as e:
        return {"error": str(e)}


# ---------- notes ----------
def _notes_file():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    return config.DATA_DIR / "notes.json"


def _load_notes() -> list[dict]:
    f = _notes_file()
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []


@tool("Save a note for the user.", text="the note")
def add_note(text: str) -> dict:
    notes = _load_notes()
    notes.append({"id": len(notes) + 1, "text": text, "created": datetime.now().isoformat(timespec="minutes")})
    _notes_file().write_text(json.dumps(notes, indent=2), encoding="utf-8")
    return {"saved": True, "id": notes[-1]["id"]}


@tool("List the user's saved notes, optionally filtered by a keyword.", keyword="optional filter")
def list_notes(keyword: str = "") -> list[dict]:
    return [n for n in _load_notes() if keyword.lower() in n["text"].lower()]


# ---------- reminders ----------
REMINDER_CALLBACK = print  # replaced by the UI so reminders are spoken / shown
_pending: list[dict] = []


@tool("Set a reminder that fires after a number of minutes.", message="what to remind about", minutes="minutes from now")
def set_reminder(message: str, minutes: float) -> dict:
    if not 0 < minutes <= 24 * 60:
        return {"error": "minutes must be between 0 and 1440"}
    due = datetime.now() + timedelta(minutes=minutes)
    item = {"message": message, "due": due.strftime("%I:%M %p")}
    _pending.append(item)

    def fire():
        _pending.remove(item)
        REMINDER_CALLBACK(f"Reminder: {message}")

    t = threading.Timer(minutes * 60, fire)
    t.daemon = True
    t.start()
    return {"set": True, **item}


@tool("List reminders that have not fired yet.")
def list_reminders() -> list[dict]:
    return list(_pending)
