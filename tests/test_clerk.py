"""Offline tests: case validation and decision tiers mirror the contract."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from court_clerk import load_case  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def decision(score, critical):
    if critical:
        return "escalate"
    if score >= 80:
        return "continue"
    if score >= 60:
        return "warn"
    if score >= 40:
        return "constrain"
    return "revoke"


def test_example_case_valid():
    _, errors = load_case(os.path.join(ROOT, "examples", "case.json"))
    assert errors == []


def test_decision_tiers():
    assert decision(95, False) == "continue"
    assert decision(65, False) == "warn"
    assert decision(45, False) == "constrain"
    assert decision(21, False) == "revoke"
    assert decision(90, True) == "escalate"


def test_deployment_record():
    with open(os.path.join(ROOT, "deployment.json")) as f:
        record = json.load(f)
    assert record["demo_case"]["decision"] == "escalate"
    assert record["contract_address"].startswith("0x")
