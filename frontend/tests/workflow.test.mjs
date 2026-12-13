import { test } from 'node:test';
import assert from 'node:assert/strict';
import { entryPath } from '../src/lib/entry.ts';
import { followTimeline } from '../src/lib/followTimeline.ts';

test('account status and explicit entry take precedence over workspace selection', () => {
  assert.equal(entryPath('PENDING', false, 'gpu'), '/workspace?start=gpu');
  assert.equal(entryPath('ACTIVE', false, 'gpu'), '/workers?view=mine');
  assert.equal(entryPath('ACTIVE', false, 'research'), '/workspace?start=research');
  assert.equal(entryPath('ACTIVE', true, 'research'), '/install?section=notebook');
  assert.equal(entryPath('ACTIVE', true, 'https://outside.test'), '/experiments');
  assert.equal(entryPath('ACTIVE', false, null), '/workspace');
});
for (const mode of ['silent', 'stalled', 'expired', 'quick', 'terminal', 'cancel']) {
  test('timeline handles ' + mode, async (t) => {
    t.mock.timers.enable({ apis: ['setTimeout'] });
    const seen = [];
    let polls = 0,
      opened = 0;
    const abort = followTimeline({
      quick: mode === 'quick',
      stream: async (signal, accept) => {
        opened++;
        if (mode === 'terminal') {
          accept('COMPLETED');
          return;
        }
        if (mode === 'expired') {
          accept('RUNNING');
          return;
        }
        if (mode === 'stalled') accept('RUNNING');
        await new Promise((resolve) => signal.addEventListener('abort', () => resolve(), { once: true }));
      },
      poll: async () => (++polls === 1 ? 'RUNNING' : 'COMPLETED'),
      accept: (value, source) => {
        seen.push([value, source]);
        return value === 'COMPLETED';
      },
      failed: () => assert.fail(),
    });
    if (mode === 'cancel') abort();
    const flush = () => new Promise((resolve) => setImmediate(resolve));
    await flush();
    t.mock.timers.tick(5000);
    await flush();
    if (mode === 'stalled') {
      assert.equal(polls, 0);
      t.mock.timers.tick(20000);
      await flush();
    }
    if (mode === 'quick') assert.equal(opened, 0);
    if (mode === 'cancel' || mode === 'terminal') assert.equal(polls, 0);
    else {
      assert.ok(polls >= 1);
      t.mock.timers.tick(3000);
      await flush();
      t.mock.timers.tick(30000);
      await flush();
      assert.equal(polls, 2);
      assert.deepEqual(seen.at(-1), ['COMPLETED', 'polling']);
    }
    abort();
  });
}
