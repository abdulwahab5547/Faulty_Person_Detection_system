import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { persons } from "../api/client";
import { PersonCard } from "../components/PersonCard";

export function PersonsPage() {
  const [faultyOnly, setFaultyOnly] = useState(false);
  const q = useQuery({
    queryKey: ["persons", faultyOnly],
    queryFn: () => persons.list(faultyOnly, 200),
    refetchInterval: 5_000,
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Persons</h1>
        <label className="text-sm flex items-center gap-2">
          <input
            type="checkbox"
            checked={faultyOnly}
            onChange={(e) => setFaultyOnly(e.target.checked)}
          />
          Faulty only
        </label>
      </div>

      {q.isLoading && <div>Loading…</div>}
      {q.data?.length === 0 && (
        <div className="text-slate-400">No persons detected yet.</div>
      )}
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
        {q.data?.map((p) => <PersonCard key={p.id} person={p} />)}
      </div>
    </div>
  );
}
