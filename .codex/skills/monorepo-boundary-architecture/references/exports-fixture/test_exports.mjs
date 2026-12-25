import assert from 'node:assert/strict';
import { buttonLabel } from '@fixture/ui';

assert.equal(buttonLabel, 'Save');
const privateSubpath = 'private.mjs';
const { internalLabel } = await import(`./${privateSubpath}`);
assert.equal(internalLabel, 'Internal implementation detail');
await assert.rejects(import(`@fixture/ui/${privateSubpath}`), { code: 'ERR_PACKAGE_PATH_NOT_EXPORTED' });
console.log('Public package export resolves; private package subpath is rejected.');
