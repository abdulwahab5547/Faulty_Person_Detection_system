export function FaultyBadge({ on }: { on: boolean }) {
  if (!on) {
    return (
      <span className="inline-block text-xs px-2 py-0.5 rounded-full bg-emerald-700/40 border border-emerald-500/40 text-emerald-200">
        Clear
      </span>
    );
  }
  return (
    <span className="inline-block text-xs px-2 py-0.5 rounded-full bg-red-700/60 border border-red-500/60 text-white animate-pulse">
      Faulty
    </span>
  );
}
