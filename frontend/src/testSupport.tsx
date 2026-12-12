import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, vi } from 'vitest'
import App from './App'

export const show = {
  id: 'one',
  event_code: 'LIVE',
  name: 'Night Music',
  venue: 'Forum',
  category: 'Music',
  starts_at: '2099-05-01T18:00:00Z',
  ticket_price: '12.50',
  seats_available: 3,
}
export function setup(
  path: string,
  role = 'user',
  handler: (url: URL, init: RequestInit) => Response | Promise<Response> = () =>
    Response.json([]),
) {
  history.replaceState({}, '', path)
  const fetcher = vi.fn(async (input: string, init: RequestInit) => {
    const url = new URL(input)
    if (url.pathname.endsWith('/login'))
      return Response.json({
        access_token: 'session',
        expires_in: 1800,
        user: { name: 'Alex', role },
      })
    return handler(url, init)
  })
  vi.stubGlobal('fetch', fetcher)
  render(<App />)
  return fetcher
}
export async function signIn() {
  fireEvent.change(await screen.findByLabelText('Email'), {
    target: { value: 'alex@example.org' },
  })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'test-only-example' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
}
export function resetAfterTest() {
  afterEach(() => {
    cleanup()
    vi.unstubAllGlobals()
    history.replaceState({}, '', '/')
  })
}
