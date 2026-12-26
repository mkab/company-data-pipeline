from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from anthropic.types import ToolParam

# Committed next to the code that grades them,
# so a change to an expected answer is a reviewed PR
EVAL_CASES_PATH = Path(__file__).parent / "cases.toml"

REPOSITORY_ROOT = Path(__file__).parents[2]
# Gitignored: the full results, one file per report
EVAL_RESULTS_DIR = REPOSITORY_ROOT / "eval-results"
# Committed: what a reader sees without running the evals
LATEST_SUMMARY_PATH = REPOSITORY_ROOT / "docs" / "evals" / "latest.md"

MAX_MODEL_CALLS = 15

# Per reply, thinking included
MAX_REPLY_TOKENS = 16_000

SUBMIT_ANSWER_TOOL_NAME = "submit_answer"

SYSTEM_PROMPT = (
    "Answer the question using only what the tools return, never what you remember. "
    f"Give your answer by calling `{SUBMIT_ANSWER_TOOL_NAME}` once. "
    "Give numbers in full, not in thousands or millions. "
    "When the data is not there, set `no_data`."
)

# Offered by the agent loop only, never by the MCP server.
# Strict, so its input reads as a `SubmittedAnswer`:
# a strict tool needs every property required and no other allowed
SUBMIT_ANSWER_TOOL: ToolParam = {
    "name": SUBMIT_ANSWER_TOOL_NAME,
    "description": "Submit the final answer to the question. This ends the conversation.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "value": {
                "type": ["string", "null"],
                "description": (
                    "The answer alone: a number in full as plain digits, a CIK or a name. "
                    "Null when the data is not there"
                ),
            },
            "unit": {
                "type": ["string", "null"],
                "description": "The unit of a number, such as `USD`. Null when it has none",
            },
            "no_data": {
                "type": "boolean",
                "description": "Whether the data needed to answer is not there",
            },
        },
        "required": ["value", "unit", "no_data"],
        "additionalProperties": False,
    },
}
