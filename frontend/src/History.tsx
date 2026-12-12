import { useState } from 'react'
import {
  localTime,
  message,
  useApi,
  useClock,
  useList,
  type Booking,
} from './api'
import { ListState, Modal } from './components'

export function History() {
  const list = useList<Booking>('/bookings/me'),
    api = useApi(),
    now = useClock()
  const [selected, select] = useState<Booking | null>(null),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState('')
  async function cancel() {
    if (!selected || busy) return
    setBusy(true)
    try {
      await api('/bookings/' + selected.id + '/cancel', 'POST')
      setNotice('Booking cancelled')
    } catch (e) {
      setNotice(message(e))
    } finally {
      setBusy(false)
      select(null)
      list.reload()
    }
  }
  return (
    <>
      <h1>My bookings</h1>
      {notice && <p role="status">{notice}</p>}
      <ListState list={list} empty="No bookings yet" />
      <div className="rows">
        {list.items.map((b) => (
          <article className="row" key={b.id}>
            <div>
              <span className="tag">{b.status}</span>
              <h2>{b.event_name}</h2>
              <p>{localTime(b.starts_at)}</p>
              <small>
                Booked {localTime(b.booked_at)}
                {b.cancelled_at && ' · Cancelled ' + localTime(b.cancelled_at)}
              </small>
            </div>
            <div>
              <p>
                {b.ticket_count} tickets · Total{' '}
                <strong>{b.total_price}</strong>
              </p>
              {b.status === 'confirmed' && Date.parse(b.starts_at) > now && (
                <button className="quiet" onClick={() => select(b)}>
                  Cancel booking
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
      {selected && (
        <Modal
          title="Cancel this booking?"
          close={() => select(null)}
          busy={busy}
        >
          <p>
            {selected.event_name} · {selected.ticket_count} tickets
          </p>
          <button
            disabled={busy || Date.parse(selected.starts_at) <= now}
            onClick={cancel}
          >
            Confirm cancellation
          </button>
        </Modal>
      )}
    </>
  )
}
