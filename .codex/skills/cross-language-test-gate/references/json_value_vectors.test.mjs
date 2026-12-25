import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const vectors = JSON.parse(readFileSync(new URL('./json_value_vectors.json', import.meta.url), 'utf8'));
const expectedIds = ['missing', 'null', 'false', 'zero', 'empty', 'integer', 'integral-decimal',
  'integral-exponent', 'negative-zero', 'largest-safe-integer', 'smallest-safe-integer',
  'positive-overflow', 'negative-overflow', 'fraction', 'array'];


function classify(payload) {
  if (!Object.hasOwn(payload, 'value')) return { kind: 'missing' };
  const value = payload.value;
  if (value === null) return { kind: 'null' };
  if (typeof value === 'boolean') return { kind: 'boolean', value };
  if (Number.isSafeInteger(value)) return { kind: 'integer', value: value === 0 ? 0 : value };
  if (typeof value === 'string') return { kind: 'text', value };
  return { kind: 'error', code: 'unsupported-value' };
}

function truthinessMutant(payload) {
  return classify({ value: payload.value || null });
}

test('shared contract', () => {
  assert.deepStrictEqual(vectors.map(row => row.id).sort(), [...expectedIds].sort(), 'shared vector inventory changed');
  for (const vector of vectors) {
    assert.deepStrictEqual(classify(vector.input), vector.expected, vector.id);
  }
});

test('truthiness mutant rejected', () => {
  const vector = vectors.find(row => row.id === 'zero');
  assert.throws(() => assert.deepStrictEqual(truthinessMutant(vector.input), vector.expected), {
    name: 'AssertionError'
  });
});
