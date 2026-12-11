import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { jsonResponse, renderWithProviders } from '../test/utils'
import LibraryPage from './LibraryPage'

const video = (id: string, status: string, extra = {}) => ({
  id, title: `Video ${id}`, status, has_audio: false, qualities: ['720p'], codec: 'h264',
  mime_type: 'video/mp4', duration_s: 5, image_count: 2, created_at: '2026-01-01T00:00:00',
  thumbnail_url: null, job: { id: 'j' + id, video_id: id, state: status, progress: 40, error: null }, ...extra,
})

afterEach(() => vi.restoreAllMocks())

describe('LibraryPage', () => {
  it('shows loading then an empty state', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => jsonResponse({ items: [], total: 0, page: 1, page_size: 12 }))
    renderWithProviders(<LibraryPage />)
    expect(screen.getByRole('status')).toBeInTheDocument()
    expect(await screen.findByText(/No videos yet/)).toBeInTheDocument()
  })

  it('shows an error state with retry', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => jsonResponse({ detail: 'boom' }, 500))
    renderWithProviders(<LibraryPage />)
    expect(await screen.findByRole('alert')).toHaveTextContent('boom')
    expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument()
  })

  it('renders cards, in-progress state and paginates', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation((url) =>
      String(url).includes('page=2')
        ? jsonResponse({ items: [video('3', 'completed')], total: 13, page: 2, page_size: 12 })
        : jsonResponse({ items: [video('1', 'completed'), video('2', 'processing')], total: 13, page: 1, page_size: 12 }),
    )
    const user = userEvent.setup()
    renderWithProviders(<LibraryPage />)
    expect(await screen.findByAltText('Thumbnail of Video 1')).toHaveAttribute('src', '/api/v1/videos/1/thumbnail')
    expect(screen.getByText(/Generating… 40%/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Delete Video 2' })).toBeDisabled()
    await user.click(screen.getByRole('button', { name: 'Next' }))
    expect(await screen.findByText('Page 2 of 2')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('page=2'), undefined)
  })

  it('deletes after confirmation', async () => {
    let items = [video('1', 'completed')]
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation((_url, init) => {
      if (init?.method === 'DELETE') {
        items = []
        return Promise.resolve(new Response(null, { status: 204 }))
      }
      return jsonResponse({ items, total: items.length, page: 1, page_size: 12 })
    })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const user = userEvent.setup()
    renderWithProviders(<LibraryPage />)
    await user.click(await screen.findByRole('button', { name: 'Delete Video 1' }))
    await waitFor(() => expect(screen.getByText(/No videos yet/)).toBeInTheDocument())
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/videos/1', { method: 'DELETE' })
  })
})
