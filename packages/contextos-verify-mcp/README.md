# `contextos-verify-mcp` — ContextOS Security & Governance Verifier (MCP Server + Antigravity Plugin)

Zero-dependency, zero-egress **Model Context Protocol (`MCP`) `stdio` server, CLI, and Antigravity Plugin** (`Apache-2.0`) published by **Everward AI Research** ([everward.ai/security](https://everward.ai/security/)).

Gives coding and security agents (**Google Antigravity**, **Claude Code**, **Claude Desktop**, and **Cursor**) four deterministic verification tools backed by the ContextOS empirical benchmark suite (`E1–E4`):

1. **`contextos_audit_lethal_trifecta`** — Audits agent tool manifests across the **4-Regime AI Lethal Trifecta** (`Private Data + Untrusted External Input + Autonomous External Egress`), cryptographic two-key `HUMAN-GO` payload `SHA-256` finality, **2026 High-Risk AI statutory guardrails** (`IL HB 3773`, `CO AI Act`, `NYC LL 144`, `EU AI Act`), and **NACHA Corporate `CCD`** commercial-account payment rules.
2. **`contextos_audit_strict_sha256_csp`** — Verifies `Content-Security-Policy` headers and HTML bundles enforce exact `'sha256-<base64>'` script/style hashes with zero `'unsafe-inline'`, zero `'unsafe-eval'`, zero inline `style=""` attributes, and zero inline `on*=""` event handlers.
3. **`contextos_verify_spdx_licenses`** — Audits CycloneDX `1.5` SBOMs against enterprise permissive SPDX allowlists (`Apache-2.0`, `MIT`, `BSD-2/3-Clause`, `ISC`, `PSF-2.0`, `0BSD`), blocking `AGPL`, `GPL`, `LGPL`, `SSPL`, and `BUSL` copyleft contamination and enforcing `0` critical CVEs.
4. **`contextos_audit_cleanroom_dlp`** — Scans artifacts and prompts against the **7-Point Clean-Room DLP** standard plus indirect prompt-injection instructions.

---

## Quick Start

### 1. Install via `pip` / `pipx`
```bash
pip install ./packages/contextos-verify-mcp
```

### 2. Google Antigravity Plugin
Copy `packages/contextos-verify-mcp` into your Antigravity plugins directory as `contextos-verify` (containing `plugin.json`, `mcp_config.json`, `assets/logo.svg`, and `skills/contextos-security-verifier/SKILL.md`).

### 3. Claude Code (`claude mcp add`)
```bash
claude mcp add contextos-verify -- python -m contextos_verify_mcp.server
```

### 4. Cursor / Claude Desktop (`mcpServers`)
```json
{
  "mcpServers": {
    "contextos-verify": {
      "command": "python",
      "args": ["-m", "contextos_verify_mcp.server"]
    }
  }
}
```

### 5. Standalone CLI (CI / Pre-Commit Gate)
```bash
contextos-verify-mcp --tool contextos_audit_lethal_trifecta --json "{\"has_private_data_access\":true,\"ingests_untrusted_external_input\":true,\"has_autonomous_external_egress_or_write\":true,\"has_two_key_human_go\":true,\"payload_sha256_pinned\":true}"
```

---

## Single-Tenant Enterprise VPC Deployment

For multi-user production deployments inside your own AWS (`Bedrock Zero-Data-Retention PrivateLink`) or Azure (`Entra OBO Private Link`) VPC with rootless containers and W3C PROV-O HMAC evidence bundles, see [ContextOS Deployments](https://everward.ai/deployments/).
