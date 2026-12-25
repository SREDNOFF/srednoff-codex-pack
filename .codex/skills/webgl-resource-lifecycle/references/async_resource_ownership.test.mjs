import assert from "node:assert/strict";
import test from "node:test";

function deferred() {
    let resolve;
    const promise = new Promise(done => { resolve = done; });
    return {promise, resolve};
}

function texture() {
    let owners = 0;
    let disposals = 0;
    return {
        acquire() {
            assert.equal(disposals, 0, "cannot acquire a disposed texture");
            owners++;
            let released = false;
            return () => {
                assert.equal(released, false, "lease released twice");
                released = true;
                owners--;
                if (owners === 0) disposals++;
            };
        },
        state: () => ({owners, disposals}),
    };
}

function asset(id, shared) {
    const releaseTexture = shared.acquire();
    let disposals = 0;
    return {
        id,
        release() {
            assert.equal(disposals, 0, "asset disposed twice");
            disposals++;
            releaseTexture();
        },
        disposals: () => disposals,
    };
}

// A sequential ownership model with deliberately reordered async completions;
// no renderer, asset loader, browser, or GPU is involved.
function scene() {
    let revision = 0;
    let mounted = true;
    let current = null;
    const releaseCurrent = () => {
        if (current) current.release();
        current = null;
    };
    return {
        async load(promise) {
            assert.equal(mounted, true);
            const requested = ++revision;
            const loaded = await promise;
            if (!mounted || requested !== revision) {
                loaded.release();
                return false;
            }
            releaseCurrent();
            current = loaded;
            return true;
        },
        current: () => current?.id ?? null,
        unmount() {
            mounted = false;
            revision++;
            releaseCurrent();
        },
    };
}

test("late old result cannot replace the latest scene or dispose its texture", async () => {
    const shared = texture();
    const older = asset("old", shared);
    const newer = asset("new", shared);
    const a = deferred();
    const b = deferred();
    const owner = scene();
    const slow = owner.load(a.promise);
    const fast = owner.load(b.promise);
    b.resolve(newer);
    assert.equal(await fast, true);
    assert.equal(owner.current(), "new");

    a.resolve(older);
    assert.equal(await slow, false);
    assert.equal(owner.current(), "new");
    assert.equal(older.disposals(), 1);
    assert.equal(newer.disposals(), 0);
    assert.deepEqual(shared.state(), {owners: 1, disposals: 0});

    owner.unmount();
    owner.unmount();
    assert.equal(owner.current(), null);
    assert.equal(newer.disposals(), 1);
    assert.deepEqual(shared.state(), {owners: 0, disposals: 1});
});

test("completion after unmount releases owned assets without attaching", async () => {
    const existingTexture = texture();
    const lateTexture = texture();
    const existing = asset("current", existingTexture);
    const late = asset("late", lateTexture);
    const owner = scene();
    assert.equal(await owner.load(Promise.resolve(existing)), true);
    const deferredLoad = deferred();
    const pending = owner.load(deferredLoad.promise);
    owner.unmount();
    assert.equal(existing.disposals(), 1);
    deferredLoad.resolve(late);
    assert.equal(await pending, false);
    assert.equal(owner.current(), null);
    assert.equal(late.disposals(), 1);
    assert.deepEqual(lateTexture.state(), {owners: 0, disposals: 1});
});

test("unguarded completion is a negative control for reordered requests", async () => {
    const a = deferred(), b = deferred();
    let displayed = null;
    const loadWithoutRevision = async promise => { displayed = await promise; };
    const slow = loadWithoutRevision(a.promise);
    const fast = loadWithoutRevision(b.promise);
    b.resolve("new");
    await fast;
    assert.equal(displayed, "new");
    a.resolve("old");
    await slow;
    assert.equal(displayed, "old");
    assert.notEqual(displayed, "new");
});
