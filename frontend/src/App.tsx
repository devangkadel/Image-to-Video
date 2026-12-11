import { NavLink, Route, Routes } from 'react-router-dom'
import LibraryPage from './pages/LibraryPage'
import PlayerPage from './pages/PlayerPage'
import UploadPage from './pages/UploadPage'

const link = ({ isActive }: { isActive: boolean }) =>
  `rounded px-3 py-1 ${isActive ? 'bg-indigo-600' : 'hover:bg-slate-800'}`

export default function App() {
  return (
    <div className="mx-auto max-w-5xl p-6">
      <header className="mb-6 flex items-center gap-2">
        <span className="mr-4 text-lg font-bold">Image → Video</span>
        <NavLink to="/" end className={link}>Create</NavLink>
        <NavLink to="/library" className={link}>Library</NavLink>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="/videos/:id" element={<PlayerPage />} />
        </Routes>
      </main>
    </div>
  )
}
