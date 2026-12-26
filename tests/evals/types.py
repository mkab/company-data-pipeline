from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from anthropic.types import MessageParam, ToolParam


@dataclass(frozen=True)
class ModelRequest:
    """One call the agent loop made to the model."""

    model: str
    system: str
    messages: list[MessageParam]
    tools: list[ToolParam]
