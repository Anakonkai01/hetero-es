/** One request at a time. A closed stream can be a proxy timeout even when it sent an end event. */
export function followTimeline<T>({
  quick,
  stream,
  poll,
  accept,
  failed,
}: {
  quick: boolean;
  stream: (signal: AbortSignal, receive: (value: T) => void) => Promise<void>;
  poll: (signal: AbortSignal) => Promise<T>;
  accept: (value: T, source: 'stream' | 'polling') => boolean;
  failed: () => void;
}) {
  let stopped = false,
    timer: ReturnType<typeof setTimeout> | undefined;
  const connection = new AbortController();
  const stop = () => {
    stopped = true;
    clearTimeout(timer);
    connection.abort();
  };
  const read = async () => {
    const request = new AbortController();
    const cancel = () => request.abort();
    connection.signal.addEventListener('abort', cancel, { once: true });
    timer = setTimeout(cancel, 10000);
    try {
      const next = await poll(request.signal);
      if (!stopped && accept(next, 'polling')) stop();
    } catch {
      if (!stopped) failed();
    } finally {
      clearTimeout(timer);
      connection.signal.removeEventListener('abort', cancel);
    }
    if (!stopped) timer = setTimeout(() => void read(), 2500);
  };
  const subscribe = async () => {
    const live = new AbortController();
    const cancel = () => live.abort();
    connection.signal.addEventListener('abort', cancel, { once: true });
    timer = setTimeout(cancel, 5000);
    try {
      await stream(live.signal, (value) => {
        if (stopped || live.signal.aborted) return;
        clearTimeout(timer);
        if (accept(value, 'stream')) stop();
        else timer = setTimeout(cancel, 20000);
      });
    } catch {
      /* The snapshot request below can still succeed. */
    } finally {
      clearTimeout(timer);
      connection.signal.removeEventListener('abort', cancel);
      cancel();
    }
    if (!stopped) void read();
  };
  if (quick) void read();
  else void subscribe();
  return stop;
}
