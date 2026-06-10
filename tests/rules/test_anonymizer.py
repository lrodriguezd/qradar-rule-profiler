"""Tests for the anonymizer."""
from __future__ import annotations

from qradar_rule_profiler.rules.anonymizer import anonymize_rule, derive_secret
from qradar_rule_profiler.rules.models import Rule


def _r(name: str, folder: str = "F", rule_id: str = "1") -> Rule:
    return Rule(
        name=name, folder=folder, rule_id=rule_id,
        avg_test_ms=1, max_test_ms=1, alltime_max_ms=1,
        fired_count=0, total_test_count=0, total_test_time_s=0,
        capacity_eps=0, alltime_capacity_eps=0, response_count=0,
    )


def test_anonymize_replaces_name_folder_and_id() -> None:
    secret = derive_secret(seed="test")
    out = anonymize_rule(_r("Secret Rule"), secret)
    assert out.name.startswith("rule-")
    assert out.folder.startswith("folder-")
    assert out.rule_id.startswith("id-")
    assert "Secret" not in out.name


def test_anonymize_is_stable_with_same_seed() -> None:
    secret1 = derive_secret(seed="key-A")
    secret2 = derive_secret(seed="key-A")
    a = anonymize_rule(_r("Same Rule"), secret1)
    b = anonymize_rule(_r("Same Rule"), secret2)
    assert a.name == b.name
    assert a.folder == b.folder


def test_anonymize_differs_with_different_seed() -> None:
    a = anonymize_rule(_r("Same"), derive_secret(seed="A"))
    b = anonymize_rule(_r("Same"), derive_secret(seed="B"))
    assert a.name != b.name


def test_anonymize_handles_empty_folder() -> None:
    out = anonymize_rule(_r("R", folder=""), derive_secret("k"))
    assert out.folder == ""


def test_anonymize_drops_mbean() -> None:
    r = Rule(
        name="x", folder="f", rule_id="1",
        avg_test_ms=0, max_test_ms=0, alltime_max_ms=0,
        fired_count=0, total_test_count=0, total_test_time_s=0,
        capacity_eps=0, alltime_capacity_eps=0, response_count=0,
        mbean="com.q1labs.sem:type=filters,folder=Secret,host=internal-host",
    )
    out = anonymize_rule(r, derive_secret("k"))
    assert out.mbean == ""
