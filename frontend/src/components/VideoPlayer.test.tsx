import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VideoPlayer from './VideoPlayer'

describe('VideoPlayer', () => {
  it('defaults to 720p and lists available qualities', () => {
    render(<VideoPlayer videoId="abc" qualities={['480p', '720p', '1080p']} />)
    expect(screen.getByTestId('video').getAttribute('src')).toBe('/api/v1/videos/abc/stream?quality=720p')
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['480p', '720p', '1080p'])
  })

  it('toggles mute and persists the preference', async () => {
    const user = userEvent.setup()
    render(<VideoPlayer videoId="abc" qualities={['720p']} />)
    const video = screen.getByTestId('video') as HTMLVideoElement
    expect(video.muted).toBe(false)
    await user.click(screen.getByRole('button', { name: 'Mute' }))
    expect(video.muted).toBe(true)
    expect(localStorage.getItem('muted')).toBe('true')
    expect(screen.getByRole('button', { name: 'Unmute' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Unmute' }))
    expect(video.muted).toBe(false)
    expect(localStorage.getItem('muted')).toBe('false')
  })

  it('restores the saved mute preference', () => {
    localStorage.setItem('muted', 'true')
    render(<VideoPlayer videoId="abc" qualities={['720p']} />)
    expect((screen.getByTestId('video') as HTMLVideoElement).muted).toBe(true)
  })

  it('keeps playback position and play state when switching quality', async () => {
    const user = userEvent.setup()
    render(<VideoPlayer videoId="abc" qualities={['480p', '720p']} />)
    const video = screen.getByTestId('video') as HTMLVideoElement
    let time = 12.5
    Object.defineProperty(video, 'currentTime', { get: () => time, set: (v) => (time = v), configurable: true })
    Object.defineProperty(video, 'paused', { get: () => false, configurable: true })
    const play = vi.fn().mockResolvedValue(undefined)
    video.play = play

    await user.selectOptions(screen.getByLabelText('Quality'), '480p')
    expect(video.getAttribute('src')).toBe('/api/v1/videos/abc/stream?quality=480p')
    time = 0 // browser resets the position when the source changes
    fireEvent.loadedMetadata(video)
    expect(time).toBe(12.5)
    expect(play).toHaveBeenCalled()
  })
})
