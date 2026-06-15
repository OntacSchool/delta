import { useCallback, useRef, useState } from "react";

export interface RunEvent {
  type: string;
  step_id: number | null;
  seq: number | null;
  text: string;
  payload: Record<string, any>;
  ts: string;
}

const EVENT_TYPES = [
  "log",
  "tool_call",
  "file_edit",
  "diff",
  "assistant_message",
  "error",
  "step_start",
  "step_done",
  "plan",
  "run_done",
  "ping",
  "end",
];

/** Subscribe to a run's SSE stream. Returns events plus running state. */
export function useRunStream() {
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [running, setRunning] = useState(false);
  const esRef = useRef<EventSource | null>(null);

  const start = useCallback((runId: string, onDone?: () => void) => {
    setEvents([]);
    setRunning(true);
    const es = new EventSource(`/api/runs/${runId}/stream`);
    esRef.current = es;

    const handle = (type: string) => (e: MessageEvent) => {
      if (type === "ping") return;
      if (type === "end") {
        es.close();
        setRunning(false);
        onDone?.();
        return;
      }
      let parsed: RunEvent;
      try {
        parsed = JSON.parse(e.data);
      } catch {
        parsed = { type, step_id: null, seq: null, text: e.data, payload: {}, ts: "" };
      }
      setEvents((prev) => [...prev, parsed]);
      if (type === "run_done") {
        es.close();
        setRunning(false);
        onDone?.();
      }
    };

    EVENT_TYPES.forEach((t) => es.addEventListener(t, handle(t)));
    es.onerror = () => {
      es.close();
      setRunning(false);
    };
  }, []);

  const stop = useCallback(() => {
    esRef.current?.close();
    setRunning(false);
  }, []);

  return { events, running, start, stop };
}
