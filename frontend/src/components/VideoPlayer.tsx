import { useEffect, useRef, useState } from 'react'
import { streamUrl } from '../api'

const MUTE_KEY = 'muted'
const DEFAULT_QUALITY = '720p'

interface Props {
  videoId: string
  qualities: string[]
}

export default function VideoPlayer({ videoId, qualities }: Props) {
  const ref = useRef<HTMLVideoElement>(null)
  const resume = useRef<{ time: number; playing: boolean } | null>(null)
  const [quality, setQuality] = useState(
    qualities.includes(DEFAULT_QUALITY) ? DEFAULT_QUALITY : qualities[0],
  )
  const [muted, setMuted] = useState(() => localStorage.getItem(MUTE_KEY) === 'true')

  useEffect(() => {
    if (ref.current) ref.current.muted = muted
    localStorage.setItem(MUTE_KEY, String(muted))
  }, [muted])

  function changeQuality(next: string) {
    const el = ref.current
    if (el) resume.current = { time: el.currentTime, playing: !el.paused }
    setQuality(next)
  }

  function onLoadedMetadata() {
    const el = ref.current
    const r = resume.current
    if (!el) return
    el.muted = muted
    if (r) {
      el.currentTime = r.time
      if (r.playing) void el.play()?.catch(() => {})
      resume.current = null
    }
  }

  return (
    <div className="space-y-2">
      <video
        ref={ref}
        data-testid="video"
        src={streamUrl(videoId, quality)}
        controls
        playsInline
        preload="metadata"
        onLoadedMetadata={onLoadedMetadata}
        className="aspect-video w-full rounded-lg bg-black"
      />
      <div className="flex items-center gap-3">
        <label className="flex items-center gap-2 text-sm text-slate-300">
          Quality
          <select
            aria-label="Quality"
            value={quality}
            onChange={(e) => changeQuality(e.target.value)}
            className="rounded bg-slate-800 px-2 py-1"
          >
            {qualities.map((q) => (
              <option key={q} value={q}>
                {q}
              </option>
            ))}
          </select>
        </label>
        <button
          onClick={() => setMuted((m) => !m)}
          aria-pressed={muted}
          className="rounded bg-slate-800 px-3 py-1 text-sm hover:bg-slate-700"
        >
          {muted ? 'Unmute' : 'Mute'}
        </button>
      </div>
    </div>
  )
}
