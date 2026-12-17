---
name: mcp-integration-builder
description: "Use this skill for MCP servers, tools, connector workflows, schemas, auth, safe tool contracts."
---

# MCP Integration Builder

## Decisions

- Inventory server tools/resources, transport, auth, schemas, and host protocol support.
- Keep tool scope explicit, validate inputs/results, and treat external content as untrusted data.

## Acceptance

Test handshake/discovery, one authorized tool, error handling, cancellation, and token redaction.

For a new read tool ([MCP Builder](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/mcp-builder/SKILL.md)), pin the negotiated protocol and test
`tools/list` against `tools/call`. For structured-capable hosts declare
`outputSchema`, validate `structuredContent` against it and compare the
decoded text fallback with that same public projection. Reject unexpected
fields. Freeze a question and expected value independently of the handler
(e.g. quantity for fixture A = 7); a schema-valid wrong value must fail.
Repeat with forbidden scope and cancellation: no data or late success.
An in-process fixture does not establish wire interoperability.

## Constraints

- Do not create tools that can perform destructive actions without confirmation gates.
