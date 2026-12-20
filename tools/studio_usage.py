"""Collect token usage from Studio's Codex jobs and estimate standard API cost."""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Iterable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

# USD per million tokens (input, cached input, output).
# https://developers.openai.com/api/docs/pricing
RATES = {
    "gpt-6.3-astra": (8, 0.40, 40),
    "gpt-6.2-sol": (2, 0.10, 10),
    "gpt-6.1-terra": (1, 0.05, 5),
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6.2-astra": (8, 0.40, 40),
    "gpt-6-astra": (10, 1, 50),
    "gpt-6.1-sol": (2, 0.10, 10),
    "gpt-6-sol": (2, 0.20, 10),
    "gpt-5.6-sol": (5, 0.50, 30),
    "gpt-5.6-terra": (2, 0.20, 12),
    "gpt-5.6-luna": (0.20, 0.02, 1.20),
    "gpt-5.5": (5, 0.50, 30),
    "gpt-5.4": (2.50, 0.25, 15),
    "gpt-5.4-mini": (0.75, 0.075, 4.50),
    "gpt-5.3-codex": (1.75, 0.175, 14),
    "gpt-5.2-codex": (1.75, 0.175, 14),
}
TOKENS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens")
THREAD_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def token_counts(data: dict[str, Any]) -> dict[str, int]:
    """Validate Codex usage counters.

    Returns:
        Nonnegative input, cached input, cache write and output counters.
    """
    return {key: value if type(value) is int and value >= 0 else 0 for key in TOKENS for value in [data.get(key)]}


def estimate(model: str, provider: str, counts: dict[str, int], *, per_request: bool) -> float | None:
    """Estimate token spend at standard API rates.

    Returns:
        The estimate, or None if rates or context pricing are unavailable.
    """
    rates = RATES.get(model)
    incoming, cached, written, outgoing = (counts[key] for key in TOKENS)
    if not rates or provider != "openai" or cached + written > incoming:
        return None
    input_rate, cache_rate, output_rate = rates
    if incoming > 272_000 and model.startswith(("gpt-6", "gpt-5.6", "gpt-5.5", "gpt-5.4")):
        if not per_request:
            return None
        input_rate *= 2
        cache_rate *= 2
        output_rate *= 1.5
    return (
        (incoming - cached - written) * input_rate
        + cached * cache_rate
        + written * input_rate * 1.25
        + outgoing * output_rate
    ) / 1_000_000


class CodexUsage:
    """Read only the rollout belonging to the thread Studio started."""

    def __init__(self) -> None:
        """Start an empty meter for one Codex invocation."""
        self.home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
        self.thread = ""
        self.path: Path | None = None
        self.offset = 0
        self.next_search = 0.0
        self.provider = ""
        self.model = ""
        self.counts = dict.fromkeys(TOKENS, 0)
        self.cost = 0.0
        self.unpriced = False
        self.final: dict[str, int] | None = None

    def event(self, event: dict[str, Any]) -> str:
        """Collect CLI events and format relevant activity messages.

        Returns:
            The text to show in Activity, if any.
        """
        kind = event.get("type")
        if kind == "thread.started":
            identity = event.get("thread_id", "")
            if isinstance(identity, str) and THREAD_ID.fullmatch(identity):
                self.thread = identity
        elif kind == "turn.completed" and isinstance(event.get("usage"), dict):
            self.final = token_counts(event["usage"])
        elif kind in ("error", "turn.failed"):
            error = event.get("error", {})
            return str(event.get("message") or error.get("message") or "") + "\n"
        elif kind == "item.completed":
            item = event.get("item", {})
            if item.get("type") in ("agent_message", "command_execution", "error"):
                return (
                    item.get("text")
                    or item.get("message")
                    or (item.get("command", "") + "\n" + item.get("aggregated_output", ""))
                ) + "\n"
        return ""

    def read_rollout(self) -> None:
        """Read newly flushed usage events without storing prompts or tool output."""
        if not self.thread:
            return
        try:
            if self.path is None and time.monotonic() >= self.next_search:
                self.next_search = time.monotonic() + 1
                today = datetime.now()
                for day in (today, today - timedelta(days=1), today + timedelta(days=1)):
                    folder = self.home / "sessions" / day.strftime("%Y/%m/%d")
                    self.path = next(folder.glob(f"rollout-*-{self.thread}.jsonl"), None)
                    if self.path:
                        break
            if self.path is None:
                return
            with self.path.open("rb") as stream:
                stream.seek(self.offset)
                for line in stream:
                    if not line.endswith(b"\n"):
                        break
                    self.offset += len(line)
                    try:
                        row = json.loads(line)
                    except (ValueError, UnicodeError):
                        continue
                    payload = row.get("payload", {})
                    if row.get("type") == "session_meta":
                        self.provider = payload.get("model_provider", "")
                    elif row.get("type") == "turn_context":
                        self.model = payload.get("model", "")
                    elif row.get("type") == "event_msg" and payload.get("type") == "token_count":
                        self.record(payload.get("info") or {})
        except OSError:
            # Users can disable rollout persistence. CLI end-of-turn usage remains available.
            return

    def record(self, info: dict[str, Any]) -> None:
        """Count one updated cumulative usage report, pricing only its delta."""
        totals = token_counts(info.get("total_token_usage") or {})
        delta = {key: max(0, totals[key] - self.counts[key]) for key in TOKENS}
        if not any(delta.values()):
            return
        last = token_counts(info.get("last_token_usage") or {})
        cost = estimate(self.model, self.provider, delta, per_request=delta == last)
        self.unpriced |= cost is None
        self.cost += cost or 0.0
        self.counts = {key: max(totals[key], self.counts[key]) for key in TOKENS}

    def report(self, *, done: bool = False) -> dict[str, Any]:
        """Collect current usage, falling back to CLI totals for an unflushed tail.

        Returns:
            The job's tokens, priced USD amount, and tracking status.
        """
        self.read_rollout()
        counts, cost, unpriced = self.counts, self.cost, self.unpriced
        if self.final is not None:
            # Some CLI releases omit cache-write counters from the final event.
            counts = {key: max(self.final[key], count) for key, count in self.counts.items()}
            delta = {key: max(0, counts[key] - count) for key, count in self.counts.items()}
            if any(delta.values()):
                estimate_delta = estimate(self.model, self.provider, delta, per_request=False)
                unpriced |= estimate_delta is None
                cost += estimate_delta or 0.0
        return {
            **counts,
            "model": self.model,
            "usd": cost,
            "pending": not done and self.final is None,
            "unpriced": unpriced,
            "untracked": done and not any(counts.values()) and self.final is None,
        }


def summary(jobs: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Sum usage by video and stable scene ID, including removed scenes.

    Returns:
        The aggregate totals and a scene and planning breakdown.
    """

    def blank() -> dict[str, Any]:
        return {**dict.fromkeys(TOKENS, 0), "usd": 0.0, "pending": 0, "unpriced": 0, "untracked": 0, "runs": 0}

    video, planning = blank(), blank()
    scenes: dict[str, dict[str, Any]] = {}
    for job in jobs:
        usage = job.get("llm")
        if usage is None:
            if job.get("action") not in {"outline", "generate"} and not (
                job.get("action") == "visual" and job.get("generate")
            ):
                continue
            usage = {"pending": job.get("status") == "running", "untracked": job.get("status") != "running"}
        scope = scenes.setdefault(job["scene"], blank()) if job.get("scene") else planning
        for total in (video, scope):
            total["runs"] += 1
            for key in (*TOKENS, "usd", "pending", "unpriced", "untracked"):
                total[key] += usage.get(key, 0)
    return {"video": video, "planning": planning, "scenes": scenes}
