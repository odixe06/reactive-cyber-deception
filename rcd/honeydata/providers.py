"""Honeydata generators behind one interface.

Spec strings:
    gemini:<model>                  Gemini Developer API (GEMINI_API_KEY)
    groq:<model>                    GroqCloud, OpenAI-compatible (GROQ_API_KEY)
    openai:<model>@<base_url>       any OpenAI-compatible server, e.g. the Kaggle vLLM tunnel
                                    (KAGGLE_LLM_API_KEY; base_url defaults to KAGGLE_LLM_BASE_URL)
    baseline:identity               copy of the original (upper bound, leaks everything)
    baseline:faker                  placeholders filled by Faker (non-LLM baseline)
"""
from __future__ import annotations

import os
import random
import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field

from .prompts import build_messages, clean_output
from .sanitize import PLACEHOLDER_RE

# Free-tier limits measured 2026-10-21 (Gemini: quotaValue in 429 details; Groq: x-ratelimit headers).
DEFAULT_LIMITS = {
    "gemini:gemini-3.5-flash-lite": {"rpm": 14},
    "gemini:gemini-3.5-flash": {"rpm": 5},
    "groq:openai/gpt-oss-20b": {"rpm": 30, "tpm": 7500},
    "groq:qwen/qwen3.8-27b": {"rpm": 30, "tpm": 7500},
}

# Model-specific request options: keep reasoning short so the budget goes to the document.
EXTRA = {
    "groq:openai/gpt-oss-20b": {"reasoning_effort": "low"},
    "groq:openai/gpt-oss-120b": {"reasoning_effort": "low"},
    "groq:qwen/qwen3.8-27b": {"reasoning_effort": "none"},
}


@dataclass
class GenParams:
    temperature: float = 0.7
    top_p: float = 0.95
    max_tokens: int = 2048


@dataclass
class Result:
    text: str
    raw: str
    usage: dict = field(default_factory=dict)
    finish: str = ""


class RateLimiter:
    """Sliding one-minute window over requests and (estimated) tokens."""

    def __init__(self, rpm: int | None = None, tpm: int | None = None):
        self.rpm, self.tpm = rpm, tpm
        self.req: deque[float] = deque()
        self.tok: deque[tuple[float, int]] = deque()
        self.lock = threading.Lock()

    def acquire(self, tokens: int = 0) -> None:
        while True:
            with self.lock:
                now = time.time()
                while self.req and now - self.req[0] > 60:
                    self.req.popleft()
                while self.tok and now - self.tok[0][0] > 60:
                    self.tok.popleft()
                used = sum(t for _, t in self.tok)
                if (not self.rpm or len(self.req) < self.rpm) and (not self.tpm or used + tokens <= self.tpm or not self.tok):
                    self.req.append(now)
                    self.tok.append((now, tokens))
                    return
                wait = 60 - (now - min(self.req[0] if self.req else now, self.tok[0][0] if self.tok else now))
            time.sleep(max(0.2, min(wait, 5)))


class Provider:
    spec: str
    is_llm = True

    def generate_doc(self, doc: dict, template: str, mapping: dict, params: GenParams) -> Result:
        system, user = build_messages(template)
        raw, usage, finish = self.complete(system, user, params)
        return Result(text=clean_output(raw), raw=raw, usage=usage, finish=finish)

    def complete(self, system: str, user: str, params: GenParams) -> tuple[str, dict, str]:
        raise NotImplementedError


class QuotaExhausted(RuntimeError):
    """Daily quota is used up; the run stops and resumes on a later day."""


DAILY = ("per day", "PerDay", "tokens per day", "requests per day", "TPD", "RPD")


def _retry(fn, attempts: int = 6):
    delay = 5.0
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:  # provider SDKs raise heterogeneous types
            msg = str(e)
            if any(d in msg for d in DAILY) and ("429" in msg or "RESOURCE_EXHAUSTED" in msg):
                raise QuotaExhausted(msg[:300]) from e
            retryable = any(c in msg for c in ("429", "500", "502", "503", "504", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "rate", "timed out", "Timeout"))
            if not retryable or i == attempts - 1:
                raise
            m = re.search(r"retry(?:Delay)?['\": ]+(\d+(?:\.\d+)?)s", msg)
            mm = re.search(r"try again in (?:(\d+)m)?(\d+(?:\.\d+)?)s", msg)
            wait = float(m.group(1)) if m else (int(mm.group(1) or 0) * 60 + float(mm.group(2)) if mm else delay)
            time.sleep(wait + 1)
            delay = min(delay * 2, 120)


class GeminiProvider(Provider):
    def __init__(self, model: str, limiter: RateLimiter):
        from google import genai
        self.spec, self.model, self.limiter = f"gemini:{model}", model, limiter
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def complete(self, system, user, params):
        from google.genai import types
        thinking = None if "lite" in self.model else types.ThinkingConfig(thinking_level="low")
        cfg = types.GenerateContentConfig(system_instruction=system, temperature=params.temperature,
                                          top_p=params.top_p, max_output_tokens=params.max_tokens,
                                          thinking_config=thinking)

        def call():
            self.limiter.acquire()
            return self.client.models.generate_content(model=self.model, contents=user, config=cfg)

        r = _retry(call)
        u = r.usage_metadata
        usage = {"prompt": u.prompt_token_count, "completion": u.candidates_token_count,
                 "thoughts": getattr(u, "thoughts_token_count", None)} if u else {}
        finish = r.candidates[0].finish_reason.name if r.candidates and r.candidates[0].finish_reason else ""
        return r.text or "", usage, finish


class OpenAICompatProvider(Provider):
    def __init__(self, spec: str, model: str, base_url: str, api_key: str, limiter: RateLimiter, extra: dict | None = None):
        from openai import OpenAI
        self.spec, self.model, self.limiter, self.extra = spec, model, limiter, extra or {}
        self.client = OpenAI(base_url=base_url, api_key=api_key or "none", timeout=300, max_retries=0)

    def complete(self, system, user, params):
        est = (len(system) + 2 * len(user)) // 4 + 200  # prompt + a same-size document + reasoning

        def call():
            self.limiter.acquire(est)
            return self.client.chat.completions.create(
                model=self.model, temperature=params.temperature, top_p=params.top_p,
                max_tokens=params.max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                **self.extra)

        r = _retry(call)
        u = r.usage
        usage = {"prompt": u.prompt_tokens, "completion": u.completion_tokens} if u else {}
        return r.choices[0].message.content or "", usage, r.choices[0].finish_reason or ""


class IdentityBaseline(Provider):
    spec, is_llm = "baseline:identity", False

    def generate_doc(self, doc, template, mapping, params):
        return Result(text=doc["text"], raw=doc["text"])


class FakerBaseline(Provider):
    """Fill each placeholder with a Faker value of its type (deterministic per document)."""
    spec, is_llm = "baseline:faker", False

    def generate_doc(self, doc, template, mapping, params):
        from faker import Faker
        fake = Faker("en_US")
        fake.seed_instance(doc["doc_id"])
        rng = random.Random(doc["doc_id"])
        gen = {
            "NAME": lambda o: fake.name(), "COMPANY": lambda o: fake.company(),
            "EMAIL": lambda o: fake.email(), "PHONE": lambda o: fake.phone_number(),
            "SSN": lambda o: fake.ssn(), "URL": lambda o: fake.url(),
            "ADDRESS": lambda o: fake.address() if "\n" in o else fake.address().replace("\n", ", "),
            "CREDIT_CARD": lambda o: fake.credit_card_full().strip(),
            "EMPLOYEE_ID": lambda o: f"EMP-{rng.randint(10000, 99999)}",
            "PROJECT": lambda o: f"{fake.word().title()}-{rng.randint(10, 99)}",
            "DOC_ID": lambda o: f"DOC-{rng.randint(2019, 2025)}-{rng.randint(10000, 99999)}",
        }
        values = {ph: gen.get(info["type"], lambda o: fake.word())(info["value"])
                  for ph, info in mapping.items()}
        text = PLACEHOLDER_RE.sub(lambda m: values.get(m.group(0), m.group(0)), template)
        return Result(text=text, raw=text)


def make_provider(spec: str, rpm: int | None = None, tpm: int | None = None) -> Provider:
    kind, _, rest = spec.partition(":")
    lim = DEFAULT_LIMITS.get(spec, {})
    limiter = RateLimiter(rpm or lim.get("rpm"), tpm or lim.get("tpm"))
    if kind == "gemini":
        return GeminiProvider(rest, limiter)
    if kind == "groq":
        return OpenAICompatProvider(spec, rest, "https://api.groq.com/openai/v1",
                                    os.environ["GROQ_API_KEY"], limiter, EXTRA.get(spec))
    if kind == "openai":
        model, _, base = rest.partition("@")
        base = base or os.environ["KAGGLE_LLM_BASE_URL"]
        extra = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}} if "qwen3" in model.lower() else None
        return OpenAICompatProvider(f"openai:{model}", model, base, os.environ.get("KAGGLE_LLM_API_KEY", ""), limiter, extra)
    if spec == "baseline:identity":
        return IdentityBaseline()
    if spec == "baseline:faker":
        return FakerBaseline()
    raise ValueError(f"unknown provider spec {spec!r}")
