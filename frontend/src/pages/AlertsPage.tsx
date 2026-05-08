import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { alerts as alertsApi } from "../api/client";

export function AlertsPage() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["alerts"],
    queryFn: () => alertsApi.list(false),
    refetchInterval: 3_000,
  });
  const ack = useMutation({
    mutationFn: (id: number) => alertsApi.ack(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts"] }),
  });

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Alerts</h1>
      {q.data?.length === 0 && <div className="text-slate-400">No alerts.</div>}
      <div className="rounded-xl overflow-hidden border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400">
            <tr>
              <th className="text-left p-2">When</th>
              <th className="text-left p-2">Person</th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2"></th>
            </tr>
          </thead>
          <tbody>
            {q.data?.map((a) => (
              <tr key={a.id} className="border-t border-slate-800">
                <td className="p-2">{new Date(a.triggered_at).toLocaleString()}</td>
                <td className="p-2">
                  <Link to={`/persons/${a.person_id}`} className="underline">
                    person {a.person_id}
                  </Link>
                </td>
                <td className="p-2">
                  {a.acknowledged ? (
                    <span className="text-slate-400">acknowledged</span>
                  ) : (
                    <span className="text-red-300">open</span>
                  )}
                </td>
                <td className="p-2 text-right">
                  {!a.acknowledged && (
                    <button
                      onClick={() => ack.mutate(a.id)}
                      disabled={ack.isPending}
                      className="px-3 py-1 rounded bg-slate-700 hover:bg-slate-600"
                    >
                      Acknowledge
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
