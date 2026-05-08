import { create } from "zustand";

export type Toast = {
  id: number;
  kind: "alert" | "info";
  title: string;
  body?: string;
};

type State = {
  toasts: Toast[];
  push: (t: Omit<Toast, "id">) => void;
  dismiss: (id: number) => void;
};

let nextId = 1;

export const useAlertsStore = create<State>((set) => ({
  toasts: [],
  push: (t) =>
    set((s) => ({
      toasts: [...s.toasts, { id: nextId++, ...t }].slice(-5),
    })),
  dismiss: (id) =>
    set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));
