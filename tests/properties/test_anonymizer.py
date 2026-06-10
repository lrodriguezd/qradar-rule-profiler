"""Tests for the properties anonymizer."""
from __future__ import annotations

from qradar_rule_profiler.properties.anonymizer import (
    anonymize_property,
    derive_secret,
)
from qradar_rule_profiler.properties.models import Property


def _p(name: str = "secret-prop", pattern: str = "user=([^\\s]+)") -> Property:
    return Property(
        name=name, pattern=pattern,
        mbean='com.q1labs.semsources:type=customproperty,name="x",host=internal',
        times_called=100, times_cancelled=0,
        avg_ns=10_000, max_ns=20_000, min_ns=5_000, source_file="t.tabular",
    )


def test_anonymize_replaces_name() -> None:
    s = derive_secret(seed="k")
    out = anonymize_property(_p(), s)
    assert out.name.startswith("prop-")
    assert "secret" not in out.name.lower()


def test_anonymize_drops_mbean() -> None:
    s = derive_secret(seed="k")
    out = anonymize_property(_p(), s)
    assert out.mbean == ""


def test_anonymize_preserves_pattern() -> None:
    """The pattern MUST stay intact - regex analysis depends on it."""
    s = derive_secret(seed="k")
    pattern = "user=([^\\s]+)"
    out = anonymize_property(_p(pattern=pattern), s)
    assert out.pattern == pattern


def test_anonymize_stable_with_same_seed() -> None:
    a = anonymize_property(_p(name="X"), derive_secret(seed="A"))
    b = anonymize_property(_p(name="X"), derive_secret(seed="A"))
    assert a.name == b.name


def test_anonymize_differs_with_different_seed() -> None:
    a = anonymize_property(_p(name="X"), derive_secret(seed="A"))
    b = anonymize_property(_p(name="X"), derive_secret(seed="B"))
    assert a.name != b.name
