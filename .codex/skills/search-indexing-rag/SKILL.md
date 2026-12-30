---
name: search-indexing-rag
description: "Use this skill for search indexing, embeddings, RAG chunking, freshness, retrieval evaluation, source citations."
---

# Search Indexing RAG

## Task Decisions

1. Track document version, chunk/source identity, permissions and deletion propagation through retrieval.
2. Evaluate retrieval relevance and grounded answers separately; never return chunks the caller is not authorized to read.

Use this skill for AI Engineering tasks focused on search indexing, embeddings, RAG chunking, freshness, retrieval evaluation, source citations.

## Revision and grounding proof

Freeze a small corpus and expected document revisions, supporting passages and unanswerable cases. Score retrieval recall and claim support separately; a correct-looking answer with an unsupported citation fails. Replay an update and deletion across the index and query cache; an obsolete revision must not be presented as current. Report indexing lag and ask for newer evidence when freshness cannot be established.

Offline fixture: item stock changes from 7 to 9, then the document is removed. Cite the current revision when returning 9; after removal, return no grounded answer rather than presenting the obsolete revision as current. Separate retrieval and generation failures.

## Access changes and evidence checks

Trace permitted document revisions through retrieval, the model request and the returned evidence. On a warmed cache hit, re-check present authorization and source revision before reusing a result; a cached answer is not an entitlement. Test a fictional branch timetable plus a restricted maintenance memo: two callers submit the same question, then the authorized caller loses access. The restricted memo's bytes and identifiers must be absent from the model input, response, citation list and shared diagnostics for every unauthorized request. An unavailable source is not an empty source.

For checkable assertions, retain the supporting passage and label the result established, conflicting, or not established; separate subjective statements from factual scoring. Recompute amounts and dates from permitted records. A syntactically valid reference alone does not establish a claim. A critical disclosure is a failed case even when aggregate answer accuracy improves.

## Guardrails

- Do not mix trusted and untrusted retrieval sources without boundaries.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
