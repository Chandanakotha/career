// Resume Management API layer.
// Components must call this service — never fetch() directly.
import {
  RESUME_ENDPOINTS,
  MAX_FILE_SIZE,
  ALLOWED_EXTENSIONS,
} from "@/constants/api"
import { isDemo, READ_ONLY } from "@/demo/demo"

function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function handleJson(response) {
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data?.detail
    const message =
      typeof detail === "string"
        ? detail
        : "Something went wrong. Please try again."
    throw new Error(message)
  }
  return data
}

async function ensureOkBlob(response, fallback) {
  if (!response.ok) {
    // Error bodies are JSON even on the file endpoints.
    const data = await response.json().catch(() => ({}))
    throw new Error(
      typeof data?.detail === "string" ? data.detail : fallback
    )
  }
  return response.blob()
}

// Upload/replace use XHR so we can report real upload progress (fetch cannot).
function xhrSend(method, url, formData, onProgress) {
  if (isDemo()) return Promise.reject(new Error(READ_ONLY))
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open(method, url)
    const token = localStorage.getItem("token")
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`)

    if (onProgress) {
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          onProgress(Math.round((event.loaded / event.total) * 100))
        }
      }
    }

    xhr.onload = () => {
      let data = {}
      try {
        data = JSON.parse(xhr.responseText || "{}")
      } catch {
        // keep the default empty object on malformed JSON
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(data)
      } else {
        reject(
          new Error(
            typeof data?.detail === "string"
              ? data.detail
              : "Upload failed. Please try again."
          )
        )
      }
    }
    xhr.onerror = () =>
      reject(new Error("Network error. Please check your connection and try again."))
    xhr.onabort = () => reject(new Error("Upload cancelled."))
    xhr.send(formData)
  })
}

/**
 * Client-side pre-validation so obvious errors are caught before hitting the
 * network. The backend performs the authoritative validation.
 * Returns an error message string, or null if the file is valid.
 */
export function validateResumeFile(file) {
  if (!file) return "Please select a file to upload."
  const ext = file.name.split(".").pop()?.toLowerCase() || ""
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return "Unsupported file type. Only PDF (.pdf) and Word (.docx) files are allowed."
  }
  if (file.size > MAX_FILE_SIZE) {
    return "File is too large. Maximum allowed size is 10 MB."
  }
  if (file.size === 0) {
    return "The selected file is empty."
  }
  return null
}

export const resumeService = {
  // GET /api/resume?search=
  async list(search) {
    const url = new URL(RESUME_ENDPOINTS.base)
    if (search) url.searchParams.set("search", search)
    const response = await fetch(url.toString(), { headers: authHeaders() })
    return handleJson(response)
  },

  // GET /api/resume/{id}
  async get(id) {
    const response = await fetch(RESUME_ENDPOINTS.byId(id), {
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // POST /api/resume/upload  (multipart)
  async upload(file, { resumeName, onProgress } = {}) {
    const formData = new FormData()
    formData.append("file", file)
    if (resumeName) formData.append("resume_name", resumeName)
    return xhrSend("POST", RESUME_ENDPOINTS.upload, formData, onProgress)
  },

  // PUT /api/resume/{id}/file  (multipart — replace the underlying file)
  async replace(id, file, { onProgress } = {}) {
    const formData = new FormData()
    formData.append("file", file)
    return xhrSend("PUT", RESUME_ENDPOINTS.file(id), formData, onProgress)
  },

  // PUT /api/resume/{id}  (rename)
  async rename(id, resumeName) {
    const response = await fetch(RESUME_ENDPOINTS.byId(id), {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ resume_name: resumeName }),
    })
    return handleJson(response)
  },

  // PATCH /api/resume/{id}/active
  async setActive(id) {
    const response = await fetch(RESUME_ENDPOINTS.active(id), {
      method: "PATCH",
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // DELETE /api/resume/{id}
  async remove(id) {
    const response = await fetch(RESUME_ENDPOINTS.byId(id), {
      method: "DELETE",
      headers: authHeaders(),
    })
    return handleJson(response)
  },

  // GET /api/resume/preview/{id} -> object URL for in-browser preview.
  // Caller is responsible for revoking the returned url.
  async getPreview(id) {
    const response = await fetch(RESUME_ENDPOINTS.preview(id), {
      headers: authHeaders(),
    })
    const blob = await ensureOkBlob(response, "Unable to load the resume preview.")
    return { url: URL.createObjectURL(blob), type: blob.type, blob }
  },

  // GET /api/resume/download/{id} -> triggers a browser download.
  async download(id, filename = "resume") {
    const response = await fetch(RESUME_ENDPOINTS.download(id), {
      headers: authHeaders(),
    })
    const blob = await ensureOkBlob(response, "Unable to download the resume.")
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement("a")
    anchor.href = url
    anchor.download = filename
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
  },
}

export default resumeService
