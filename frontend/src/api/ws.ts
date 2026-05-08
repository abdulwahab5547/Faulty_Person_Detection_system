import { useEffect, useRef } from "react";

export type WsEvent =
  | { type: "hello" }
  | { type: "ping" }
  | { type: "camera_started"; camera_id: number }
  | { type: "camera_stopped"; camera_id: number }
  | { type: "camera_error"; camera_id: number; message: string }
  | {
      type: "person_created";
      person_id: number;
      public_uid: string;
      camera_id: number;
      first_seen_at: string;
    }
  | {
      type: "person_seen";
      person_id: number;
      public_uid: string;
      camera_id: number;
      score: number;
      modality: string;
    }
  | {
      type: "faulty_alert";
      person_id: number;
      public_uid: string;
      camera_id: number;
      alert_id: number;
      score: number;
      modality: string;
      triggered_at: string;
    }
  | {
      type: "person_faulty_updated";
      person_id: number;
      public_uid: string;
      is_faulty: boolean;
    };

export function useWebSocket(onEvent: (e: WsEvent) => void) {
  const cb = useRef(onEvent);
  cb.current = onEvent;

  useEffect(() => {
    let stopped = false;
    let ws: WebSocket | null = null;
    let retry = 1000;

    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/ws`);
      ws.onmessage = (m) => {
        try {
          const e = JSON.parse(m.data) as WsEvent;
          cb.current(e);
        } catch {
          /* ignore */
        }
      };
      ws.onopen = () => {
        retry = 1000;
      };
      ws.onclose = () => {
        if (stopped) return;
        setTimeout(connect, retry);
        retry = Math.min(retry * 2, 10_000);
      };
      ws.onerror = () => ws?.close();
    };
    connect();

    return () => {
      stopped = true;
      ws?.close();
    };
  }, []);
}
