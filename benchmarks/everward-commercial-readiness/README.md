# Everward Independent Commercial & Autonomous Operations Readiness Suite

Executable black-box acceptance harness and independent first-principles verification oracles for Everward's **Autonomous Operations and First Customer Revenue Readiness** evaluation across five lanes:

- **Lane 1 (`lane1_acceptance.py`):** Black-box acceptance across all `20` Customer Zero workflows (`CZ-01..CZ-20`) and `11` operational pods (`00-executive-pmo` through `75-incubator-pod`), verifying truthful status reporting, durable SQLite queue persistence & expired-lease crash recovery, recurring billing invocation, pre-revenue monthly close behavior, `/ceremony` approval invalidation, RBAC privilege boundaries, W3C PROV-O & GL append-only integrity, and Chart of Accounts `1050` tax-reserve wiring.
- **Lane 2 (`contractor_scenarios.py`):** `24` independent specialty-trade contractor scenarios (`SCN-01..SCN-24`) backed by first-principles CSI Division 04 masonry takeoff and AIA G702/G703 integer-cent half-up math oracles covering messy documents, incomplete bids, conflicting drawing quantities, retainage policies, deductive change orders, partial & final lien waivers, duplicate BOL/T&M suppression, disputed holdbacks, free `design-partner-rw` Day-11+ continuity & Point-to-Coach rules, customer-ready PDF exports, live corporate bid intake, and `375px` mobile `>=44px` touch targets.
- **Lane 3 (`lane3_4_5_evaluators.py`):** Privacy-preserving audit of the 100-prospect cohort (`145` candidates evaluated), emitting **only** anonymized `EVW-LEAD-001..EVW-LEAD-100` identifiers and aggregate quality, duplicate-suppression, HTTP-probe, rubric-scoring, vertical-routing, Touch-1 copy, and RFC 8058 unsubscribe metrics (`0` identifiable prospect records committed, `0` outreach sent).
- **Lane 4 (`lane3_4_5_evaluators.py`):** Commercial, W1 30-day software-credit rollover, Stripe ACH `livemode` & `R01`/`R29` return accounting, Day `10..30` pilot conversion, `Class B-Rev` cumulative `$1,000` tranche math, and cross-repo CFO `0.50x` slack-haircut ROI verification.
- **Lane 5 (`lane3_4_5_evaluators.py` & `run_acceptance.py`):** Pre-formation statutory readiness, container/VPC IaC & CISO Fast-Pass audit, software replacement assessment, and prioritized `P0`/`P1`/`P2` defect register tracking exact status across `origin/main`, `feat/autonomous-operations-revenue-readiness`, and remediated candidate branches.

## Running Standalone CI Verification

```bash
pytest -q tests/everward-commercial-readiness/test_commercial_readiness_suite.py
```

## Regenerating Live Multi-Repo Black-Box Reports Locally

Point environment variables at clean disposable read-only checkouts and run:

```bash
python benchmarks/everward-commercial-readiness/run_acceptance.py
```

All generated artifacts are automatically audited by `benchmarks.dlp_audit.audit_directory_for_leaks` under the 7-Point Clean-Room DLP standard (`WORKLOAD_CLASS=research_open`).
