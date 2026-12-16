---
name: site-api-integration-boundaries
description: Use for Site Building work when Codex should design resilient site API integration boundaries, failure states, caching, secrets, and contract tests.
---

# site api integration boundaries

## Task Decisions

1. Keep browser-safe and server-only credentials/data contracts separated and validate untrusted responses.
2. Test timeout, schema drift and partial failure; do not expose privileged upstream APIs through a generic proxy.

## AI streaming disconnects

Trace cancellation from UI through the server request to the provider.
For [AI SDK](https://ai-sdk.dev/docs/advanced/stopping-streams), verify the
adapter actually propagates disconnects before relying on request.signal.
Replay one chunk, abort, then a late chunk. Assert upstream cancellation,
one cleanup and no completed reply or automatic retry. Test normal completion
separately. For resumable streams specify a distinct detach policy; a closed
tab alone is not proof that provider work or billing stopped.

## Official Sources

https://web.dev/learn/ | https://www.w3.org/WAI/standards-guidelines/wcag/

## Guardrails

- Preserve existing design and content conventions unless the task calls for a redesign.
- Review external code, assets, and components for provenance, license, accessibility, performance, and dependency cost.
- Require explicit approval for production deployment, DNS, publishing, or irreversible migrations.
