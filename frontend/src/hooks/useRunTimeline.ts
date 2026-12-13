import { useEffect, useRef, useState } from 'react';
import { apiGet, readStream } from '../api/client';
import { applyDelta, type Timeline } from '../lib/runFrame';

export type TimelineSource = 'loading' | 'stream' | 'polling' | 'done' | 'error';
import { followTimeline } from '../lib/followTimeline';

/**
 * The timeline of one run, kept fresh while it runs: pushed over the event stream, with a quiet fall-back to polling
 * so a proxy that buffers or a dropped connection never leaves a blank screen.
 */
export function useRunTimeline(
  runId: string,
  enabled = true,
): { timeline?: Timeline; source: TimelineSource; clockOffsetMs: number } {
  const [timeline, setTimeline] = useState<Timeline>();
  const [source, setSource] = useState<TimelineSource>('loading');
  const [clockOffsetMs, setOffset] = useState(0);
  const latest = useRef<Timeline | undefined>(undefined);
  // Another run (or the view switched off): start again from nothing. Adjusting state while rendering is the supported way.
  const [watched, setWatched] = useState(`${runId}:${enabled}`);
  if (watched !== `${runId}:${enabled}`) {
    setWatched(`${runId}:${enabled}`);
    setTimeline(undefined);
    setSource('loading');
  }

  useEffect(() => {
    if (!enabled || !runId) return;
    latest.current = undefined;
    const path = '/api/v1/experiments/' + encodeURIComponent(runId);
    return followTimeline<Timeline>({
      quick: window.location.hostname.endsWith('.trycloudflare.com'),
      stream: (signal, receive) =>
        readStream(
          path + '/stream',
          (message) => {
            if (message.event === 'timeline') receive(JSON.parse(message.data) as Timeline);
          },
          signal,
        ),
      poll: (signal) => apiGet<Timeline>(path + '/timeline', signal),
      accept: (incoming, transport) => {
        const next = applyDelta(latest.current, incoming);
        if (next !== latest.current) {
          latest.current = next;
          setTimeline(next);
          setOffset(next.nowMs - Date.now());
        }
        const done = ['COMPLETED', 'CANCELLED', 'FAILED'].includes(next.experiment.status ?? '');
        setSource(done ? 'done' : transport);
        return done;
      },
      failed: () => setSource('error'),
    });
  }, [runId, enabled]);
  return { timeline, source, clockOffsetMs };
}
