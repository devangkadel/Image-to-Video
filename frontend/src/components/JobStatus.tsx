import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getJob, getVideo } from '../api'
import VideoPlayer from './VideoPlayer'
import { ErrorState, Loading, ProgressBar } from './States'

export default function JobStatus({ jobId, videoId }: { jobId: string; videoId: string }) {
  const job = useQuery({
    queryKey: ['job', jobId],
    queryFn: () => getJob(jobId),
    refetchInterval: (q) => (q.state.data && ['completed', 'failed'].includes(q.state.data.state) ? false : 1000),
  })
  const done = job.data?.state === 'completed'
  const video = useQuery({ queryKey: ['video', videoId], queryFn: () => getVideo(videoId), enabled: done })

  if (job.isError) return <ErrorState error={job.error} onRetry={() => job.refetch()} />
  if (!job.data) return <Loading label="Starting…" />
  if (job.data.state === 'failed')
    return <ErrorState error={new Error(`Generation failed: ${job.data.error ?? 'unknown error'}`)} />
  if (!done)
    return (
      <div className="space-y-2">
        <p>
          {job.data.state === 'queued' ? 'Queued…' : `Generating video… ${job.data.progress}%`}
        </p>
        <ProgressBar value={job.data.progress} />
      </div>
    )
  if (video.isError) return <ErrorState error={video.error} />
  if (!video.data) return <Loading />
  return (
    <div className="space-y-3">
      <VideoPlayer videoId={videoId} qualities={video.data.qualities} />
      <Link to="/library" className="text-indigo-400 hover:underline">
        Go to library
      </Link>
    </div>
  )
}
