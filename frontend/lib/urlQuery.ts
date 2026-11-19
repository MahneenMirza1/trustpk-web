/** Reads `?q=` from the current URL (client only). Used so homepage search links open pre-filtered. */
export function readQueryParam(name = "q"): string {
  if (typeof window === "undefined") return "";
  return (new URLSearchParams(window.location.search).get(name) ?? "").trim().slice(0, 100);
}
