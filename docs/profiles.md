# Profiles

Profiles separate public defaults from local or user-specific behavior.

## Profile Index

| Profile | Default | Purpose |
|---|---:|---|
| `public-default` | yes | Portable behavior safe for public sharing |
| `ivan` | no | Sanitized example for a personal overlay |
| `agency` | no | Agency/client workflow hints without private data |
| `ru-market` | no | Regional policy hints for Russian-market work |

Profiles are metadata. They do not override system safety rules and do not install tools.

## Public Core Boundary

Public files may contain:

- generic workflow rules;
- sanitized examples;
- disabled metadata;
- validation commands;
- public documentation.

Public files must not contain:

- private user secrets;
- client-specific data;
- local connector state;
- hardcoded private paths beyond documented examples;
- production credentials.

## Existing project refresh

Use the [reviewed project upgrade](../RELEASE.md#upgrade) for an existing
managed project. From the target package checkout, with `PREVIOUS` set to the
exact prior public distribution, preview the project upgrade:

```bash
python3 scripts/update_installed_library.py --package . --previous-package PREVIOUS --home "<project-path>" --project-installation
```

On Windows, use `python` in place of `python3`. Review conflicts and back up the project before applying the reviewed upgrade.
The legacy sync wrapper creates timestamped backups but copies differing files
over existing versions; it is not a three-way upgrade. Its `-TemplateRoot`
defaults to `$HOME/.codex/templates/codex-md-os`, even with a custom
`CODEX_HOME`. Open a fresh Codex session after verification; prior context may
remain in an existing chat.
