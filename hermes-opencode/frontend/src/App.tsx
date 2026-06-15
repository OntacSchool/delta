import { Link, Route, Routes } from "react-router-dom";
import AuthBadge from "./components/AuthBadge";
import HistoryPage from "./pages/HistoryPage";
import NewGoalPage from "./pages/NewGoalPage";
import RunPage from "./pages/RunPage";

export default function App() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-6">
          <Link to="/" className="font-semibold">
            Hermes <span className="text-indigo-400">·</span> OpenCode
          </Link>
          <nav className="flex gap-4 text-sm text-slate-400">
            <Link to="/" className="hover:text-slate-100">
              New goal
            </Link>
            <Link to="/history" className="hover:text-slate-100">
              History
            </Link>
          </nav>
        </div>
        <AuthBadge />
      </header>
      <main className="p-6">
        <Routes>
          <Route path="/" element={<NewGoalPage />} />
          <Route path="/run/:id" element={<RunPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </main>
    </div>
  );
}
