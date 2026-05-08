import { useQuery } from "@tanstack/react-query";
import { cameras, persons } from "../api/client";
import { CameraTile } from "../components/CameraTile";

export function LivePage() {
  const camsQ = useQuery({ queryKey: ["cameras"], queryFn: cameras.list });
  const statsQ = useQuery({
    queryKey: ["stats"],
    queryFn: persons.stats,
    refetchInterval: 3_000,
  });

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-4">
        <Stat label="Total persons" value={statsQ.data?.total_persons ?? "—"} />
        <Stat
          label="Faulty"
          value={statsQ.data?.faulty_persons ?? "—"}
          tone="red"
        />
        <Stat label="Sightings" value={statsQ.data?.total_sightings ?? "—"} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {camsQ.isLoading && <div>Loading cameras…</div>}
        {camsQ.data?.length === 0 && (
          <div className="col-span-2 p-6 rounded-xl bg-slate-900 border border-slate-800">
            <div className="font-semibold mb-1">No cameras configured.</div>
            <div className="text-slate-400 text-sm">
              Run{" "}
              <code className="bg-slate-800 px-1 rounded">
                python backend/scripts/seed_cameras.py
              </code>{" "}
              or POST to <code className="bg-slate-800 px-1 rounded">/api/cameras</code>.
            </div>
          </div>
        )}
        {camsQ.data?.map((c) => (
          <CameraTile key={c.id} camera={c} />
        ))}
      </div>
    </div>
  );
}

function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: number | string;
  tone?: "red";
}) {
  return (
    <div
      className={`rounded-xl border p-4 ${
        tone === "red"
          ? "bg-red-950/30 border-red-500/40"
          : "bg-slate-900 border-slate-800"
      }`}
    >
      <div className="text-slate-400 text-sm">{label}</div>
      <div className="text-3xl font-semibold mt-1">{value}</div>
    </div>
  );
}
