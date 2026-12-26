from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from anthropic.types import Message, MessageParam, ToolParam


class ModelClient(Protocol):
    """What the agent loop needs of the Claude API: `AsyncAnthropic().messages` is one."""

    async def create(
        self,
        *,
        model: str,
        max_tokens: int,
        system: str,
        messages: list[MessageParam],
        tools: list[ToolParam],
    ) -> Message: ...
