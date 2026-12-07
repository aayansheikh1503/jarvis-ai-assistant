"""A tiny registry that turns Python functions into LLM tool schemas."""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass
from typing import Any, Callable, get_type_hints

_JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


@dataclass
class Tool:
    name: str
    description: str
    func: Callable[..., Any]
    parameters: dict

    def schema(self) -> dict:
        return {"type": "function", "function": {"name": self.name, "description": self.description, "parameters": self.parameters}}

    def run(self, arguments: str | dict) -> str:
        args = json.loads(arguments or "{}") if isinstance(arguments, str) else arguments
        result = self.func(**args)
        return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)


REGISTRY: dict[str, Tool] = {}


def tool(description: str, **param_docs: str):
    """Register a function as a tool. Parameter types come from type hints;
    parameters without defaults are required. Pass per-parameter descriptions as kwargs."""

    def wrap(func):
        hints = get_type_hints(func)
        props, required = {}, []
        for name, p in inspect.signature(func).parameters.items():
            props[name] = {"type": _JSON_TYPES.get(hints.get(name, str), "string")}
            if name in param_docs:
                props[name]["description"] = param_docs[name]
            if p.default is inspect.Parameter.empty:
                required.append(name)
        REGISTRY[func.__name__] = Tool(
            func.__name__, description, func, {"type": "object", "properties": props, "required": required}
        )
        return func

    return wrap
