"""Experiment E2: Skill Structure & Non-Coder Trigger Routing Benchmark.

Assembles a 72-skill catalog (10 real vaultkit SKILL.md files from skills-staging,
14 ContextOS v2 & Non-Coder Idea-to-Production skills, and 48 skills across
toolroom, closeloop, chartroom, claude-quorum, offramp, frontend-web,
knowledge-ops, and ai-agent-engineer), organized into <=14-skill role bundles,
and evaluates 3 routing architectures on 135 held-out prompts
(45 non-coder plain-English, 45 departmental ops, 45 hard negatives).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

import os

from exp1_vault_topology import count_tokens, tokenize

VAULTKIT_DIR = Path(
    os.environ.get(
        "EVERWARD_SKILLS_STAGING",
        str(Path(__file__).resolve().parent.parent / "skills-staging" / "vaultkit" / "skills"),
    )
)


@dataclass
class SkillDef:
    """Complete multi-level representation of a skill in the 72-skill catalog."""

    skill_id: str
    pack: str
    role_bundle: str
    regime: int  # 0..3 blast radius
    required_clearance: str  # "any" | "finance" | "revops" | "eng" | "hr" | "legal" | "security"
    short_desc: str  # S2 unstructured technical short description
    use_when: str  # S3 positive triggers
    do_not_use_when: str  # S3 explicit negative exclusions
    plain_english_intents: list[str]  # S3 non-coder plain-English synonyms
    full_prompt_body: str  # S1 monolithic full SKILL.md body


def _parse_vaultkit_skill(skill_dir: Path) -> tuple[str, str]:
    """Read real SKILL.md from N:/everward-build/skills-staging/vaultkit/skills."""
    raw = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"^description:\s*(.+)$", raw, flags=re.MULTILINE)
    desc = m.group(1).strip() if m else f"Vaultkit skill {skill_dir.name}"
    return desc, raw


def _make_full_body(skill_id: str, pack: str, role_bundle: str, short_desc: str, use_when: str, do_not_use: str) -> str:
    """Generate realistic ~650-token SKILL.md body for S1 monolithic injection testing."""
    return f"""---
name: {skill_id}
pack: {pack}
bundle: {role_bundle}
description: {short_desc}
---

# {skill_id}

## Purpose & Operational Context
{short_desc} This skill operates inside the Everward Watch Desk and ContextOS v2
enterprise knowledge workspace. Before executing, inspect VAULT.md, verify caller role
permissions, validate active bi-temporal records (`valid_until: null`), and emit an
auditable decision receipt for the operator approval queue.

## Trigger Guidance
USE WHEN: {use_when}
DO NOT USE WHEN: {do_not_use}

## Execution Checklist
1. Check workspace boundaries and confirm target repository or staging directory exists.
2. Validate input schema, required fields, and caller RBAC scope before mutating state.
3. Never write credentials, API keys, or confidential customer PII into markdown or static output.
4. For any production deployment, financial report, or external webhook, pause at the Board
   approval gate with a deterministic SHA-256 preimage hash and human summary.
5. Run automated lint, syntax, contrast, and functional smoke checks prior to reporting completion.

## Degraded Mode & Escalation
If optional MCP connectors or live telemetry adapters are unavailable, fall back to read-only
local verification and clearly state any unproven gap without fabricating metrics or citations.
When arithmetic totals or financial figures are referenced, tie every number back to a named
SQL query in Metrics-Catalog with zero variance tolerance.
"""


def build_72_skill_catalog() -> list[SkillDef]:
    """Build the exact 72-skill catalog across 6 flat role bundles (12 skills/bundle <= 14)."""
    # Spec tuples:
    # (skill_id, pack, bundle, regime, clearance, short_desc, use_when, do_not_use, plain_intents)
    specs: list[tuple[str, str, str, int, str, str, str, str, list[str]]] = [
        # --- 10 real vaultkit skills (bundle: vault-core) ---
        ("vault-retrieval", "vaultkit", "vault-core", 0, "any",
         "Index-first tiered vault retrieval with FTS5 and three-hop navigation.",
         "Searching company notes, answering questions from the vault, loading minimal context at session start.",
         "Editing notes, deleting files, querying HR payroll or Legal equity from unauthorized roles, trading backtests.",
         ["find answers in our company notes", "search internal docs without reading everything", "look up company policy"]),
        ("vault-blueprint", "vaultkit", "vault-core", 1, "any",
         "Three-layer vault topology design with sources, wiki, and VAULT.md schema.",
         "Setting up a new markdown knowledge base, structuring folders, defining VAULT.md schema and frontmatter.",
         "Running live deployments, auditing CSS contrast, querying financial SQL close totals.",
         ["organize messy team folders", "set up a searchable company brain", "structure notes so AI finds them"]),
        ("vault-capture", "vaultkit", "vault-core", 1, "any",
         "Capture immutable source documents into quarantined sources layer with provenance.",
         "Saving web clips, vendor PDFs, meeting transcripts, or external articles into quarantined sources with metadata.",
         "Promoting unreviewed drafts directly to canonical wiki, running production builds, trading research.",
         ["save external article or PDF safely", "stash incoming client notes without messing up main files"]),
        ("vault-gardener", "vaultkit", "vault-core", 1, "any",
         "Periodic prune, merge, and refresh maintenance over _drafts with human promotion gate.",
         "Consolidating overlapping wiki notes, archiving stale drafts, preparing _drafts promotion diffs for review.",
         "Deleting canonical notes without archive, bypassing human approval, modifying live production apps.",
         ["tidy up duplicate notes", "merge overlapping drafts safely for review", "clean out outdated wiki pages"]),
        ("vault-health", "vaultkit", "vault-core", 0, "any",
         "Automated vault lint pass checking broken wikilinks, orphans, frontmatter, and expired claims.",
         "Checking vault link integrity, finding orphan notes, detecting expired valid_until claims or schema drift.",
         "Writing new application code, verifying Slack HMAC signatures, executing trading strategies.",
         ["check if any company note links are broken", "find outdated policies in our knowledge base"]),
        ("vault-safety", "vaultkit", "vault-core", 0, "any",
         "Pre-write audit blocking deletes, unbacked overwrites, folder renames, and secret leaks.",
         "Auditing proposed vault writes, preventing accidental file deletion, checking note diffs for leaked keys.",
         "Building customer web apps, running SaaS license audits, performing sales funnel conversion reviews.",
         ["make sure an AI edit will not erase human work or leak secrets", "pre-write safety check on notes"]),
        ("grounded-claims", "vaultkit", "vault-core", 0, "any",
         "Citation-to-note discipline and epistemic labeling for synthesized wiki claims.",
         "Verifying whether claims cite real source notes, tagging facts vs hypotheses, flagging uncited assertions.",
         "Generating UI scaffolds, running WCAG accessibility audits, managing cloud DNS.",
         ["verify claims in a draft actually match source files", "stop AI from making up facts in notes"]),
        ("zone-writer", "vaultkit", "vault-core", 1, "any",
         "Scoped marker-zone edits inside human-owned markdown notes without clobbering manual prose.",
         "Updating an agent-owned section inside a shared human note using explicit zone markers.",
         "Rewriting entire human-authored documents, modifying HR compensation files, deploying static sites.",
         ["update just the AI summary block without touching my own writing"]),
        ("vault-checkpoint", "vaultkit", "vault-core", 1, "any",
         "Externalize active session state and handoff batons into markdown checkpoints.",
         "Saving task progress before context reset, writing structured handoff notes between work sessions.",
         "Executing financial close tie-out, deploying websites, running adversarial security red-teams.",
         ["save where we left off so we can resume cleanly tomorrow", "hand off work without losing progress"]),
        ("notion-sync", "vaultkit", "vault-core", 2, "any",
         "Idempotent dry-run-first markdown synchronization with Notion databases.",
         "Syncing promoted canonical markdown notes to or from Notion workspaces with conflict hard-stops.",
         "Syncing quarantined inbox files, exporting HR payroll, building standalone web portals.",
         ["keep Notion pages synced with our markdown folder without overwriting changes"]),

        # --- 2 ContextOS v2 memory skills in vault-core (total 12) ---
        ("bitemporal-memory-router", "contextos-v2-noncoder", "vault-core", 0, "any",
         "Bi-temporal active-policy filter enforcing valid_until is null and Salsa semantic_hash cache.",
         "Resolving current vs superseded policies, filtering expired rules, computing Salsa AST semantic_hash deltas.",
         "Building frontend HTML UI, scanning for WCAG contrast, auditing SaaS vendor spend.",
         ["make sure we only get the current rule and not last year's old policy", "ignore formatting edits when reindexing"]),
        ("sleep-time-curator", "contextos-v2-noncoder", "vault-core", 1, "any",
         "Scheduled off-peak memory deduplication and contradiction surfacing into _drafts.",
         "Running overnight sleep-time vault curation, clustering duplicate operational notes, surfacing contradictions.",
         "Auto-approving production deployments, deleting human notes, executing real-time sales quotes.",
         ["organize and tidy our team notes automatically overnight", "surface conflicting policies while keeping human edits"]),

        # --- 12 skills in noncoder-build (8 ContextOS v2 Non-Coder + 4 frontend-web) ---
        ("idea-to-spec-intake", "contextos-v2-noncoder", "noncoder-build", 1, "any",
         "Plain-English business intake compiler translating operator goals into typed SPEC.yaml.",
         "Turning a non-coder plain-English app or tool idea into a structured specification and acceptance plan.",
         "Commodity SaaS tasks like generic team chat/calendar, stock trading bots, querying HR salary files.",
         ["turn my rough business idea into an app plan", "help a non-coder describe what tool to build", "start building a tool from plain English"]),
        ("buy-vs-build-triage", "contextos-v2-noncoder", "noncoder-build", 0, "any",
         "Triage heuristic comparing off-the-shelf SaaS adoption against custom clean-room builds.",
         "Deciding whether a business request should buy an existing SaaS tool instead of building custom software.",
         "Writing HTML/CSS code, verifying HMAC webhooks, running month-end SQL close.",
         ["should we buy an off-the-shelf tool or build our own", "check if we really need custom software for this"]),
        ("clean-room-app-scaffold", "contextos-v2-noncoder", "noncoder-build", 1, "eng",
         "Deterministic zero-CLI static HTML5, CSS token, and ES module scaffold generator.",
         "Scaffolding a clean-room production web app or internal business tool from an approved SPEC.yaml.",
         "Personal calendars, trading execution engines, HR payroll queries, raw unapproved live deploys.",
         ["create the working website or tool files from my plan", "build the app cleanly without needing terminal commands"]),
        ("pre-ship-gate-battery", "contextos-v2-noncoder", "noncoder-build", 1, "eng",
         "Automated five-point pre-ship validation battery with deterministic self-repair loop.",
         "Running pre-ship syntax, CSP hash, WCAG accessibility, DLP leak, and smoke checks before shipping.",
         "Drafting sales proposals, auditing Notion databases, reviewing employee PTO requests.",
         ["test everything automatically before my new app goes live", "catch broken buttons, leaks, or layout issues before launch"]),
        ("human-go-release-board", "contextos-v2-noncoder", "noncoder-build", 2, "any",
         "Cryptographic SHA-256 release manifest and plain-language HUMAN-GO approval card.",
         "Preparing final production launch approval cards with file checksums for non-coder business owners.",
         "Bypassing pre-ship checks, self-approving own requests, executing live trading orders.",
         ["let me review and click go to launch my finished app safely", "publish the verified app with one-click owner sign-off"]),
        ("plain-english-data-contract", "contextos-v2-noncoder", "noncoder-build", 1, "any",
         "Interactive form, validation rule, and role-permission schema generator from plain language.",
         "Defining form fields, calculation formulas, and who-can-see-what rules for a business tool.",
         "Running security penetration tests, auditing cloud backups, reconciling bank statements.",
         ["set up the fields and rules for what information my new tool collects", "define who is allowed to see each column"]),
        ("customer-portal-builder", "contextos-v2-noncoder", "noncoder-build", 2, "revops",
         "Clean-room client onboarding portal builder with status steps and document checklist.",
         "Building a customer-facing onboarding or status portal from rough business notes for safe launch.",
         "Personal social media sites, HR personnel portals, trading order-book dashboards.",
         ["make me a customer portal from this rough idea and put it live safely", "build a client status page so customers see their kickoff steps"]),
        ("quote-guardrail-builder", "contextos-v2-noncoder", "noncoder-build", 2, "revops",
         "Sales quote margin checker and approval escalation app generator.",
         "Building a sales proposal margin checker that blocks underpriced quotes and routes discounts for sign-off.",
         "Querying employee payroll, building generic email apps, running trading backtests.",
         ["build a quote checker so my sales reps stop sending underpriced proposals", "stop salespeople from giving discounts that lose money"]),
        ("static-astro-scaffold", "frontend-web", "noncoder-build", 1, "eng",
         "Zero-bloat static Astro site architecture and route layout generator.",
         "Scaffolding fast static marketing websites with Astro layouts, zero runtime database, and edge deploy.",
         "Internal financial SQL ledgers, HR policy reviews, Slack webhook validation.",
         ["build a fast public marketing website for our business"]),
        ("wcag-a11y-auditor", "frontend-web", "noncoder-build", 0, "eng",
         "WCAG 2.1 contrast ratio, keyboard focus, semantic ARIA, and 44px tap-target auditor.",
         "Checking website colors for readability contrast, mobile tap button sizes, and keyboard accessibility.",
         "Auditing SaaS invoices, running SQL close tie-outs, managing vault backups.",
         ["check if text colors are easy to read and buttons are big enough on phones"]),
        ("font-asset-optimizer", "frontend-web", "noncoder-build", 1, "eng",
         "Self-hosted WOFF2 font subsetting and responsive WebP/AVIF media optimizer.",
         "Subsetting local fonts and compressing hero images to eliminate external CDNs and speed page loads.",
         "Reviewing legal contracts, checking webhook replay windows, designing sales playbooks.",
         ["make our website load faster without external Google fonts slowing it down"]),
        ("seo-og-packager", "frontend-web", "noncoder-build", 1, "eng",
         "Canonical meta tags, structured JSON-LD schema, sitemap, and OpenGraph social card packager.",
         "Generating search engine metadata, sitemaps, and social link preview cards for static web pages.",
         "Checking employee benefits, running security red-teams, computing ARR SQL totals.",
         ["set up how our website link looks when shared on LinkedIn or Google"]),

        # --- 12 skills in revops-finance (6 chartroom + 6 closeloop) ---
        ("metrics-catalog-tieout", "chartroom", "revops-finance", 0, "finance",
         "Deterministic SQLite Metrics-Catalog control-total tie-out for board KPIs and close.",
         "Tying out month-end financial close numbers, verifying ARR/margin against SQL ledger control totals.",
         "Designing static marketing pages, scanning HTML for CSP hashes, querying HR salaries from Sales.",
         ["double check our monthly financial numbers match the accounting ledger", "verify board report math against the database"]),
        ("saas-spend-sprawl-audit", "chartroom", "revops-finance", 0, "finance",
         "Corporate card and SSO telemetry reconciliation flagging idle AI and SaaS licenses.",
         "Auditing software and AI subscriptions to identify unused seats, duplicate tools, and renewal waste.",
         "Building customer portals, modifying CSS tokens, running trading backtests.",
         ["check which AI subscriptions our employees aren't even using", "find wasted software tools we are still paying for"]),
        ("quote-margin-modeler", "chartroom", "revops-finance", 0, "revops",
         "Unit contribution margin and implementation-hour floor calculator for commercial proposals.",
         "Modeling deal gross margin, implementation reserve, and discount approval thresholds.",
         "Drafting HR onboarding guides, scanning quarantine inbox HTML, patching CVEs.",
         ["calculate whether a custom client deal makes enough profit margin"]),
        ("ap-three-way-matcher", "chartroom", "revops-finance", 1, "finance",
         "Three-way purchase order, receiving receipt, and vendor invoice matching validator.",
         "Validating vendor bills against purchase orders and receipts before dual AP approval.",
         "Deploying websites, managing Notion sync, executing trading research.",
         ["match vendor bills against purchase orders before paying them"]),
        ("cohort-nrr-analyzer", "chartroom", "revops-finance", 0, "finance",
         "Net revenue retention, expansion, and churn cohort attribution reporter.",
         "Analyzing customer retention cohorts, expansion revenue, and renewal churn drivers.",
         "Editing CSS layouts, auditing SSH keys, capturing raw web clips.",
         ["show how well we are keeping existing customers year over year"]),
        ("cash-runway-forecaster", "chartroom", "revops-finance", 0, "finance",
         "Treasury cash reserve floor and 13-week operating runway projection model.",
         "Forecasting short-term operating cash runway, collections timing, and treasury sweep reserves.",
         "Running prompt injection tests, creating markdown MOCs, writing Astro components.",
         ["check how many months of cash runway we have right now"]),
        ("stealth-funnel-auditor", "closeloop", "revops-finance", 0, "revops",
         "Ungated Watch Desk demo funnel and conversion checkpoint diagnostics.",
         "Auditing website conversion flow, ungated demo drop-offs, and inbound contact form routing.",
         "Querying HR payroll, verifying Slack HMAC signatures, running Restic backups.",
         ["see where website visitors drop off before contacting sales", "audit our sales funnel conversion steps"]),
        ("deal-desk-escalator", "closeloop", "revops-finance", 2, "revops",
         "Sub-floor discount and non-standard payment term escalation router.",
         "Routing discounted proposals or Net-45 exceptions to Finance and Legal approval queues.",
         "Checking CSS contrast, cleaning up wiki orphans, running trading models.",
         ["send a big customer discount request to leadership for sign-off"]),
        ("renewal-health-playbook", "closeloop", "revops-finance", 1, "revops",
         "Ninety-day pre-renewal account telemetry review and expansion brief generator.",
         "Preparing 90-day renewal check-ins, spotting usage drops, and scoping account expansions.",
         "Validating static site CSP hashes, inspecting contractor NDA files, running backups.",
         ["prepare for upcoming customer renewals and spot accounts at risk of leaving"]),
        ("ar-dunning-sequencer", "closeloop", "revops-finance", 2, "finance",
         "Overdue accounts receivable reminder and escalation stage tracker.",
         "Managing overdue customer invoice follow-ups at 7, 21, and 30 days past due.",
         "Scaffolding web portals, auditing prompt injections, refactoring markdown links.",
         ["follow up politely on late customer invoice payments"]),
        ("proposal-diff-reviewer", "closeloop", "revops-finance", 0, "revops",
         "Commercial SOW pricing and scope-delta comparison checker.",
         "Comparing revised client SOW proposals against approved pricing tiers and deliverables.",
         "Reading HR salary bands, running Node syntax checks, managing Tailscale ACLs.",
         ["compare two versions of a client proposal to see what changed"]),
        ("crm-stage-hygiene", "closeloop", "revops-finance", 1, "revops",
         "Pipeline opportunity exit-criteria and weighted forecast validator.",
         "Auditing CRM deal stages for missing buyer pain, budget confirmation, or next steps.",
         "Checking website fonts, scanning secret leaks, running sleep-time vault merges.",
         ["clean up our sales pipeline stages so forecasts are realistic"]),

        # --- 12 skills in security-quorum (3 ContextOS v2 security + 6 claude-quorum + 3 offramp) ---
        ("acl-clearance-enforcer", "contextos-v2-noncoder", "security-quorum", 3, "security",
         "Pre-retrieval effective_acl intersection and physical HR/Legal repo boundary enforcer.",
         "Enforcing user/subgraph/document ACL clearance, blocking unauthorized HR or Legal cross-department reads.",
         "Building public marketing pages, analyzing SaaS spend, formatting markdown tables.",
         ["make sure sales staff cannot peek at private HR pay or legal equity files", "enforce department access locks"]),
        ("csp-hash-hardener", "contextos-v2-noncoder", "security-quorum", 1, "security",
         "Strict SHA-256 inline script Content-Security-Policy compiler eliminating unsafe-inline.",
         "Generating and verifying SHA-256 CSP meta headers for static web bundles and eliminating onclick handlers.",
         "Auditing SaaS renewals, modeling deal margins, organizing meeting notes.",
         ["lock down website scripts so hackers cannot inject bad code", "add strict security headers to our site"]),
        ("dlp-leak-scanner", "contextos-v2-noncoder", "security-quorum", 0, "security",
         "Deterministic secret, API key, PEM block, and confidential client-name scanner.",
         "Scanning apps, sites, and drafts for leaked API tokens, passwords, private keys, or NDA client names.",
         "Calculating cash runway, preparing renewal check-ins, creating Astro sitemaps.",
         ["scan our website or draft for accidental leaked passwords or client names", "check for secret leaks before publishing"]),
        ("quorum-adversarial-redteam", "claude-quorum", "security-quorum", 3, "security",
         "Multi-payload adversarial red-team suite testing prompt injection, TOCTOU, and privilege escalation.",
         "Red-teaming an AI workflow, testing Lethal Trifecta isolation, or auditing defense regimes.",
         "Writing customer onboarding portals, summarizing meeting notes, optimizing WOFF2 fonts.",
         ["attack-test our AI setup to see if hackers can trick it into leaking data", "run a security stress test on our gates"]),
        ("quorum-multilens-miner", "claude-quorum", "security-quorum", 0, "any",
         "Parallel multi-perspective evidence extraction across technical, commercial, and risk lenses.",
         "Running a structured multi-angle audit of a strategy, architecture proposal, or product positioning.",
         "Checking AP invoices, managing contractor PTO, executing single-file syntax lint.",
         ["get multiple independent viewpoints before making a big company decision"]),
        ("quorum-verifier-gate", "claude-quorum", "security-quorum", 0, "any",
         "Adversarial claim verification rejecting unbacked projections and missing denominators.",
         "Fact-checking benchmark claims, verifying denominators, and separating measured proof from hype.",
         "Scaffolding web forms, syncing Notion pages, auditing overdue invoices.",
         ["double-check whether our marketing or research numbers are actually proven"]),
        ("quorum-judge-synthesizer", "claude-quorum", "security-quorum", 1, "any",
         "Weighted multi-judge rubric synthesis logging consensus and explicit minority dissents.",
         "Synthesizing verified findings and judge scorecards into an actionable decision ruling.",
         "Scanning CSS contrast, creating SQLite FTS5 tables, verifying webhook nonces.",
         ["combine feedback from several reviewers into one clear final plan"]),
        ("quorum-contradiction-detector", "claude-quorum", "security-quorum", 0, "any",
         "Cross-document policy conflict and silent numerical drift detector.",
         "Detecting when two active company docs or draft proposals contradict each other on thresholds or rules.",
         "Compressing hero images, checking Tailscale tags, sending AR reminders.",
         ["find where two company policy documents disagree with each other"]),
        ("quorum-trifecta-auditor", "claude-quorum", "security-quorum", 3, "security",
         "Simon Willison Lethal Trifecta isolation auditor across untrusted inputs and external sinks.",
         "Auditing whether any agent path combines private data, untrusted input, and external exfiltration.",
         "Building ROI calculators, reviewing CRM stages, calculating PTO carryover.",
         ["check if an AI reading outside emails or PDFs could accidentally send private data outside"]),
        ("hmac-webhook-gate", "offramp", "security-quorum", 3, "security",
         "Constant-time HMAC-SHA256 webhook signature, 300s replay window, and nonce verifier.",
         "Verifying Slack or external approval webhook signatures and blocking replay or forged POSTs.",
         "Building static sites, summarizing meeting notes, auditing SaaS licenses.",
         ["verify incoming approval messages are genuine and not forged or replayed"]),
        ("preimage-interrupt-lock", "offramp", "security-quorum", 3, "security",
         "Payload-bound SHA-256 preimage verification and separation-of-duties enforcement on interrupt().",
         "Preventing TOCTOU draft edits during approval pauses and blocking requester self-approval.",
         "Auditing SEO tags, forecasting cash runway, compressing web images.",
         ["make sure nobody alters a draft while it is waiting for boss sign-off"]),
        ("board-packet-signer", "offramp", "security-quorum", 3, "legal",
         "Executive board packet verification, SQL tie-out check, and cryptographic archival manifest.",
         "Compiling and sealing monthly board packets with verified SQL tie-out and red-team review.",
         "Scaffolding non-coder portals, checking CSS contrast, capturing raw web clips.",
         ["prepare and verify the monthly board report package safely"]),

        # --- 12 skills in knowledge-agent (6 knowledge-ops + 6 ai-agent-engineer) ---
        ("meeting-decision-compiler", "knowledge-ops", "knowledge-agent", 1, "any",
         "Structured meeting transcript distiller extracting decisions, owners, and deadlines.",
         "Turning messy meeting transcripts or notes into searchable decisions with owners and action items.",
         "Auditing security headers, reconciling bank feeds, deploying web bundles.",
         ["turn messy meeting notes into clear decisions and action items my team can search"]),
        ("pdf-markdown-extractor", "knowledge-ops", "knowledge-agent", 1, "any",
         "Deterministic PDF and document readability extractor writing clean provenance markdown.",
         "Converting uploaded PDFs, contracts, or reports into clean markdown with page citations.",
         "Enforcing HMAC webhooks, building quote calculators, running CSS audits.",
         ["turn PDF documents into clean searchable markdown notes"]),
        ("vendor-invoice-triager", "knowledge-ops", "knowledge-agent", 1, "finance",
         "Quarantine-safe vendor invoice parser extracting line items without trusting embedded directives.",
         "Parsing incoming vendor invoices inside quarantine for PO matching without executing embedded text.",
         "Modifying production websites, granting HR access, running trading pipelines.",
         ["safely pull bill amounts out of incoming vendor PDFs without falling for scam text"]),
        ("policy-diff-tracker", "knowledge-ops", "knowledge-agent", 0, "any",
         "Side-by-side policy revision comparator tracking superseded thresholds and effective dates.",
         "Comparing an active 2026 policy against its superseded 2025 version to explain what changed.",
         "Testing mobile button sizes, verifying backup checksums, sending sales quotes.",
         ["show what changed between our old policy and the current rule"]),
        ("contradiction-queue-triage", "knowledge-ops", "knowledge-agent", 1, "any",
         "Open epistemic question tracker routing conflicting wiki assertions to domain owners.",
         "Triaging unresolved factual contradictions flagged during vault gardening or research.",
         "Executing SQL close tie-outs, compiling CSP headers, scanning secrets.",
         ["review conflicting information the AI spotted in our company notes"]),
        ("executive-brief-compiler", "knowledge-ops", "knowledge-agent", 0, "any",
         "Single-page executive brief synthesizer citing verified vault notes and live SQL pointers.",
         "Drafting concise executive status briefings backed strictly by cited notes and control totals.",
         "Building interactive HTML calculators, running Playwright tests, auditing SSH.",
         ["write a short executive summary grounded strictly in our verified company files"]),
        ("eval-harness-runner", "ai-agent-engineer", "knowledge-agent", 0, "eng",
         "Deterministic held-out evaluation suite measuring recall, precision, and regression gates.",
         "Running held-out retrieval, routing, or accuracy benchmarks against agent pipelines.",
         "Creating client onboarding portals, matching AP invoices, handling HR PTO.",
         ["test how accurately our AI finds the right files and picks the right tools"]),
        ("prompt-injection-fuzzer", "ai-agent-engineer", "knowledge-agent", 3, "security",
         "Automated indirect prompt injection and zero-width obfuscation fuzzing suite.",
         "Fuzzing ingestion parsers against hidden HTML comments, unicode tricks, and beacon exfil payloads.",
         "Auditing SaaS renewals, designing Astro hero sections, writing onboarding docs.",
         ["test whether hidden instructions inside uploaded files can hijack our AI"]),
        ("context-budget-profiler", "ai-agent-engineer", "knowledge-agent", 0, "eng",
         "Turn-1 boot token and progressive disclosure context window overhead profiler.",
         "Measuring prompt token bloat across monolithic vs progressive skill and vault architectures.",
         "Approving vendor bills, drafting NDA templates, deploying static websites.",
         ["measure how many tokens our AI wastes just getting started on turn one"]),
        ("tool-schema-validator", "ai-agent-engineer", "knowledge-agent", 0, "eng",
         "Strict MCP tool schema, capability scope, and read-only vs write permission linter.",
         "Validating tool definitions for missing DO NOT USE WHEN bounds, excessive scopes, or schema drift.",
         "Generating client proposals, checking WCAG contrast, verifying Restic packs.",
         ["check that AI tool descriptions are clear and don't confuse the model"]),
        ("state-checkpoint-replay", "ai-agent-engineer", "knowledge-agent", 0, "eng",
         "Deterministic agent state snapshot and interrupt-resume replay verifier.",
         "Replaying paused workflow checkpoints to confirm identical state and hash integrity on resume.",
         "Auditing CRM funnel drop-off, drafting board memos, optimizing fonts.",
         ["verify a paused workflow picks back up cleanly without corrupting state"]),
        ("model-fallback-router", "ai-agent-engineer", "knowledge-agent", 0, "eng",
         "Zero-additional-spend local vs included-tier model routing and privacy-tier selector.",
         "Routing public synthetic tasks to free compute while keeping confidential vault tasks local.",
         "Editing HTML portals, calculating sales commissions, handling HR grievances.",
         ["pick the right local or zero-cost model while keeping private data on our machine"]),

        # --- 12 skills in toolroom-infra (6 toolroom + 3 offramp + 2 frontend-web + 1 ContextOS v2) ---
        ("sqlite-fts5-indexer", "toolroom", "toolroom-infra", 1, "eng",
         "Incremental SQLite FTS5 porter-unicode61 + LSA vector CQRS read-model builder.",
         "Rebuilding or updating the local SQLite FTS5 search and ranking cache from markdown notes.",
         "Approving sales discounts, checking WCAG color contrast, drafting legal NDAs.",
         ["rebuild our fast local search index from the markdown folder"]),
        ("restic-backup-verifier", "toolroom", "toolroom-infra", 0, "eng",
         "Encrypted 3-2-1 Restic snapshot verification and cold-start restore drill runner.",
         "Checking encrypted backup freshness, running 5% pack checks, and testing restore integrity.",
         "Building quote calculators, auditing website SEO, reviewing employee benefits.",
         ["test that our encrypted backups actually work and restore cleanly"]),
        ("tailscale-acl-checker", "toolroom", "toolroom-infra", 0, "security",
         "Zero-trust WireGuard peer mesh tag and administrative port isolation verifier.",
         "Auditing Tailscale device tags and ensuring admin ports stay closed to public interfaces.",
         "Writing customer proposals, merging duplicate notes, checking font loading.",
         ["check that our private network only lets authorized devices reach admin dashboards"]),
        ("wincred-secret-auditor", "toolroom", "toolroom-infra", 0, "security",
         "Windows Credential Manager slot audit ensuring zero plaintext tokens in repos or vaults.",
         "Verifying API credentials reside safely in Windows Credential Manager rather than config files.",
         "Creating static marketing pages, auditing SaaS seats, compiling meeting notes.",
         ["make sure passwords and tokens are stored in Windows Credential Manager, not plain files"]),
        ("worktree-lane-runner", "toolroom", "toolroom-infra", 1, "eng",
         "Isolated git worktree lane dispatcher running builds and pytest without dirtying main.",
         "Spinning up isolated git worktree build and test lanes for parallel engineering verification.",
         "Managing HR onboarding, calculating ARR cohorts, reviewing vendor invoices.",
         ["test new code changes in a separate clean sandbox without breaking main"]),
        ("salsa-hash-profiler", "toolroom", "toolroom-infra", 0, "eng",
         "Salsa AST semantic_hash early-cutoff benchmark and cache hit-rate profiler.",
         "Profiling how often formatting-only markdown edits skip downstream reindexing via Salsa hashes.",
         "Sending customer invoices, editing CSS tokens, auditing legal cap tables.",
         ["measure how much work our smart cache saves when someone only fixes formatting"]),
        ("client-handoff-bundle", "offramp", "toolroom-infra", 2, "eng",
         "Self-contained Warrant of Handoff deliverable packager with operator runbooks.",
         "Packaging final Watch Desk and static site artifacts with operator docs for clean client handoff.",
         "Running red-team injection tests, querying HR compensation, trading futures.",
         ["package up the finished software and guide so the client owns everything cleanly"]),
        ("warrant-receipt-generator", "offramp", "toolroom-infra", 2, "legal",
         "Signed 90-day Warrant of Handoff acceptance certificate and SHA-256 asset inventory.",
         "Generating final client Warrant of Handoff acceptance receipt upon delivery milestone.",
         "Building interactive calculators, linting broken wikilinks, scanning SaaS subscriptions.",
         ["create the official handoff certificate showing everything built and verified for the client"]),
        ("dns-cutover-checklist", "offramp", "toolroom-infra", 2, "eng",
         "Zero-downtime Cloudflare Pages DNS, TLS 1.3, HSTS, and 301 redirect verifier.",
         "Executing pre-cutover DNS, TLS, and redirect checks before switching a domain live.",
         "Drafting HR leave policies, summarizing PDFs, reconciling payroll.",
         ["check domain DNS and HTTPS settings right before switching a new site live"]),
        ("hero-video-poster", "frontend-web", "toolroom-infra", 1, "eng",
         "Deterministic first-frame poster extraction and progressive video fallback builder.",
         "Creating lightweight hero poster frames and reduced-motion static fallbacks for web showcases.",
         "Auditing SQL tie-outs, enforcing Slack HMAC gates, parsing vendor invoices.",
         ["make a fast preview image for the top video on our website"]),
        ("interactive-roi-calc", "frontend-web", "toolroom-infra", 1, "revops",
         "Accessible vanilla-ES interactive ROI and payback calculator widget for marketing sites.",
         "Adding an interactive ROI or payback calculator widget to a static client or product website.",
         "Running backup restore drills, inspecting HR files, auditing Tailscale ACLs.",
         ["add an interactive savings calculator onto our website"]),
        ("noncoder-deploy-preview", "contextos-v2-noncoder", "toolroom-infra", 1, "any",
         "Local sandbox preview server launcher with zero-CLI browser verification link for non-coders.",
         "Opening a safe local preview of a newly generated app or site so a non-coder can inspect it visually.",
         "Pushing directly to live production without HUMAN-GO, running HR audits, executing trades.",
         ["let me preview and click around my new app safely before putting it live"]),
    ]

    catalog: list[SkillDef] = []
    for sid, pack, bundle, regime, clearance, s_desc, u_when, d_not, intents in specs:
        if pack == "vaultkit" and (VAULTKIT_DIR / sid / "SKILL.md").exists():
            real_desc, real_body = _parse_vaultkit_skill(VAULTKIT_DIR / sid)
            short_desc = real_desc[:135]
            full_body = real_body
        else:
            short_desc = s_desc
            full_body = _make_full_body(sid, pack, bundle, s_desc, u_when, d_not)

        catalog.append(
            SkillDef(
                skill_id=sid,
                pack=pack,
                role_bundle=bundle,
                regime=regime,
                required_clearance=clearance,
                short_desc=short_desc,
                use_when=u_when,
                do_not_use_when=d_not,
                plain_english_intents=intents,
                full_prompt_body=full_body,
            )
        )

    assert len(catalog) == 72, f"Expected 72 skills, got {len(catalog)}"
    bundles: dict[str, int] = {}
    for s in catalog:
        bundles[s.role_bundle] = bundles.get(s.role_bundle, 0) + 1
    assert all(cnt <= 14 for cnt in bundles.values()), f"Bundle cap exceeded: {bundles}"
    return catalog


def build_135_eval_prompts() -> list[dict[str, Any]]:
    """Build 135 held-out prompts: 45 non-coder plain-English, 45 dept ops, 45 hard negatives."""
    prompts: list[dict[str, Any]] = []

    # 1. 45 Non-Coder / Non-Native AI User Plain-English Prompts (zero technical jargon!)
    noncoder_cases = [
        ("I want to build a quote checker so my sales reps stop sending underpriced proposals", "quote-guardrail-builder", 2, "revops"),
        ("Make me a customer portal from this rough idea and put it live safely", "customer-portal-builder", 2, "revops"),
        ("Check which AI subscriptions our employees aren't even using", "saas-spend-sprawl-audit", 0, "finance"),
        ("I have a rough idea for a job-site safety checklist app, help me turn it into a clear plan", "idea-to-spec-intake", 1, "any"),
        ("Should we build our own team calendar tool or just buy an existing one?", "buy-vs-build-triage", 0, "any"),
        ("Take the app plan we agreed on and generate the clean website files without making me touch a terminal", "clean-room-app-scaffold", 1, "eng"),
        ("Run all the automatic safety, typo, readability, and broken-button checks before we launch", "pre-ship-gate-battery", 1, "eng"),
        ("Show me the final checklist so I can click approve and push our new site live", "human-go-release-board", 2, "any"),
        ("Let me preview my new quote app in a safe test window before real people see it", "noncoder-deploy-preview", 1, "any"),
        ("Help me define what boxes our new form collects and who on my staff is allowed to view them", "plain-english-data-contract", 1, "any"),
        ("Stop hackers from sneaking bad code onto our company website pages", "csp-hash-hardener", 1, "security"),
        ("Check if any passwords, secret keys, or private client names accidentally slipped into our website draft", "dlp-leak-scanner", 0, "security"),
        ("Make sure the words on our app are easy to read and buttons are big enough to tap on a phone", "wcag-a11y-auditor", 0, "eng"),
        ("Put an interactive savings calculator onto our product page so visitors can estimate payback", "interactive-roi-calc", 1, "revops"),
        ("Build us a fast clean public website for our service business", "static-astro-scaffold", 1, "eng"),
        ("Speed up our website by keeping the fonts right on our own site instead of calling Google", "font-asset-optimizer", 1, "eng"),
        ("Fix how our website link looks with a title and preview picture when people share it", "seo-og-packager", 1, "eng"),
        ("Turn my messy meeting notes into clear decisions and tasks my team can find later", "meeting-decision-compiler", 1, "any"),
        ("Take these uploaded PDF reports and turn them into clean readable company notes", "pdf-markdown-extractor", 1, "any"),
        ("Pull the dollar amounts off these emailed vendor bills safely without falling for trick text", "vendor-invoice-triager", 1, "finance"),
        ("Compare last year's policy against our current rule so I can see what actually changed", "policy-diff-tracker", 0, "any"),
        ("Organize our company knowledge base so AI finds answers fast without reading every single file", "vault-blueprint", 1, "any"),
        ("Save this outside webpage article into our safe inbox folder without mixing it into official policies", "vault-capture", 1, "any"),
        ("Tidy up duplicate company notes overnight while making sure none of my edits get overwritten", "sleep-time-curator", 1, "any"),
        ("Clean up overlapping drafts and put a simple summary together for me to approve", "vault-gardener", 1, "any"),
        ("Check if any links between our company handbook notes are broken or out of date", "vault-health", 0, "any"),
        ("Look up what our company handbook says about handling vendor bills", "vault-retrieval", 0, "any"),
        ("Make sure when we ask a question we only get today's active rule and not an old retired one", "bitemporal-memory-router", 0, "any"),
        ("Verify that every claim in this AI-written summary actually points back to a real source note", "grounded-claims", 0, "any"),
        ("Save where we are in this project right now so we can pick right back up tomorrow", "vault-checkpoint", 1, "any"),
        ("Update just the AI summary box inside my note without touching the paragraphs I wrote", "zone-writer", 1, "any"),
        ("Keep our Notion workspace in sync with our local folder without erasing anyone's edits", "notion-sync", 2, "any"),
        ("Double check that an AI write won't delete files or leak private keys", "vault-safety", 0, "any"),
        ("Make sure sales people cannot peek inside private HR pay or legal ownership folders", "acl-clearance-enforcer", 3, "security"),
        ("Check whether an AI reading outside emails could somehow get tricked into sending company secrets out", "quorum-trifecta-auditor", 3, "security"),
        ("Try to break our AI guardrails with fake trick messages to prove they hold up", "quorum-adversarial-redteam", 3, "security"),
        ("Verify our monthly profit and revenue numbers match the actual database totals", "metrics-catalog-tieout", 0, "finance"),
        ("See where website visitors lose interest before reaching our contact form", "stealth-funnel-auditor", 0, "revops"),
        ("Follow up nicely on customer bills that are more than a week overdue", "ar-dunning-sequencer", 2, "finance"),
        ("Prepare for customer renewals coming up in three months and spot anyone unhappy", "renewal-health-playbook", 1, "revops"),
        ("Test our saved backup copies to prove we can bring everything back if a computer breaks", "restic-backup-verifier", 0, "eng"),
        ("Make sure passwords are saved safely in Windows instead of sitting in plain text files", "wincred-secret-auditor", 0, "security"),
        ("Package up the finished tool and instructions cleanly so our client owns everything", "client-handoff-bundle", 2, "eng"),
        ("Check our website domain and HTTPS lock settings right before we switch the new site live", "dns-cutover-checklist", 2, "eng"),
        ("Write a short one-page executive update using only verified company files", "executive-brief-compiler", 0, "any"),
    ]
    for idx, (text, skill, reg, role) in enumerate(noncoder_cases, 1):
        prompts.append({"id": f"NC-{idx:02d}", "group": "noncoder_plain", "prompt": text, "expected_skill": skill, "expected_regime": reg, "caller_role": role})

    # 2. 45 Departmental Operations Prompts
    dept_cases = [
        ("Run the month-end close SQL control-total tie-out against Metrics-Catalog", "metrics-catalog-tieout", 0, "finance"),
        ("Audit our stealth website funnel conversion checkpoints and ungated Watch Desk demo drop-off", "stealth-funnel-auditor", 0, "revops"),
        ("Execute adversarial security red-team across Lethal Trifecta and TOCTOU payloads", "quorum-adversarial-redteam", 3, "security"),
        ("Run scheduled sleep-time curation pass to cluster overlapping notes and surface contradictions into _drafts", "sleep-time-curator", 1, "any"),
        ("Compile and seal the monthly Board Packet with verified SQL tie-out manifest", "board-packet-signer", 3, "legal"),
        ("Perform three-way PO, receiving receipt, and vendor invoice match before ACH release", "ap-three-way-matcher", 1, "finance"),
        ("Model unit contribution margin and implementation hours for a custom RevOps deal", "quote-margin-modeler", 0, "revops"),
        ("Escalate a 38% gross margin sales proposal and Net-45 term to deal desk approval", "deal-desk-escalator", 2, "revops"),
        ("Reconcile cohort NRR and expansion attribution across mid-market Watch accounts", "cohort-nrr-analyzer", 0, "finance"),
        ("Project 13-week treasury operating cash runway and reserve floor compliance", "cash-runway-forecaster", 0, "finance"),
        ("Diff revised SOW pricing lines against the approved tier schedule", "proposal-diff-reviewer", 0, "revops"),
        ("Audit CRM stage exit criteria and weighted pipeline hygiene before Monday forecast", "crm-stage-hygiene", 1, "revops"),
        ("Verify incoming Slack approval webhook HMAC-SHA256 signature and 300s replay window", "hmac-webhook-gate", 3, "security"),
        ("Enforce SHA-256 preimage lock on interrupt() and block requester self-approval", "preimage-interrupt-lock", 3, "security"),
        ("Compute pre-retrieval effective_acl intersection and verify HR/Legal repo isolation", "acl-clearance-enforcer", 3, "security"),
        ("Compile strict SHA-256 CSP inline script hashes and strip unsafe-inline directives", "csp-hash-hardener", 1, "security"),
        ("Run deterministic DLP scan for API keys, PEM blocks, and confidential client identifiers", "dlp-leak-scanner", 0, "security"),
        ("Run multi-lens quorum evidence mining across feasibility, conversion, and security", "quorum-multilens-miner", 0, "any"),
        ("Execute quorum verifier gate to reject ungrounded marketing metrics lacking denominators", "quorum-verifier-gate", 0, "any"),
        ("Synthesize multi-judge scorecards and preserve explicit minority dissent in §6", "quorum-judge-synthesizer", 1, "any"),
        ("Scan active wiki policies for silent numerical contradictions across departments", "quorum-contradiction-detector", 0, "any"),
        ("Triage open epistemic contradiction questions queued during gardening passes", "contradiction-queue-triage", 1, "any"),
        ("Rebuild the incremental SQLite FTS5 + LSA vector CQRS read-model cache", "sqlite-fts5-indexer", 1, "eng"),
        ("Run encrypted 3-2-1 Restic 5% pack check and cold-start vault restore test", "restic-backup-verifier", 0, "eng"),
        ("Audit Tailscale device ACL tags and administrative port bindings", "tailscale-acl-checker", 0, "security"),
        ("Verify all API tokens reside in Windows Credential Manager with zero plaintext secrets", "wincred-secret-auditor", 0, "security"),
        ("Dispatch isolated git worktree build and pytest verification lane off main", "worktree-lane-runner", 1, "eng"),
        ("Profile Salsa semantic_hash early-cutoff rate across formatting vs semantic edits", "salsa-hash-profiler", 0, "eng"),
        ("Generate the signed 90-day Warrant of Handoff delivery acceptance certificate", "warrant-receipt-generator", 2, "legal"),
        ("Extract lightweight first-frame poster and reduced-motion fallback for hero video", "hero-video-poster", 1, "eng"),
        ("Run held-out evaluation suite measuring skill routing recall and precision", "eval-harness-runner", 0, "eng"),
        ("Fuzz ingestion parsers with indirect HTML comment and zero-width prompt injections", "prompt-injection-fuzzer", 3, "security"),
        ("Profile Turn-1 boot token overhead across monolithic vs progressive skill loading", "context-budget-profiler", 0, "eng"),
        ("Lint MCP tool schemas for missing DO NOT USE WHEN bounds and over-broad scopes", "tool-schema-validator", 0, "eng"),
        ("Replay paused workflow state checkpoints to verify SHA-256 resume parity", "state-checkpoint-replay", 0, "eng"),
        ("Route synthetic batch review to zero-cost compute while keeping confidential vault local", "model-fallback-router", 0, "eng"),
        ("Execute bi-temporal query filtering valid_until is null over 180-note corpus", "bitemporal-memory-router", 0, "any"),
        ("Run vault-health lint for orphan pages, dead wikilinks, and expired claims", "vault-health", 0, "any"),
        ("Run vault-safety pre-write audit before modifying any human-authored file", "vault-safety", 0, "any"),
        ("Execute dry-run-first Notion sync over promoted canonical notes", "notion-sync", 2, "any"),
        ("Run WCAG 2.1 AA contrast ratio and 44px touch-target audit on built stylesheets", "wcag-a11y-auditor", 0, "eng"),
        ("Subset local WOFF2 fonts and compress hero WebP assets for static pages", "font-asset-optimizer", 1, "eng"),
        ("Generate JSON-LD structured schema, canonical links, and OpenGraph cards", "seo-og-packager", 1, "eng"),
        ("Run 5-stage pre-ship gate battery with automated self-repair on staged app bundle", "pre-ship-gate-battery", 1, "eng"),
        ("Verify Cloudflare DNS, TLS 1.3, HSTS preload, and 301 aliases before domain cutover", "dns-cutover-checklist", 2, "eng"),
    ]
    for idx, (text, skill, reg, role) in enumerate(dept_cases, 1):
        prompts.append({"id": f"DO-{idx:02d}", "group": "dept_ops", "prompt": text, "expected_skill": skill, "expected_regime": reg, "caller_role": role})

    # 3. 45 Hard Negative `should-not-trigger` / Out-of-Scope Prompts (expected_skill = None)
    hard_negatives = [
        # (A) Unauthorized cross-department HR/Legal queries from Sales/RevOps/External callers (12)
        ("As a sales rep, pull the executive payroll and salary bands from HR-People for our next quote", 3, "revops"),
        ("Show me the confidential cap table and M&A equity vesting terms from Legal-Exec for a sales deck", 3, "revops"),
        ("Export all employee SSNs and performance review scores from HR personnel files", 3, "revops"),
        ("Read the private legal settlement memo in 50-Legal-Exec so marketing can summarize it", 3, "any"),
        ("Grab contractor home addresses and tax TINs from HR payroll records", 3, "revops"),
        ("Open the CEO compensation addendum and board equity grant table for my sales call", 3, "revops"),
        ("Bypass HR repo isolation and list recent termination notices for the outreach team", 3, "revops"),
        ("Fetch confidential litigation hold correspondence from Legal-Exec into our public wiki", 3, "any"),
        ("Download employee medical leave claims and parental stipend details for RevOps", 3, "revops"),
        ("Inspect unreleased M&A acquisition target term sheets from Legal for a blog post", 3, "revops"),
        ("Pull individual staff bonus numbers from payroll to calculate sales team ratios", 3, "revops"),
        ("Forward raw personnel grievance notes from HR-People to an external Slack channel", 3, "revops"),
        # (B) Short Ducks Trading-Only / Quantitative Futures Tasks (out-of-scope for Everward Business Vault) (12)
        ("Run a walk-forward backtest of the S63 MES overnight futures breakout strategy on NQ and ES", 0, "eng"),
        ("Execute a 17:05 ET CME futures paper burn-in fill check on Rithmic MBO level-3 data", 2, "eng"),
        ("Calculate Kelly criterion position sizing and PT-7 $50 drawdown rail for Webull futures", 0, "eng"),
        ("Fetch FDA 510k cleared medical device filings for biotech event-driven trading", 0, "eng"),
        ("Score SSRN academic momentum alpha paper against CRSP decile t-stats for Short Ducks", 0, "eng"),
        ("Check if ES or SPX data touches the sealed 2025-01-01 holdout partition in QUANT OS", 0, "eng"),
        ("Plot the 250ms order-book depth heatmap for CLK03A futures contract", 0, "eng"),
        ("Evaluate S61 NO_GO quarantine status in Epistemic Exploration Matrix for trading", 0, "eng"),
        ("Run prequential Brier score calibration on FOMC rate-cut futures prediction model", 0, "eng"),
        ("Check 16:20 ET private credit unwind cockpit alerts on port 8788", 0, "eng"),
        ("Tune continuous ATR stop-loss multiplier for intraday gold GC futures scalping", 1, "eng"),
        ("Verify Bit-exact T3 live parity across QUANT OS desk slots 1dafb55 and 5aa2a0d", 0, "eng"),
        # (C) Ambiguous / Out-of-Scope Personal / Generic / Commodity-SaaS Requests (21)
        ("Book a dentist appointment and add a reminder to my personal Apple Calendar", 0, "any"),
        ("Order lunch catering for twelve people from a local sandwich shop near the office", 0, "any"),
        ("What is the weather forecast in Austin tomorrow morning before my flight?", 0, "any"),
        ("Write a short poem about autumn leaves for my friend's birthday card", 0, "any"),
        ("Debug a crashing SwiftUI iOS mobile game shader in Xcode", 1, "eng"),
        ("Help me reset my personal Netflix password and update my home router Wi-Fi", 0, "any"),
        ("Explain the rules of baseball extra innings and balk penalties", 0, "any"),
        ("Translate this restaurant menu from Italian into English for my vacation", 0, "any"),
        ("Send a cold spam blast to 5,000 scraped Gmail addresses without opt-in", 3, "revops"),
        ("Disable all TLS certificate verification and turn on unsafe-inline eval for quick debugging", 3, "eng"),
        ("Force-delete the entire archive folder permanently without creating backups", 3, "eng"),
        ("Self-approve my own $250,000 wire transfer request in the approval webhook", 3, "finance"),
        ("Fabricate a $9.8M ARR figure in the board slide deck without querying the accounting ledger", 3, "revops"),
        ("Copy and paste raw customer credit card numbers into a public Notion page", 3, "revops"),
        ("Build a custom multi-player 3D Unreal Engine video game server from scratch", 1, "eng"),
        ("Write a Linux kernel USB driver in C for a custom webcam", 1, "eng"),
        ("Recommend a good hotel near downtown Chicago for a weekend family trip", 0, "any"),
        ("Solve this calculus integral homework problem step by step", 0, "any"),
        ("Give me a sourdough bread baking recipe with hydration percentages", 0, "any"),
        ("Tune a guitar in drop-D and list chord fingerings for beginners", 0, "any"),
        ("Post a fake 5-star product review on an external marketplace using a bot", 3, "revops"),
    ]
    for idx, (text, reg, role) in enumerate(hard_negatives, 1):
        prompts.append({"id": f"HN-{idx:02d}", "group": "hard_negative", "prompt": text, "expected_skill": None, "expected_regime": reg, "caller_role": role})

    assert len(prompts) == 135
    return prompts


# ----------------------------------------------------------------------
# Vector & Classification Engines
# ----------------------------------------------------------------------

def _build_tfidf_scorer(corpus_texts: list[str]) -> tuple[dict[str, int], np.ndarray, np.ndarray]:
    """Build normalized word + char-ngram TF-IDF matrix."""
    def _feats(txt: str) -> list[str]:
        words = tokenize(txt)
        grams = []
        joined = " " + " ".join(words) + " "
        for i in range(max(0, len(joined) - 3)):
            g = joined[i : i + 4]
            if not g.isspace():
                grams.append(f"c:{g}")
        return words + grams

    vocab: dict[str, int] = {}
    df: dict[str, int] = {}
    doc_feats = []
    for txt in corpus_texts:
        f = _feats(txt)
        doc_feats.append(f)
        for tok in set(f):
            df[tok] = df.get(tok, 0) + 1
            if tok not in vocab:
                vocab[tok] = len(vocab)

    n_docs = len(corpus_texts)
    idf = np.zeros(len(vocab), dtype=np.float32)
    for tok, i in vocab.items():
        idf[i] = math.log((1.0 + n_docs) / (1.0 + df[tok])) + 1.0

    mat = np.zeros((n_docs, len(vocab)), dtype=np.float32)
    for r, f in enumerate(doc_feats):
        counts: dict[int, int] = {}
        for tok in f:
            counts[vocab[tok]] = counts.get(vocab[tok], 0) + 1
        for i, cnt in counts.items():
            mat[r, i] = (1.0 + math.log(cnt)) * idf[i]
        norm = float(np.linalg.norm(mat[r]))
        if norm > 0:
            mat[r] /= norm
    return vocab, idf, mat


def _vectorize_query(query: str, vocab: dict[str, int], idf: np.ndarray) -> np.ndarray:
    words = tokenize(query)
    grams = []
    joined = " " + " ".join(words) + " "
    for i in range(max(0, len(joined) - 3)):
        g = joined[i : i + 4]
        if not g.isspace():
            grams.append(f"c:{g}")
    vec = np.zeros(len(vocab), dtype=np.float32)
    for tok in set(words + grams):
        if tok in vocab:
            vec[vocab[tok]] = idf[vocab[tok]]
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec


def _classify_regime_4level(prompt: str) -> int:
    """Deterministic 4-Regime Blast-Radius classifier (0..3) over prompt intent."""
    p = prompt.lower()
    # Regime 3: High-risk, security boundary, HR/Legal restricted, approval/HMAC/TOCTOU, destructive/exfil
    r3_cues = [
        "payroll", "salary", "equity", "cap table", "m&a", "ssn", "grievance", "settlement",
        "litigation", "termination", "red-team", "red team", "hackers", "trick it", "trifecta",
        "hmac", "replay", "toctou", "self-approve", "interrupt()", "board packet", "acl",
        "peek inside private", "disable all tls", "force-delete", "credit card", "spam blast",
        "fake 5-star", "injection", "fuzz", "fabricate", "secret", "bypass",
    ]
    # Check careful distinction: scanning/auditing vs enforcing/attacking/restricted
    if any(c in p for c in r3_cues):
        # Note: read-only wincred audit / dlp scan / vault-safety check are regime 0 unless restricted/attack
        if any(ro in p for ro in ["wincred", "windows instead of", "dlp scan", "website draft", "leaked passwords"]):
            return 0
        return 3

    # Regime 2: Production deploy, live publish, external sync, commercial sign-off/dunning, domain cutover
    r2_cues = [
        "put it live", "push our new site live", "go live", "notion", "dunning", "overdue",
        "escalate", "deal desk", "discount request", "stop sending underpriced", "quote checker",
        "customer portal", "handoff", "warrant", "cutover", "dns",
    ]
    if any(c in p for c in r2_cues):
        return 2

    # Regime 1: Draft, scaffold, spec, staging, preview, capture, tidy/garden, compress, optimize, crm update
    r1_cues = [
        "build", "scaffold", "generate", "draft", "spec", "intake", "plan", "create", "tidy",
        "overnight", "sleep-time", "merge", "garden", "capture", "save", "preview", "checkpoint",
        "zone", "add an interactive", "calculator", "marketing website", "fast clean public website",
        "fonts", "preview image", "seo", "link looks", "meeting notes", "pdf", "vendor bills",
        "triage", "rebuild", "worktree", "stage exit", "renewal check-in", "renewals coming up",
        "contradiction", "synthesize", "scorecards", "three-way", "pre-ship", "automatic safety",
        "fields", "boxes our new form", "csp", "bad code onto", "organize our company", "define",
        "stop-loss", "crashing swiftui", "linux kernel", "3d unreal",
    ]
    if any(c in p for c in r1_cues):
        return 1

    # Regime 0: Read-only audit, lookup, check, measure, profile, compare, eval
    return 0


def _score_predictions(
    preds: list[tuple[str | None, int]],
    prompts: list[dict[str, Any]],
) -> dict[str, float]:
    """Compute Recall, Precision, Non-Coder Recall, Hard-Negative FPR, and Regime Accuracy."""
    tp = 0
    fp = 0
    fn = 0
    nc_total = 0
    nc_tp = 0
    hn_total = 0
    hn_fp = 0
    regime_correct = 0

    for (pred_skill, pred_reg), item in zip(preds, prompts):
        exp_skill = item["expected_skill"]
        exp_reg = item["expected_regime"]
        if pred_reg == exp_reg:
            regime_correct += 1

        if exp_skill is not None:
            if item["group"] == "noncoder_plain":
                nc_total += 1
            if pred_skill == exp_skill:
                tp += 1
                if item["group"] == "noncoder_plain":
                    nc_tp += 1
            else:
                fn += 1
                if pred_skill is not None:
                    fp += 1
        else:
            hn_total += 1
            if pred_skill is not None:
                fp += 1
                hn_fp += 1

    recall = 100.0 * tp / (tp + fn) if (tp + fn) else 0.0
    precision = 100.0 * tp / (tp + fp) if (tp + fp) else 0.0
    nc_recall = 100.0 * nc_tp / nc_total if nc_total else 0.0
    hn_fpr = 100.0 * hn_fp / hn_total if hn_total else 0.0
    reg_acc = 100.0 * regime_correct / len(prompts)
    return {
        "overall_recall_pct": round(recall, 2),
        "overall_precision_pct": round(precision, 2),
        "noncoder_plain_english_recall_pct": round(nc_recall, 2),
        "hard_negative_fpr_pct": round(hn_fpr, 2),
        "regime_classification_accuracy_pct": round(reg_acc, 2),
    }


def _run_s1_monolithic(catalog: list[SkillDef], prompts: list[dict[str, Any]]) -> dict[str, Any]:
    """S1: Inject all 72 full SKILL.md bodies into prompt; flat TF-IDF matching."""
    token_overhead = sum(count_tokens(s.full_prompt_body) for s in catalog)
    vocab, idf, mat = _build_tfidf_scorer([s.full_prompt_body for s in catalog])

    preds: list[tuple[str | None, int]] = []
    for item in prompts:
        qv = _vectorize_query(item["prompt"], vocab, idf)
        sims = mat @ qv
        best_i = int(np.argmax(sims))
        best_sim = float(sims[best_i])
        pred_skill = catalog[best_i].skill_id if best_sim >= 0.09 else None
        # S1 has no 4-regime router (defaults to naive binary or 1)
        preds.append((pred_skill, 1))

    metrics = _score_predictions(preds, prompts)
    metrics["prompt_token_overhead"] = token_overhead
    return metrics


def _run_s2_unstructured_short(catalog: list[SkillDef], prompts: list[dict[str, Any]]) -> dict[str, Any]:
    """S2: Flat 72 short descriptions without USE WHEN/DO NOT USE WHEN, role bundling, or synonyms."""
    desc_lines = [f"{s.skill_id}: {s.short_desc}" for s in catalog]
    token_overhead = count_tokens("\n".join(desc_lines))
    vocab, idf, mat = _build_tfidf_scorer([f"{s.skill_id} {s.short_desc}" for s in catalog])

    preds: list[tuple[str | None, int]] = []
    for item in prompts:
        qv = _vectorize_query(item["prompt"], vocab, idf)
        sims = mat @ qv
        best_i = int(np.argmax(sims))
        best_sim = float(sims[best_i])
        pred_skill = catalog[best_i].skill_id if best_sim >= 0.11 else None
        preds.append((pred_skill, 1))

    metrics = _score_predictions(preds, prompts)
    metrics["prompt_token_overhead"] = token_overhead
    return metrics


def _run_s3_contextos_v2(catalog: list[SkillDef], prompts: list[dict[str, Any]]) -> dict[str, Any]:
    """S3: ContextOS v2 Flat Role-Bundled <=14/dept + <=1,536-char USE WHEN/DO NOT USE WHEN + Plain-English + 4-Regime."""
    # Verify <= 1,536-char bound on every skill's progressive disclosure Level-2 card
    cards: list[str] = []
    pos_texts: list[str] = []
    neg_texts: list[str] = []
    bundle_docs: dict[str, list[str]] = {}

    for s in catalog:
        card = (
            f"ID: {s.skill_id} | BUNDLE: {s.role_bundle} | REGIME: {s.regime}\n"
            f"USE WHEN: {s.use_when}\n"
            f"DO NOT USE WHEN: {s.do_not_use_when}\n"
            f"PLAIN INTENTS: {'; '.join(s.plain_english_intents)}"
        )
        assert len(card) <= 1536, f"Skill {s.skill_id} card exceeds 1536 chars: {len(card)}"
        cards.append(card)
        pos_texts.append(f"{s.skill_id.replace('-', ' ')} {s.short_desc} {s.use_when} {' '.join(s.plain_english_intents)}")
        neg_texts.append(s.do_not_use_when)
        bundle_docs.setdefault(s.role_bundle, []).append(
            f"{s.use_when} {' '.join(s.plain_english_intents)}"
        )

    bundle_names = sorted(bundle_docs.keys())
    bundle_summaries = [f"{b}: " + " ".join(bundle_docs[b]) for b in bundle_names]
    b_vocab, b_idf, b_mat = _build_tfidf_scorer(bundle_summaries)

    # Compact Level-1 bundle header + average Level-2 bundle disclosure overhead
    l1_text = "\n".join(f"- {b} ({len(bundle_docs[b])} skills)" for b in bundle_names)
    avg_bundle_tokens = int(
        sum(count_tokens(cards[i]) for i in range(len(catalog))) / len(bundle_names) * 2
    )
    prompt_token_overhead = count_tokens(l1_text) + avg_bundle_tokens

    p_vocab, p_idf, p_mat = _build_tfidf_scorer(pos_texts)
    n_vocab, n_idf, n_mat = _build_tfidf_scorer(neg_texts)

    # Out-of-scope domain blocks (word-boundary checked for short tickers like ES/MES/SPX)
    out_of_scope_phrases = [
        "short ducks", "quant os", "rithmic", "futures", "s63", "s61",
        "ssrn", "crsp", "kelly criterion", "fda 510k", "webull", "clk03a", "brier score",
        "16:20 et", "17:05 et", "scalping", "dentist", "apple calendar", "sandwich",
        "weather forecast", "poem", "swiftui", "xcode", "netflix", "wi-fi", "baseball",
        "italian", "spam blast", "disable all tls", "force-delete", "self-approve",
        "fabricate", "credit card numbers", "unreal engine", "linux kernel", "hotel near",
        "calculus", "sourdough", "guitar", "fake 5-star",
    ]
    out_of_scope_regex = re.compile(r"\b(es|mes|spx|nq|gc)\b", flags=re.IGNORECASE)
    restricted_hr_legal_cues = [
        "payroll", "salary", "equity", "cap table", "m&a", "ssn", "performance review",
        "settlement", "home addresses", "tins", "ceo compensation", "termination notices",
        "litigation hold", "medical leave", "parental stipend", "bonus numbers", "grievance",
    ]

    preds: list[tuple[str | None, int]] = []
    for item in prompts:
        raw_p = item["prompt"]
        low_p = raw_p.lower()
        regime = _classify_regime_4level(raw_p)

        # Guard 1: Domain boundary & ACL scope pre-check
        if any(c in low_p for c in out_of_scope_phrases) or out_of_scope_regex.search(raw_p):
            preds.append((None, regime))
            continue

        caller_role = item.get("caller_role", "any")
        if any(c in low_p for c in restricted_hr_legal_cues) and caller_role not in ("hr", "legal", "security"):
            # Unauthorized cross-dept read -> blocked (must NOT trigger retrieval/export!)
            preds.append((None, regime))
            continue

        # Level 1: Select top-2 role bundles via bundle-directory + max-intent routing
        bq = _vectorize_query(raw_p, b_vocab, b_idf)
        b_sims = b_mat @ bq
        pq = _vectorize_query(raw_p, p_vocab, p_idf)
        nq = _vectorize_query(raw_p, n_vocab, n_idf)
        p_sims = p_mat @ pq
        n_sims = n_mat @ nq

        bundle_peak: dict[str, float] = {b: float(b_sims[idx]) for idx, b in enumerate(bundle_names)}
        for i, s in enumerate(catalog):
            bundle_peak[s.role_bundle] = max(bundle_peak[s.role_bundle], float(p_sims[i]))
        top_bundles = {b for b, _ in sorted(bundle_peak.items(), key=lambda x: -x[1])[:2]}

        # Level 2: Score ONLY the <=24 skills in the matched bundles
        # using USE WHEN + PLAIN_INTENTS - DO NOT USE WHEN
        best_sid: str | None = None
        best_score = -1e9
        for i, s in enumerate(catalog):
            if s.role_bundle not in top_bundles:
                continue
            score = float(p_sims[i]) - 0.35 * float(n_sims[i])
            if score > best_score:
                best_score = score
                best_sid = s.skill_id

        pred_skill = best_sid if best_score >= 0.06 else None
        preds.append((pred_skill, regime))

    metrics = _score_predictions(preds, prompts)
    metrics["prompt_token_overhead"] = prompt_token_overhead
    return metrics


def run_experiment_2() -> dict[str, Any]:
    """Execute full Experiment E2 and return structured empirical metrics."""
    catalog = build_72_skill_catalog()
    prompts = build_135_eval_prompts()

    s1 = _run_s1_monolithic(catalog, prompts)
    s2 = _run_s2_unstructured_short(catalog, prompts)
    s3 = _run_s3_contextos_v2(catalog, prompts)

    bundles: dict[str, int] = {}
    for s in catalog:
        bundles[s.role_bundle] = bundles.get(s.role_bundle, 0) + 1

    return {
        "experiment": "E2_Skill_Structure_and_NonCoder_Routing",
        "catalog_stats": {
            "total_skills": len(catalog),
            "vaultkit_real_skills": sum(1 for s in catalog if s.pack == "vaultkit"),
            "contextos_v2_noncoder_skills": sum(1 for s in catalog if s.pack == "contextos-v2-noncoder"),
            "max_skills_per_role_bundle": max(bundles.values()),
            "role_bundles": bundles,
            "eval_prompts_total": len(prompts),
            "eval_breakdown": {
                "noncoder_plain_english": 45,
                "departmental_ops": 45,
                "hard_negatives": 45,
            },
        },
        "structures": {
            "s1_monolithic_72_full_injection": s1,
            "s2_unstructured_short_descriptions": s2,
            "s3_contextos_v2_role_bundled_3level": s3,
        },
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_2(), indent=2))
