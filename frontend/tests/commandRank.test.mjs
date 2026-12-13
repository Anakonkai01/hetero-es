import assert from 'node:assert/strict';
import { test } from 'node:test';
import { commandRank } from '../src/lib/commandRank.ts';
test('the command palette ranks exact and prefix matches first, ignores accents and case, and drops non-matches', () => {
  const items = [
    { id: 'a', label: 'Create experiment' },
    { id: 'b', label: 'Experiments' },
    { id: 'c', label: 'Thí nghiệm' },
    { id: 'd', label: 'Workers' },
    { id: 'e', label: 'My experiment notes' },
  ];
  assert.deepEqual(
    commandRank(items, 'exp').map((i) => i.id),
    ['b', 'a', 'e'],
  );
  assert.deepEqual(
    commandRank(items, 'thi ng').map((i) => i.id),
    ['c'],
    'accents are ignored',
  );
  assert.deepEqual(
    commandRank(items, 'WORK').map((i) => i.id),
    ['d'],
  );
  assert.deepEqual(
    commandRank(items, '').map((i) => i.id),
    ['a', 'b', 'c', 'd', 'e'],
    'no query keeps the order',
  );
  assert.deepEqual(commandRank(items, 'zzz'), []);
  assert.deepEqual(
    commandRank(items, 'cr ex').map((i) => i.id),
    ['a'],
    'every word must match somewhere',
  );
});
