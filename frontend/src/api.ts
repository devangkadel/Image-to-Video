export interface Job {
  id: string
  video_id: string
  state: 'queued' | 'processing' | 'completed' | 'failed'
  progress: number
  error: string | null
}

export interface Video {
  id: string
  title: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  has_audio: boolean
  qualities: string[]
  codec: string | null
  mime_type: string | null
  duration_s: number | null
  image_count: number
  created_at: string
  thumbnail_url: string | null
  job: Job | null
}

export interface VideoPage {
  items: Video[]
  total: number
  page: number
  page_size: number
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

const BASE = '/api/v1'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(BASE + path, init)
  } catch {
    throw new ApiError('Cannot reach the server. Is the backend running?', 0)
  }
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') detail = body.detail
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(detail || `HTTP ${res.status}`, res.status)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const listVideos = (page: number, pageSize = 12) =>
  request<VideoPage>(`/videos?page=${page}&page_size=${pageSize}`)
export const getVideo = (id: string) => request<Video>(`/videos/${id}`)
export const getJob = (id: string) => request<Job>(`/jobs/${id}`)
export const deleteVideo = (id: string) => request<void>(`/videos/${id}`, { method: 'DELETE' })
export const uploadVideo = (files: File[], title: string) => {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  if (title.trim()) form.append('title', title.trim())
  return request<{ video_id: string; job_id: string }>('/videos', { method: 'POST', body: form })
}
export const streamUrl = (id: string, quality: string) =>
  `${BASE}/videos/${id}/stream?quality=${encodeURIComponent(quality)}`
export const thumbnailUrl = (id: string) => `${BASE}/videos/${id}/thumbnail`
