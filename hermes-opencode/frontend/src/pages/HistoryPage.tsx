import { useEffect, useState } from "react";
import { api, Goal } from "../api/client";
import HistoryList from "../components/HistoryList";

export default function HistoryPage() {
  const [goals, setGoals] = useState<Goal[]>([]);

  useEffect(() => {
    api.listGoals().then(setGoals).catch(() => setGoals([]));
  }, []);

  return (
    <div className="max-w-2xl">
      <h2 className="text-lg font-semibold mb-4">History &amp; memory</h2>
      <HistoryList goals={goals} />
    </div>
  );
}
