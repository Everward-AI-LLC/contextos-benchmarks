"""Rendered evidence must describe the checkouts and observations in this run."""

import json
from pathlib import Path
import re
import runpy

import pytest


ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "everward-commercial-readiness"
SUITE = runpy.run_path(str(ROOT / "benchmarks" / "everward-commercial-readiness" / "run_acceptance.py"))
HEADS = {
    "contextos": "1" * 40,
    "contextos-vpc-iac": "2" * 40,
    "everward-site": "3" * 40,
    "smb-modernization-funnel": "4" * 40,
}


@pytest.fixture
def reports():
    """Use fresh in-memory observations. Never run probes or publish the fixture."""
    def read(name):
        return json.loads((REPORTS / f"{name}.json").read_text(encoding="utf-8"))

    verdict = read("commercial_readiness_verdict")
    lane1 = read("lane1_customer_zero_and_pods")
    lane2 = read("lane2_contractor_scenarios")
    lane3 = read("lane3_sanitized_cohort_audit")
    lane4 = read("lane4_commercial_and_roi_audit")
    register = read("lane5_defect_register")
    oids = {k: v for k, v in verdict["tested_commit_oids"].items() if "_autonomous_ops_" not in k}
    oids.update({f"{repo}_remediated_candidate": sha for repo, sha in HEADS.items()})
    verdict["tested_commit_oids"] = register["tested_commit_oids"] = oids
    verdict["headline_metrics"]["contractor_scenarios_passed_on_autonomous_ops_branch"] = None
    lane1["codex_autonomous_ops_probe"] = None
    lane2["codex_autonomous_ops_candidate"] = lane4["codex_autonomous_ops_candidate"] = None
    lane1["codex_remediated_candidate_probe"]["commit_oid"] = HEADS["contextos"]
    lane4["codex_remediated_candidate"]["commit_oid"] = HEADS["contextos"]
    # Match the compatibility aliases produced by the live runner.
    lane1["codex_candidate_probe"] = lane1["codex_remediated_candidate_probe"]
    lane2["codex_candidate"] = lane2["codex_remediated_candidate"]
    lane4["codex_candidate"] = lane4["codex_remediated_candidate"]
    return verdict, lane1, lane2, lane3, lane4, register


def render(reports):
    verdict, _, lane2, _, _, register = reports
    receipt = SUITE["candidate_receipt"](
        verdict["tested_commit_oids"], lane2["codex_remediated_candidate"], register
    )
    verdict["candidate_receipt"] = receipt
    return SUITE["_render_markdown_report"](*reports), receipt


def test_only_tested_heads_and_current_offline_evidence_are_reported(reports):
    markdown, receipt = render(reports)
    assert receipt["all_scenarios_passed"] is True
    assert all(sha in markdown for sha in HEADS.values())
    for stale in ("7646cd62", "8b82b6ab", "c9f60819", "637df868", "46bca2db"):
        assert stale not in markdown
    assert receipt["evidence_sha256"] in markdown
    assert re.search(r"(?im)^.*historical.*register|^.*register.*historical", markdown)


def test_absent_autonomous_probe_never_inherits_main_results(reports):
    markdown, _ = render(reports)
    rows = [line for line in markdown.splitlines() if re.match(r"^\|\s*`?SCN-\d\d", line)]
    assert len(rows) == 24
    for row in rows:
        assert row.split("|")[4].strip(" `*") == "Not run"
    assert not re.search(r"(?i)autonomous-operations-revenue-readiness.*pass rate.*\d+/24", markdown)


def test_failed_observation_overrides_stale_passing_totals(reports):
    _, original = render(reports)
    # Keep the stale headline and rollup to catch renderers that trust counts alone.
    reports[2]["codex_remediated_candidate"]["scenarios"][0]["verdict"] = "FAIL"
    markdown, receipt = render(reports)
    assert receipt["all_scenarios_passed"] is False
    assert receipt["evidence_sha256"] != original["evidence_sha256"]
    assert "24/24" not in markdown
    assert "REMEDIATED_OFFLINE_IN_CANDIDATE_PRS" not in markdown
    assert receipt["evidence_sha256"] in markdown


def test_cannot_render_new_outcomes_beside_an_earlier_receipt(reports):
    render(reports)
    reports[2]["codex_remediated_candidate"]["scenarios"][0]["verdict"] = "FAIL"
    with pytest.raises(ValueError, match="receipt"):
        SUITE["_render_markdown_report"](*reports)
