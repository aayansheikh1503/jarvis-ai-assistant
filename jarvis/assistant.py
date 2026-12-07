"""The Jarvis brain: conversation history + an LLM tool-calling loop."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import config
from .memory import MEMORY, Memory
from .tools import REGISTRY, Tool

SYSTEM_PROMPT = """You are J.A.R.V.I.S., a witty, concise personal AI assistant. Address the user as {user}.
It is {now}. Your replies are often spoken aloud, so keep them short (1-3 sentences) unless asked for detail,
and avoid Markdown tables or long lists.
Use tools whenever they help: live facts, opening apps or sites, notes, reminders, maths. Never invent live data.
When the user tells you something lasting about themselves, call `remember`.
What you know about the user:
{facts}"""

MAX_STEPS = 6
HISTORY_TURNS = 10


@dataclass
class ToolCall:
    name: str
    arguments: str
    result: str


@dataclass
class Reply:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)


class Jarvis:
    def __init__(self, llm=None, model: str | None = None, memory: Memory | None = None, tools=None):
        if llm is None:
            from openai import OpenAI
            import os

            llm = OpenAI(base_url=config.LLM_BASE_URL, api_key=os.environ["LLM_API_KEY"])
        self.llm = llm
        self.model = model or config.LLM_MODEL
        self.memory = memory or MEMORY
        self.tools = dict(tools if tools is not None else REGISTRY)
        self._bind_memory_tools()
        self.history: list[dict] = []

    def _bind_memory_tools(self) -> None:
        """Point remember/forget at this assistant's own memory, so each user of the web app has their own."""
        if "remember" in self.tools:
            t = self.tools["remember"]
            self.tools["remember"] = Tool(t.name, t.description, lambda fact: (self.memory.add(fact), {"remembered": fact})[1], t.parameters)
        if "forget" in self.tools:
            t = self.tools["forget"]
            self.tools["forget"] = Tool(t.name, t.description, lambda keyword: {"forgotten": self.memory.forget(keyword)}, t.parameters)

    def _system(self) -> dict:
        facts = "\n".join(f"- {f}" for f in self.memory.facts()) or "- nothing yet"
        now = config.now().strftime("%A %d %B %Y, %I:%M %p")
        return {"role": "system", "content": SYSTEM_PROMPT.format(user=config.USER_NAME, now=now, facts=facts)}

    def ask(self, text: str) -> Reply:
        self.history.append({"role": "user", "content": text})
        messages = [self._system(), *self.history[-HISTORY_TURNS * 2 :]]
        schemas = [t.schema() for t in self.tools.values()]
        calls: list[ToolCall] = []

        for _ in range(MAX_STEPS):
            resp = self.llm.chat.completions.create(model=self.model, messages=messages, tools=schemas, temperature=0.4)
            msg = resp.choices[0].message
            if not msg.tool_calls:
                answer = (msg.content or "").strip()
                self.history.append({"role": "assistant", "content": answer})
                return Reply(answer, calls)
            messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
                {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls]})
            for tc in msg.tool_calls:
                t = self.tools.get(tc.function.name)
                try:
                    result = t.run(tc.function.arguments) if t else f'{{"error": "unknown tool {tc.function.name}"}}'
                except Exception as e:  # keep the conversation alive; let the model explain
                    result = f'{{"error": "{type(e).__name__}: {e}"}}'
                calls.append(ToolCall(tc.function.name, tc.function.arguments, result))
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

        answer = "Sorry, that took too many steps. Could you ask more specifically?"
        self.history.append({"role": "assistant", "content": answer})
        return Reply(answer, calls)

    def reset(self) -> None:
        self.history.clear()
