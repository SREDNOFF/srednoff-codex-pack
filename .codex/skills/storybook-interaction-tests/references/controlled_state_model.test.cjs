// Pure state oracle only: no component rendering, Storybook runner, or browser.
const assert = require('node:assert/strict');
const { test } = require('node:test');

function exercise(ownerUpdates) {
  let checked = false;
  const calls = [];
  const toggle = () => {
    calls.push(!checked);
    if (ownerUpdates) checked = !checked;
  };
  toggle();
  const first = checked;
  toggle();
  return { first, checked, calls };
}

test('state owner and callback agree in both directions', () => {
  assert.deepEqual(exercise(true), { first: true, checked: false, calls: [true, false] });
});

test('negative control catches callbacks without owner state updates', () => {
  const spyOnly = exercise(false);
  assert.equal(spyOnly.calls.length, 2);
  assert.notDeepEqual(spyOnly, exercise(true));
  assert.equal(spyOnly.first, false);
});
