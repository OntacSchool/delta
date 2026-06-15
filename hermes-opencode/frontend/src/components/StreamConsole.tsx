import { useEffect, useRef } from "react";
import { RunEvent } from "../api/sse";

const TYPE_COLOR: Record<string, string> = {
  log: "text-slate-400",
  tool_call: "text-cyan-400",
  file_edit: "text-amber-300",
  diff: "text-slate-500",
  assistant_message: "text-slate-200",
  error: "text-rose-400",
  step_start: "text-indigo-300",
  step_done: "text-emerald-300",
  plan: "text-indigo-400",
  run_done: "text-emerald-400",
};

export default function StreamConsole({ events }: { events: RunEvent[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.scrollTo(0, ref.current.scrollHeight);
  }, [events]);

  return (
    <div
      ref={ref}
      className="h-96 overflow-y-auto rounded bg-black/60 border border-slate-800 p-3 font-mono text-xs space-y-0.5"
    >
      {events.length === 0 && <div className="text-slate-600">Waiting for output…</div>}
      {events.map((e, i) => (
        <div key={i} className={TYPE_COLOR[e.type] || "text-slate-400"}>
          <span className="text-slate-600">[{e.type}]</span>{" "}
          {e.text || JSON.stringify(e.payload)}
        </div>
      ))}
    </div>
  );
}
