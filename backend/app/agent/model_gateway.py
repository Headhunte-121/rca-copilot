"""Single module wrapping the LLM provider: env model IDs, backoff, JSON schema + repair, logging."""
from __future__ import annotations

import json
import logging
import random
import re
import threading
import time
from typing import Any, Callable, Dict, Optional, Type

import groq
from pydantic import BaseModel, ValidationError

from app.agent import llm_settings
from app.agent.rate_limiter import DailyLimitExceeded, SlidingWindowLimiter
from app.core.config import get_settings

log = logging.getLogger("app.llm")
_RETRYABLE = (groq.RateLimitError, groq.APITimeoutError, groq.APIConnectionError, groq.InternalServerError)
_CHARS_PER_TOKEN = 3.5
_RESERVED_OUTPUT = {"primary": 2200, "fast": 500}  # typical completion size seen per tier; corrected after each call

_limiters: Dict[str, SlidingWindowLimiter] = {}
_limiters_lock = threading.Lock()
_run_hooks = threading.local()  # per node thread: cancellation check and rate-limit wait notice


def _limiter_for(model: str) -> Optional[SlidingWindowLimiter]:
    """Groq's limits apply per model, so each model gets its own window. The paid plan is not paced."""
    if llm_settings.plan() == llm_settings.PAID:
        return None
    with _limiters_lock:
        if model not in _limiters:
            s = get_settings()
            _limiters[model] = SlidingWindowLimiter(s.groq_tpm_limit, s.groq_rpm_limit, s.groq_tpd_limit, s.groq_rpd_limit)
        return _limiters[model]


def _estimate_tokens(request: Dict[str, Any], is_fast: bool) -> int:
    return int(len(json.dumps(request, default=str)) / _CHARS_PER_TOKEN) + _RESERVED_OUTPUT["fast" if is_fast else "primary"]


def set_run_hooks(check: Optional[Callable[[], None]] = None, on_wait: Optional[Callable[[float], None]] = None) -> None:
    _run_hooks.check, _run_hooks.on_wait = check, on_wait


class LLMError(Exception):
    def __init__(self, message: str, retryable: bool = True, user_message: Optional[str] = None):
        super().__init__(message)
        self.retryable = retryable
        self.user_message = user_message  # shown in chat when the user can act on it


def _daily_limit_error() -> LLMError:
    return LLMError("Daily model limit reached", retryable=False,
                    user_message="The daily Groq limit for this model has been reached. The record is unchanged; "
                                 "try again later, or switch to the paid plan in AI settings.")


class GroqLLM:
    name = "groq"

    def __init__(self):
        s = get_settings()
        self.settings = s
        self._clients: Dict[str, groq.Groq] = {}

    @property
    def client(self) -> groq.Groq:
        """One client per key, so switching plan in AI settings takes effect on the next call."""
        key = llm_settings.api_key()
        if key not in self._clients:
            self._clients[key] = groq.Groq(api_key=key, timeout=self.settings.llm_timeout_s, max_retries=0)
        return self._clients[key]

    def model_for(self, tier: str) -> str:
        return self.settings.groq_model_fast if tier == "fast" else self.settings.groq_model_primary

    def _effort(self, tier: str, effort: Optional[str]) -> str:
        s = self.settings
        return effort or (s.groq_reasoning_effort_fast if tier == "fast" else s.groq_reasoning_effort_primary)

    def _call(self, model: str, messages, schema: Type[BaseModel], effort: str, use_schema: bool) -> str:
        kwargs: Dict[str, Any] = {"model": model, "messages": messages, "temperature": 0.1}
        if "gpt-oss" in model:
            kwargs["reasoning_effort"] = effort
        if use_schema:
            kwargs["response_format"] = {"type": "json_schema", "json_schema": {
                "name": schema.__name__, "schema": schema.model_json_schema(), "strict": False}}
        else:
            kwargs["response_format"] = {"type": "json_object"}
        limiter = _limiter_for(model)
        hooks = _run_hooks.__dict__
        reservation = None
        if limiter:
            try:
                reservation = limiter.acquire(_estimate_tokens(kwargs, model == self.settings.groq_model_fast),
                                              on_wait=hooks.get("on_wait"), check=hooks.get("check"))
            except DailyLimitExceeded:
                raise _daily_limit_error()
        started = time.monotonic()
        try:
            resp = self.client.chat.completions.create(**kwargs)
        except Exception:
            if limiter:
                limiter.release(reservation)
            raise
        usage = resp.usage
        if limiter:
            limiter.settle(reservation, getattr(usage, "total_tokens", None))
        log.info("llm_call", extra={"model": model, "ms": int((time.monotonic() - started) * 1000),
                                    "prompt_tokens": getattr(usage, "prompt_tokens", None),
                                    "completion_tokens": getattr(usage, "completion_tokens", None)})
        return resp.choices[0].message.content or ""

    def _with_backoff(self, model, messages, schema, effort) -> str:
        attempts = max(1, self.settings.llm_max_retries)
        use_schema = True
        last: Optional[Exception] = None
        for attempt in range(attempts + 1):
            try:
                return self._call(model, messages, schema, effort, use_schema)
            except groq.BadRequestError as e:
                # Schema mode unsupported, or provider-side schema rejection: JSON mode + Pydantic still validates.
                if use_schema:
                    use_schema = False
                    last = e
                    continue
                raise LLMError(f"Model rejected the request: {type(e).__name__}", retryable=False)
            except _RETRYABLE as e:
                # The local daily count resets on restart, so Groq's own answer is the backstop. Retrying can't help.
                if isinstance(e, groq.RateLimitError) and re.search(r"(?i)per day|\bTPD\b|\bRPD\b", str(e)):
                    raise _daily_limit_error()
                if isinstance(e, groq.RateLimitError):
                    log.warning("llm_rate_limited", extra={"model": model, "attempt": attempt})
                last = e
                if attempt >= attempts:
                    break
                delay = min(20.0, (2 ** attempt) + random.random())
                retry_after = getattr(getattr(e, "response", None), "headers", {}).get("retry-after")
                if retry_after:
                    try:
                        delay = min(30.0, float(retry_after))
                    except ValueError:
                        pass
                time.sleep(delay)
            except groq.APIStatusError as e:
                raise LLMError(f"AI service error {e.status_code}", retryable=False)
        raise LLMError(f"AI service unavailable: {type(last).__name__}", retryable=True)

    def structured(self, *, node: str, system: str, user: str, schema: Type[BaseModel], tier: str = "primary",
                   effort: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> BaseModel:
        model = self.model_for(tier)
        effort = self._effort(tier, effort)
        sys_text = (system + "\n\nReturn one JSON object matching this JSON schema. No prose outside the JSON.\n"
                    + json.dumps(schema.model_json_schema()))
        messages = [{"role": "system", "content": sys_text}, {"role": "user", "content": user}]
        try:
            raw = self._with_backoff(model, messages, schema, effort)
        except LLMError as e:
            fallback = self.settings.groq_model_fallback
            if not (fallback and e.retryable):
                raise
            model = fallback
            raw = self._with_backoff(model, messages, schema, effort)
        try:
            return schema.model_validate(_loads(raw))
        except (ValidationError, ValueError) as first:  # one repair attempt, then the node fails soft
            repair = messages + [{"role": "assistant", "content": raw[:6000]},
                                 {"role": "user", "content": f"That output was invalid: {str(first)[:800]}. Return corrected JSON only."}]
            raw = self._with_backoff(model, repair, schema, effort)
            try:
                return schema.model_validate(_loads(raw))
            except (ValidationError, ValueError):
                raise LLMError("The AI returned invalid output after repair.", retryable=True)


_TYPOGRAPHY = str.maketrans({"‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-", " ": " ",
                             " ": " ", " ": " ", "‘": "'", "’": "'", "“": '"', "”": '"'})


def _loads(raw: str) -> Any:
    """Models emit typographic hyphens ('CV‑102'). Tags must match source text and the deterministic rules exactly."""
    raw = raw.strip().translate(_TYPOGRAPHY)
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", raw, re.S)
    return json.loads(fenced.group(1) if fenced else raw)


_override: Optional[Any] = None
_instance: Optional[Any] = None


def set_llm(llm: Optional[Any]) -> None:
    """Test hook: inject a scripted LLM."""
    global _override
    _override = llm


def get_llm() -> Any:
    global _instance
    if _override is not None:
        return _override
    if _instance is None:
        if get_settings().llm_provider.lower() == "fake":
            from app.agent.fake_llm import FakeLLM

            _instance = FakeLLM()
        else:
            _instance = GroqLLM()
    return _instance


def model_id(tier: str = "primary") -> str:
    s = get_settings()
    if s.llm_provider.lower() == "fake" or _override is not None:
        return "fake-llm"
    return s.groq_model_fast if tier == "fast" else s.groq_model_primary
