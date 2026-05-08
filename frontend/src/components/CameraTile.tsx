import type { Camera } from "../api/client";
import { useState } from "react";

export function CameraTile({ camera }: { camera: Camera }) {
  const [errored, setErrored] = useState(false);
  return (
    <div className="bg-slate-900 rounded-xl overflow-hidden border border-slate-800">
      <div className="px-4 py-2 flex items-center justify-between border-b border-slate-800">
        <div className="font-semibold">
          {camera.name}
          <span className="ml-2 text-slate-500 text-sm">{camera.location ?? ""}</span>
        </div>
        <span
          className={`h-2.5 w-2.5 rounded-full ${
            errored ? "bg-red-500" : "bg-emerald-500"
          }`}
        />
      </div>
      <div className="aspect-video bg-black relative">
        {!errored ? (
          <img
            src={`/api/stream/${camera.id}`}
            className="h-full w-full object-contain"
            onError={() => setErrored(true)}
            alt={camera.name}
          />
        ) : (
          <div className="absolute inset-0 grid place-items-center text-slate-500">
            <div className="text-center">
              <div className="text-lg">camera unavailable</div>
              <button
                className="mt-2 text-sm underline"
                onClick={() => setErrored(false)}
              >
                retry
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
