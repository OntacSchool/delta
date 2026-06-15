import { useCallback, useRef, useState } from "react";
import "./App.css";

type State =
  | { phase: "idle" }
  | { phase: "loading"; filename: string }
  | { phase: "done"; filename: string; html: string }
  | { phase: "error"; filename: string; message: string };

const ACCEPT = ".hwp,.hwpx";

async function uploadFile(file: File): Promise<string> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch("/api/document/preview", { method: "POST", body: form });

  if (!res.ok) {
    let msg = `오류 ${res.status}`;
    try {
      const j = await res.json();
      msg = j.detail ?? msg;
    } catch {
      msg = await res.text().catch(() => msg);
    }
    throw new Error(msg);
  }

  return res.text();
}

export default function App() {
  const [state, setState] = useState<State>({ phase: "idle" });
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const process = useCallback(async (file: File) => {
    const filename = file.name;
    setState({ phase: "loading", filename });
    try {
      const html = await uploadFile(file);
      setState({ phase: "done", filename, html });
    } catch (e) {
      setState({ phase: "error", filename, message: (e as Error).message });
    }
  }, []);

  const onFiles = useCallback(
    (files: FileList | null) => {
      if (!files?.length) return;
      const file = files[0];
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      if (!["hwp", "hwpx"].includes(ext)) {
        setState({
          phase: "error",
          filename: file.name,
          message: ".hwp 또는 .hwpx 파일만 지원합니다.",
        });
        return;
      }
      process(file);
    },
    [process]
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      onFiles(e.dataTransfer.files);
    },
    [onFiles]
  );

  const reset = () => {
    setState({ phase: "idle" });
    if (inputRef.current) inputRef.current.value = "";
  };

  const filename = state.phase !== "idle" ? state.filename : "";

  return (
    <div className="app">
      {/* ── Header ── */}
      <header className="header">
        <span className="header-logo">HWP 뷰어</span>
        {filename && <span className="header-filename">{filename}</span>}
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          style={{ display: "none" }}
          onChange={(e) => onFiles(e.target.files)}
        />
        {state.phase === "done" ? (
          <button className="btn btn-ghost" onClick={reset}>
            다른 파일
          </button>
        ) : (
          <button className="btn btn-primary" onClick={() => inputRef.current?.click()}>
            파일 열기
          </button>
        )}
      </header>

      {/* ── Error banner ── */}
      {state.phase === "error" && (
        <div className="error-banner" role="alert">
          <span>⚠️ {state.message}</span>
          <button onClick={reset} aria-label="닫기">✕</button>
        </div>
      )}

      {/* ── Body ── */}
      <main className="body">
        {(state.phase === "idle" || state.phase === "error") && (
          <div className="dropzone-wrapper">
            <div
              className={`dropzone${dragging ? " dragging" : ""}`}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              onClick={() => inputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
            >
              <span className="dropzone-icon">📄</span>
              <p className="dropzone-title">클릭하거나 파일을 여기에 끌어다 놓으세요</p>
              <p className="dropzone-sub">한글 문서를 HTML로 변환하여 미리봅니다</p>
              <div className="dropzone-ext">
                <span className="ext-badge">HWP</span>
                <span className="ext-badge">HWPX</span>
              </div>
            </div>
          </div>
        )}

        {state.phase === "loading" && (
          <div className="loading">
            <div className="spinner" />
            <span>{state.filename} 변환 중…</span>
          </div>
        )}

        {state.phase === "done" && (
          <iframe
            className="doc-frame"
            srcDoc={state.html}
            title="문서 미리보기"
            sandbox="allow-same-origin"
          />
        )}
      </main>
    </div>
  );
}
