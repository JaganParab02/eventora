import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, it } from 'vitest'
import { setup, signIn, resetAfterTest, show } from './testSupport'
resetAfterTest()
it('books a strict quantity, shows the server total and refreshes availability', async () => {
  let calls = 0
  setup('/events', 'user', (url, init) => {
    if (url.pathname.endsWith('/book')) {
      expect(JSON.parse(String(init.body))).toEqual({ tickets: 2 })
      return Response.json({ total_price: '28.00' })
    }
    calls++
    return Response.json([{ ...show, seats_available: calls === 1 ? 3 : 0 }])
  })
  await signIn()
  fireEvent.click(await screen.findByRole('button', { name: 'Book tickets' }))
  const input = screen.getByLabelText('Tickets') as HTMLInputElement
  fireEvent.change(input, { target: { value: '4' } })
  expect(input.checkValidity()).toBe(false)
  fireEvent.change(input, { target: { value: '2' } })
  expect(screen.getByText('25.00')).toBeDefined()
  fireEvent.click(screen.getByRole('button', { name: 'Confirm booking' }))
  expect(await screen.findByText(/Booked.*28.00/)).toBeDefined()
  expect(
    await screen.findByRole('button', { name: 'Sold out' }),
  ).toHaveProperty('disabled', true)
})
it('encodes combined filters and clears empty results', async () => {
  const fetcher = setup('/events', 'user', (url) =>
    Response.json(url.search ? [] : [show]),
  )
  await signIn()
  await screen.findByText(show.name)
  fireEvent.change(screen.getByLabelText('Event name'), {
    target: { value: 'R&B' },
  })
  fireEvent.change(screen.getByLabelText('Venue'), {
    target: { value: 'Hall' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  await screen.findByText('No matching events')
  expect(
    fetcher.mock.calls.some(
      ([url]) =>
        new URL(url).searchParams.get('name') === 'R&B' &&
        new URL(url).searchParams.get('venue') === 'Hall',
    ),
  ).toBe(true)
  fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
  await screen.findByText(show.name)
})
it('returns to sign-in after a protected request expires', async () => {
  const fetcher = setup('/events', 'user', () =>
    Response.json({ detail: 'Expired' }, { status: 401 }),
  )
  await signIn()
  await waitFor(() =>
    expect(
      fetcher.mock.calls.some(([url]) => url.endsWith('/api/events')),
    ).toBe(true),
  )
  await waitFor(() => expect(location.pathname).toBe('/login'))
})

it('handles stale seats, prevents a second pending booking and refreshes', async () => {
  let resolveBooking: (response: Response) => void = () => {}
  let reads = 0
  setup('/events', 'user', (url) => {
    if (url.pathname.endsWith('/book'))
      return new Promise<Response>((resolve) => {
        resolveBooking = resolve
      })
    return Response.json([{ ...show, seats_available: ++reads === 1 ? 3 : 0 }])
  })
  await signIn()
  fireEvent.click(await screen.findByRole('button', { name: 'Book tickets' }))
  fireEvent.click(screen.getByRole('button', { name: 'Confirm booking' }))
  expect(
    await screen.findByRole('button', { name: 'Booking…' }),
  ).toHaveProperty('disabled', true)
  resolveBooking(
    Response.json({ detail: 'Insufficient available seats' }, { status: 409 }),
  )
  await screen.findByText('Insufficient available seats')
  expect(
    await screen.findByRole('button', { name: 'Sold out' }),
  ).toHaveProperty('disabled', true)
})

it('retries a failed list and disables events that have already started', async () => {
  let first = true
  setup('/events', 'user', () => {
    if (first) {
      first = false
      return Response.json({ detail: 'Service unavailable' }, { status: 503 })
    }
    return Response.json([{ ...show, starts_at: '2020-01-01T00:00:00Z' }])
  })
  await signIn()
  fireEvent.click(await screen.findByRole('button', { name: 'Retry' }))
  expect(
    await screen.findByRole('button', { name: 'Event started' }),
  ).toHaveProperty('disabled', true)
})
