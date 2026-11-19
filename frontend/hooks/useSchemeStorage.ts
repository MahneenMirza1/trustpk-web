"use client";

/**
 * Browser-only persistence for scheme bookmarks and the eligibility profile.
 * Nothing here is sent to the server except when the user runs an eligibility check.
 */

import { useCallback, useEffect, useState } from "react";
import type { SchemeProfile } from "@/types/scheme";

const BOOKMARKS_KEY = "trustpk.schemes.bookmarks";
const PROFILE_KEY = "trustpk.schemes.profile";
const SYNC_EVENT = "trustpk-schemes-storage";

function read<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
    window.dispatchEvent(new Event(SYNC_EVENT));
  } catch {
    /* storage full or disabled — feature degrades gracefully */
  }
}

function useStoredValue<T>(key: string, fallback: T) {
  const [value, setValue] = useState<T>(fallback);

  useEffect(() => {
    const sync = () => setValue(read(key, fallback));
    sync();
    window.addEventListener(SYNC_EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(SYNC_EVENT, sync);
      window.removeEventListener("storage", sync);
    };
    // fallback is a constant per call site
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  const update = useCallback(
    (next: T) => {
      setValue(next);
      write(key, next);
    },
    [key]
  );

  return [value, update] as const;
}

export function useBookmarks() {
  const [ids, setIds] = useStoredValue<number[]>(BOOKMARKS_KEY, []);
  const isBookmarked = useCallback((id: number) => ids.includes(id), [ids]);
  const toggle = useCallback(
    (id: number) => setIds(ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]),
    [ids, setIds]
  );
  return { bookmarkIds: ids, isBookmarked, toggleBookmark: toggle };
}

export function useSchemeProfile() {
  const [profile, setProfile] = useStoredValue<SchemeProfile | null>(PROFILE_KEY, null);
  const clearProfile = useCallback(() => {
    try {
      window.localStorage.removeItem(PROFILE_KEY);
      window.dispatchEvent(new Event(SYNC_EVENT));
    } catch {
      /* ignore */
    }
  }, []);
  return { profile, saveProfile: setProfile, clearProfile };
}
