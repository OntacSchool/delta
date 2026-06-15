interface Props {
  diff: string;
}

export default function DiffViewer({ diff }: Props) {
  if (!diff) return null;
  return (
    <pre className="mt-2 text-xs rounded bg-black/50 border border-slate-800 p-3 overflow-x-auto">
      {diff.split("\n").map((line, i) => {
        let cls = "text-slate-400";
        if (line.startsWith("+") && !line.startsWith("+++")) cls = "text-emerald-400";
        else if (line.startsWith("-") && !line.startsWith("---")) cls = "text-rose-400";
        else if (line.startsWith("@@")) cls = "text-cyan-400";
        return (
          <div key={i} className={cls}>
            {line || " "}
          </div>
        );
      })}
    </pre>
  );
}
