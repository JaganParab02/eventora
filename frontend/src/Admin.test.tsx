import { fireEvent, screen, waitFor } from '@testing-library/react'
import { expect, it } from 'vitest'
import { setup, signIn, resetAfterTest, show } from './testSupport'
resetAfterTest()
it('loads a direct edit URL and updates metadata only', async () => {
  const fetcher = setup('/admin/events/one/edit', 'admin', (_url, init) =>
    Response.json(init.method === 'PUT' ? show : [show]),
  )
  await signIn()
  const name = await screen.findByLabelText('Event name')
  fireEvent.change(name, { target: { value: 'Updated' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))
  await waitFor(() => expect(location.pathname).toBe('/admin/events'))
  const write = fetcher.mock.calls.find(([, init]) => init.method === 'PUT')
  expect(JSON.parse(String(write?.[1].body))).toMatchObject({ name: 'Updated' })
  expect(JSON.parse(String(write?.[1].body))).not.toHaveProperty(
    'seats_available',
  )
})
it('adds seats and reports an active-booking deletion conflict', async () => {
  let seats = 3
  setup('/admin', 'admin', (url, init) => {
    if (url.pathname.endsWith('/add-seats')) {
      seats += JSON.parse(String(init.body)).seats
      return Response.json(show)
    }
    if (init.method === 'DELETE')
      return Response.json(
        { detail: 'Event has confirmed bookings' },
        { status: 409 },
      )
    return Response.json([{ ...show, seats_available: seats }])
  })
  await signIn()
  fireEvent.click(await screen.findByRole('button', { name: 'Add seats' }))
  fireEvent.change(screen.getByLabelText('Additional seats'), {
    target: { value: '2' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Confirm seats' }))
  await screen.findByText('5 available')
  fireEvent.click(screen.getByRole('button', { name: 'Delete' }))
  fireEvent.click(screen.getByRole('button', { name: 'Delete event' }))
  expect(await screen.findByText('Event has confirmed bookings')).toBeDefined()
})
it('creates an event with UTC time and integer inventory', async () => {
  const fetcher = setup('/admin/events/new', 'admin', (_u, init) =>
    Response.json(init.method === 'POST' ? show : []),
  )
  await signIn()
  for (const [label, value] of Object.entries({
    'Event name': 'Show',
    'Event code': 'ABC',
    Venue: 'Hall',
    Category: 'Art',
    'Start time': '2099-04-12T18:00',
    'Ticket price': '2.50',
    'Available seats': '4',
  })) {
    fireEvent.change(await screen.findByLabelText(label), { target: { value } })
  }
  fireEvent.click(screen.getByRole('button', { name: 'Create event' }))
  await waitFor(() => expect(location.pathname).toBe('/admin/events'))
  const call = fetcher.mock.calls.find(
    ([u, i]) => u.endsWith('/api/events') && i.method === 'POST',
  )
  expect(JSON.parse(String(call?.[1].body))).toMatchObject({
    starts_at: new Date('2099-04-12T18:00').toISOString(),
    seats_available: 4,
  })
})
