import { useAlertsStore } from "../store/alertsStore";

export function AlertToasts() {
  const toasts = useAlertsStore((s) => s.toasts);
  const dismiss = useAlertsStore((s) => s.dismiss);
  return (
    <div className="fixed top-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`min-w-[260px] rounded-lg shadow-lg px-4 py-3 border ${
            t.kind === "alert"
              ? "bg-red-600/90 border-red-400 text-white"
              : "bg-slate-800/90 border-slate-600 text-slate-100"
          }`}
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="font-semibold">{t.title}</div>
              {t.body && <div className="text-sm opacity-90">{t.body}</div>}
            </div>
            <button onClick={() => dismiss(t.id)} className="opacity-70 hover:opacity-100">
              ×
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
