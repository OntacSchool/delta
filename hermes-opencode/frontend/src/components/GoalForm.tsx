import { useState } from "react";

interface Props {
  onSubmit: (goal: string, targetDir: string, maxSteps: number) => void;
  busy?: boolean;
}

export default function GoalForm({ onSubmit, busy }: Props) {
  const [goal, setGoal] = useState("");
  const [targetDir, setTargetDir] = useState("");
  const [maxSteps, setMaxSteps] = useState(6);

  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (goal.trim() && targetDir.trim()) onSubmit(goal, targetDir, maxSteps);
      }}
    >
      <div>
        <label className="block text-sm text-slate-400 mb-1">Coding goal</label>
        <textarea
          className="w-full h-32 rounded bg-slate-900 border border-slate-700 p-3 text-sm"
          placeholder="e.g. Add a /version endpoint that returns the app version"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
        />
      </div>
      <div className="flex gap-4">
        <div className="flex-1">
          <label className="block text-sm text-slate-400 mb-1">
            Target repo (inside workspace root)
          </label>
          <input
            className="w-full rounded bg-slate-900 border border-slate-700 p-2 text-sm"
            placeholder="my-project"
            value={targetDir}
            onChange={(e) => setTargetDir(e.target.value)}
          />
        </div>
        <div className="w-28">
          <label className="block text-sm text-slate-400 mb-1">Max steps</label>
          <input
            type="number"
            min={1}
            max={20}
            className="w-full rounded bg-slate-900 border border-slate-700 p-2 text-sm"
            value={maxSteps}
            onChange={(e) => setMaxSteps(Number(e.target.value))}
          />
        </div>
      </div>
      <button
        type="submit"
        disabled={busy}
        className="px-4 py-2 rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-medium"
      >
        {busy ? "Planning…" : "Plan & queue goal"}
      </button>
    </form>
  );
}
