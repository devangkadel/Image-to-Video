import { useRef, useState } from 'react'

export interface PickedImage {
  id: number
  file: File
  url: string
}

interface Props {
  images: PickedImage[]
  onAdd: (files: File[]) => void
  onMove: (index: number, delta: -1 | 1) => void
  onRemove: (index: number) => void
}

export default function ImagePicker({ images, onAdd, onMove, onRemove }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)

  return (
    <div className="space-y-4">
      <div
        data-testid="dropzone"
        onDragOver={(e) => {
          e.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setOver(false)
          onAdd(Array.from(e.dataTransfer.files))
        }}
        onClick={() => input.current?.click()}
        className={`cursor-pointer rounded-lg border-2 border-dashed p-10 text-center ${
          over ? 'border-indigo-400 bg-indigo-950/40' : 'border-slate-700'
        }`}
      >
        <p>Drag &amp; drop images here, or click to choose</p>
        <p className="text-sm text-slate-500">JPEG, PNG or WebP</p>
        <input
          ref={input}
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp"
          aria-label="Choose images"
          className="hidden"
          onClick={(e) => e.stopPropagation()}
          onChange={(e) => {
            onAdd(Array.from(e.target.files ?? []))
            e.target.value = ''
          }}
        />
      </div>
      {images.length > 0 && (
        <ol className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {images.map((img, i) => (
            <li key={img.id} className="space-y-1 rounded-lg bg-slate-900 p-2">
              <img src={img.url} alt={img.file.name} className="aspect-video w-full rounded object-cover" />
              <p className="truncate text-xs text-slate-400">
                {i + 1}. {img.file.name}
              </p>
              <div className="flex gap-1 text-xs">
                <button aria-label={`Move ${img.file.name} earlier`} disabled={i === 0}
                  onClick={() => onMove(i, -1)} className="rounded bg-slate-800 px-2 py-1 disabled:opacity-30">
                  ←
                </button>
                <button aria-label={`Move ${img.file.name} later`} disabled={i === images.length - 1}
                  onClick={() => onMove(i, 1)} className="rounded bg-slate-800 px-2 py-1 disabled:opacity-30">
                  →
                </button>
                <button aria-label={`Remove ${img.file.name}`} onClick={() => onRemove(i)}
                  className="ml-auto rounded bg-red-900 px-2 py-1">
                  ✕
                </button>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
