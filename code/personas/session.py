"""Orchestrates a conversation: persona (Claude) <-> advisor (Claude, with tools)."""
import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

from code.agent.advisor import ConversationLog, advisor_turn
from code.agent.tools import ToolRuntime
from code.personas.prompts import Persona
from code.registry.search import RegistrySearch
from code.registry.store import CodelistStore

load_dotenv()

_client = Anthropic()
CLAUDE_MODEL = "claude-opus-4-7"


@dataclass
class SessionRecord:
    session_id: str
    persona_key: str
    outcome: str  # satisfied | abandoned | turn_limit
    transcript: list[dict] = field(default_factory=list)
    tool_events: list[dict] = field(default_factory=list)


def _persona_reply(persona: Persona, advisor_text: str, history: list[dict]) -> str:
    history.append({"role": "user", "content": advisor_text})
    resp = _client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1024,
        system=persona.system_prompt,
        messages=history,
    )
    text = "\n".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
    history.append({"role": "assistant", "content": text})
    return text


def run_session(persona: Persona, store: CodelistStore, search: RegistrySearch) -> SessionRecord:
    session_id = f"{persona.key}-{uuid.uuid4().hex[:8]}"
    convo = ConversationLog()
    persona_history: list[dict] = []

    runtime = ToolRuntime(
        store=store,
        search=search,
        current_persona=persona.display_name,
        current_session=session_id,
    )

    user_msg = persona.opening_message
    transcript: list[dict] = []
    outcome = "turn_limit"

    for turn in range(persona.turn_limit):
        advisor_reply = advisor_turn(user_msg, convo, runtime)
        transcript.append({"turn": turn, "persona": user_msg, "advisor": advisor_reply})

        user_msg = _persona_reply(persona, advisor_reply, persona_history)
        if user_msg.startswith("SATISFIED:"):
            transcript.append({"turn": turn + 1, "persona": user_msg, "advisor": None})
            outcome = "satisfied"
            break
        if user_msg.startswith("ABANDONED:"):
            transcript.append({"turn": turn + 1, "persona": user_msg, "advisor": None})
            outcome = "abandoned"
            break

    tool_events: list[dict] = []
    for msg in convo.messages:
        content = msg.get("content")
        if isinstance(content, list):
            for block in content:
                block_type = getattr(block, "type", None) or (
                    block.get("type") if isinstance(block, dict) else None
                )
                if block_type == "tool_use":
                    tool_events.append(
                        {
                            "role": "tool_call",
                            "name": getattr(block, "name", None)
                            or (block.get("name") if isinstance(block, dict) else None),
                            "input": getattr(block, "input", None)
                            or (block.get("input") if isinstance(block, dict) else None),
                        }
                    )
                elif block_type == "tool_result":
                    tool_events.append(
                        {
                            "role": "tool_result",
                            "content": getattr(block, "content", None)
                            or (block.get("content") if isinstance(block, dict) else None),
                        }
                    )

    record = SessionRecord(
        session_id=session_id,
        persona_key=persona.key,
        outcome=outcome,
        transcript=transcript,
        tool_events=tool_events,
    )
    Path("data/sessions").mkdir(parents=True, exist_ok=True)
    Path(f"data/sessions/{session_id}.json").write_text(json.dumps(asdict(record), indent=2))
    return record
