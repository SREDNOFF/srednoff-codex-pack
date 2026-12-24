import assert from 'node:assert/strict';
import { buttonLabel } from '@fixture/ui';

assert.equal(buttonLabel, 'Save');
await assert.rejects(import('@fixture/ui/private.mjs'), { code: 'ERR_PACKAGE_PATH_NOT_EXPORTED' });
console.log('Public package export resolves; private package subpath is rejected.');
