import { Link, NavLink, Route, Routes } from "react-router-dom";
import { LivePage } from "./pages/LivePage";
import { PersonsPage } from "./pages/PersonsPage";
import { PersonDetailPage } from "./pages/PersonDetailPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AlertToasts } from "./components/AlertToast";
import { useWebSocket } from "./api/ws";
import { useAlertsStore } from "./store/alertsStore";
import { useQueryClient } from "@tanstack/react-query";

const navCls = ({ isActive }: { isActive: boolean }) =>
  `px-3 py-1.5 rounded-md text-sm font-medium ${
    isActive ? "bg-slate-800 text-white" : "text-slate-300 hover:text-white"
  }`;

export default function App() {
  const push = useAlertsStore((s) => s.push);
  const qc = useQueryClient();

  useWebSocket((e) => {
    switch (e.type) {
      case "faulty_alert":
        push({
          kind: "alert",
          title: "Faulty person detected",
          body: `${e.public_uid.slice(0, 8)} on cam ${e.camera_id} (${e.modality} ${e.score.toFixed(2)})`,
        });
        qc.invalidateQueries({ queryKey: ["alerts"] });
        qc.invalidateQueries({ queryKey: ["persons"] });
        break;
      case "person_created":
        qc.invalidateQueries({ queryKey: ["persons"] });
        qc.invalidateQueries({ queryKey: ["stats"] });
        break;
      case "person_seen":
        qc.invalidateQueries({ queryKey: ["stats"] });
        break;
      case "person_faulty_updated":
        qc.invalidateQueries({ queryKey: ["persons"] });
        qc.invalidateQueries({ queryKey: ["person", e.person_id] });
        break;
      case "camera_error":
        push({
          kind: "alert",
          title: `Camera ${e.camera_id} error`,
          body: e.message,
        });
        break;
    }
  });

  return (
    <div className="min-h-full">
      <header className="border-b border-slate-800 bg-slate-950 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center gap-4">
          <Link to="/" className="font-bold tracking-tight">
            FPDS
            <span className="text-slate-400 font-normal ml-2">
              Faulty Person Detection
            </span>
          </Link>
          <nav className="ml-6 flex gap-1">
            <NavLink to="/" end className={navCls}>
              Live
            </NavLink>
            <NavLink to="/persons" className={navCls}>
              Persons
            </NavLink>
            <NavLink to="/alerts" className={navCls}>
              Alerts
            </NavLink>
          </nav>
        </div>
      </header>
      <main className="max-w-7xl mx-auto p-4">
        <Routes>
          <Route path="/" element={<LivePage />} />
          <Route path="/persons" element={<PersonsPage />} />
          <Route path="/persons/:id" element={<PersonDetailPage />} />
          <Route path="/alerts" element={<AlertsPage />} />
        </Routes>
      </main>
      <AlertToasts />
    </div>
  );
}
