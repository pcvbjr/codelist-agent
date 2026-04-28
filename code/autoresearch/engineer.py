"""Claude pattern engineer. Authors and revises a regex codelist based on
PHI-safe aggregate statistics. Never sees patient text."""
import json
import random
import re
import time
from dataclasses import dataclass, field

from anthropic import Anthropic, APIError
from dotenv import load_dotenv

from code.autoresearch.checklist import CRITIC_CHECKLIST
from code.autoresearch.pattern_stats import EnsembleStats

load_dotenv()

CLAUDE_MODEL = "claude-opus-4-7"
_client = Anthropic()


ENGINEER_SYSTEM_TEMPLATE = """You are a regex engineer authoring a cohort-definition codelist.

You will NEVER see patient text or matched spans — only aggregate pattern statistics on a
labeled sample of discharge summaries.

Medical intent for this cohort:
{medical_intent}

Each iteration you will:
1. Output a JSON object with a single key "patterns" whose value is a list of Python-style regex
   strings. Example: {{"patterns": ["\\\\bdiabetes\\\\b", "\\\\bT2DM\\\\b"]}}
2. Receive an EnsembleStats report: overall F1 and per-pattern diagnostics
   (tp_count, fp_count, hit_rate_*, unique_*, precision_if_removed, recall_if_removed).
3. Revise and repeat until satisfied or F1 plateaus.

Return ONLY the JSON object on every turn — no prose, no markdown fences.

Failure modes to watch for:

{checklist}

JSON escaping note: in the JSON you return, a regex `\\b` must be written as `\\\\b` so
it decodes to a single backslash-b. A pattern string like `\\bdiabetes\\b` is correctly
encoded as "\\\\bdiabetes\\\\b" in JSON.
"""


@dataclass
class EngineerThread:
    medical_intent: str
    messages: list[dict] = field(default_factory=list)

    @property
    def system(self) -> str:
        return ENGINEER_SYSTEM_TEMPLATE.format(
            medical_intent=self.medical_intent,
            checklist=CRITIC_CHECKLIST,
        )


_REGEX_METACHARS = "bBdDsSwWAZnrtv"


def _normalize_escapes(pattern: str) -> str:
    """Collapse `\\X` → `\\X` for regex metachars. Claude occasionally over-escapes
    and emits e.g. `\\\\b` (literal backslash + b) when it meant `\\b` (word boundary).
    Literal backslash + letter is almost never intended in medical regex."""
    return re.sub(rf"\\\\([{_REGEX_METACHARS}])", r"\\\1", pattern)


def _parse_patterns(raw: str) -> list[str]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```\s*$", "", raw)
    data = json.loads(raw)
    patterns = data.get("patterns", [])
    out: list[str] = []
    for p in patterns:
        if not isinstance(p, str):
            continue
        p = _normalize_escapes(p)
        try:
            re.compile(p, re.IGNORECASE)
            out.append(p)
        except re.error:
            continue
    return out


def _call_claude(thread: EngineerThread, max_retries: int = 5) -> str:
    for attempt in range(max_retries):
        try:
            resp = _client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=4096,
                system=thread.system,
                messages=thread.messages,
            )
            break
        except APIError as e:
            status = getattr(e, "status_code", None)
            if status in (429, 500, 502, 503, 504, 529) and attempt < max_retries - 1:
                delay = (2**attempt) + random.random()
                print(f"  claude {status}, retry in {delay:.1f}s")
                time.sleep(delay)
                continue
            raise
    text = next(
        b.text for b in resp.content if getattr(b, "type", None) == "text"
    ).strip()
    thread.messages.append({"role": "assistant", "content": text})
    return text


def propose_initial(thread: EngineerThread) -> list[str]:
    thread.messages.append(
        {
            "role": "user",
            "content": (
                "Propose your initial codelist. "
                "Output ONLY the JSON object: {\"patterns\": [...]}."
            ),
        }
    )
    return _parse_patterns(_call_claude(thread))


def revise(thread: EngineerThread, stats: EnsembleStats) -> list[str]:
    thread.messages.append(
        {
            "role": "user",
            "content": (
                f"Here are the stats for your last proposal:\n\n{stats.to_json()}\n\n"
                "Revise. Output ONLY the JSON object: {\"patterns\": [...]}."
            ),
        }
    )
    return _parse_patterns(_call_claude(thread))
