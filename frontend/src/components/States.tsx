export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <p role="status" className="py-10 text-center text-slate-400">
      {label}
    </p>
  )
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="rounded-lg border border-dashed border-slate-700 py-12 text-center text-slate-400">{children}</div>
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const message = error instanceof Error ? error.message : 'Something went wrong'
  return (
    <div role="alert" className="rounded-lg border border-red-800 bg-red-950/50 p-4 text-red-200">
      <p>{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="mt-2 rounded bg-red-800 px-3 py-1 text-sm hover:bg-red-700">
          Retry
        </button>
      )}
    </div>
  )
}

export function ProgressBar({ value }: { value: number }) {
  return (
    <div
      role="progressbar"
      aria-valuenow={value}
      aria-valuemin={0}
      aria-valuemax={100}
      className="h-2 w-full overflow-hidden rounded bg-slate-800"
    >
      <div className="h-full bg-indigo-500 transition-all" style={{ width: `${value}%` }} />
    </div>
  )
}
