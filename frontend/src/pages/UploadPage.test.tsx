import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { jsonResponse, renderWithProviders } from '../test/utils'
import UploadPage from './UploadPage'

const png = (name: string) => new File(['x'], name, { type: 'image/png' })
afterEach(() => vi.restoreAllMocks())

describe('UploadPage', () => {
  it('disables submit until images are chosen, then previews and reorders', async () => {
    const user = userEvent.setup()
    renderWithProviders(<UploadPage />)
    const submit = screen.getByRole('button', { name: 'Generate video' })
    expect(submit).toBeDisabled()
    await user.upload(screen.getByLabelText('Choose images'), [png('a.png'), png('b.png')])
    expect(submit).toBeEnabled()
    const names = () => screen.getAllByRole('listitem').map((li) => li.querySelector('p')?.textContent)
    expect(names()).toEqual(['1. a.png', '2. b.png'])
    await user.click(screen.getByRole('button', { name: 'Move b.png earlier' }))
    expect(names()).toEqual(['1. b.png', '2. a.png'])
    await user.click(screen.getByRole('button', { name: 'Remove b.png' }))
    expect(names()).toEqual(['1. a.png'])
  })

  it('rejects unsupported files with a notice', async () => {
    const user = userEvent.setup({ applyAccept: false })
    renderWithProviders(<UploadPage />)
    await user.upload(screen.getByLabelText('Choose images'), [new File(['x'], 'doc.pdf', { type: 'application/pdf' })])
    expect(screen.getByText(/1 file\(s\) skipped/)).toBeInTheDocument()
    expect(screen.queryAllByRole('listitem')).toHaveLength(0)
  })

  it('uploads in order, polls progress and shows the player when completed', async () => {
    let polls = 0
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
      const u = String(url)
      if (u.endsWith('/videos')) return jsonResponse({ video_id: 'v1', job_id: 'j1' }, 202)
      if (u.includes('/jobs/')) {
        polls++
        return jsonResponse({ id: 'j1', video_id: 'v1', state: polls < 2 ? 'processing' : 'completed', progress: polls < 2 ? 42 : 100, error: null })
      }
      return jsonResponse({ id: 'v1', title: 't', status: 'completed', has_audio: false, qualities: ['480p', '720p'], codec: 'h264',
        mime_type: 'video/mp4', duration_s: 3, image_count: 2, created_at: '', thumbnail_url: null, job: null })
    })
    const user = userEvent.setup()
    renderWithProviders(<UploadPage />)
    await user.upload(screen.getByLabelText('Choose images'), [png('a.png'), png('b.png')])
    await user.click(screen.getByRole('button', { name: 'Generate video' }))
    expect(await screen.findByText(/Generating video… 42%/)).toBeInTheDocument()
    await waitFor(() => expect(screen.getByTestId('video')).toBeInTheDocument(), { timeout: 4000 })
    const body = (fetchMock.mock.calls[0][1] as RequestInit).body as FormData
    expect(body.getAll('files').map((f) => (f as File).name)).toEqual(['a.png', 'b.png'])
  })

  it('shows server errors', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => jsonResponse({ detail: 'unsupported file type' }, 415))
    const user = userEvent.setup()
    renderWithProviders(<UploadPage />)
    await user.upload(screen.getByLabelText('Choose images'), [png('a.png')])
    await user.click(screen.getByRole('button', { name: 'Generate video' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('unsupported file type')
  })
})
