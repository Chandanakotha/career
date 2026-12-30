import { readFileSync } from "node:fs"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { API_URL } from "@/constants/api"
import { DEMO_TOKEN, installDemo, moveDatesToToday } from "./demo"

const data = JSON.parse(readFileSync("public/demo/data.json", "utf8"))
const server = vi.fn(async (url) =>
  url === "/demo/data.json" ? new Response(JSON.stringify(data)) : new Response("from the server")
)

const call = async (path, init) => {
  const response = await window.fetch(API_URL + path, init)
  return { status: response.status, body: await response.json() }
}

describe("demo mode", () => {
  // The shared test setup replaces fetch before every test, so this comes after it.
  beforeEach(() => {
    window.fetch = server
    installDemo()
    localStorage.setItem("token", DEMO_TOKEN)
  })

  it("leaves normal users alone", async () => {
    localStorage.setItem("token", "a-real-token")
    const response = await window.fetch(`${API_URL}/api/jobs`)
    expect(await response.text()).toBe("from the server")
  })

  it("logs in as the sample person", async () => {
    expect((await call("/api/auth/me")).body.full_name).toBe("Asha Rao")
  })

  it("sorts and filters jobs like the backend did", async () => {
    const all = (await call("/api/jobs?sort=score_desc")).body
    const recommended = (await call("/api/jobs?sort=score_desc&filter=recommended")).body
    expect(all.total).toBe(5)
    expect(all.jobs[0].company_name).toBe("Fabrikam")
    expect(recommended.total).toBeLessThan(all.total)
  })

  it("searches", async () => {
    const { body } = await call("/api/jobs?search=JAVA%20engineer")
    expect(body.jobs.map((job) => job.company_name)).toEqual(["Woodgrove Systems"])
  })

  it("does not save changes", async () => {
    const { status, body } = await call("/api/jobs/1", { method: "DELETE" })
    expect(status).toBe(403)
    expect(body.detail).toMatch(/read-only/)
  })

  it("moves recorded times forward", () => {
    const moved = moveDatesToToday(
      { recordedAt: "2026-01-01T00:00:00Z", a: "2025-12-31T23:00:00Z", b: "2025-12-31T23:00:00", c: "2024" },
      Date.parse("2026-03-01T00:00:00Z")
    )
    expect(moved).toMatchObject({ a: "2026-02-28T23:00:00.000Z", b: "2026-02-28T23:00:00.000", c: "2024" })
  })
})
