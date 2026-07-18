// Shared definition of the analytics filter set (Stage 14).
//
// Lives outside the components so the filter drawer and the API service agree on
// one thing: which values mean "not filtering". The backend treats an absent
// query param as unfiltered, so those values are simply never sent.

export const EMPTY_FILTERS = {
  start_date: "",
  end_date: "",
  company: "",
  job_title: "",
  status: "All",
  min_match: "any",
  min_ats: "any",
  email_status: "All",
}

// "All"/"any" are the select placeholders; "" is an untouched text or date input.
const UNSET = new Set(["", "All", "any", null, undefined])

export function isUnset(value) {
  return UNSET.has(value)
}

/** How many filters the user has actually set (drives the "N applied" badge). */
export function countActiveFilters(filters = {}) {
  return Object.values(filters).filter((v) => !isUnset(v)).length
}

/** Drop unset values so only real filters reach the API. */
export function toQueryParams(filters = {}) {
  return Object.fromEntries(Object.entries(filters).filter(([, v]) => !isUnset(v)))
}
