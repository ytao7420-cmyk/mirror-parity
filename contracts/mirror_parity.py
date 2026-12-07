# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""MirrorParity — two official public mirrors settled for agreement on a stated fact.

Validators independently fetch an official documentation page and decide whether
a frozen capability claim is EQUIVALENT, DIVERGENT, or UNCLEAR with that page.
The stored verdict is that consensus result. The contract never maps claim
wording, hostnames, or URL paths to an outcome, and it never asks an LLM only
to comment on a precomputed decision.

This is an evidence reading of a public docs page, not a product endorsement,
not a certification, and not a support commitment.
"""

from __future__ import annotations

import json
import typing
from dataclasses import dataclass

from genlayer import *


ALLOWED_VERDICTS = ("EQUIVALENT", "DIVERGENT", "UNCLEAR")
MAX_URL_LEN = 500
MAX_FACT_LEN = 2000
MAX_PAGE_CHARS = 12000
MAX_QUOTE_LEN = 400
MAX_RATIONALE_LEN = 800

CONSENSUS_PRINCIPLE = (
    "The verdict field must be exactly one of EQUIVALENT, DIVERGENT, or UNCLEAR, "
    "and must be identical between leader and validator. Quotes and rationale may "
    "differ in wording but must support the same verdict and be grounded in the "
    "fetched page texts. If the source cannot be read or is not a relevant "
    "official docs page, the verdict must be UNCLEAR. Do not invent quotes or "
    "facts beyond the provided texts."
)


def normalize_https_url(url: str, label: str) -> str:
    if not isinstance(url, str):
        raise Exception(f"{label} must be a string URL")
    cleaned = url.strip()
    if len(cleaned) < 12 or len(cleaned) > MAX_URL_LEN:
        raise Exception(f"{label} URL length is invalid")
    if not cleaned.lower().startswith("https://"):
        raise Exception(f"{label} must be an https URL")
    lowered = cleaned.lower()
    if any(token in lowered for token in (" ", "\n", "\r", "\t", "javascript:", "data:", "@")):
        raise Exception(f"{label} URL contains forbidden characters")
    if cleaned.lower() == "https://":
        raise Exception(f"{label} URL is incomplete")
    host_and_path = cleaned[8:]
    if "." not in host_and_path.split("/")[0]:
        raise Exception(f"{label} URL host is invalid")
    return cleaned


def normalize_fact(fact: str) -> str:
    if not isinstance(fact, str):
        raise Exception("fact must be text")
    cleaned = fact.strip()
    if len(cleaned) < 8 or len(cleaned) > MAX_FACT_LEN:
        raise Exception("fact length is invalid")
    return cleaned


def _clip(value: str, limit: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def normalize_decision(raw: typing.Any) -> dict[str, str]:
    """Deterministically parse a consensus JSON payload. Does not decide the verdict."""
    if isinstance(raw, dict):
        payload = raw
    else:
        text = str(raw or "").strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:]
            text = text.strip()
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            raise Exception("consensus result is not JSON")
        payload = json.loads(text[start : end + 1])
    if not isinstance(payload, dict):
        raise Exception("consensus result is not an object")
    verdict = str(payload.get("verdict", "")).strip().upper()
    if verdict not in ALLOWED_VERDICTS:
        raise Exception("consensus verdict is not an allowed label")
    return {
        "verdict": verdict,
        "left_quote": _clip(payload.get("left_quote", ""), MAX_QUOTE_LEN),
        "right_quote": _clip(payload.get("right_quote", ""), MAX_QUOTE_LEN),
        "rationale": _clip(payload.get("rationale", ""), MAX_RATIONALE_LEN),
    }


@allow_storage
@dataclass
class Case:
    opener: Address
    fact: str
    left_url: str
    right_url: str
    status: str
    verdict: str
    rationale: str
    left_quote: str
    right_quote: str
    consensus_principle: str


class MirrorParity(gl.Contract):
    owner: Address
    cases: TreeMap[str, Case]
    case_ids: DynArray[str]
    next_index: u256

    def __init__(self):
        self.owner = gl.message.sender_address
        self.next_index = u256(0)

    def _new_id(self) -> str:
        self.next_index = self.next_index + u256(1)
        return "mp-" + str(int(self.next_index))

    @gl.public.write
    def open_case(self, fact: str, left_url: str, right_url: str) -> None:
        statement = normalize_fact(fact)
        left = normalize_https_url(left_url, "left")
        right = normalize_https_url(right_url, "right")
        if left.lower() == right.lower():
            raise Exception("left and right URLs must differ")
        case_id = self._new_id()
        self.cases[case_id] = Case(
            opener=gl.message.sender_address,
            fact=statement,
            left_url=left,
            right_url=right,
            status="OPEN",
            verdict="",
            rationale="",
            left_quote="",
            right_quote="",
            consensus_principle="",
        )
        self.case_ids.append(case_id)

    @gl.public.write
    def adjudicate(self, case_id: str) -> None:
        if case_id not in self.cases:
            raise Exception("unknown case")
        stored = self.cases[case_id]
        if stored.status != "OPEN":
            raise Exception("case already settled")

        fact = str(stored.fact)
        left_url = str(stored.left_url)
        right_url = str(stored.right_url)
        principle = CONSENSUS_PRINCIPLE

        def evaluate() -> str:
            def fetch(url: str) -> str:
                try:
                    page = gl.nondet.web.render(url, mode="text")
                    if isinstance(page, (bytes, bytearray)):
                        page = page.decode("utf-8", "replace")
                    text = str(page or "").strip()
                    if not text:
                        return "[FETCH_FAILED] empty page"
                    return text[:MAX_PAGE_CHARS]
                except Exception as exc:
                    return "[FETCH_FAILED] " + type(exc).__name__

            left_text = fetch(left_url)
            right_text = fetch(right_url)
            prompt = f"""You are reading two official public web pages to assess whether they agree about a frozen factual statement. This is an evidence reading of the fetched texts, not authenticity proof and not a legal determination.

Stated fact to check across both pages:
{fact}

Left page URL:
{left_url}

Left page text:
{left_text}

Right page URL:
{right_url}

Right page text:
{right_text}

Return ONLY compact JSON with these keys:
- verdict: exactly EQUIVALENT, DIVERGENT, or UNCLEAR
- left_quote: a short quote from the left page, or empty if unread
- right_quote: a short quote from the right page, or empty if unread
- rationale: one or two sentences explaining the verdict from the texts

Rules:
- EQUIVALENT if both fetched pages reasonably support the same reading of the stated fact.
- DIVERGENT if the pages reasonably conflict with each other about the stated fact, or one supports it while the other clearly conflicts.
- UNCLEAR if a source failed to load, is unrelated, or is insufficient to decide.
- Never invent quotes that do not appear in the fetched texts.
"""
            raw = gl.nondet.exec_prompt(prompt)
            return json.dumps(normalize_decision(raw), sort_keys=True, ensure_ascii=False)

        agreed = gl.eq_principle.prompt_comparative(evaluate, principle)
        decision = normalize_decision(agreed)

        stored.status = "SETTLED"
        stored.verdict = decision["verdict"]
        stored.rationale = decision["rationale"]
        stored.left_quote = decision["left_quote"]
        stored.right_quote = decision["right_quote"]
        stored.consensus_principle = principle

    @gl.public.view
    def get_owner(self) -> Address:
        return self.owner

    @gl.public.view
    def case_count(self) -> u256:
        return self.next_index

    @gl.public.view
    def list_case_ids(self) -> DynArray[str]:
        return self.case_ids

    @gl.public.view
    def get_case(self, case_id: str) -> dict:
        if case_id not in self.cases:
            raise Exception("unknown case")
        item = self.cases[case_id]
        return {
            "id": case_id,
            "opener": item.opener,
            "fact": item.fact,
            "left_url": item.left_url,
            "right_url": item.right_url,
            "status": item.status,
            "verdict": item.verdict,
            "rationale": item.rationale,
            "left_quote": item.left_quote,
            "right_quote": item.right_quote,
            "consensus_principle": item.consensus_principle,
        }

    @gl.public.view
    def get_settlement(self, case_id: str) -> dict:
        item = self.get_case(case_id)
        return {
            "id": item["id"],
            "status": item["status"],
            "verdict": item["verdict"],
            "rationale": item["rationale"],
        }
