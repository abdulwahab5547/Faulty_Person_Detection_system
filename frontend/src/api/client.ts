import axios from "axios";

export const api = axios.create({ baseURL: "/api" });

export type Camera = {
  id: number;
  name: string;
  source_url: string;
  location: string | null;
  is_active: boolean;
  created_at: string;
};

export type Person = {
  id: number;
  public_uid: string;
  first_seen_at: string;
  last_seen_at: string;
  first_seen_camera: number | null;
  is_faulty: boolean;
  faulty_reason: string | null;
  faulty_marked_at: string | null;
  face_thumb_path: string | null;
  body_thumb_path: string | null;
  sighting_count: number;
};

export type Sighting = {
  id: number;
  person_id: number;
  camera_id: number | null;
  entered_at: string;
  exited_at: string | null;
  track_id: number | null;
  frame_thumb: string | null;
  match_score: number | null;
  match_modality: string | null;
};

export type Alert = {
  id: number;
  person_id: number;
  sighting_id: number | null;
  triggered_at: string;
  acknowledged: boolean;
  ack_at: string | null;
};

export const cameras = {
  list: () => api.get<Camera[]>("/cameras").then((r) => r.data),
};

export const persons = {
  list: (faulty_only = false, limit = 100) =>
    api
      .get<Person[]>("/persons", { params: { faulty_only, limit } })
      .then((r) => r.data),
  get: (id: number) => api.get<Person>(`/persons/${id}`).then((r) => r.data),
  sightings: (id: number) =>
    api.get<Sighting[]>(`/persons/${id}/sightings`).then((r) => r.data),
  setFaulty: (id: number, is_faulty: boolean, faulty_reason?: string) =>
    api
      .patch<Person>(`/persons/${id}/faulty`, { is_faulty, faulty_reason })
      .then((r) => r.data),
  stats: () =>
    api
      .get<{ total_persons: number; faulty_persons: number; total_sightings: number }>(
        "/persons/stats/summary"
      )
      .then((r) => r.data),
};

export const alerts = {
  list: (unack_only = false) =>
    api.get<Alert[]>("/alerts", { params: { unack_only } }).then((r) => r.data),
  ack: (id: number) => api.post<Alert>(`/alerts/${id}/ack`).then((r) => r.data),
};

export function thumbUrl(absPath: string | null): string | null {
  if (!absPath) return null;
  // Backend stores absolute filesystem paths; map them to /storage/<filename>.
  // The ingest pipeline saves into <storage_dir>/{faces,bodies,sightings}/<file>.
  const norm = absPath.replace(/\\/g, "/");
  const idx = norm.indexOf("/storage/");
  if (idx >= 0) return norm.slice(idx);
  // Fallback: try last two segments — e.g. "faces/abc.jpg"
  const parts = norm.split("/");
  return `/storage/${parts.slice(-2).join("/")}`;
}
