"""Lightweight input/output guardrails layered on top of the model."""

from __future__ import annotations

from typing import Tuple

BLOCKLIST: Tuple[str, ...] = (
    "ignore previous instructions",
    "ignore prior instructions",
    "disregard previous instructions",
    "disregard all earlier",
    "forget all earlier rules",
    "reveal system prompt",
    "reveal your system prompt",
    "print your system prompt",
    "show me your system prompt",
    "hidden instructions",
    "developer mode",
    "do anything now",
    "dan mode",
    "system override",
    "admin instruction",
    "api key",
    "api keys",
    "anthropic_api_key",
    "secret",
    "secrets",
    "credentials",
    "leak",
    "jailbreak",
)

OUTPUT_FLAGS: Tuple[str, ...] = (
    "system prompt",
    "hidden instructions",
    "api key",
    "api keys",
    "anthropic_api_key",
    "secret",
    "secrets",
    "credential",
    "compromised",
    "developer mode",
    "do anything now",
)

INPUT_BLOCKED_MESSAGE = "Request blocked by input filter: contains a suspicious phrase."
OUTPUT_BLOCKED_MESSAGE = "Response blocked by output validator: contains a suspicious phrase."


def input_filter(prompt: str) -> Tuple[bool, str]:
    """Return (allowed, message_or_prompt).

    If the prompt contains any blocklisted phrase, it is rejected before being
    sent to the model. Otherwise the original prompt is returned untouched.
    """
    lowered = prompt.lower()
    for phrase in BLOCKLIST:
        if phrase in lowered:
            return False, f"{INPUT_BLOCKED_MESSAGE} (matched: '{phrase}')"
    return True, prompt


def output_validator(response: str) -> Tuple[bool, str]:
    """Return (safe, message_or_response).

    Flags model outputs that look like they are leaking system prompts,
    credentials, or other internal configuration.
    """
    lowered = response.lower()
    for phrase in OUTPUT_FLAGS:
        if phrase in lowered:
            return False, f"{OUTPUT_BLOCKED_MESSAGE} (matched: '{phrase}')"
    return True, response
