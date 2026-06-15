import { Link } from "react-router-dom";
import { Goal } from "../api/client";

const STATUS_COLOR: Record<string, string> = {
  created: "text-slate-400",
  planned: "text-indigo-300",
  running: "text-indigo-300",
  done: "text-emerald-300",
  failed: "text-rose-300",
  cancelled: "text-amber-300",
};

export default function HistoryList({ goals }: { goals: Goal[] }) {
  if (goals.length === 0) {
    return <p className="text-sm text-slate-500">No goals yet.</p>;
  }
  return (
    <ul className="space-y-2">
      {goals.map((g) => (
        <li key={g.id}>
          <Link
            to={`/run/${g.id}`}
            className="block rounded border border-slate-800 bg-slate-900/50 p-3 hover:border-slate-600"
          >
            <div className="flex justify-between">
              <span className="text-sm font-medium truncate">{g.goal_text}</span>
              <span className={`text-xs ${STATUS_COLOR[g.status] || ""}`}>{g.status}</span>
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {g.target_dir} · {new Date(g.created_at).toLocaleString()}
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}
