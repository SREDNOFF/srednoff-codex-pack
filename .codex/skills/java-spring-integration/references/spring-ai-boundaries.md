# Spring AI integration evidence

Find the concrete invocation path (ChatClient, ChatModel or other client), resolved Boot/Spring AI versions, provider configuration, and the application's deterministic domain boundary. Do not assume one ChatClient advisor protects a separate client. Keep authorization and durable decisions outside model output. Use local doubles for ordinary tests; no live provider call, credential transfer or unexpected costs.

With advisors, trace request and response ordering, short-circuit paths, recursion/retries, retrieval, model/tool invocation and memory/cache writes. A successful call-only check is not a stream check. If output must be verified before exposure, place that boundary before emission to the user or persistence; an aggregator forwarding chunks is not an output hold. Confirm applicable call and stream behavior against the installed API. Shared advisor instances also need safe per-call state.

Use synthetic clean/refused/unavailable responses to verify observed boundaries, cancellation or failure, and that fallback does not fabricate a domain result. Separate a deterministic model-adapter test from any real provider integration; absence of the latter is an evidence gap, not an invitation to send live data. Delegate general tool permissions, agent evaluation and deployment safety to existing focused skills.

Primary references for the installed Spring AI release: [Advisors](https://docs.spring.io/spring-ai/reference/advisors/index.html), [custom advisors and streaming aggregation](https://docs.spring.io/spring-ai/reference/advisors/custom.html).
