"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { getUniversityDetail } from "@/services/universitiesApi";
import type { DepartmentPrograms, ProgramData, UniversityDetail } from "@/types/university";

const GENERAL_FACULTY = "General Faculty";
const ALL = "All";

// Filler words ignored in programme searches ("department of computer science" -> "computer science").
const STOP_WORDS = new Set([
  "department", "departments", "dept", "school", "schools", "faculty", "faculties", "program", "programs",
  "degree", "degrees", "of", "and", "in", "the", "for", "at",
]);

/** True if the programme's name, department, degree, test or accreditation matches every meaningful search word. */
function matchesProgramSearch(program: ProgramData, query: string): boolean {
  const text = [
    program.name,
    program.department || GENERAL_FACULTY,
    program.degree_level,
    program.admission_test,
    program.accreditation_body,
  ].map((v) => (v || "").toLowerCase()).join(" ");
  if (text.includes(query)) return true;

  const words = query.split(/\s+/).filter(Boolean);
  const meaningful = words.filter((w) => !STOP_WORDS.has(w));
  return (meaningful.length > 0 ? meaningful : words).every((w) => text.includes(w));
}

/** Loads one university and filters its programmes by search text, department and degree. */
export function useUniversityDetail(universityId: string) {
  const [university, setUniversity] = useState<UniversityDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState(ALL);
  const [degree, setDegree] = useState(ALL);
  const [selectedProgram, setSelectedProgram] = useState<ProgramData | null>(null);

  const reload = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const data = await getUniversityDetail(universityId);
      setUniversity(data);
      setSelectedProgram(data.programs?.[0] ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load university details.");
    } finally {
      setLoading(false);
    }
  }, [universityId]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const departments = useMemo(() => {
    if (!university) return [];
    if (university.departments?.length) return university.departments.map((d) => d.department);
    return Array.from(new Set(university.programs.map((p) => p.department || GENERAL_FACULTY))).sort();
  }, [university]);

  /** Matching programmes grouped by department, departments in alphabetical order. */
  const filteredDepartments: DepartmentPrograms[] = useMemo(() => {
    if (!university) return [];
    const query = search.trim().toLowerCase();
    const dept = department.trim().toLowerCase();
    const deg = degree.trim().toLowerCase();

    const byDepartment = new Map<string, ProgramData[]>();
    for (const program of university.programs) {
      const name = (program.name || "").toLowerCase();
      const programDept = program.department || GENERAL_FACULTY;
      const programDegree = (program.degree_level || "").toLowerCase();
      if (deg !== "all" && !programDegree.includes(deg) && !name.includes(deg)) continue;
      if (dept !== "all" && programDept.toLowerCase() !== dept) continue;
      if (query && !matchesProgramSearch(program, query)) continue;
      byDepartment.set(programDept, [...(byDepartment.get(programDept) ?? []), program]);
    }
    return Array.from(byDepartment, ([name, programs]) => ({
      department: name,
      programs_count: programs.length,
      programs,
    })).sort((a, b) => a.department.localeCompare(b.department));
  }, [university, search, department, degree]);

  const matchingProgramCount = useMemo(
    () => filteredDepartments.reduce((sum, d) => sum + d.programs.length, 0),
    [filteredDepartments]
  );

  // Keep the selected programme visible: switch to the first match when filters hide it.
  useEffect(() => {
    const visible = filteredDepartments.flatMap((d) => d.programs);
    if (visible.length === 0) {
      setSelectedProgram(null);
    } else if (!selectedProgram || !visible.some((p) => p.id === selectedProgram.id)) {
      setSelectedProgram(visible[0]);
    }
  }, [filteredDepartments, selectedProgram]);

  const resetFilters = useCallback(() => {
    setSearch("");
    setDepartment(ALL);
    setDegree(ALL);
  }, []);

  return {
    university, loading, error, reload,
    search, setSearch, department, setDepartment, degree, setDegree, resetFilters,
    departments, filteredDepartments, matchingProgramCount,
    selectedProgram, setSelectedProgram,
  };
}
