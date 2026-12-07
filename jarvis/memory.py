"""Long-term memory: facts about the user that persist between sessions."""
from __future__ import annotations

import json
from pathlib import Path

from . import config
from .tools.registry import tool


class Memory:
    def __init__(self, path: Path | None = None):
        self._path = path

    @property
    def path(self) -> Path:
        return self._path or config.DATA_DIR / "memory.json"

    def facts(self) -> list[str]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def add(self, fact: str) -> None:
        facts = self.facts()
        if fact not in facts:
            facts.append(fact)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(facts, indent=2), encoding="utf-8")

    def forget(self, keyword: str) -> int:
        facts = self.facts()
        kept = [f for f in facts if keyword.lower() not in f.lower()]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(kept, indent=2), encoding="utf-8")
        return len(facts) - len(kept)


MEMORY = Memory()


@tool("Remember a lasting fact about the user (name, preferences, goals, schedule). "
      "Use when the user shares something worth knowing next time.", fact="one short fact")
def remember(fact: str) -> dict:
    MEMORY.add(fact)
    return {"remembered": fact}


@tool("Forget remembered facts that contain a keyword.", keyword="word to match")
def forget(keyword: str) -> dict:
    return {"forgotten": MEMORY.forget(keyword)}
