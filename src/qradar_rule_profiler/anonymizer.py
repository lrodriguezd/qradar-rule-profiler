"""Anonymize rule names and folders for safe sharing of reports.

Uses a stable HMAC-SHA256 prefix so the same rule produces the same alias
across runs (allowing diff/compare between sanitized reports), but the
original name cannot be recovered without the key.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import replace

from .models import AnalyzedRule, Rule


def _alias(secret: bytes, prefix: str, value: str) -> str:
    if not value:
        return f"{prefix}-empty"
    digest = hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{prefix}-{digest[:10]}"


def anonymize_rule(rule: Rule, secret: bytes) -> Rule:
    """Return a copy of ``rule`` with name, folder, id and mbean obfuscated."""
    return replace(
        rule,
        name=_alias(secret, "rule", rule.name),
        folder=_alias(secret, "folder", rule.folder) if rule.folder else "",
        rule_id=_alias(secret, "id", rule.rule_id) if rule.rule_id else "",
        mbean="",  # mbean may leak hostname / domain — drop it entirely
    )


def anonymize_analyzed(analyzed: list[AnalyzedRule], secret: bytes) -> list[AnalyzedRule]:
    """Anonymize all rules inside an :class:`AnalyzedRule` list."""
    out: list[AnalyzedRule] = []
    for a in analyzed:
        out.append(replace(a, rule=anonymize_rule(a.rule, secret)))
    return out


def derive_secret(seed: str | None = None) -> bytes:
    """Derive an HMAC key from an optional seed, or generate a per-run one.

    A per-run key means aliases are stable WITHIN a report but NOT across
    runs unless the same seed is supplied. Pass a fixed seed via environment
    or CLI to compare two anonymized reports.
    """
    if seed:
        return hashlib.sha256(seed.encode("utf-8")).digest()
    return os.urandom(32)
