"use client";

import { useState } from "react";
import {
  EligibilityProfileModal,
  RecommendationsPanel,
  SchemeFilters,
  SchemesEmptyState,
  SchemesGrid,
  SchemesHeader,
  SchemesLoadingState,
} from "@/components/schemes";
import { useSchemes } from "@/hooks/useSchemes";
import { useBookmarks, useSchemeProfile } from "@/hooks/useSchemeStorage";

export default function SchemesPage() {
  const { bookmarkIds, isBookmarked, toggleBookmark } = useBookmarks();
  const { profile, saveProfile, clearProfile } = useSchemeProfile();
  const [profileOpen, setProfileOpen] = useState(false);

  const {
    filters,
    updateFilters,
    resetFilters,
    applyProfileLocation,
    schemes,
    total,
    totalPages,
    page,
    setPage,
    loading,
    error,
    refetch,
    filterOptions,
    locations,
    districtOptions,
    cityOptions,
  } = useSchemes(bookmarkIds);

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page space-y-8">
        <SchemesHeader
          totalActive={filterOptions?.total_active ?? 0}
          lastVerifiedAt={filterOptions?.last_verified_at ?? null}
          hasProfile={Boolean(profile)}
          onOpenProfile={() => setProfileOpen(true)}
        />

        {profile && <RecommendationsPanel profile={profile} onEditProfile={() => setProfileOpen(true)} />}

        <SchemeFilters
          filters={filters}
          filterOptions={filterOptions}
          districtOptions={districtOptions}
          cityOptions={cityOptions}
          bookmarkCount={bookmarkIds.length}
          totalResults={total}
          onChange={updateFilters}
          onReset={resetFilters}
        />

        {error && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-danger/30 bg-danger-soft p-4 text-sm font-medium text-danger">
            {error}
            <button type="button" onClick={refetch} className="font-semibold underline underline-offset-2">
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <SchemesLoadingState />
        ) : schemes.length === 0 && !error ? (
          <SchemesEmptyState bookmarkedOnly={filters.bookmarkedOnly} onReset={resetFilters} />
        ) : (
          <SchemesGrid
            schemes={schemes}
            total={total}
            page={page}
            totalPages={totalPages}
            onPageChange={(p) => {
              setPage(p);
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
            isBookmarked={isBookmarked}
            onToggleBookmark={toggleBookmark}
          />
        )}
      </div>

      <EligibilityProfileModal
        isOpen={profileOpen}
        onClose={() => setProfileOpen(false)}
        profile={profile}
        locations={locations}
        onSave={(p) => {
          saveProfile(p);
          applyProfileLocation(p);
        }}
        onClear={clearProfile}
      />
    </main>
  );
}
