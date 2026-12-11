import { useMutation } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { uploadVideo } from '../api'
import ImagePicker, { type PickedImage } from '../components/ImagePicker'
import JobStatus from '../components/JobStatus'
import { ErrorState } from '../components/States'

const MAX_FILES = 10
const ALLOWED = ['image/jpeg', 'image/png', 'image/webp']

export default function UploadPage() {
  const [images, setImages] = useState<PickedImage[]>([])
  const [title, setTitle] = useState('')
  const [notice, setNotice] = useState<string | null>(null)
  const nextId = useRef(0)
  const upload = useMutation({ mutationFn: () => uploadVideo(images.map((i) => i.file), title) })

  function add(files: File[]) {
    const ok = files.filter((f) => ALLOWED.includes(f.type))
    const skipped = files.length - ok.length
    const room = MAX_FILES - images.length
    const take = ok.slice(0, Math.max(0, room))
    const msgs = []
    if (skipped) msgs.push(`${skipped} file(s) skipped: only JPEG, PNG and WebP are supported.`)
    if (ok.length > take.length) msgs.push(`Maximum ${MAX_FILES} images.`)
    setNotice(msgs.join(' ') || null)
    setImages((cur) => [
      ...cur,
      ...take.map((file) => ({ id: nextId.current++, file, url: URL.createObjectURL(file) })),
    ])
  }

  function move(i: number, delta: -1 | 1) {
    setImages((cur) => {
      const next = [...cur]
      ;[next[i], next[i + delta]] = [next[i + delta], next[i]]
      return next
    })
  }

  if (upload.data) {
    return (
      <section className="space-y-4">
        <h1 className="text-2xl font-semibold">Your video</h1>
        <JobStatus jobId={upload.data.job_id} videoId={upload.data.video_id} />
        <button
          onClick={() => {
            upload.reset()
            setImages([])
            setTitle('')
          }}
          className="rounded bg-slate-800 px-3 py-1 text-sm hover:bg-slate-700"
        >
          Create another
        </button>
      </section>
    )
  }

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Create a video</h1>
      <ImagePicker
        images={images}
        onAdd={add}
        onMove={move}
        onRemove={(i) => setImages((cur) => cur.filter((_, idx) => idx !== i))}
      />
      {notice && <p className="text-sm text-amber-300">{notice}</p>}
      {upload.isError && <ErrorState error={upload.error} />}
      <div className="flex items-center gap-3">
        <input
          aria-label="Title"
          placeholder="Title (optional)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="rounded bg-slate-800 px-3 py-2"
        />
        <button
          disabled={images.length === 0 || upload.isPending}
          onClick={() => upload.mutate()}
          className="rounded bg-indigo-600 px-4 py-2 font-medium hover:bg-indigo-500 disabled:opacity-40"
        >
          {upload.isPending ? 'Uploading…' : 'Generate video'}
        </button>
      </div>
    </section>
  )
}
