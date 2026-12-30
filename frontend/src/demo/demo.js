// Demo mode: explore the app without an account or a server.
//
// Every answer in public/demo/data.json was recorded from the real backend, run on
// sample data for a made-up person. In demo mode, fetch() to the API is answered from
// that file, so no page or service needs to know about it. The demo is read-only.
import { API_URL } from "@/constants/api"

export const DEMO_TOKEN = "demo"
export const isDemo = () => localStorage.getItem("token") === DEMO_TOKEN

export const READ_ONLY = "This demo is read-only. Create an account to save changes."

// These POST requests only calculate something, so the recorded answer is returned.
const CALCULATIONS = ["/api/ats/analyze", "/api/ats/score", "/api/jobs/match"]
const LISTS = {
  "/api/jobs": "jobs",
  "/api/applications": "applications",
  "/api/contacts": "contacts",
}

let loading
function loadData() {
  loading ??= realFetch("/demo/data.json")
    .then((response) => {
      if (!response.ok) throw new Error("The demo could not be loaded.")
      return response.json()
    })
    .then(moveDatesToToday)
    .catch((error) => {
      loading = undefined
      throw error
    })
  return loading
}

// Shift the recorded times, so "2 minutes ago" does not turn into "8 months ago".
export function moveDatesToToday(data, now = Date.now()) {
  const shift = now - Date.parse(data.recordedAt)
  const text = JSON.stringify(data).replace(
    /\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)?/g,
    (stamp, _fraction, zone) => {
      const moved = new Date(Date.parse(zone ? stamp : `${stamp}Z`) + shift).toISOString()
      return zone ? moved : moved.replace("Z", "")
    }
  )
  return JSON.parse(text)
}

function listAnswer(data, path, query) {
  const key = LISTS[path]
  const all = data.get[path]
  const group = query.get("filter") || query.get("status") || "All"
  const sort = query.get("sort") || "newest"
  const search = (query.get("search") || "").trim().toLowerCase()
  const byId = new Map(all[key].map((item) => [item.id, item]))
  const items = (data.views[path][`${group}|${sort}`] ?? [...byId.keys()])
    .map((id) => byId.get(id))
    .filter((item) => !search || JSON.stringify(Object.values(item)).toLowerCase().includes(search))
  return { ...all, total: items.length, page: 1, [key]: items }
}

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } })

export async function demoResponse(url, method = "GET", body = null) {
  const { pathname, searchParams } = new URL(url)
  const data = await loadData()

  if (method === "GET") {
    if (LISTS[pathname]) return json(listAnswer(data, pathname, searchParams))
    if (data.files[pathname]) return realFetch(data.files[pathname])
    if (pathname === "/api/dashboard/search") {
      return json(data.search[searchParams.get("q")?.trim().toLowerCase()] ?? data.search[""])
    }
    const answer = data.get[pathname]
    return answer ? json(answer) : json({ detail: "This is not part of the demo." }, 404)
  }

  if (method === "POST" && CALCULATIONS.includes(pathname)) {
    const id = JSON.parse(body || "{}").resume_id
    return json(data.post[`${pathname}|${id}`] ?? data.post[pathname])
  }
  return json({ detail: READ_ONLY }, 403)
}

const realFetch = (...args) => originalFetch(...args)
let originalFetch = globalThis.fetch

export function installDemo() {
  originalFetch = window.fetch.bind(window)
  window.fetch = (input, init = {}) => {
    const url = typeof input === "string" ? input : (input.url ?? String(input))
    return isDemo() && url.startsWith(API_URL)
      ? demoResponse(url, init.method, init.body)
      : originalFetch(input, init)
  }
}
