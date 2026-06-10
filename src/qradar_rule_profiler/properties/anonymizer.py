"""Anonymize property names and MBean strings while preserving the regex pattern.

Pattern is kept intact because regex analysis depends on its structure.
If you want to hide the pattern too, drop the property entirely (out of scope).
"""
from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import replace

from .models import AnalyzedProperty, Property


def _alias(secret: bytes, prefix: str, value: str) -> str:
    if not value:
        return f"{prefix}-empty"
    digest = hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{prefix}-{digest[:10]}"


def anonymize_property(prop: Property, secret: bytes) -> Property:
    """Return a copy of ``prop`` with name and mbean obfuscated.

    The regex pattern is preserved because the analyzer depends on it
    (anti-pattern detection). The source_file is also preserved (filename
    only - already non-sensitive).
    """
    return replace(
        prop,
        name=_alias(secret, "prop", prop.name),
        mbean="",  # drop MBean entirely (may contain hostname / domain)
    )


def anonymize_analyzed(
    analyzed: list[AnalyzedProperty], secret: bytes
) -> list[AnalyzedProperty]:
    return [
        replace(a, property=anonymize_property(a.property, secret)) for a in analyzed
    ]


def derive_secret(seed: str | None = None) -> bytes:
    if seed:
        return hashlib.sha256(seed.encode("utf-8")).digest()
    return os.urandom(32)
