import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { deleteVideo, listVideos, thumbnailUrl } from '../api'
import { Empty, ErrorState, Loading, ProgressBar } from '../components/States'

export default function LibraryPage() {
  const [page, setPage] = useState(1)
  const qc = useQueryClient()
  const list = useQuery({
    queryKey: ['videos', page],
    queryFn: () => listVideos(page),
    refetchInterval: (q) =>
      q.state.data?.items.some((v) => v.status === 'queued' || v.status === 'processing') ? 2000 : false,
  })
  const del = useMutation({
    mutationFn: deleteVideo,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['videos'] }),
  })

  if (list.isPending) return <Loading />
  if (list.isError) return <ErrorState error={list.error} onRetry={() => list.refetch()} />
  const { items, total, page_size } = list.data
  const pages = Math.max(1, Math.ceil(total / page_size))

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Library</h1>
      {del.isError && <ErrorState error={del.error} />}
      {items.length === 0 ? (
        <Empty>
          No videos yet. <Link to="/" className="text-indigo-400 hover:underline">Create one</Link>.
        </Empty>
      ) : (
        <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((v) => (
            <li key={v.id} className="space-y-2 rounded-lg bg-slate-900 p-3">
              {v.status === 'completed' ? (
                <Link to={`/videos/${v.id}`}>
                  <img src={thumbnailUrl(v.id)} alt={`Thumbnail of ${v.title}`}
                    className="aspect-video w-full rounded object-cover" />
                </Link>
              ) : (
                <div className="flex aspect-video items-center justify-center rounded bg-slate-800 p-4 text-sm">
                  {v.status === 'failed' ? (
                    <span className="text-red-300">Failed: {v.job?.error ?? 'unknown error'}</span>
                  ) : (
                    <div className="w-full space-y-1">
                      <p>Generating… {v.job?.progress ?? 0}%</p>
                      <ProgressBar value={v.job?.progress ?? 0} />
                    </div>
                  )}
                </div>
              )}
              <div className="flex items-center justify-between gap-2">
                <p className="truncate font-medium">{v.title}</p>
                <button
                  aria-label={`Delete ${v.title}`}
                  disabled={v.status === 'queued' || v.status === 'processing'}
                  onClick={() => window.confirm(`Delete "${v.title}"?`) && del.mutate(v.id)}
                  className="rounded bg-red-900 px-2 py-1 text-xs hover:bg-red-800 disabled:opacity-30"
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {pages > 1 && (
        <nav className="flex items-center gap-3" aria-label="Pagination">
          <button disabled={page <= 1} onClick={() => setPage(page - 1)}
            className="rounded bg-slate-800 px-3 py-1 disabled:opacity-30">Previous</button>
          <span>Page {page} of {pages}</span>
          <button disabled={page >= pages} onClick={() => setPage(page + 1)}
            className="rounded bg-slate-800 px-3 py-1 disabled:opacity-30">Next</button>
        </nav>
      )}
    </section>
  )
}
