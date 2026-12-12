import { fireEvent, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import { setup, signIn, resetAfterTest, show } from './testSupport'
resetAfterTest()
it('confirms cancellation, handles server conflict and reloads stored totals', async () => {
  let cancelled = false,
    attempts = 0
  setup('/bookings', 'user', (url) => {
    if (url.pathname.endsWith('/cancel')) {
      if (++attempts === 1)
        return Response.json(
          { detail: 'Availability changed' },
          { status: 409 },
        )
      cancelled = true
      return Response.json({})
    }
    const booking = {
      id: 'a',
      event_name: 'Night Music',
      starts_at: show.starts_at,
      booked_at: '2026-01-01',
      ticket_count: 2,
      total_price: '25.00',
      status: cancelled ? 'cancelled' : 'confirmed',
    }
    return Response.json([
      booking,
      { ...booking, id: 'b', starts_at: '2020-01-01' },
    ])
  })
  await signIn()
  for (const msg of ['Availability changed', 'Booking cancelled']) {
    fireEvent.click(
      await screen.findByRole('button', { name: 'Cancel booking' }),
    )
    fireEvent.click(
      screen.getByRole('button', { name: 'Confirm cancellation' }),
    )
    expect(await screen.findByText(msg)).toBeDefined()
  }
  await screen.findAllByText('cancelled')
  expect(screen.queryByRole('button', { name: 'Cancel booking' })).toBeNull()
  expect(screen.getAllByText('25.00').length).toBe(2)
})
