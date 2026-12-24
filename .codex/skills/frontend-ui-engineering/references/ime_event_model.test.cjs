// Pure event model only: no DOM, browser, native input method, or app integration.
const assert = require('node:assert/strict');
const { test } = require('node:test');

const events = [
  { kind: 'composeStart' },
  { kind: 'input', text: '拼' },
  { kind: 'key', key: 'Enter', isComposing: true },
  { kind: 'composeEnd', text: '拼音' },
  { kind: 'key', key: 'Enter', isComposing: false },
];

function submissions(ignoreComposition = false) {
  let text = '';
  const submitted = [];
  for (const event of events) {
    if (event.kind === 'input' || event.kind === 'composeEnd') text = event.text;
    if (event.kind === 'key' && event.key === 'Enter' &&
        (ignoreComposition || !event.isComposing)) submitted.push(text);
  }
  return submitted;
}

test('one committed contribution to synthetic submit', () => {
  assert.deepEqual(submissions(), ['拼音']);
});

test('negative control catches premature composing submit', () => {
  assert.deepEqual(submissions(true), ['拼', '拼音']);
  assert.notDeepEqual(submissions(true), submissions());
});
