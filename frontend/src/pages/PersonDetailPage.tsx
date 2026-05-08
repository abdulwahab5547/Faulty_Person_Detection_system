import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { persons, thumbUrl, cameras as camerasApi } from "../api/client";
import { FaultyBadge } from "../components/FaultyBadge";

export function PersonDetailPage() {
  const { id } = useParams();
  const personId = Number(id);
  const qc = useQueryClient();
  const [reason, setReason] = useState("");

  const personQ = useQuery({
    queryKey: ["person", personId],
    queryFn: () => persons.get(personId),
    enabled: !Number.isNaN(personId),
  });
  const sightingsQ = useQuery({
    queryKey: ["sightings", personId],
    queryFn: () => persons.sightings(personId),
    enabled: !Number.isNaN(personId),
    refetchInterval: 5_000,
  });
  const camsQ = useQuery({ queryKey: ["cameras"], queryFn: camerasApi.list });

  const setFaulty = useMutation({
    mutationFn: (next: boolean) => persons.setFaulty(personId, next, reason || undefined),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["person", personId] });
      qc.invalidateQueries({ queryKey: ["persons"] });
    },
  });

  if (personQ.isLoading) return <div>Loading…</div>;
  if (!personQ.data)
    return (
      <div>
        Not found. <Link to="/persons" className="underline">back</Link>
      </div>
    );

  const p = personQ.data;
  const camById = new Map((camsQ.data ?? []).map((c) => [c.id, c]));

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2 text-sm text-slate-400">
        <Link to="/persons" className="hover:underline">
          ← all persons
        </Link>
      </div>

      <div className="flex gap-6 items-start">
        <div className="w-56 h-56 bg-black rounded-xl overflow-hidden border border-slate-800">
          {thumbUrl(p.face_thumb_path) || thumbUrl(p.body_thumb_path) ? (
            <img
              src={(thumbUrl(p.face_thumb_path) || thumbUrl(p.body_thumb_path))!}
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="grid place-items-center h-full text-slate-600">no image</div>
          )}
        </div>
        <div className="flex-1 space-y-3">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold font-mono">{p.public_uid}</h1>
            <FaultyBadge on={p.is_faulty} />
          </div>
          <div className="text-slate-400 text-sm space-y-0.5">
            <div>First seen: {new Date(p.first_seen_at).toLocaleString()}</div>
            <div>Last seen:  {new Date(p.last_seen_at).toLocaleString()}</div>
            <div>Sightings:  {p.sighting_count}</div>
            {p.faulty_reason && (
              <div className="text-red-300">Reason: {p.faulty_reason}</div>
            )}
          </div>

          {!p.is_faulty ? (
            <div className="flex gap-2 items-center">
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Reason (optional)"
                className="bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm w-72"
              />
              <button
                disabled={setFaulty.isPending}
                onClick={() => setFaulty.mutate(true)}
                className="bg-red-600 hover:bg-red-500 px-4 py-2 rounded font-semibold"
              >
                Mark as Faulty
              </button>
            </div>
          ) : (
            <button
              disabled={setFaulty.isPending}
              onClick={() => setFaulty.mutate(false)}
              className="bg-emerald-600 hover:bg-emerald-500 px-4 py-2 rounded font-semibold"
            >
              Unmark
            </button>
          )}
        </div>
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-2">Sightings</h2>
        <div className="rounded-xl overflow-hidden border border-slate-800">
          <table className="w-full text-sm">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="text-left p-2">When</th>
                <th className="text-left p-2">Camera</th>
                <th className="text-left p-2">Match</th>
                <th className="text-left p-2">Score</th>
                <th className="text-left p-2">Frame</th>
              </tr>
            </thead>
            <tbody>
              {sightingsQ.data?.map((s) => (
                <tr key={s.id} className="border-t border-slate-800">
                  <td className="p-2">{new Date(s.entered_at).toLocaleString()}</td>
                  <td className="p-2">
                    {s.camera_id ? camById.get(s.camera_id)?.name ?? `cam ${s.camera_id}` : "—"}
                  </td>
                  <td className="p-2">{s.match_modality ?? "—"}</td>
                  <td className="p-2">
                    {s.match_score != null ? s.match_score.toFixed(3) : "—"}
                  </td>
                  <td className="p-2">
                    {thumbUrl(s.frame_thumb) ? (
                      <a href={thumbUrl(s.frame_thumb)!} target="_blank" rel="noreferrer">
                        <img
                          src={thumbUrl(s.frame_thumb)!}
                          className="h-12 w-12 object-cover rounded"
                        />
                      </a>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))}
              {sightingsQ.data?.length === 0 && (
                <tr>
                  <td colSpan={5} className="p-4 text-center text-slate-500">
                    no sightings yet
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
