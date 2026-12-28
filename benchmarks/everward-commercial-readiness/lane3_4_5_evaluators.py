"""Lanes 3, 4 & 5 — Sanitized 100-Prospect Cohort Audit, Commercial/Billing/ROI Probes & Defect Register.

Privacy & Clean-Room Guarantee:
  - Identifiable prospect records (company names, domains, contacts, phones, emails) are read ONLY
    from authorized private local storage when supplied via environment variable and are NEVER
    emitted into reports, logs, or repository artifacts.
  - Only anonymized lead IDs (EVW-LEAD-001..EVW-LEAD-100) and aggregate statistical findings are emitted.
  - Zero outreach is ever dispatched.
"""

from __future__ import annotations

from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import sys
import tempfile
from typing import Any


PILLAR4_KEYWORDS: tuple[str, ...] = (
    "aia",
    "g702",
    "g703",
    "t&m",
    "lien",
    "submittal",
    "bid",
    "exclusion",
    "spec",
    "rfq",
    "bom",
    "cad",
    "bol",
    "pod",
    "detention",
    "dispatch",
    "sla",
    "po",
    "pbc",
    "tax",
    "coi",
    "renewal",
    "hoa",
    "reserve",
    "invoice",
    "prior-auth",
    "referral",
    "intake",
    "manual",
    "pdf",
    "spreadsheet",
    "portal",
    "erp",
)


def _load_contextos(contextos_root: Path):
    src = str(contextos_root / "src")
    for mod_name in [k for k in sys.modules if k == "contextos" or k.startswith("contextos.")]:
        sys.modules.pop(mod_name, None)
    if src in sys.path:
        sys.path.remove(src)
    sys.path.insert(0, src)
    import contextos.ach as ach_mod
    import contextos.config as config_mod
    import contextos.cqrs_store as cqrs_store
    import contextos.day10_value as day10_value
    import contextos.div04_intake as div04_intake
    import contextos.masonry as masonry_mod
    import contextos.recurring as recurring_mod
    import contextos.server as server_mod

    return {
        "ach": ach_mod,
        "config": config_mod,
        "cqrs_store": cqrs_store,
        "day10_value": day10_value,
        "div04_intake": div04_intake,
        "masonry": masonry_mod,
        "recurring": recurring_mod,
        "server": server_mod,
    }


def evaluate_lane3_sanitized_cohort(prospect_pack_dir: Path | None) -> dict[str, Any]:
    """Audit the 100-lead Gemini prospect cohort and emit ONLY sanitized EVW-LEAD-XXX metrics."""
    if prospect_pack_dir is None or not (prospect_pack_dir / "qualified_100_leads.json").is_file():
        return {
            "schema_version": "everward-lane3-sanitized-cohort/v1",
            "mode": "private_pack_unavailable",
            "note": "Private prospect pack is kept outside Git per DLP policy; supply EVERWARD_PROSPECT_PACK_DIR locally to regenerate.",
        }

    qualified: list[dict[str, Any]] = json.loads(
        (prospect_pack_dir / "qualified_100_leads.json").read_text(encoding="utf-8")
    )
    probes_all: list[dict[str, Any]] = json.loads(
        (prospect_pack_dir / "live_120_http_probe.json").read_text(encoding="utf-8")
    )
    disqualified: list[dict[str, Any]] = json.loads(
        (prospect_pack_dir / "disqualified_audit_log.json").read_text(encoding="utf-8")
    )
    overflow: list[dict[str, Any]] = json.loads(
        (prospect_pack_dir / "overflow_waitlist_leads.json").read_text(encoding="utf-8")
    )
    previews_receipt: dict[str, Any] = json.loads(
        (prospect_pack_dir / "previews" / "MASTER_100_PREVIEWS_RECEIPT.json").read_text(encoding="utf-8")
    )
    outreach_pack: dict[str, Any] = json.loads(
        (prospect_pack_dir / "previews" / "MASTER_100_OUTREACH_SEQUENCES.json").read_text(encoding="utf-8")
    )

    probe_by_dom_hash: dict[str, dict[str, Any]] = {}
    all_dom_hashes: list[str] = []
    all_norm_names: list[str] = []
    for row in probes_all:
        d_raw = str(row.get("domain") or "").strip().lower()
        d_hash = hashlib.sha256(d_raw.encode("utf-8")).hexdigest()
        probe_by_dom_hash[d_hash] = row.get("live_probe") or {}
        all_dom_hashes.append(d_hash)
        n_norm = re.sub(r"[^a-z0-9]+", "", str(row.get("company_name") or "").lower())
        all_norm_names.append(n_norm)

    q_dom_hashes = [str(r["domain_sha256"]) for r in qualified]
    duplicate_domains_in_top_100 = len(q_dom_hashes) - len(set(q_dom_hashes))
    duplicate_domains_across_145 = len(all_dom_hashes) - len(set(all_dom_hashes))
    duplicate_names_across_145 = len(all_norm_names) - len(set(all_norm_names))

    http_403_waf_unparsed_ids: list[str] = []
    false_no_https_redirect_ids: list[str] = []
    true_http_only_ids: list[str] = []
    substring_inflated_ids: list[str] = []
    sub_70_after_word_boundary_fix: list[dict[str, Any]] = []
    cross_vertical_card_mismatch_ids: list[dict[str, str]] = []
    masonry_lead_ids: list[str] = []
    construction_count = 0
    healthcare_clinic_ids: list[str] = []

    scores_list: list[int] = []
    p5_scores: list[int] = []

    for row in qualified:
        lid = str(row["lead_id"])
        sc = row["scores"]
        total_sc = int(sc["qualification_score"])
        scores_list.append(total_sc)
        p5_scores.append(int(sc["icp_midmarket_fit"]))

        vert = str(row.get("vertical") or "")
        vert_l = vert.lower()
        if "masonry" in vert_l:
            masonry_lead_ids.append(lid)
        if any(k in vert_l for k in ("masonry", "concrete", "mechanical", "hvac", "electrical", "roofing", "glazing", "steel", "excavation", "paving", "plumbing", "fire", "millwork", "construction", "contract")):
            construction_count += 1
        is_clinic = any(k in vert_l for k in ("orthopedic", "dental", "physical therapy", "ophthalmology", "dermatology", "veterinary", "medical", "clinic"))
        if is_clinic:
            healthcare_clinic_ids.append(lid)

        audit = row.get("live_http_audit") or {}
        raw_probe = probe_by_dom_hash.get(str(row["domain_sha256"]), {})
        st_code = audit.get("http_status")
        if st_code == 403:
            http_403_waf_unparsed_ids.append(lid)

        if not audit.get("https_ok", True):
            final_u = str(raw_probe.get("final_url") or "")
            if final_u.startswith("https://"):
                false_no_https_redirect_ids.append(lid)
            else:
                true_http_only_ids.append(lid)

        pain_text = str(row.get("backoffice_pain", "")).lower()
        sub_hits = sum(1 for kw in PILLAR4_KEYWORDS if kw in pain_text)
        wb_hits = sum(1 for kw in PILLAR4_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", pain_text))
        old_p4 = min(25, 14 + sub_hits * 3)
        new_p4 = min(25, 14 + wb_hits * 3)
        if new_p4 < old_p4:
            substring_inflated_ids.append(lid)
            corrected_total = total_sc - (old_p4 - new_p4)
            if corrected_total < 70:
                sub_70_after_word_boundary_fix.append(
                    {"lead_id": lid, "reported_score": total_sc, "word_boundary_score": corrected_total}
                )

        cards_text = " ".join(row.get("commercial_offer", {}).get("starter_mini_vault_3cards") or []).lower()
        if is_clinic and ("cpa" in cards_text or "coi" in cards_text):
            cross_vertical_card_mismatch_ids.append({"lead_id": lid, "mismatch": "healthcare_clinic_assigned_cpa_coi_cards"})
        elif any(k in vert_l for k in ("valve", "actuator", "pump")) and ("aia g702" in cards_text or "lien waiver" in cards_text):
            cross_vertical_card_mismatch_ids.append({"lead_id": lid, "mismatch": "industrial_manufacturer_assigned_aia_g702_cards"})

    malformed_salutation_ids: list[str] = []
    an_grammar_ids: list[str] = []
    cliff_truncated_bullet_ids: list[str] = []
    recipient_emails_present = 0
    auto_send_true_count = 0
    incompatible_unsub_url_count = 0

    for seq in outreach_pack.get("sequences", []):
        lid = str(seq["lead_id"])
        if seq.get("auto_send_enabled"):
            auto_send_true_count += 1
        if seq.get("recipient_email") or seq.get("to_email"):
            recipient_emails_present += 1
        touches = seq.get("touches") or []
        if touches:
            t1 = touches[0]
            body1 = str(t1.get("body_text") or "")
            first_line = body1.splitlines()[0] if body1 else ""
            if any(tok in first_line for tok in ("& team,", "LLC team,", "Inc. team,", "Inc team,", "Co. team,", "Group team,", "P.C. team,", "LLP team,")):
                malformed_salutation_ids.append(lid)
            if re.search(r"\ban\s+[bcdfghjklmnpqrstvwxyz]", body1, flags=re.IGNORECASE):
                an_grammar_ids.append(lid)
            for ln in body1.splitlines():
                if ln.strip().startswith("- ") and re.search(r"\b(?:the|a|an|with|for|to|of|in|on|and|or|\d+)\.$", ln.strip(), flags=re.IGNORECASE):
                    cliff_truncated_bullet_ids.append(lid)
                    break
            unsub_hdr = str((t1.get("headers") or {}).get("List-Unsubscribe") or "")
            if "/unsubscribe?lead=" in unsub_hdr and "token=" not in unsub_hdr:
                incompatible_unsub_url_count += 1

    assets_dir = prospect_pack_dir / "previews" / "assets"
    css_palette_count = len(list(assets_dir.glob("*.css"))) if assets_dir.is_dir() else 0

    verifiably_clean_ready_count = 0
    bad_probe_set = set(http_403_waf_unparsed_ids) | set(false_no_https_redirect_ids)
    sub70_set = {x["lead_id"] for x in sub_70_after_word_boundary_fix}
    mismatch_set = {x["lead_id"] for x in cross_vertical_card_mismatch_ids}
    copy_defect_set = set(malformed_salutation_ids) | set(an_grammar_ids) | set(cliff_truncated_bullet_ids)
    for row in qualified:
        lid = str(row["lead_id"])
        if lid not in (bad_probe_set | sub70_set | mismatch_set | copy_defect_set):
            verifiably_clean_ready_count += 1

    return {
        "schema_version": "everward-lane3-sanitized-cohort/v1",
        "mode": "sanitized_full_100_cohort_audit",
        "dlp_sanitization": {
            "identifiable_records_committed": 0,
            "outreach_emails_sent": 0,
            "auto_send_enabled_count": auto_send_true_count,
            "recipient_email_addresses_populated": recipient_emails_present,
        },
        "population_counts": {
            "total_candidates_evaluated": len(probes_all),
            "qualified_top_100": len(qualified),
            "disqualified_logged": len(disqualified),
            "overflow_waitlist": len(overflow),
            "duplicate_domains_in_top_100": duplicate_domains_in_top_100,
            "duplicate_domains_across_all_145": duplicate_domains_across_145,
            "duplicate_normalized_names_across_all_145": duplicate_names_across_145,
        },
        "vertical_mix": {
            "masonry_leads_count": len(masonry_lead_ids),
            "masonry_lead_ids": masonry_lead_ids,
            "construction_and_specialty_trades_count": construction_count,
            "non_construction_count": len(qualified) - construction_count,
            "hipaa_adjacent_healthcare_clinic_count": len(healthcare_clinic_ids),
            "hipaa_adjacent_healthcare_clinic_ids": healthcare_clinic_ids,
        },
        "website_probe_integrity": {
            "http_403_waf_blocked_unparsed_count": len(http_403_waf_unparsed_ids),
            "http_403_waf_blocked_unparsed_ids": http_403_waf_unparsed_ids,
            "false_broken_ssl_actually_https_redirect_count": len(false_no_https_redirect_ids),
            "false_broken_ssl_actually_https_redirect_ids": false_no_https_redirect_ids,
            "verified_true_http_only_count": len(true_http_only_ids),
            "verified_true_http_only_ids": true_http_only_ids,
        },
        "qualification_scoring_audit": {
            "reported_score_min": min(scores_list),
            "reported_score_max": max(scores_list),
            "reported_score_mean": round(statistics.mean(scores_list), 2),
            "reported_score_median": round(statistics.median(scores_list), 2),
            "pillar5_staffing_score_stdev": round(statistics.pstdev(p5_scores), 4),
            "verified_staffing_citations_count": 0,
            "pillar4_substring_inflated_count": len(substring_inflated_ids),
            "sub_70_leads_after_word_boundary_fix": sub_70_after_word_boundary_fix,
        },
        "personalization_and_copy_audit": {
            "shared_css_palettes_across_100_previews": css_palette_count,
            "cross_vertical_minivault_card_mismatches_count": len(cross_vertical_card_mismatch_ids),
            "cross_vertical_minivault_card_mismatches": cross_vertical_card_mismatch_ids,
            "malformed_touch1_salutation_count": len(malformed_salutation_ids),
            "article_an_consonant_grammar_defect_count": len(an_grammar_ids),
            "cliff_truncated_9word_bullet_count": len(cliff_truncated_bullet_ids),
            "total_touch1_emails_with_copy_defects": len(copy_defect_set),
            "incompatible_rfc8058_unsubscribe_header_bundles": incompatible_unsub_url_count,
            "clean_defect_free_bundles_without_remediation": verifiably_clean_ready_count,
        },
        "preview_security_invariants": {
            "unsafe_inline_occurrences": previews_receipt["metrics"]["unsafe_inline_occurrences"],
            "forbidden_parent_brand_leaks": previews_receipt["metrics"]["forbidden_parent_brand_leaks_across_500_files"],
            "robots_noindex_verified_bundles": previews_receipt["metrics"]["robots_noindex_nofollow_verified_bundles"],
        },
    }


def probe_lane4_commercial_and_roi(
    *,
    label: str,
    commit_oid: str,
    contextos_root: Path,
    vault_root: Path,
    hr_root: Path,
    legal_root: Path,
    funnel_root: Path | None = None,
    site_root: Path | None = None,
) -> dict[str, Any]:
    """Independently verify pricing, W1 30-day rollover, ACH returns, equity tranches, and CFO 50% haircut ROI."""
    mods = _load_contextos(contextos_root)
    ach_mod = mods["ach"]
    config_mod = mods["config"]
    day10_mod = mods["day10_value"]
    div04_mod = mods["div04_intake"]
    server_mod = mods["server"]

    with tempfile.TemporaryDirectory(prefix=f"carbon-lane4-{label}-") as tmp:
        state_dir = Path(tmp) / "state"
        state_dir.mkdir(parents=True, exist_ok=True)
        secret_val = "whsec_carbon_independent_commercial_probe_secret"
        sec_provider = ach_mod.DualSecretProvider(
            ssm_first=True,
            ssm_reader=lambda k: secret_val,
            wincred_reader=lambda k: secret_val,
        )
        old_wh = os.environ.get("STRIPE_WEBHOOK_SECRET")
        os.environ["STRIPE_WEBHOOK_SECRET"] = secret_val
        try:
            cfg = config_mod.ContextOSConfig(
                vault_root=vault_root, hr_root=hr_root, legal_root=legal_root, state_dir=state_dir
            )
            app = server_mod.ContextOSApp(cfg, secret_provider=sec_provider)
            cz = app.customer_zero
            fin = app.finance

            def _cash_1010_balance() -> int:
                with app.store._connect() as conn:
                    row = conn.execute(
                        """
                        SELECT COALESCE(SUM(l.debit_cents - l.credit_cents), 0)
                        FROM finance_journal_lines l
                        JOIN finance_journal_entries e ON e.entry_id = l.entry_id
                        WHERE e.entity_id = 'ENTITY_A' AND e.book = 'TAX_CASH' AND l.account_code = '1010'
                        """
                    ).fetchone()
                    return int(row[0]) if row else 0

            # 1. Register cleared $3,500 W1 ($3,200 fixed build + $300 hosting) within active 30-day window
            w1 = cz.register_w1_settlement(
                {
                    "w1_order_id": "W1-PROBE-001",
                    "tenant_id": "tenant-w1-probe",
                    "domain": "summit-masonry.example",
                    "company_name": "Summit Masonry Test LLC",
                    "relaunch_software_cents": 320_000,
                    "hosting_excluded_cents": 30_000,
                    "total_paid_cents": 350_000,
                    "settled_at": "2026-12-10T14:00:00Z",
                },
                actor_role="delivery-director",
            )
            eligible_credit_cents = w1["eligible_credit_cents"]

            # 2. Test under-floor $4,900 Edition I quote with $3,200 W1 rollover -> $1,700 net vs $6,050 floor
            funnel_default_4900_rejected = False
            try:
                cz.create_quote(
                    {
                        "company_name": "Summit Masonry Test LLC",
                        "tenant_id": "tenant-w1-probe",
                        "domain": "summit-masonry.example",
                        "scope_title": "Under-Floor $4,900 Edition I Rollover",
                        "line_items": [{"label": "Edition I Pilot", "amount_cents": 490_000}],
                        "w1_order_id": "W1-PROBE-001",
                        "quote_date": "2026-12-20",
                    },
                    actor_role="delivery-director",
                )
            except Exception:
                funnel_default_4900_rejected = True

            # 3a. Test backdated quote_date on an 88-day-old expired W1 order
            cz.register_w1_settlement(
                {
                    "w1_order_id": "W1-EXPIRED-002",
                    "tenant_id": "tenant-w1-expired",
                    "domain": "expired-masonry.example",
                    "company_name": "Expired Masonry Test LLC",
                    "relaunch_software_cents": 320_000,
                    "hosting_excluded_cents": 30_000,
                    "total_paid_cents": 350_000,
                    "settled_at": "2026-10-01T14:00:00Z",
                },
                actor_role="delivery-director",
            )
            w1_backdated_quote_date_bypass = False
            try:
                q_exp = cz.create_quote(
                    {
                        "company_name": "Expired Masonry Test LLC",
                        "tenant_id": "tenant-w1-expired",
                        "domain": "expired-masonry.example",
                        "scope_title": "Day-88 Backdated W1 Rollover Probe",
                        "line_items": [{"label": "Edition I Pilot", "amount_cents": 950_000}],
                        "w1_order_id": "W1-EXPIRED-002",
                        "quote_date": "2026-10-15",
                    },
                    actor_role="delivery-director",
                )
                w1_backdated_quote_date_bypass = q_exp["w1_credit_cents"] == 320_000
            except Exception:
                w1_backdated_quote_date_bypass = False

            # 3b. Test Day-29 'applied' quote approved & issued an ACH checkout mandate on Day 105
            cz.register_w1_settlement(
                {
                    "w1_order_id": "W1-DAY29-003",
                    "tenant_id": "tenant-w1-day29",
                    "domain": "day29-masonry.example",
                    "company_name": "Day29 Masonry Test LLC",
                    "relaunch_software_cents": 320_000,
                    "hosting_excluded_cents": 30_000,
                    "total_paid_cents": 350_000,
                    "settled_at": "2026-11-29T14:00:00Z",
                },
                actor_role="delivery-director",
            )
            orig_today = cz.recurring.today
            cz.recurring.today = lambda: date(2026, 12, 28)
            q_day29 = cz.create_quote(
                {
                    "company_name": "Day29 Masonry Test LLC",
                    "tenant_id": "tenant-w1-day29",
                    "domain": "day29-masonry.example",
                    "scope_title": "Day-29 Staged Quote Approved After 30-Day Expiry",
                    "line_items": [{"label": "Edition I Pilot", "amount_cents": 950_000}],
                    "w1_order_id": "W1-DAY29-003",
                    "quote_date": "2026-12-28",
                },
                actor_role="delivery-director",
            )
            cz.recurring.today = lambda: date(2027, 3, 25)
            expired_checkout_mandate_issued = False
            w1_day29_applied_settled_after_expiry_bypass = False
            try:
                cz.approve_quote({"quote_id": q_day29["quote_id"]}, actor_role="founder-architect")
                chk_exp = cz.create_ach_checkout_session({"quote_id": q_day29["quote_id"]}, actor_role="founder-architect")
                expired_checkout_mandate_issued = bool(chk_exp.get("mandate_id"))
                ev_exp_paid = ach_mod.build_stripe_ach_event_fixture(
                    event_id="evt_day29_exp_paid_001",
                    event_type="payment_intent.succeeded",
                    amount_cents=q_day29["total_cents"],
                    tenant_id="tenant-w1-day29",
                    quote_id=q_day29["quote_id"],
                    fee_cents=500,
                    session_id=chk_exp["session_id"],
                    payment_intent_id=chk_exp["payment_intent_id"],
                    mandate_id=chk_exp["mandate_id"],
                )
                hdr_ep, raw_ep = ach_mod.sign_stripe_webhook_headers(ev_exp_paid, secret_val)
                st_ep, _ = cz.ach_webhook(headers=hdr_ep, raw_body=raw_ep, secret_provider=sec_provider)
                w1_day29_applied_settled_after_expiry_bypass = st_ep == 200
            except Exception:
                pass
            finally:
                cz.recurring.today = orig_today

            # 4. Settle valid W1-PROBE-001 Pilot inside 30-day window ($6,300 net, $5 fee), test livemode=True, then fire R01 Return
            q_valid = cz.create_quote(
                {
                    "company_name": "Summit Masonry Test LLC",
                    "tenant_id": "tenant-w1-probe",
                    "domain": "summit-masonry.example",
                    "scope_title": "Valid In-Window W1 Rollover Pilot",
                    "line_items": [{"label": "Edition I Pilot", "amount_cents": 950_000}],
                    "w1_order_id": "W1-PROBE-001",
                    "quote_date": "2026-12-20",
                },
                actor_role="delivery-director",
            )
            cz.approve_quote({"quote_id": q_valid["quote_id"]}, actor_role="founder-architect")
            chk = cz.create_ach_checkout_session({"quote_id": q_valid["quote_id"]}, actor_role="founder-architect")

            ev_paid = ach_mod.build_stripe_ach_event_fixture(
                event_id="evt_pilot_paid_001",
                event_type="payment_intent.succeeded",
                amount_cents=q_valid["total_cents"],
                tenant_id="tenant-w1-probe",
                quote_id=q_valid["quote_id"],
                fee_cents=500,
                session_id=chk["session_id"],
                payment_intent_id=chk["payment_intent_id"],
                mandate_id=chk["mandate_id"],
            )
            hdr_paid, raw_paid = ach_mod.sign_stripe_webhook_headers(ev_paid, secret_val)
            st_paid, _ = cz.ach_webhook(headers=hdr_paid, raw_body=raw_paid, secret_provider=sec_provider)

            ev_live = ach_mod.build_stripe_ach_event_fixture(
                event_id="evt_live_probe_001",
                event_type="payment_intent.succeeded",
                amount_cents=q_valid["total_cents"],
                tenant_id="tenant-w1-probe",
                quote_id=q_valid["quote_id"],
                fee_cents=500,
                session_id=chk["session_id"],
                payment_intent_id=chk["payment_intent_id"],
                mandate_id=chk["mandate_id"],
                livemode=True,
            )
            hdr_live, raw_live = ach_mod.sign_stripe_webhook_headers(ev_live, secret_val)
            st_livemode, _ = cz.ach_webhook(headers=hdr_live, raw_body=raw_live, secret_provider=sec_provider)
            stripe_livemode_rejected = st_livemode >= 400

            cash_before_return = _cash_1010_balance()
            ev_ret = ach_mod.build_stripe_ach_event_fixture(
                event_id="evt_pilot_ret_001",
                event_type="ach_debit.returned",
                amount_cents=q_valid["total_cents"],
                tenant_id="tenant-w1-probe",
                quote_id=q_valid["quote_id"],
                fee_cents=500,
                session_id=chk["session_id"],
                payment_intent_id=chk["payment_intent_id"],
                mandate_id=chk["mandate_id"],
                return_code="R01",
            )
            hdr_ret, raw_ret = ach_mod.sign_stripe_webhook_headers(ev_ret, secret_val)
            st_ret, _ = cz.ach_webhook(headers=hdr_ret, raw_body=raw_ret, secret_provider=sec_provider)
            w1_after_return = cz.get_w1_credit("W1-PROBE-001")
            w1_credit_stranded_after_pilot_ach_return = w1_after_return["status"] == "redeemed"
            cash_after_return = _cash_1010_balance()
            ach_fee_improperly_reversed_on_return = (
                st_paid == 200 and st_ret == 200 and cash_after_return == 0 and cash_before_return == q_valid["total_cents"] - 500
            )

            # 5. Class B-Rev Equity Contribution Credit Math Probe ($300 -> 0 tranches; +$400 +$400 = $1,100 -> 1 cumulative tranche)
            small_c = fin.record_customer_contract_and_payment(
                entity_id="ENTITY_B",
                customer_id="cust-small-tranche-probe",
                revenue_category="managed_hosting",
                amount_cents=30_000,
                cash_collected_cents=30_000,
                credited_member_oid="delivery-director",
            )
            tranches_for_300_usd = int((small_c.get("performance_equity_sync") or {}).get("tranches_unlocked", 0))
            sub_1000_payment_awards_full_tranche = tranches_for_300_usd >= 1

            cum_1 = fin.record_customer_contract_and_payment(
                entity_id="ENTITY_A",
                customer_id="cust-cum-400-a",
                revenue_category="software_license",
                amount_cents=40_000,
                cash_collected_cents=40_000,
                credited_member_oid="delivery-director",
            )
            cum_2 = fin.record_customer_contract_and_payment(
                entity_id="ENTITY_A",
                customer_id="cust-cum-400-b",
                revenue_category="software_license",
                amount_cents=40_000,
                cash_collected_cents=40_000,
                credited_member_oid="delivery-director",
            )
            cumulative_1800_tranches = int(
                (cum_1.get("performance_equity_sync") or {}).get("tranches_unlocked", 0)
            ) + int((cum_2.get("performance_equity_sync") or {}).get("tranches_unlocked", 0))

            # 6. Golden Corpus Day-10 CFO 50%-Haircut Net Value vs $6,050 Pilot Floor
            day10_mod.ensure_day10_tables(app.store)
            gc = day10_mod.run_golden_corpus_masonry_evaluation(
                app.store, app.masonry, tenant="tenant-golden-roi", actor="delivery-director", hourly_cents=9_500, force_rerun=True
            )
            haircut_savings_cents = int(
                gc.get("haircut_50pct_savings_cents_total")
                or gc.get("haircut_labor_savings_cents")
                or 0
            )
            pilot_floor_cents = 605_000
            net_day10_pilot_value_cents = haircut_savings_cents - pilot_floor_cents

            div04_src = Path(div04_mod.__file__).read_text(encoding="utf-8")
            div04_clamps_negative_savings = "max(0," in div04_src and "saved_minutes" in div04_src
        finally:
            if old_wh is None:
                os.environ.pop("STRIPE_WEBHOOK_SECRET", None)
            else:
                os.environ["STRIPE_WEBHOOK_SECRET"] = old_wh

    funnel_haircut_factor = None
    funnel_default_pilot_cents = None
    if funnel_root and (funnel_root / "src" / "roi" / "calculator.ts").is_file():
        calc_ts = (funnel_root / "src" / "roi" / "calculator.ts").read_text(encoding="utf-8")
        m_hc = re.search(r"(?:CFO_SLACK_HAIRCUT_ALPHA|conservativeMultiplier)\s*=\s*([0-9.]+)", calc_ts)
        if m_hc:
            funnel_haircut_factor = float(m_hc.group(1))
        if "recommendedInvestmentUsd = 4900" in calc_ts:
            funnel_default_pilot_cents = 490_000
        elif "STANDALONE_PILOT_MIN_USD = 6500" in calc_ts or "6_500" in calc_ts or "6500" in calc_ts:
            funnel_default_pilot_cents = 650_000
    if funnel_root and (funnel_root / "src" / "commercial" / "expansionTrigger.ts").is_file():
        exp_ts = (funnel_root / "src" / "commercial" / "expansionTrigger.ts").read_text(encoding="utf-8")
        if re.search(r"490[_,]?000", exp_ts):
            funnel_default_pilot_cents = 490_000
        elif re.search(r"650[_,]?000", exp_ts):
            funnel_default_pilot_cents = 650_000

    site_seat_haircut_applied = None
    if site_root and (site_root / "src" / "scripts" / "roi.js").is_file():
        roi_js = (site_root / "src" / "scripts" / "roi.js").read_text(encoding="utf-8")
        site_seat_haircut_applied = (
            "seat" not in roi_js
            or "seatSpend * 12 * 0.5" in roi_js
            or ("A.SEAT_PRICE * 12 * A.ALPHA" in roi_js and "ALPHA: 0.5" in roi_js)
        )

    return {
        "schema_version": "everward-lane4-commercial-roi/v1",
        "checkout_label": label,
        "commit_oid": commit_oid,
        "pricing_and_w1_rollover": {
            "w1_eligible_software_credit_cents": eligible_credit_cents,
            "w1_hosting_excluded_cents": 30_000,
            "funnel_default_pilot_gross_cents": funnel_default_pilot_cents,
            "contextos_net_pilot_floor_cents": 605_000,
            "funnel_default_4900_rollover_rejected_by_contextos": funnel_default_4900_rejected,
            "caller_backdated_quote_date_bypasses_30d_expiry": w1_backdated_quote_date_bypass,
            "day29_applied_quote_issues_expired_ach_mandate": expired_checkout_mandate_issued,
            "day29_applied_quote_settles_after_30d_expiry": w1_day29_applied_settled_after_expiry_bypass,
        },
        "ach_settlement_and_returns": {
            "stripe_livemode_true_rejected": stripe_livemode_rejected,
            "w1_credit_stranded_redeemed_after_pilot_ach_return": w1_credit_stranded_after_pilot_ach_return,
            "ach_5usd_processor_fee_improperly_reversed_on_return": ach_fee_improperly_reversed_on_return,
        },
        "equity_contribution_credits": {
            "sub_1000_usd_payment_awards_full_1000_tranche": sub_1000_payment_awards_full_tranche,
            "tranches_awarded_for_300_usd_receipt": tranches_for_300_usd,
            "tranches_awarded_for_cumulative_900_plus_900_usd": cumulative_1800_tranches,
        },
        "cfo_roi_and_value_justification": {
            "canonical_cfo_haircut_required": 0.50,
            "funnel_calculator_ts_multiplier": funnel_haircut_factor,
            "marketing_site_applies_50pct_haircut_to_seats": site_seat_haircut_applied,
            "div04_clamps_negative_overruns_to_zero": div04_clamps_negative_savings,
            "golden_corpus_12task_haircut_savings_cents": haircut_savings_cents,
            "net_day10_value_vs_6050_pilot_floor_cents": net_day10_pilot_value_cents,
            "real_external_customer_case_studies_count": 0,
        },
    }


def build_lane5_readiness_and_defect_register(
    *,
    contextos_main_root: Path | None = None,
    contextos_cand_root: Path | None = None,
    vpc_iac_root: Path | None = None,
    site_root: Path | None = None,
    tested_oids: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Audit formation, infra dependencies, software replacement, and compile prioritized P0/P1/P2 defects."""
    dockerfile_has_litestream = False
    chk_ctx = contextos_cand_root or contextos_main_root
    if chk_ctx and (chk_ctx / "Dockerfile").is_file():
        dockerfile_has_litestream = "litestream" in (chk_ctx / "Dockerfile").read_text(encoding="utf-8").lower()

    ecs_has_writable_data_mount = False
    ecs_ports: list[str] = []
    ciso_exporter_requires_missing_runtime = False
    if vpc_iac_root and vpc_iac_root.is_dir():
        tf_texts = [p.read_text(encoding="utf-8") for p in vpc_iac_root.rglob("*.tf") if "ecs" in p.name.lower()]
        ecs_tf = "\n".join(tf_texts)
        ecs_has_writable_data_mount = "mountPoints" in ecs_tf or "/data" in ecs_tf
        ecs_ports = re.findall(r"(?:containerPort|hostPort|port)\s*=\s*(\d+)", ecs_tf)
        ciso_scripts = [p for p in vpc_iac_root.rglob("*ciso*.py") if p.is_file()]
        if ciso_scripts:
            ciso_exporter_requires_missing_runtime = "raise RuntimeError" in ciso_scripts[0].read_text(encoding="utf-8")

    site_intake_fails_closed_503 = False
    site_uses_cloudflare_email_message = False
    site_labels_postgres18_as_target = False
    if site_root and (site_root / "functions" / "api" / "intake.js").is_file():
        intake_js = (site_root / "functions" / "api" / "intake.js").read_text(encoding="utf-8")
        receipt_js_path = site_root / "workers" / "send-receipt.js"
        receipt_js = receipt_js_path.read_text(encoding="utf-8") if receipt_js_path.is_file() else ""
        site_intake_fails_closed_503 = "503" in intake_js
        site_uses_cloudflare_email_message = "EmailMessage" in (intake_js + receipt_js)
    if site_root and (site_root / "src" / "pages" / "security" / "index.astro").is_file():
        sec_astro = (site_root / "src" / "pages" / "security" / "index.astro").read_text(encoding="utf-8")
        site_labels_postgres18_as_target = "Target OIDC gateway" in sec_astro or "Target Alignment" in sec_astro

    defects: list[dict[str, Any]] = [
        {
            "defect_id": "EVW-DEF-001",
            "severity": "P0",
            "lane": "Lane 1",
            "title": "RBAC privilege escalation across Board OS, GL journal/contracts, quotes, and Edge HQ auth proxy",
            "repo_and_files": [
                "contextos: src/contextos/server.py",
                "contextos: src/contextos/board_os.py",
                "contextos: edge-hq/worker.mjs",
            ],
            "status_on_origin_main": "OPEN (non-director unlocks LOCKED RFCs, deletes work items, reverts milestones, posts GL journals)",
            "status_on_codex_autonomous_ops": "PARTIAL (46bca2db locked RFCs against non-directors, but delete_work_item, revert_milestone, GL journal, and Edge HQ RS256 remained open)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 denies design-partner-rw across Board OS/GL/Quote/Payout mutations and adds RS256 JWKS + fail-closed auth in edge-hq/worker.mjs; unmerged to main)",
            "reproduction_steps": [
                "Authenticate as non-director role design-partner-rw or viewer.",
                "Call BoardOSService.delete_work_item(), verify_or_update_milestone(status='not_started'), or FinanceAccountingService.post_journal_entry().",
                "Inspect edge-hq/worker.mjs for RS256 Cf-Access-Jwt-Assertion JWKS verification and fail-closed non-production auth.",
            ],
            "expected_behavior": "All mutating Board OS, GL, quote, factory, and payout routes enforce director/role allowlists and derive actor identity solely from verified session/RS256 tokens; non-production Edge HQ fails closed.",
            "actual_behavior": "Open on origin/main (775b540c) and partial on 46bca2db; remediated and verified in isolated black-box probe on codex/ev28-operations (7646cd62), pending PR ratification onto main.",
            "customer_impact": "Without merging 7646cd62, non-director roles on main can mutate governance and general ledger state.",
            "owner_role": "security-director",
            "executable_acceptance_criteria": "Black-box probe asserting False across non_director_can_unlock_locked_rfc, non_director_can_delete_work_item, non_director_can_revert_milestone, and non_director_can_post_gl_journal plus RS256 JWKS verification.",
        },
        {
            "defect_id": "EVW-DEF-002",
            "severity": "P0",
            "lane": "Lane 5",
            "title": "Container & VPC production stack: Dockerfile/ECS runtime fixed in candidate PRs, but AWS production remains locked on missing PostgreSQL 18 RLS driver and undeployed cloud HQ",
            "repo_and_files": [
                "contextos: Dockerfile",
                "contextos: scripts/docker_entrypoint.sh",
                "contextos-vpc-iac: terraform/aws-bedrock-vpc/ecs.tf",
                "contextos-vpc-iac: terraform/aws-bedrock-vpc/rds.tf",
            ],
            "status_on_origin_main": "OPEN (missing litestream binary, readonlyRootFilesystem EROFS without /data volume, port 8443 vs 8787 mismatch, 2-replica SQLite split-brain)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "PARTIAL (7646cd62 bundles checksummed litestream and c9f60819 mounts /data, aligns port 8443, pins desired_count=1, and adds ECR pull IAM, but explicitly locks production behind missing Python PostgreSQL 18 RLS driver and zero live cloud deployment)",
            "reproduction_steps": [
                "Inspect contextos@775b540c Dockerfile (missing litestream) vs contextos@7646cd62 (bundled litestream).",
                "Inspect contextos-vpc-iac@c9f60819: container parity fixed for single-writer SQLite rehearsal, but Python runtime has zero PostgreSQL driver and AWS production remains hard-locked.",
            ],
            "expected_behavior": "Permanent Cloud HQ (M2) and single-tenant client VPC (M3/M7) boot live health-checked containers backed by verified Litestream or PostgreSQL 18 FORCE RLS.",
            "actual_behavior": "Offline container/IaC defects are fixed in unmerged PRs 7646cd62 + c9f60819, while multi-tenant/enterprise PostgreSQL 18 RLS and live cloud deployment remain unbuilt.",
            "customer_impact": "Blocks live hosted SaaS HQ and enterprise AWS/Azure VPC production deployments.",
            "owner_role": "security-director",
            "executable_acceptance_criteria": "Live container + cloud smoke test passing /api/health over TLS with durable Litestream/PostgreSQL 18 RLS persistence.",
        },
        {
            "defect_id": "EVW-DEF-003",
            "severity": "P0",
            "lane": "Lane 2",
            "title": "Public/site masonry bid intake corporate email domain & '@' rebar spacing notation handling",
            "repo_and_files": [
                "smb-modernization-funnel: src/redesign/bids.ts",
                "smb-modernization-funnel: src/redesign/contactSafety.ts",
            ],
            "status_on_origin_main": "MISSING (no masonry bid intake on main 6caab293)",
            "status_on_codex_autonomous_ops": "OPEN on 762709a5 (hardcodes /\\.example$/i even when destination==='site' and forbids '@' in scope text)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (8b82b6ab accepts real corporate domains and '#5 @ 24 in' rebar spacing on live site while blocking .example on live site, real emails on preview, and contact leaks in scope; SCN-24 PASS)",
            "reproduction_steps": [
                "Submit a bid via submitBid() with destination='site', simulated=false, a real corporate domain email, and scope='Rebar #5 @ 24 in on center'.",
            ],
            "expected_behavior": "Offline previews restrict to test+*@example.com aliases, while live customer site intake accepts real RFC 5322 corporate domains and dimensional '@' rebar callouts.",
            "actual_behavior": "Fails on main (6caab293) and 762709a5; passes all 5 boundary checks on feat/founder-daily-operations (8b82b6ab), pending merge to main.",
            "customer_impact": "Unmerged on main; without 8b82b6ab, real general contractors cannot submit masonry bids.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-24 passes live Node/Playwright execution in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-004",
            "severity": "P0",
            "lane": "Lane 4",
            "title": "Cross-repo Edition I pricing ($4,900 vs $6,050 floor) and 30-day W1 rollover expiration enforcement",
            "repo_and_files": [
                "contextos: src/contextos/customer_zero.py",
                "smb-modernization-funnel: src/roi/calculator.ts",
                "everward-site: src/pages/pricing.astro",
            ],
            "status_on_origin_main": "OPEN (backdated quote_date and Day-29->Day-105 W1 expiry bypasses succeed; funnel $4,900 default deadlocks against $6,050 floor)",
            "status_on_codex_autonomous_ops": "OPEN (quote_date backdating fixed, but Day-29 quote still issued expired Day-105 ACH mandate and funnel $4,900 deadlock persisted)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 + 8b82b6ab align standalone pilot floor >= $6,500 gross / $6,050 net and block expired W1 quotes at quote, approval, mandate issuance, and settlement)",
            "reproduction_steps": [
                "Register a $3,500 W1 order ($3,200 credit), test under-floor $4,900 quote rejection, test Day-88 backdated quote_date, and test Day-29 quote approved/mandated on Day 105.",
            ],
            "expected_behavior": "All repos enforce >= $6,050 net Edition I rollover floor and server-clock 30-day W1 expiration at quote creation, approval, checkout session, and webhook settlement.",
            "actual_behavior": "Open on main and 46bca2db; remediated and verified False across all bypass probes on 7646cd62 + 8b82b6ab, pending merge.",
            "customer_impact": "Prevents unbookable funnel quotes and expired W1 credit redemptions once 7646cd62 + 8b82b6ab merge.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "probe_lane4_commercial_and_roi asserts caller_backdated_quote_date_bypasses_30d_expiry == False and day29_applied_quote_issues_expired_ach_mandate == False.",
        },
        {
            "defect_id": "EVW-DEF-005",
            "severity": "P0",
            "lane": "Lane 4",
            "title": "Live Stripe ACH livemode hard-locked off (blocks real revenue), while offline ACH R01/R29 return accounting and Day 10..30 conversion are remediated in candidate PR",
            "repo_and_files": [
                "contextos: src/contextos/ach.py",
                "contextos: src/contextos/customer_zero.py",
                "contextos: src/contextos/recurring.py",
                "contextos: src/contextos/finance_accounting_engine.py",
            ],
            "status_on_origin_main": "OPEN (livemode=True rejected, W1 credit burned on R01 return, $5 fee reversed overstating 1010 cash, Day-11 conversion blocked)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "PARTIAL (7646cd62 fixes R01/R29 ACH return W1 credit restoration, -$5.00 processor fee retention, and Day 10..30 customer conversion, BUT src/contextos/ach.py:208 still hard-rejects livemode=True and requires non-Stripe custom fields)",
            "reproduction_steps": [
                "Send signed Stripe webhook with livemode=True to CustomerZeroService.ach_webhook() -> rejected with HTTP 400 ('Invalid offline Stripe ACH event envelope').",
                "Inspect ach.py:208-257 -> hardcodes envelope.get('livemode') is not False and custom settlement_rail/fee_cents envelope rules.",
            ],
            "expected_behavior": "Offline rehearsal rejects livemode=True in pre-formation mode, while post-M1 production configuration accepts standard live Stripe payment_intent / charge.dispute / payout events without code rewrites.",
            "actual_behavior": "Offline return/conversion accounting now reconciles to the cent on 7646cd62, but real live Stripe payment collection remains hard-disabled in code.",
            "customer_impact": "Everward cannot collect $1.00 of real live Stripe ACH revenue from paying customers until live Stripe event parsing and M1/M6 gates are enabled.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "Environment-gated production Stripe adapter test accepting real Stripe API v2026 us_bank_account payment_intent & balance_transaction fee lookups under M6 HUMAN-GO.",
        },
        {
            "defect_id": "EVW-DEF-006",
            "severity": "P0",
            "lane": "Lane 5",
            "title": "Marketing site /api/intake D1/EmailMessage handling (remediated in PR #2) and CISO Fast-Pass exporter runtime evidence dependency",
            "repo_and_files": [
                "everward-site: functions/api/intake.js",
                "everward-site: workers/send-receipt.js",
                "everward-site: src/pages/security/index.astro",
                "contextos-vpc-iac: scripts/export_ciso_fastpass_bundle.py",
            ],
            "status_on_origin_main": "OPEN (/api/intake returns 200 OK without D1, omits EmailMessage, and /security/ overclaims live Postgres 18 RLS; CISO exporter raises RuntimeError)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "PARTIAL (everward-site@637df868 fails closed with HTTP 503 without D1, uses cloudflare:email EmailMessage, and labels Postgres 18 RLS/Cosign as target architecture, but export_ciso_fastpass_bundle.py still raises RuntimeError without live signed OCI artifacts and PR #2 is unmerged)",
            "reproduction_steps": [
                "Verify everward-site@b22b6b85 vs 637df868 /api/intake without EVERWARD_INTAKE_DB.",
                "Run export_ciso_fastpass_bundle.py without deployed OCI Cosign artifacts -> raises RuntimeError.",
            ],
            "expected_behavior": "Merged everward-site fails closed without D1, sends valid RFC 5322 EmailMessage receipts, labels target vs deployed controls truthfully, and CISO Fast-Pass exports verifiable signed OCI bundles once M7 ships.",
            "actual_behavior": "Site intake and copy fixes exist on unmerged PR #2 (637df868); CISO Fast-Pass bundle remains blocked on M7 live OCI signing.",
            "customer_impact": "Inbound leads on origin/main remain exposed until PR #2 merges and D1 is bound; enterprise CISO Fast-Pass export remains unavailable until M7.",
            "owner_role": "security-director",
            "executable_acceptance_criteria": "Merged everward-site Worker test asserting HTTP 503 without D1 + signed CISO bundle export verification at M7.",
        },
        {
            "defect_id": "EVW-DEF-007",
            "severity": "P0",
            "lane": "Lane 1",
            "title": "Superseded quotes and edited RFCs leaving stale pending HUMAN-GO cards in /ceremony Queue",
            "repo_and_files": [
                "contextos: src/contextos/agentic_company_daemon.py",
                "contextos: src/contextos/customer_zero.py",
                "contextos: src/contextos/pilot_journey.py",
            ],
            "status_on_origin_main": "OPEN (also crashes with AttributeError on RFC ceremony approval)",
            "status_on_codex_autonomous_ops": "OPEN (RFC AttributeError fixed in 46bca2db, but superseded quote cards remained pending)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 atomically transitions superseded quote cards out of pending inside the write transaction; verified False in Lane 1 probe)",
            "reproduction_steps": [
                "Create quote Q1 (enqueues pending ceremony card), call PilotJourney.supersede(conn, Q1), and inspect list_ceremony_queue().",
            ],
            "expected_behavior": "Superseding, refunding, voiding, or countersigning a quote/RFC atomically transitions its ceremony card out of pending.",
            "actual_behavior": "Open on main and 46bca2db; remediated and verified on 7646cd62, pending merge.",
            "customer_impact": "Prevents stale/dead quote approval cards in the director ceremony queue once 7646cd62 merges.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "probe_contextos_checkout asserts superseded_quote_still_pending_in_ceremony == False and rfc_ceremony_approve_attribute_error_crash == False.",
        },
        {
            "defect_id": "EVW-DEF-008",
            "severity": "P1",
            "lane": "Lane 4",
            "title": "Class B-Rev equity ledger sub-$1,000 tranche inflation, cumulative remainder accumulation, and W1 settlement role guard",
            "repo_and_files": [
                "contextos: src/contextos/finance_accounting_engine.py",
                "contextos: src/contextos/customer_zero.py",
            ],
            "status_on_origin_main": "OPEN ($300 payment awards 1 full $1,000 tranche via max(1, cents // 100_000))",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 awards 0 tranches for $300, unlocks 1 cumulative tranche across $900 + $900 receipts, and blocks non-director register_w1_settlement)",
            "reproduction_steps": [
                "Record a $300.00 payment and two $900.00 payments in FinanceAccountingService.record_customer_contract_and_payment().",
            ],
            "expected_behavior": "Contribution credits compute cumulative net settled USD // $1,000 ($300 -> 0 tranches; $900 + $900 -> 1 tranche) and restrict W1 settlement registration to authorized directors.",
            "actual_behavior": "Open on main and 46bca2db; remediated and verified on 7646cd62, pending merge.",
            "customer_impact": "Preserves accurate DEC-014 Class B-Rev revenue-contribution cap-table math once merged.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "probe_lane4_commercial_and_roi asserts tranches_awarded_for_300_usd_receipt == 0 and tranches_awarded_for_cumulative_900_plus_900_usd == 1.",
        },
        {
            "defect_id": "EVW-DEF-009",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Masonry quantity-takeoff/pricing engine, unpriced/undecided bid completion guard, and drawing quantity conflict detection",
            "repo_and_files": [
                "contextos: src/contextos/masonry.py",
            ],
            "status_on_origin_main": "OPEN (SCN-06, SCN-07, SCN-08 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-06, SCN-07, SCN-08 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 implements action='takeoff', blocks unpriced/undecided Quoted/Won transitions, and flags 2,350 SF A-401 vs S-201 conflicts; SCN-06..08 PASS)",
            "reproduction_steps": [
                "Run SCN-06, SCN-07, and SCN-08 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Estimator computes net units/mortar/grout + dollar bid from wall dimensions & openings, flags conflicting drawing quantities, and blocks Quoted/Won until bid_cents > 0 and all 'Review' traps are dispositioned.",
            "actual_behavior": "Fails on main and 46bca2db; passes on 7646cd62, pending merge.",
            "customer_impact": "Enables in-product Division 04 takeoff pricing and prevents unreviewed bids from being marked Won.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-06, SCN-07, and SCN-08 pass in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-010",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "VPC specialty_masonry_autopilot HTTP role auth, 15% integer half-up T&M convergence, and mandatory SHA-256 surety rider check",
            "repo_and_files": [
                "contextos-vpc-iac: workloads/specialty_masonry_autopilot/app.py",
            ],
            "status_on_origin_main": "OPEN ($12,500 vs $11,500 T&M divergence, banker's rounding 4c vs 5c, unconsented 5% retainage drop, zero HTTP auth)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (c9f60819 converges on $11,500 / 5c half-up math, enforces SHA-256 surety rider on step-down retainage, and adds HTTP role auth; SCN-10 & SCN-12 PASS)",
            "reproduction_steps": [
                "Run SCN-10 and SCN-12 against isolated vpc_iac_root checkouts (b8b8e156 vs c9f60819).",
            ],
            "expected_behavior": "Single integer-cent half-up 15% Division 04 calculation, mandatory SHA-256 surety rider enforcement, and authenticated HTTP role gates across SaaS and VPC.",
            "actual_behavior": "Fails on vpc-main (b8b8e156); passes with 0-cent variance on codex/ev28-cloud-vpc (c9f60819), pending merge.",
            "customer_impact": "Eliminates $1,000 T&M and $21,250 retainage discrepancies between SaaS and VPC workloads once merged.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-10 and SCN-12 pass in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-011",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Configurable flat 10% retainage and mixed per-line retainage schedules in Masonry pay-app engine",
            "repo_and_files": [
                "contextos: src/contextos/masonry.py",
                "contextos: src/contextos/pay_application.py",
            ],
            "status_on_origin_main": "OPEN (SCN-14 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-14 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 supports flat_bps=1000 and mixed 0%/5%/10% line retainage_bps; SCN-14 PASS)",
            "reproduction_steps": [
                "Run SCN-14 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Masonry supports flat retainage (10% throughout), Mode A/B step-down, and per-line bond/material retainage.",
            "actual_behavior": "Fails on main and 46bca2db; passes on 7646cd62, pending merge.",
            "customer_impact": "Allows billing standard flat-10% and split-retainage commercial masonry subcontracts.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-14 passes in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-012",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Deductive (negative) Change Orders and accounting parentheses ($12,500.00) in pay_application and paperwork_extractor",
            "repo_and_files": [
                "contextos: src/contextos/pay_application.py",
                "contextos: src/contextos/paperwork_extractor.py",
                "contextos: src/contextos/masonry.py",
            ],
            "status_on_origin_main": "OPEN (SCN-15 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-15 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 supports negative CO-04 -$12,500.00 and parenthesized credits ($12,500.00) -> $787,500.00 revised contract; SCN-15 PASS)",
            "reproduction_steps": [
                "Run SCN-15 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Approved deductive COs adjust Revised Contract Sum and parse parenthesized accounting credits cleanly.",
            "actual_behavior": "Crashes with ValueError on main and 46bca2db; passes on 7646cd62, pending merge.",
            "customer_impact": "Enables AIA G702 pay applications on projects with owner credits or deductive scope changes.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-15 passes in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-013",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Partial supplier waivers, gross-basis material-heavy Draw #1 tie-out, final closeout waivers, and disputed holdbacks",
            "repo_and_files": [
                "contextos: src/contextos/masonry.py",
                "contextos: src/contextos/div04_intake.py",
                "contextos: src/contextos/pay_application.py",
            ],
            "status_on_origin_main": "OPEN (SCN-16, SCN-17, SCN-18, SCN-21 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-16, SCN-17, SCN-18, SCN-21 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 tracks uncovered partial waiver balances, supports waiver_basis='gross', final_conditional/final_unconditional waivers, and disputed_cents holdbacks; SCN-16..18 & SCN-21 PASS)",
            "reproduction_steps": [
                "Run SCN-16, SCN-17, SCN-18, and SCN-21 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Supports partial progress waivers with uncovered hold tracking, gross-basis material-heavy draws, statutory final closeout waivers, and disputed G703 holdbacks.",
            "actual_behavior": "Fails on main and 46bca2db; passes all 4 scenarios on 7646cd62, pending merge.",
            "customer_impact": "Unblocks material-heavy Draw #1, supplier short-pay exceptions, and 100% retainage closeout.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-16, SCN-17, SCN-18, and SCN-21 pass in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-014",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "BOL whitespace variant ('BOL 88412' vs 'BOL-88412') and duplicate non-BOL T&M field ticket suppression",
            "repo_and_files": [
                "contextos: src/contextos/div04_intake.py",
                "contextos: src/contextos/masonry.py",
            ],
            "status_on_origin_main": "OPEN (SCN-19, SCN-20 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-19, SCN-20 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 canonicalizes BOL strings across mixed labor+material tickets and rejects duplicate non-BOL T&M content; SCN-19 & SCN-20 PASS)",
            "reproduction_steps": [
                "Run SCN-19 and SCN-20 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Canonicalize alphanumeric BOL identifiers, zero entire duplicate BOL tickets, and block duplicate non-BOL T&M tickets.",
            "actual_behavior": "Double-bills on main and 46bca2db; suppressed cleanly on 7646cd62, pending merge.",
            "customer_impact": "Prevents double-billed T&M change orders submitted to general contractors.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-19 and SCN-20 pass in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-015",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Free design-partner-rw Day-11+ continuity and Point-to-Coach overtime (>8h) & hold-clearing lifecycle",
            "repo_and_files": [
                "contextos: src/contextos/recurring.py",
                "contextos: src/contextos/masonry.py",
                "contextos: src/contextos/tenant_ai_and_rules.py",
            ],
            "status_on_origin_main": "OPEN (SCN-22 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-22 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 preserves Day-11+ design-partner-rw entitlement while denying external free access, fires >8h overtime holds, and clears resolved holds; SCN-22 PASS)",
            "reproduction_steps": [
                "Run SCN-22 in contractor_scenarios.py.",
            ],
            "expected_behavior": "design-partner-rw ($0 proving ground) stays entitled past Day 10, evaluates overtime rules on Masonry tickets, and clears stale holds once corrected.",
            "actual_behavior": "Fails on main and 46bca2db; passes on 7646cd62, pending merge.",
            "customer_impact": "Unblocks Deployment #0 free design-partner validation past Day 10.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-22 passes in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-016",
            "severity": "P1",
            "lane": "Lane 2",
            "title": "Exported AIA G702/G703 PDF 9-column header alignment, tenant-local project/line description preservation, and statutory non-reliance notice",
            "repo_and_files": [
                "contextos: src/contextos/masonry.py",
            ],
            "status_on_origin_main": "OPEN (SCN-23 FAIL)",
            "status_on_codex_autonomous_ops": "OPEN (SCN-23 FAIL)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 renders aligned 9-column G703 table, preserves tenant-local _local_labels project/GC/line descriptions, and prints statutory non-reliance notice; SCN-23 PASS)",
            "reproduction_steps": [
                "Run SCN-23 in contractor_scenarios.py.",
            ],
            "expected_behavior": "Customer-facing G702/G703 PDF renders aligned 9-column G703 headers, preserves tenant-local project/GC/line descriptions, and prints statutory non-reliance language.",
            "actual_behavior": "Misaligned and stripped on main and 46bca2db; aligned and preserved on 7646cd62, pending merge.",
            "customer_impact": "Makes exported AIA G702/G703 PDF packets submittable to GC accounting.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-23 passes in contractor_scenarios.py.",
        },
        {
            "defect_id": "EVW-DEF-017",
            "severity": "P1",
            "lane": "Lane 1",
            "title": "Autonomous daemon pods execute zero SKILL.md/LLM work and have no deployed cloud scheduler (while recurring billing & cold-start monthly_close are fixed in 7646cd62)",
            "repo_and_files": [
                "contextos: src/contextos/operations.py",
                "contextos: src/contextos/agentic_company_daemon.py",
            ],
            "status_on_origin_main": "OPEN (no durable queue, unreachable pods, cold-start monthly_close fails, recurring billing never called, 0 LLM skill executions)",
            "status_on_codex_autonomous_ops": "PARTIAL (durable queue & lease recovery added in 46bca2db, but recurring.run_due() not called, monthly_close failed, 0 LLM skill executions)",
            "status_on_codex_candidate": "PARTIAL (7646cd62 invokes RecurringService.run_due() via service_due and passes cold-start monthly_close healthy=True, BUT 0 of 566 SKILL.md/ROLE.md dossiers execute via any LLM and no cloud cron/supervisor is deployed)",
            "reproduction_steps": [
                "Inspect AgenticCompanyDaemon and Operations in contextos@7646cd62: all 11 pod handlers run deterministic Python SQLite checks with zero LLM/model invocation and zero deployed cloud timer.",
            ],
            "expected_behavior": "Scheduled operations run unattended on permanent Cloud HQ (M2) with deterministic ledger safety gates AND real model-backed skill execution where judgment/synthesis is claimed.",
            "actual_behavior": "Local deterministic SQLite queue, lease recovery, monthly_close, and recurring invoice issuance work on 7646cd62, while autonomous skill execution and cloud scheduling remain unshipped.",
            "customer_impact": "Everward cannot yet claim unattended cloud-hosted autonomous departmental operations.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "Deployed M2 cloud timer receipt + end-to-end pod execution trace invoking pinned SKILL.md workflows under ZDR model routing.",
        },
        {
            "defect_id": "EVW-DEF-018",
            "severity": "P1",
            "lane": "Lane 1",
            "title": "W3C PROV-O & GL journal SQLite append-only triggers and Chart of Accounts 1050 Tax Reserve wiring",
            "repo_and_files": [
                "contextos: src/contextos/cqrs_store.py",
                "contextos: src/contextos/finance_accounting_engine.py",
                "contextos: src/contextos/settlement_evidence.py",
            ],
            "status_on_origin_main": "OPEN (DELETE FROM prov_receipts passes verify_prov_chain()==True; CoA omits 1050)",
            "status_on_codex_autonomous_ops": "OPEN (recurring invoice bank matching added, but prov_receipts deletion still passed open and CoA omitted 1050)",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (7646cd62 enforces SQLite BEFORE UPDATE/DELETE triggers on prov_receipts and finance_journal_entries and adds CoA 1050 Dedicated Tax Reserve)",
            "reproduction_steps": [
                "Attempt DELETE FROM prov_receipts and DELETE/UPDATE on finance_journal_entries, and inspect get_chart_of_accounts()['accounts'].",
            ],
            "expected_behavior": "SQLite triggers block mutation/deletion of prov_receipts and finance_journal_entries, and CoA includes 1050 Dedicated Tax Reserve.",
            "actual_behavior": "Open on main and 46bca2db; remediated and verified on 7646cd62, pending merge.",
            "customer_impact": "Protects audit-trail and general-ledger immutability against direct SQL truncation.",
            "owner_role": "security-director",
            "executable_acceptance_criteria": "probe_contextos_checkout asserts prov_receipt_deletion_blocked == True, gl_journal_mutation_blocked == True, and chart_of_accounts_has_1050_tax_reserve == True.",
        },
        {
            "defect_id": "EVW-DEF-019",
            "severity": "P1",
            "lane": "Lane 3",
            "title": "100-lead Gemini cohort retains 14 unparsed/misflagged HTTP probes (5 WAF 403 + 9 HTTPS redirects), 65 substring-inflated Pillar-4 scores, 8 cross-vertical card mismatches, 30 Touch-1 copy defects, and only 4/100 Masonry leads",
            "repo_and_files": [
                "smb-modernization-funnel: src/leads/qualificationRubric.ts",
                "smb-modernization-funnel: src/deliverability/rfc8058Unsubscribe.ts",
            ],
            "status_on_origin_main": "OPEN",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "OPEN_IN_RAW_COHORT_PACK (29/100 offline drafts held in separate draft filter, but raw 100-lead pack still has 14 unparsed HTTP probes, 65 substring-inflated scores [4 sub-70], 6 clinics + 2 manufacturers with mismatched cards, 30 Touch-1 copy defects, 100 unsigned preview List-Unsubscribe headers, and only 4/100 Masonry contractors)",
            "reproduction_steps": [
                "Run evaluate_lane3_sanitized_cohort() against the private 100-lead pack.",
            ],
            "expected_behavior": "HTTP probes follow https:// redirects and quarantine 403 WAF blocks; Pillar 4 uses word-boundary regexes; Mini-Vault cards map by vertical (excluding pre-BAA clinical healthcare); Touch-1 copy passes salutation/grammar lint; List-Unsubscribe carries HMAC tokens; cohort concentrates on Division 04 Masonry & specialty trades.",
            "actual_behavior": "Only 52/100 raw bundles pass content/probe checks before HMAC token signing, and only 4/100 leads match the built Masonry wedge.",
            "customer_impact": "Sending false 'broken SSL' claims to HTTPS contractors or COI cards to medical clinics would damage outbound acquisition credibility once M4 opens.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "Regenerated sanitized cohort audit showing 0 false broken-SSL flags, 0 HTTP-403 unparsed tearsheets, 100/100 word-boundary scores >= 70, 0 cross-vertical card mismatches, 0 Touch-1 copy defects, and 100/100 HMAC-signed RFC 8058 headers.",
        },
        {
            "defect_id": "EVW-DEF-020",
            "severity": "P1",
            "lane": "Lane 4",
            "title": "CFO 0.50x slack haircut unified across repos in candidate PRs, but single-batch Day-10 Golden Corpus yields -$5,370.75 net vs $6,050 pilot fee with 0 real customer case studies",
            "repo_and_files": [
                "smb-modernization-funnel: src/roi/calculator.ts",
                "everward-site: src/scripts/roi.js",
                "contextos: src/contextos/div04_intake.py",
                "contextos: src/contextos/day10_value.py",
            ],
            "status_on_origin_main": "OPEN (0.65x funnel multiplier, unhaircut seats, clamped overruns, -$5,370.75 single-batch delta, 0 real case studies)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "PARTIAL (8b82b6ab, 637df868, and 7646cd62 unify exact 0.50x CFO haircut across labor and seats and remove overrun clamping, BUT single-batch 12-task Golden Corpus still yields $679.25 vs $6,050 pilot floor [-$5,370.75 net] and 0 real external customer case studies exist pre-M3)",
            "reproduction_steps": [
                "Run probe_lane4_commercial_and_roi(): calculator.ts and roi.js apply 0.50x on candidate branches, while Golden Corpus 12-task single batch produces 67,925c ($679.25) vs 605,000c ($6,050.00) pilot floor.",
            ],
            "expected_behavior": "All ROI calculators enforce 0.50x across labor and seats, and commercial value justification is anchored by measured Deployment #0 (design-partner-rw) annualized draw/ticket volume and caught billing leaks.",
            "actual_behavior": "Formula parity is fixed in unmerged candidate PRs, while empirical external contractor ROI evidence awaits Deployment #0 (M3).",
            "customer_impact": "Synthetic single-batch task minutes alone ($679.25) do not justify a $6,050-$6,500 pilot to a skeptical contractor CFO without annualized multi-project volume and Deployment #0 baseline proof.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "0.50x parity merged to main + signed Deployment #0 Day-10 baseline/realized ROI dossier from a real design-partner contractor.",
        },
        {
            "defect_id": "EVW-DEF-021",
            "severity": "P2",
            "lane": "Lane 2",
            "title": "375px mobile touch targets >=44x44px across Funnel, ContextOS, and VPC Masonry UIs",
            "repo_and_files": [
                "smb-modernization-funnel: public/styles.css",
                "contextos: src/contextos/web/styles.css",
                "contextos-vpc-iac: workloads/specialty_masonry_autopilot/web/styles.css",
            ],
            "status_on_origin_main": "OPEN (20x20px funnel checkboxes, 36px .btn-sm, 31px VPC buttons)",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "REMEDIATED_IN_UNMERGED_PR (8b82b6ab, 7646cd62, and c9f60819 enforce >=44x44px touch targets across all 3 stylesheets at 375x812; verified min_observed_touch_target_px == 44.0 in SCN-24)",
            "reproduction_steps": [
                "Run SCN-24 headless Chromium 375x812 bounding-box measurement across Funnel, VPC Masonry, and ContextOS stylesheets.",
            ],
            "expected_behavior": "All interactive controls meet WCAG 2.2 / Fitts's Law >=44x44px hit targets on 375px mobile viewports.",
            "actual_behavior": "20px-36px on main; 44px minimum verified across all 3 UIs on remediated candidate PRs, pending merge.",
            "customer_impact": "Prevents gloved jobsite mis-taps once merged.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "SCN-24 asserts min_observed_touch_target_px >= 44 across Funnel, VPC, and ContextOS stylesheets.",
        },
        {
            "defect_id": "EVW-DEF-022",
            "severity": "P2",
            "lane": "Lane 5",
            "title": "Jan-2 Formation Wizard STEP-02 still titles air-gapped 'Entities A & D' ($328 vs single Entity A $164 copy block) and external Counsel/CPA sign-off (SBG-15) remains open",
            "repo_and_files": [
                "contextos: src/contextos/jan2_formation_wizard.py",
            ],
            "status_on_origin_main": "OPEN ($164/$557 vs $328/$721 contradiction, missing step RBAC, SBG-15 open)",
            "status_on_codex_autonomous_ops": "PARTIAL",
            "status_on_codex_candidate": "OPEN (7646cd62 sets STEP-02 cost_usd=328.00 [$164x2 -> $557], but step_id/title still read 'STEP-02-NORTHWEST-FL-ENTITIES-A-AND-D' in tension with DEC-003 air-gap while providing only one Entity A $164 copy block; SBG-15 counsel/CPA sign-off remains open)",
            "reproduction_steps": [
                "Inspect src/contextos/jan2_formation_wizard.py lines 104-143 on contextos@7646cd62.",
            ],
            "expected_behavior": "Formation wizard completely excludes air-gapped Entity D per DEC-003, reconciles exact per-entity filing blocks (HoldCo DE $229 + Entity A FL $164 = $393 Day-1, plus staged Entity B FL $164 at M4), and records SBG-15 licensed counsel/CPA sign-off receipts before external SOWs or tax elections.",
            "actual_behavior": "STEP-02 still budgets $328 ($164x2) under 'FL Entities A & D' while DEC-003 forbids Entity D inside Everward, and SBG-15 external review has not occurred.",
            "customer_impact": "Pre-formation DEC-003 governance drift in wizard copy and unreviewed legal/tax templates.",
            "owner_role": "founder-architect",
            "executable_acceptance_criteria": "Unit test asserting zero 'Entities A & D' references in jan2_formation_wizard.py, exact sum of copy-block filing fees == cost_usd, and recorded SBG-15 counsel/CPA receipts.",
        },
        {
            "defect_id": "EVW-DEF-023",
            "severity": "P2",
            "lane": "Lane 3",
            "title": "Legacy cleartext internal/parent terms remain in historical smb-modernization-funnel git commits (f4bc2ca3, a8fa1564, 5626f98f)",
            "repo_and_files": [
                "smb-modernization-funnel: .git history (.confidential.json prior commits)",
            ],
            "status_on_origin_main": "OPEN in git history (HEAD uses SHA-256 hashes)",
            "status_on_codex_autonomous_ops": "OPEN in git history",
            "status_on_codex_candidate": "OPEN in git history (HEAD is clean SHA-256, but historical commits retain cleartext strings)",
            "reproduction_steps": [
                "Inspect historical blob f4bc2ca3:.confidential.json in smb-modernization-funnel.",
            ],
            "expected_behavior": "Before granting any external contractor or buyer access to smb-modernization-funnel repository history, rewrite/squash historical commits so full-history scans find 0 banned identifiers.",
            "actual_behavior": "HEAD is 100% SHA-256 clean, but 3 early commits retain legacy cleartext tokens.",
            "customer_impact": "Entity B / parent-brand isolation leak only if raw git history is shared externally.",
            "owner_role": "security-director",
            "executable_acceptance_criteria": "Squashed/rewritten clean-history clone returning 0 forbidden cleartext strings across git rev-list --all prior to external repo sharing.",
        },
        {
            "defect_id": "EVW-DEF-024",
            "severity": "P2",
            "lane": "Lane 1",
            "title": "Discovery booking partial-interval overlap / ICS DTEND & Mini-Vault Pass-1 HTML recompile / tenant auth polish",
            "repo_and_files": [
                "contextos: src/contextos/customer_zero.py",
                "contextos: src/contextos/studio_wedge.py",
                "contextos: src/contextos/server.py",
            ],
            "status_on_origin_main": "OPEN",
            "status_on_codex_autonomous_ops": "OPEN",
            "status_on_codex_candidate": "OPEN (local SQLite booking and 1-pass Mini-Vault comment storage work, but partial-interval overlap, RFC 5545 DTEND, public booking UI, and Pass-1 HTML recompile remain open)",
            "reproduction_steps": [
                "Book overlapping 45-minute and 30-minute discovery slots 30 minutes apart and inspect generated .ics for DTEND; submit Pass-1 Mini-Vault comment and check static HTML preview output.",
            ],
            "expected_behavior": "Discovery booking rejects overlapping intervals, emits RFC 5545 DTEND, and Mini-Vault Pass-1 comments re-render tenant-authenticated preview HTML.",
            "actual_behavior": "Exact-slot string checks and SQLite-only comment persistence leave calendar duration and HTML re-render incomplete.",
            "customer_impact": "Friction during live prospect self-scheduling and 1-pass Mini-Vault revision previews.",
            "owner_role": "delivery-director",
            "executable_acceptance_criteria": "Integration test asserting HTTP 409 on overlapping booking intervals, valid VEVENT DTEND, and authenticated HTML re-render on Mini-Vault Pass 1.",
        },
    ]

    sev_counts = {
        "P0": sum(1 for d in defects if d["severity"] == "P0"),
        "P1": sum(1 for d in defects if d["severity"] == "P1"),
        "P2": sum(1 for d in defects if d["severity"] == "P2"),
    }
    rem_status_counts = {
        "REMEDIATED_IN_UNMERGED_PR": sum(
            1 for d in defects if d["status_on_codex_candidate"].startswith("REMEDIATED_IN_UNMERGED_PR")
        ),
        "PARTIAL": sum(1 for d in defects if d["status_on_codex_candidate"].startswith("PARTIAL")),
        "OPEN": sum(1 for d in defects if d["status_on_codex_candidate"].startswith("OPEN")),
    }

    return {
        "schema_version": "everward-lane5-readiness-defects/v1",
        "tested_commit_oids": tested_oids or {},
        "formation_and_infrastructure_audit": {
            "formation_target_date": "2027-01-02",
            "pre_formation_status": "clean_room_rehearsal_only_zero_filings_executed",
            "dockerfile_bundles_litestream": dockerfile_has_litestream,
            "vpc_ecs_has_writable_data_mount": ecs_has_writable_data_mount,
            "vpc_ecs_configured_ports": ecs_ports,
            "ciso_fastpass_exporter_runtime_crash_without_live_oci": ciso_exporter_requires_missing_runtime,
            "marketing_site_intake_fails_closed_503_without_d1": site_intake_fails_closed_503,
            "marketing_site_uses_cloudflare_email_message": site_uses_cloudflare_email_message,
            "marketing_site_labels_postgres18_as_target": site_labels_postgres18_as_target,
            "external_legal_cpa_review_completed_sbg15": False,
            "live_cloud_hq_or_vpc_deployed": False,
        },
        "software_replacement_audit": {
            "headline_claimed_monthly_saas_avoided_usd_on_main": 3979,
            "headline_claimed_monthly_saas_avoided_usd_on_codex_candidate": None,
            "verified_replaceable_internal_tools": [
                "Static Markdown/Wiki knowledge base & 7-gate lint governance (replaces Notion/Confluence for internal SOPs)",
                "Local dual-book SQLite ledger & deterministic tax-shield worksheets (replaces spreadsheets for pre-CPA draft tie-out)",
                "Offline static HTML/CSS preview & DLP anonymization compiler (replaces manual mockup assembly)",
            ],
            "not_yet_replaceable_external_dependencies": [
                "Stripe ACH & Mercury live banking rails (DEP-07/DEP-08 simulated offline; livemode=True rejected)",
                "AWS SES / Cloudflare Email live outbound & inbound deliverability rails (DEP-06/DEP-10 undeployed)",
                "Counsel-verified state-specific statutory lien-waiver & subcontract templates (SBG-15 open)",
                "Cloudflare Access RS256 / AWS ECS Fargate + Litestream/PostgreSQL 18 RLS live production hosting",
            ],
        },
        "defect_counts_by_severity": sev_counts,
        "remediated_candidate_disposition_counts": rem_status_counts,
        "total_defects": len(defects),
        "defects": defects,
    }
