import { Step } from "../api/client";
import DiffViewer from "./DiffViewer";

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-slate-700 text-slate-300",
  running: "bg-indigo-500/30 text-indigo-300 animate-pulse",
  done: "bg-emerald-500/20 text-emerald-300",
  failed: "bg-rose-500/20 text-rose-300",
  skipped: "bg-slate-600 text-slate-400",
};

export default function StepCard({ step }: { step: Step }) {
  return (
    <div className="rounded border border-slate-800 bg-slate-900/50 p-3">
      <div className="flex items-center justify-between">
        <div className="font-medium text-sm">
          <span className="text-slate-500 mr-2">{step.seq + 1}.</span>
          {step.title}
        </div>
        <span className={`text-xs px-2 py-0.5 rounded ${STATUS_STYLE[step.status] || ""}`}>
          {step.status}
        </span>
      </div>
      {step.detail && <p className="text-xs text-slate-400 mt-1">{step.detail}</p>}
      {step.result_summary && (
        <p className="text-xs text-slate-300 mt-2 whitespace-pre-wrap">{step.result_summary}</p>
      )}
      {step.error && <p className="text-xs text-rose-400 mt-2">{step.error}</p>}
      {step.diff_text && <DiffViewer diff={step.diff_text} />}
    </div>
  );
}
