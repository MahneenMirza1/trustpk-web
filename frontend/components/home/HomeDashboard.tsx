"use client";

import { useHomeData } from "@/hooks/useHomeData";
import { HomeHero } from "./HomeHero";
import { ModuleGrid } from "./ModuleGrid";
import { OpportunityFeed } from "./OpportunityFeed";
import { PersonalPanel } from "./PersonalPanel";
import { TrustBand } from "./TrustBand";

export function HomeDashboard() {
  const { loading, reload, ...data } = useHomeData();

  return (
    <>
      <HomeHero {...data} loading={loading} reload={reload} />
      <ModuleGrid data={data} loading={loading} />
      <div className="container-page grid gap-6 pt-8 sm:pt-10 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <OpportunityFeed data={data} loading={loading} reload={reload} />
        </div>
        <div className="lg:col-span-4">
          <PersonalPanel />
        </div>
      </div>
      <TrustBand />
    </>
  );
}
