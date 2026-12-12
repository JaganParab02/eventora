import { useCallback, useEffect, useState } from 'react'
import {
  BrowserRouter,
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from 'react-router-dom'
import {
  ApiContext,
  ApiError,
  request,
  type Session,
  type RequestApi,
} from './api'
import { Auth } from './Auth'
import { Discovery } from './Discovery'
import { History } from './History'
import { Manage, EditEvent, EventForm } from './Admin'

function Shell() {
  const [session, setSession] = useState<Session | null>(null)
  const location = useLocation(),
    navigate = useNavigate()
  useEffect(() => {
    if (!session) return
    const timer = setTimeout(() => setSession(null), session.expires_in * 1000)
    return () => clearTimeout(timer)
  }, [session])
  const api: RequestApi = useCallback(
    async (path, method, body, signal) => {
      try {
        return await request(session?.access_token, path, method, body, signal)
      } catch (e) {
        if (e instanceof ApiError && e.status === 401)
          setSession((s) => (s === session ? null : s))
        throw e
      }
    },
    [session],
  )
  const authPage = ['/login', '/register'].includes(location.pathname)
  if (authPage && !session)
    return (
      <Auth
        key={location.pathname}
        register={location.pathname === '/register'}
        onLogin={setSession}
      />
    )
  if (authPage && session)
    return <Navigate to={location.state?.from || '/events'} replace />
  if (!session)
    return (
      <Navigate
        to="/login"
        replace
        state={{
          from:
            location.pathname === '/'
              ? '/events'
              : location.pathname + location.search,
        }}
      />
    )
  if (location.pathname.startsWith('/admin') && session.user.role !== 'admin')
    return <Navigate to="/events" replace />
  return (
    <ApiContext.Provider value={api}>
      <header>
        <Link className="brand" to="/events">
          Eventora
        </Link>
        <nav aria-label="Main">
          <NavLink to="/events">Discover</NavLink>
          <NavLink to="/bookings">My bookings</NavLink>
          {session.user.role === 'admin' && (
            <NavLink to="/admin">Manage events</NavLink>
          )}
        </nav>
        <button
          className="quiet"
          onClick={() => {
            setSession(null)
            navigate('/login')
          }}
        >
          Sign out
        </button>
      </header>
      <main className="workspace">
        <Routes>
          <Route path="/events" element={<Discovery />} />
          <Route path="/bookings" element={<History />} />
          <Route
            path="/admin"
            element={<Navigate to="/admin/events" replace />}
          />
          <Route path="/admin/events" element={<Manage />} />
          <Route path="/admin/events/new" element={<EventForm />} />
          <Route path="/admin/events/:id/edit" element={<EditEvent />} />
          {['/', '/login', '/register'].map((path) => (
            <Route
              key={path}
              path={path}
              element={<Navigate to="/events" replace />}
            />
          ))}
          <Route
            path="*"
            element={
              <>
                <h1>Page not found</h1>
                <Link to="/events">Browse events</Link>
              </>
            }
          />
        </Routes>
      </main>
    </ApiContext.Provider>
  )
}
export default function App() {
  return (
    <BrowserRouter>
      <Shell />
    </BrowserRouter>
  )
}
