"use client";

import { useCallback, useEffect, useState } from "react";
import { getJobs } from "@/services/jobsApi";
import { getSchemes } from "@/services/schemesApi";
import { getScholarshipStats } from "@/services/scholarshipsApi";
import { getUniversities } from "@/services/universitiesApi";
import type { GovernmentJobListItem } from "@/types/job";
import type { SchemeListItem } from "@/types/scheme";
import type { ScholarshipDashboardStats } from "@/types/scholarship";

/** One module's slice of homepage data. `null` data + `error` means that module's API failed. */
export type Slice<T> = { data: T | null; error: boolean };

export type HomeData = {
  scholarships: Slice<ScholarshipDashboardStats>;
  jobs: Slice<{ total: number; closingSoon: number; latest: GovernmentJobListItem[] }>;
  schemes: Slice<{ total: number; open: number; openItems: SchemeListItem[] }>;
  universities: Slice<{ total: number; hecFlagged: number }>;
};

const empty = { data: null, error: false };

function settle<T>(r: PromiseSettledResult<T>): Slice<T> {
  return r.status === "fulfilled" ? { data: r.value, error: false } : { data: null, error: true };
}

/**
 * Live, read-only summaries from every module API, fetched in parallel.
 * A failing module never blocks the others.
 */
export function useHomeData() {
  const [data, setData] = useState<HomeData>({ scholarships: empty, jobs: empty, schemes: empty, universities: empty });
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const [sch, jobs, closing, schemes, openSchemes, unis] = await Promise.allSettled([
      getScholarshipStats(),
      getJobs({ page_size: 6 }),
      getJobs({ status: "Closing Soon", page_size: 1 }),
      getSchemes({ page_size: 1 }),
      getSchemes({ application_status: "Open", sort: "deadline", page_size: 6 }),
      getUniversities(),
    ]);
    setData({
      scholarships: settle(sch),
      jobs:
        jobs.status === "fulfilled"
          ? {
              data: {
                total: jobs.value.total,
                closingSoon: closing.status === "fulfilled" ? closing.value.total : 0,
                latest: jobs.value.items,
              },
              error: false,
            }
          : { data: null, error: true },
      schemes:
        schemes.status === "fulfilled"
          ? {
              data: {
                total: schemes.value.total,
                open: openSchemes.status === "fulfilled" ? openSchemes.value.total : 0,
                openItems: openSchemes.status === "fulfilled" ? openSchemes.value.items : [],
              },
              error: false,
            }
          : { data: null, error: true },
      universities:
        unis.status === "fulfilled"
          ? {
              data: {
                total: unis.value.length,
                hecFlagged: unis.value.filter((u) => /not recogni[sz]ed/i.test(u.hec_recognition_status)).length,
              },
              error: false,
            }
          : { data: null, error: true },
    });
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return { ...data, loading, reload: load };
}
