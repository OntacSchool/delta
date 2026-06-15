import { Step } from "../api/client";
import StepCard from "./StepCard";

export default function PlanView({ steps }: { steps: Step[] }) {
  if (steps.length === 0) {
    return <p className="text-sm text-slate-500">No plan yet.</p>;
  }
  return (
    <div className="space-y-2">
      {steps.map((s) => (
        <StepCard key={s.id} step={s} />
      ))}
    </div>
  );
}
