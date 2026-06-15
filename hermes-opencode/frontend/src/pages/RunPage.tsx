import { useCallback, useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { api, Goal } from "../api/client";
import { useRunStream } from "../api/sse";
import PlanView from "../components/PlanView";
import StreamConsole from "../components/StreamConsole";

export default function RunPage() {
  const { id } = useParams();
  const goalId = Number(id);
  const [params] = useSearchParams();
  const [goal, setGoal] = useState<Goal | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const { events, running, start } = useRunStream();

  const refresh = useCallback(() => api.getGoal(goalId).then(setGoal), [goalId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const run = useCallback(async () => {
    const { run_id } = await api.startRun(goalId);
    setRunId(run_id);
    start(run_id, refresh);
  }, [goalId, start, refresh]);

  // Auto-start when navigated from the new-goal form.
  useEffect(() => {
    if (params.get("autostart") === "1" && goal && !runId) {
      run();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [goal]);

  // Refresh persisted plan/diffs as step_done events arrive.
  useEffect(() => {
    if (events.some((e) => e.type === "step_done" || e.type === "plan")) refresh();
  }, [events, refresh]);

  const stop = async () => {
    if (runId) await api.stopRun(runId);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold">Plan</h2>
          <div className="flex gap-2">
            <button
              onClick={run}
              disabled={running}
              className="px-3 py-1.5 text-sm rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50"
            >
              {running ? "Running…" : "Run"}
            </button>
            {running && (
              <button
                onClick={stop}
                className="px-3 py-1.5 text-sm rounded bg-rose-700 hover:bg-rose-600"
              >
                Stop
              </button>
            )}
          </div>
        </div>
        {goal && (
          <div className="mb-3 text-sm">
            <p className="text-slate-200">{goal.goal_text}</p>
            <p className="text-xs text-slate-500 mt-1">
              {goal.target_dir} · status: {goal.status}
            </p>
          </div>
        )}
        <PlanView steps={goal?.plan?.steps || []} />
      </div>
      <div>
        <h2 className="text-lg font-semibold mb-3">Live output</h2>
        <StreamConsole events={events} />
      </div>
    </div>
  );
}
