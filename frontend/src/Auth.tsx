import { useState, type FormEvent } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { message, request, type Session } from './api'

export function Auth({
  register,
  onLogin,
}: {
  register: boolean
  onLogin: (s: Session) => void
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const location = useLocation()
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    const data = Object.fromEntries(new FormData(e.currentTarget))
    setBusy(true)
    setError('')
    try {
      if (register) await request(undefined, '/auth/register', 'POST', data)
      onLogin(
        await request<Session>(undefined, '/auth/login', 'POST', {
          email: data.email,
          password: data.password,
        }),
      )
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <main className="auth-layout">
      <aside className="poster" aria-hidden="true">
        <div className="sun" />
        <div className="arches" />
        <div className="ticket-stub" />
      </aside>
      <section className="auth-panel">
        <h1>Eventora</h1>
        <h2>{register ? 'Create an account' : 'Sign in'}</h2>
        <form onSubmit={submit}>
          {register && (
            <label>
              Name
              <input name="name" required maxLength={255} autoComplete="name" />
            </label>
          )}
          <label>
            Email
            <input type="email" name="email" required autoComplete="email" />
          </label>
          <label>
            Password
            <input
              type="password"
              name="password"
              required
              minLength={register ? 12 : 1}
              maxLength={1024}
              autoComplete={register ? 'new-password' : 'current-password'}
            />
          </label>
          {register && <small>Use at least 12 characters.</small>}
          {error && <p role="alert">{error}</p>}
          <button disabled={busy}>
            {busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}
          </button>
        </form>
        <Link state={location.state} to={register ? '/login' : '/register'}>
          {register ? 'Sign in to an existing account' : 'Create an account'}
        </Link>
      </section>
    </main>
  )
}
