# Security

Srednoff OS security is a guardrail layer, not a replacement for platform permissions, sandboxing, secret management, or human approval.

## Hook Posture

Optional hooks are not active until the user configures them and completes Codex's own review and trust process. Platform policy, sandboxing and tool approvals remain authoritative.

| Hook | Purpose | Intended behavior when enabled and trusted |
|---|---|---|
| `SessionStart` | Startup status and loaded notification | Report status |
| `UserPromptSubmit` | Prompt preflight | Block high-confidence secrets |
| `PreToolUse` | Tool/action preflight | Block destructive or secret-leaking actions; ask on externally visible or bypass-prone actions |

The public template lives in [hooks.example.json](../hooks.example.json). Review each handler, replace placeholders with approved absolute installed script paths and use the approved shell for your platform. Merge only the intended groups into your existing `hooks.json` under `$CODEX_HOME` (or `$HOME/.codex` when unset). Do not overwrite or commit local hook configuration. The Stop handler is separately opt-in. See [optional setup](../INSTALL.md#4-optional-hooks).

Synthetic fixtures check package-internal responses and diagnostics. They do not prove compatibility with an installed Codex host's event schema or runtime hook trust. Treat an unavailable or unverified hook as such, not as evidence of enforcement.

## Decisions

| Decision | Meaning |
|---|---|
| `allow` | Low-risk or read-only action can continue |
| `ask` | Human confirmation is required before continuing |
| `block` | Action is denied because the risk is too high |

High-confidence secrets and destructive filesystem actions are blocked earlier. Publish, deploy, bypass, production, payment, DNS, and account-changing actions require explicit confirmation.

## Redacted Audit Trail

The hook ledger records metadata and hashes, not raw prompts or raw tool payloads. This avoids turning safety logs into a second leak surface.

## Provenance Gates

External source intake uses conservative rules:

- no copied prompt leaks;
- no license-unclear code import;
- no unreviewed MCP/CLI execution;
- no external package or tool install without confirmation;
- no source is trusted only because it appears in a catalog.

## Private Boundary

The public repo must not contain:

- `.env` files;
- tokens, cookies, private keys, connector state;
- private client data;
- machine-specific credentials;
- private local hook state.

Public profile examples are allowed only when sanitized. Personal overlays should live locally.

## Residual Risk

Srednoff OS reduces common mistakes, but it cannot prove that every model action is safe. Treat it as a tested workflow layer with explicit blind spots, not as a formal security boundary.

