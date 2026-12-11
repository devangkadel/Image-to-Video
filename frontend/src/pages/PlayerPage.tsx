import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { getVideo } from '../api'
import { ErrorState, Loading } from '../components/States'
import VideoPlayer from '../components/VideoPlayer'

export default function PlayerPage() {
  const { id = '' } = useParams()
  const q = useQuery({ queryKey: ['video', id], queryFn: () => getVideo(id) })
  if (q.isPending) return <Loading />
  if (q.isError) return <ErrorState error={q.error} onRetry={() => q.refetch()} />
  const v = q.data
  return (
    <section className="space-y-4">
      <Link to="/library" className="text-indigo-400 hover:underline">← Library</Link>
      <h1 className="text-2xl font-semibold">{v.title}</h1>
      {v.status === 'completed' && v.qualities.length > 0 ? (
        <VideoPlayer videoId={v.id} qualities={v.qualities} />
      ) : (
        <ErrorState error={new Error(v.status === 'failed' ? `Generation failed: ${v.job?.error ?? ''}` : 'This video is not ready yet.')} />
      )}
    </section>
  )
}
