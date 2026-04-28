"""Claude-side advisor runner. Must not read MIMIC data."""
from dataclasses import dataclass, field

from anthropic import Anthropic
from dotenv import load_dotenv

from code.agent.system_prompt import ADVISOR_SYSTEM
from code.agent.tools import TOOL_DEFS, ToolRuntime

load_dotenv()

_client = Anthropic()
CLAUDE_MODEL = "claude-opus-4-7"


@dataclass
class ConversationLog:
    messages: list[dict] = field(default_factory=list)


def advisor_turn(user_message: str, convo: ConversationLog, runtime: ToolRuntime) -> str:
    """Append user message, run Claude with tool use, append assistant reply, return text."""
    convo.messages.append({"role": "user", "content": user_message})

    while True:
        resp = _client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4096,
            system=ADVISOR_SYSTEM,
            tools=TOOL_DEFS,
            messages=convo.messages,
        )
        convo.messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason != "tool_use":
            texts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
            return "\n".join(texts)

        tool_results = []
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use":
                try:
                    result = runtime.dispatch(block.name, block.input)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": str(result),
                        }
                    )
                except Exception as e:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Error: {e}",
                            "is_error": True,
                        }
                    )
        convo.messages.append({"role": "user", "content": tool_results})
