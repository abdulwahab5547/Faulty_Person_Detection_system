import { Link } from "react-router-dom";
import { thumbUrl, type Person } from "../api/client";
import { FaultyBadge } from "./FaultyBadge";

export function PersonCard({ person }: { person: Person }) {
  const thumb = thumbUrl(person.face_thumb_path) ?? thumbUrl(person.body_thumb_path);
  return (
    <Link
      to={`/persons/${person.id}`}
      className={`block rounded-xl overflow-hidden border transition ${
        person.is_faulty
          ? "border-red-500/60 hover:border-red-400 bg-red-950/20"
          : "border-slate-800 hover:border-slate-600 bg-slate-900"
      }`}
    >
      <div className="aspect-square bg-black relative">
        {thumb ? (
          <img src={thumb} alt={person.public_uid} className="h-full w-full object-cover" />
        ) : (
          <div className="absolute inset-0 grid place-items-center text-slate-600">
            no image
          </div>
        )}
        <div className="absolute top-2 right-2">
          <FaultyBadge on={person.is_faulty} />
        </div>
      </div>
      <div className="p-3">
        <div className="text-xs font-mono text-slate-400 truncate">
          {person.public_uid.slice(0, 8)}
        </div>
        <div className="text-sm text-slate-300 mt-1">
          {person.sighting_count} sighting{person.sighting_count === 1 ? "" : "s"}
        </div>
        <div className="text-xs text-slate-500 mt-0.5">
          last {new Date(person.last_seen_at).toLocaleString()}
        </div>
      </div>
    </Link>
  );
}
