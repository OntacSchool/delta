import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import GoalForm from "../components/GoalForm";

export default function NewGoalPage() {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (goal: string, targetDir: string, maxSteps: number) => {
    setBusy(true);
    setError("");
    try {
      const created = await api.createGoal(goal, targetDir, { max_steps: maxSteps });
      navigate(`/run/${created.id}?autostart=1`);
    } catch (e: any) {
      setError(e.message || "Failed to create goal");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-2xl">
      <h2 className="text-lg font-semibold mb-1">New coding goal</h2>
      <p className="text-sm text-slate-400 mb-6">
        Hermes plans the goal, then delegates each step to OpenCode running on your Codex
        subscription. Output streams live below.
      </p>
      <GoalForm onSubmit={handleSubmit} busy={busy} />
      {error && <p className="mt-4 text-sm text-rose-400">{error}</p>}
    </div>
  );
}
