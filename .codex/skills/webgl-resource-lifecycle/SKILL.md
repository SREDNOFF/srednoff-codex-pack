---
name: webgl-resource-lifecycle
description: "Diagnose GPU resource retention and context-loss recovery in Three.js/WebGL scenes."
---

# Webgl Resource Lifecycle

## Decisions And Evidence

1. Map ownership of geometries, materials, textures, image bitmaps, render targets, controls and animation callbacks.
2. Repeat mount/load/variant/unmount cycles and compare retained resources; exercise context-loss and error recovery.

## Boundary

Dispose shared resources only after their last owner releases them; do not claim memory safety from JS heap alone.

For async scene/variant loads, give each mounted owner a monotonically increasing request generation. Check ownership and generation on completion before attaching; cancellation alone may not stop a pending callback. A stale completion releases only leases/resources it owns; do not dispose a loader-cached or other active owner's shared texture. Invalidate pending generations before teardown, make cleanup idempotent, and handle failed/partial loads under the same ownership contract. Rehearse B-before-A completion and unmount-before-completion. Run `node --test --test-reporter=tap references/async_resource_ownership.test.mjs` (Node 20+) for three deterministic synthetic ownership/negative controls. This models JS resource ownership only; verify real renderer resource counts, loader cache, context loss and browser lifecycle separately.

## Source

[Current primary reference](https://threejs.org/manual/pages/how-to-dispose-of-objects.html). Check the installed version and current contract before execution.
