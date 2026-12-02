"""The model client. One interface, two implementations: LiteLLM for a real model and a
deterministic stub for tests and SMOKE runs.

LiteLLM is the library the free agent uses through OpenHands, pinned to the same version, so
both arms reach a model the same way and the same code runs an OpenAI or a Claude model. The
request is plain text in, plain text out: no temperature, no forced tool choice, no
provider-specific structured output. The harness validates the JSON itself."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ModelReply:
    text: str
    usage: dict = field(default_factory=dict)     # prompt_tokens, completion_tokens when the provider reports them
    cost_usd: float | None = None


class ModelClient(Protocol):
    model_id: str

    def complete(self, role: str, system: str, payload: dict, schema: dict, repair: dict | None = None) -> ModelReply: ...


def litellm_model(model: str) -> str:
    """LiteLLM wants provider/model. A bare OpenAI id gets the openai/ prefix (same rule as the free agent)."""
    return model if "/" in model else f"openai/{model}"


def provider_credentials(model: str, env=None) -> tuple[str, str | None]:
    """The API key and base URL for the model's provider: the free agent's rule, copied so both arms
    pick a key the same way (src/baseline/baseline/run_case.py).

    Claude models (anthropic/...) use ANTHROPIC_API_KEY and the provider's own endpoint. Every other
    model uses LLM_API_KEY and the optional LLM_BASE_URL. One arm of an experiment can then run on a
    second provider by changing LLM_MODEL alone."""
    import os

    env = os.environ if env is None else env
    if litellm_model(model).startswith("anthropic/"):
        key = env.get("ANTHROPIC_API_KEY")
        if not key:
            raise SystemExit("ANTHROPIC_API_KEY is not set (needed for an anthropic/ model)")
        return key, None
    key = env.get("LLM_API_KEY")
    if not key:
        raise SystemExit("LLM_API_KEY is not set")
    return key, env.get("LLM_BASE_URL") or None


def render_user(payload: dict, schema: dict, repair: dict | None = None) -> str:
    """The user message of a role call: the input as JSON, the schema the answer must match, and,
    on the one repair retry, the previous answer with the reason it was refused."""
    parts = ["INPUT", json.dumps(payload, indent=1),
             "Answer with one JSON object that matches this schema, and nothing else:", json.dumps(schema, indent=1)]
    if repair:
        parts += ["Your previous answer was refused.", "Reason: " + str(repair.get("error")),
                  "Previous answer:", str(repair.get("previous_output")), "Return the corrected JSON object only."]
    return "\n\n".join(parts)


def extract_json(text: str):
    """The JSON object in a model reply. Accepts a bare object, a fenced block, or an object with
    text around it; raises ValueError otherwise."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty reply")
    s = text.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in the reply")
    try:
        return json.loads(s[start:end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"reply is not valid JSON: {e}") from None


class LiteLLMClient:
    def __init__(self, model: str, api_key: str, base_url: str | None = None, reasoning_effort: str | None = None,
                 max_output_tokens: int | None = None, timeout: int = 180, num_retries: int = 2, extra: dict | None = None):
        self.extra = dict(extra or {})     # further completion arguments; the tests pass LiteLLM's mock_response
        self.model_id = model
        self.model = litellm_model(model)
        self.api_key, self.base_url, self.reasoning_effort = api_key, base_url, reasoning_effort
        # Anthropic requires max_tokens and counts thinking against it, so a Claude model gets room by
        # default. Other providers keep their own default unless HARNESS_MAX_OUTPUT_TOKENS is set.
        self.max_output_tokens = max_output_tokens if max_output_tokens else (16000 if self.model.startswith("anthropic/") else None)
        self.timeout, self.num_retries = timeout, num_retries

    def complete(self, role: str, system: str, payload: dict, schema: dict, repair: dict | None = None) -> ModelReply:
        import litellm  # imported here so tests and the stub never load it

        kwargs = dict(model=self.model, api_key=self.api_key, drop_params=True, num_retries=self.num_retries, timeout=self.timeout,
                      messages=[{"role": "system", "content": system},
                                {"role": "user", "content": render_user(payload, schema, repair)}])
        if self.base_url:
            kwargs["api_base"] = self.base_url
        if self.reasoning_effort:
            kwargs["reasoning_effort"] = self.reasoning_effort
        if self.max_output_tokens:
            kwargs["max_tokens"] = self.max_output_tokens
        resp = litellm.completion(**kwargs, **self.extra)
        text = resp.choices[0].message.content or ""
        usage = {}
        u = getattr(resp, "usage", None)
        if u is not None:
            usage = {k: int(getattr(u, k)) for k in ("prompt_tokens", "completion_tokens") if isinstance(getattr(u, k, None), (int, float))}
        try:
            # OpenRouter reports billed cost, including its routing/cache choices.
            # Prefer it to a local catalogue estimate when available.
            reported = getattr(u, "cost", None) if u is not None else None
            cost = float(reported) if reported is not None else float(litellm.completion_cost(completion_response=resp))
        except Exception:  # noqa: BLE001  a model LiteLLM has no price for
            cost = None
        return ModelReply(text=text, usage=usage, cost_usd=cost)


class StubClient:
    """No model. Deterministic, schema-valid answers built from the input, so the whole chain can be
    checked without a key: the first candidates as hypotheses (all positive), the default test for
    each, keep for every variable the audit is asked about, and the two half-sample checks."""

    model_id = "stub"

    def complete(self, role: str, system: str, payload: dict, schema: dict, repair: dict | None = None) -> ModelReply:
        if role == "hypothesis":
            cands = payload["candidates"][: payload["max_hypotheses"]]
            # the schema decides whether a hypothesis has a reason (harness parameter hypothesis_reason)
            wants_reason = "reason" in schema["properties"]["hypotheses"]["items"]["properties"]
            out = {"hypotheses": [{"variable": c["variable"], "direction": "positive", **({"reason": "stub model"} if wants_reason else {})}
                                  for c in cands]}
        elif role == "design":
            hyps = payload["hypotheses"][: payload["max_tests"]]
            out = {"tests": [{"variable": h["variable"], "direction": h["direction"],
                              "test": {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal"}} for h in hyps]}
        elif role == "audit":
            out = {"verdicts": [{"variable": v, "verdict": "keep", "reason": "stub model"} for v in payload["candidates"]]}
        elif role == "robustness":
            menu = [m["check"] for m in payload["menu"]]
            want = [c for c in ("first_half", "second_half") if c in menu]
            pairs = [(c["variable"], k) for c in payload["claims"] for k in want]
            out = {"checks": [{"variable": v, "check": k} for v, k in pairs[: payload["max_robustness"]]]}
        else:
            raise ValueError(f"unknown role {role}")
        return ModelReply(text=json.dumps(out))
