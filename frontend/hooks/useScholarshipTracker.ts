"use client";

/**
 * Browser-only storage for the scholarship profile, saved scholarships, application tracking,
 * reminder preferences and dismissed alerts. Nothing here is stored on the server.
 * (The project has no user accounts or email service yet, so alerts are in-app only.)
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import type { ScholarshipListItem, StudentProfile, TrackingStatus } from "@/types/scholarship";

const KEY = "trustpk.scholarships.v1";
const EVENT = "trustpk-scholarships-storage";

export type TrackedEntry = {
  status: TrackingStatus;
  savedAt: string;
  // Snapshot so alerts/calendar work without refetching every saved scholarship.
  name: string;
  slug: string;
  deadline: string | null;
  opening_date: string | null;
  application_status: ScholarshipListItem["application_status"];
};

type Store = {
  profile: StudentProfile | null;
  tracked: Record<string, TrackedEntry>;
  reminders: number[]; // days before deadline
  dismissed: string[]; // `${id}:${days}`
};

const EMPTY: Store = { profile: null, tracked: {}, reminders: [30, 15, 7, 3], dismissed: [] };

function read(): Store {
  if (typeof window === "undefined") return EMPTY;
  try {
    return { ...EMPTY, ...JSON.parse(window.localStorage.getItem(KEY) || "{}") };
  } catch {
    return EMPTY;
  }
}

function write(store: Store) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(store));
    window.dispatchEvent(new Event(EVENT));
  } catch {
    /* storage unavailable */
  }
}

export type DeadlineAlert = {
  key: string;
  id: number;
  name: string;
  slug: string;
  deadline: string;
  daysLeft: number;
  threshold: number;
};

export function daysUntil(iso: string, today = new Date()): number {
  const d = new Date(`${iso}T00:00:00`);
  const t = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((d.getTime() - t.getTime()) / 86_400_000);
}

export function useScholarshipTracker() {
  const [store, setStore] = useState<Store>(EMPTY);

  useEffect(() => {
    const sync = () => setStore(read());
    sync();
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  const update = useCallback((fn: (s: Store) => Store) => {
    const next = fn(read());
    setStore(next);
    write(next);
  }, []);

  const track = useCallback(
    (s: ScholarshipListItem, status: TrackingStatus = "Interested") =>
      update((st) => ({
        ...st,
        tracked: {
          ...st.tracked,
          [s.id]: {
            status,
            savedAt: st.tracked[s.id]?.savedAt ?? new Date().toISOString(),
            name: s.name,
            slug: s.slug,
            deadline: s.deadline,
            opening_date: s.opening_date,
            application_status: s.application_status,
          },
        },
      })),
    [update]
  );

  const untrack = useCallback(
    (id: number) =>
      update((st) => {
        const tracked = { ...st.tracked };
        delete tracked[id];
        return { ...st, tracked };
      }),
    [update]
  );

  const toggleSaved = useCallback(
    (s: ScholarshipListItem) => (store.tracked[s.id] ? untrack(s.id) : track(s)),
    [store.tracked, track, untrack]
  );

  /** In-app reminders: one alert per scholarship for the tightest reminder window it has entered. */
  const alerts = useMemo<DeadlineAlert[]>(() => {
    const out: DeadlineAlert[] = [];
    const thresholds = [...store.reminders].sort((a, b) => a - b);
    for (const [id, t] of Object.entries(store.tracked)) {
      if (!t.deadline || t.status === "Submitted") continue;
      const left = daysUntil(t.deadline);
      if (left < 0) continue;
      const threshold = thresholds.find((d) => left <= d);
      if (threshold === undefined) continue;
      const key = `${id}:${threshold}`;
      if (store.dismissed.includes(key)) continue;
      out.push({ key, id: Number(id), name: t.name, slug: t.slug, deadline: t.deadline, daysLeft: left, threshold });
    }
    return out.sort((a, b) => a.daysLeft - b.daysLeft);
  }, [store]);

  return {
    profile: store.profile,
    saveProfile: (profile: StudentProfile) => update((s) => ({ ...s, profile })),
    clearProfile: () => update((s) => ({ ...s, profile: null })),
    tracked: store.tracked,
    savedIds: Object.keys(store.tracked).map(Number),
    isSaved: (id: number) => Boolean(store.tracked[id]),
    track,
    untrack,
    toggleSaved,
    setStatus: (id: number, status: TrackingStatus) =>
      update((s) => (s.tracked[id] ? { ...s, tracked: { ...s.tracked, [id]: { ...s.tracked[id], status } } } : s)),
    reminders: store.reminders,
    setReminders: (reminders: number[]) => update((s) => ({ ...s, reminders })),
    alerts,
    dismissAlert: (key: string) => update((s) => ({ ...s, dismissed: [...s.dismissed, key].slice(-500) })),
  };
}
