"""Tool registry. Importing this package registers every built-in tool."""
from .registry import REGISTRY, Tool, tool  # noqa: F401
from . import info, productivity, system  # noqa: F401,E402
