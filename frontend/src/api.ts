import { createContext, useContext, useEffect, useState } from 'react'

export interface Session {
  access_token: string
  expires_in: number
  user: { name: string; role: string }
}
export interface EventItem {
  id: string
  event_code: string
  name: string
  venue: string
  category: string
  starts_at: string
  ticket_price: string
  seats_available: number
}
export interface Booking {
  id: string
  event_id: string
  event_name: string
  starts_at: string
  ticket_count: number
  unit_price: string
  total_price: string
  booked_at: string
  status: string
  cancelled_at: string | null
}
export type RequestApi = <T>(
  path: string,
  method?: string,
  body?: unknown,
  signal?: AbortSignal,
) => Promise<T>
export const ApiContext = createContext<RequestApi>(() =>
  Promise.reject(new Error('Missing API provider')),
)
export const useApi = () => useContext(ApiContext)
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
  }
}
export async function request<T>(
  token: string | undefined,
  path: string,
  method = 'GET',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = 'Bearer ' + token
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const base = (
    import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
  ).replace(/\/$/, '')
  const res = await fetch(base + '/api' + path, {
    method,
    headers,
    body: JSON.stringify(body),
    signal,
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    const detail = data.detail
    throw new ApiError(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((x) => x.loc.slice(1).join('.') + ' ' + x.msg).join('; ')
          : 'Request failed. Please try again.',
      res.status,
    )
  }
  return res.status === 204 ? (undefined as T) : res.json()
}
export const message = (error: unknown) =>
  error instanceof Error ? error.message : 'Request failed'
export const localTime = (stamp: string) =>
  new Date(stamp).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
export function useList<T>(path: string) {
  const api = useApi()
  const [revision, setRevision] = useState(0)
  const [state, setState] = useState<{
    items: T[]
    loading: boolean
    error: string
  }>({ items: [], loading: true, error: '' })
  useEffect(() => {
    const c = new AbortController()
    setState({ items: [], loading: true, error: '' })
    api<T[]>(path, 'GET', undefined, c.signal)
      .then((items) => {
        if (!c.signal.aborted) setState({ items, loading: false, error: '' })
      })
      .catch((e) => {
        if (!c.signal.aborted)
          setState({ items: [], loading: false, error: message(e) })
      })
    return () => c.abort()
  }, [api, path, revision])
  return { ...state, reload: () => setRevision((n) => n + 1) }
}
export function useClock() {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(id)
  }, [])
  return now
}
