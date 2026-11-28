"use client";

import {
  AlertCircle,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  Compass,
  Info,
  Layers,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { use, useState } from "react";
import { Button } from "@/components/common/Button";
import {
  AskUniversityAI,
  DepartmentProgramHierarchy,
  DepartmentProgramSearch,
  OfficialLinks,
  ProgramDetailView,
  RecognitionStatus,
  UniversityHeaderCompact,
  VerificationSummary,
} from "@/components/universities";
import { useUniversityDetail } from "@/hooks/useUniversityDetail";
import type { ProgramData } from "@/types/university";

type PageProps = {
  params: Promise<{ id: string }>;
};

export default function UniversityDetailPage({ params }: PageProps) {
  const { id } = use(params);
  const {
    university, loading, error, reload,
    search, setSearch, department, setDepartment, degree, setDegree, resetFilters,
    departments, filteredDepartments, matchingProgramCount,
    selectedProgram, setSelectedProgram,
  } = useUniversityDetail(id);

  // Campus facilities, HEC profile and the AI assistant are collapsed by default.
  const [showCampusInfo, setShowCampusInfo] = useState(false);

  function handleSelectProgram(program: ProgramData) {
    setSelectedProgram(program);
    document.getElementById(`program-detail-${program.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-page py-12">
        <div className="container-page flex flex-col items-center justify-center py-24 text-center">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-brand-600 border-t-transparent" />
          <p className="mt-4 text-sm font-semibold text-ink-muted">
            Verifying department records, merit cutoffs, and programs...
          </p>
        </div>
      </main>
    );
  }

  if (error || !university) {
    return (
      <main className="min-h-screen bg-page py-12">
        <div className="container-page max-w-xl py-16 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-danger-soft text-danger">
            <AlertCircle className="h-8 w-8" />
          </div>
          <h1 className="mt-4 text-2xl font-bold text-navy">
            University Not Found
          </h1>
          <p className="mt-2 text-sm text-ink-muted">
            {error ||
              "The requested university profile could not be verified in the TrustPK database."}
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Button href="/universities" variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4" />
              Back to Universities
            </Button>
            <Button onClick={reload} variant="primary" size="sm">
              <RefreshCw className="h-4 w-4" />
              Try Again
            </Button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page max-w-6xl space-y-8">
        {/* Navigation Breadcrumb */}
        <div className="flex items-center justify-between">
          <Link
            href="/universities"
            className="inline-flex items-center gap-2 text-xs font-semibold text-ink-muted hover:text-brand-700 transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Universities Directory
          </Link>

          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 border border-emerald-200/60">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            Official Department Data
          </span>
        </div>

        {/* 1. Concise University Header */}
        <UniversityHeaderCompact university={university} />

        {/* 2. Prominent Department / Program Search Section */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl sm:text-2xl font-black text-navy tracking-tight">
                Academic Departments & Programs
              </h2>
              <p className="text-xs sm:text-sm text-ink-muted mt-0.5">
                Search programs by name or department to view closing merit,
                deadlines, and accreditation.
              </p>
            </div>
          </div>

          <DepartmentProgramSearch
            search={search}
            onSearchChange={setSearch}
            selectedDepartment={department}
            onDepartmentChange={setDepartment}
            departments={departments}
            selectedDegree={degree}
            onDegreeChange={setDegree}
            totalProgramsCount={matchingProgramCount}
            totalDepartmentsCount={filteredDepartments.length}
            onClear={resetFilters}
          />
        </div>

        {/* 3. Selected Program Detailed Information View */}
        {selectedProgram ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-brand-800 flex items-center gap-1.5">
                <Layers className="h-4 w-4 text-brand-600" />
                Active Program Details
              </span>
              <span className="text-xs text-ink-muted">
                Click any program below to switch view
              </span>
            </div>

            <ProgramDetailView
              program={selectedProgram}
              universityName={university.name}
              universityId={university.id}
            />
          </div>
        ) : null}

        {/* 4. Structured Department & Program Hierarchy */}
        <div className="space-y-4">
          <div className="flex items-center justify-between border-b border-surface-border pb-3">
            <h3 className="font-bold text-navy text-lg flex items-center gap-2">
              <Compass className="h-5 w-5 text-brand-600" />
              Browse Departments & Degree Offerings
            </h3>
            <span className="text-xs text-ink-muted">
              Select a program to view its admission profile
            </span>
          </div>

          <DepartmentProgramHierarchy
            departments={filteredDepartments}
            selectedProgram={selectedProgram}
            onSelectProgram={handleSelectProgram}
            searchQuery={search}
            onResetSearch={resetFilters}
          />
        </div>

        {/* 5. Collapsible Secondary Information (Campus Facilities, HEC Profile & AI) */}
        <div className="rounded-3xl border border-surface-border bg-white p-6 shadow-soft">
          <button
            type="button"
            onClick={() => setShowCampusInfo(!showCampusInfo)}
            className="flex w-full items-center justify-between text-left"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
                <Info className="h-5 w-5" />
              </div>
              <div>
                <h3 className="font-bold text-navy text-base sm:text-lg">
                  Campus Facilities, HEC Profile & AI Assistant
                </h3>
                <p className="text-xs text-ink-muted">
                  View campus route transport, official HEC charter verification,
                  or ask questions.
                </p>
              </div>
            </div>

            <span className="rounded-full bg-surface-muted p-2 text-ink-muted hover:text-navy transition-colors">
              {showCampusInfo ? (
                <ChevronUp className="h-5 w-5" />
              ) : (
                <ChevronDown className="h-5 w-5" />
              )}
            </span>
          </button>

          {showCampusInfo && (
            <div className="mt-8 space-y-8 border-t border-surface-border pt-6">
              {/* HEC Recognition Status */}
              <RecognitionStatus
                status={university.hec_recognition_status}
                sourceUrl={university.hec_source_url}
                lastVerified={university.hec_last_verified}
                tier={university.hec_tier}
                advisoryNote={university.hec_advisory_note}
              />

              {/* Official Gateway & Campus Portals */}
              <OfficialLinks
                website={university.website}
                admissionPortal={university.admission_portal_url}
                hecSource={university.hec_source_url}
                routePortal={university.route_portal_url}
                routeCharges={university.route_charges}
              />

              {/* Verification Summary */}
              <VerificationSummary
                records={university.verification_records}
                lastChecked={university.hec_last_verified}
              />

              {/* Ask University AI */}
              <AskUniversityAI
                universityId={university.id}
                universityName={university.name}
                admissionPortalUrl={university.admission_portal_url}
              />
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
