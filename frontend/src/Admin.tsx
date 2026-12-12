import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { localTime, message, useApi, useList, type EventItem } from './api'
import { ListState, Modal } from './components'

const textFields = [
  ['name', 'Event name'],
  ['event_code', 'Event code'],
  ['venue', 'Venue'],
  ['category', 'Category'],
] as const
function localInput(value: string) {
  const d = new Date(value)
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16)
}
export function EventForm({ event }: { event?: EventItem }) {
  const api = useApi(),
    navigate = useNavigate()
  const [error, setError] = useState(''),
    [busy, setBusy] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    const data = Object.fromEntries(new FormData(e.currentTarget))
    const start = String(data.starts_at)
    const body = {
      ...data,
      starts_at:
        event && localInput(event.starts_at) === start
          ? event.starts_at
          : new Date(start).toISOString(),
      ...(event ? {} : { seats_available: Number(data.seats_available) }),
    }
    setBusy(true)
    setError('')
    try {
      await api(
        event ? '/events/' + event.id : '/events',
        event ? 'PUT' : 'POST',
        body,
      )
      navigate('/admin/events')
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <Link to="/admin/events">← Manage events</Link>
      <h1>{event ? 'Edit event' : 'New event'}</h1>
      <form className="editor" onSubmit={submit}>
        <div className="fields">
          {textFields.map(([key, label]) => (
            <label key={key}>
              {label}
              <input
                name={key}
                required
                maxLength={255}
                pattern=".*\S.*"
                defaultValue={event?.[key]}
              />
            </label>
          ))}
          <label>
            Start time
            <input
              type="datetime-local"
              name="starts_at"
              required
              defaultValue={event && localInput(event.starts_at)}
            />
          </label>
          <label>
            Ticket price
            <input
              type="number"
              min="0"
              max="9999999999.99"
              step=".01"
              required
              name="ticket_price"
              defaultValue={event?.ticket_price}
            />
          </label>
          {!event && (
            <label>
              Available seats
              <input
                name="seats_available"
                type="number"
                min="0"
                max="2147483647"
                step="1"
                required
              />
            </label>
          )}
        </div>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>
          {busy ? 'Saving…' : event ? 'Save changes' : 'Create event'}
        </button>
      </form>
    </>
  )
}
export function EditEvent() {
  const { id } = useParams(),
    list = useList<EventItem>('/events')
  const item = list.items.find((e) => e.id === id)
  if (list.loading || list.error) return <ListState list={list} empty="" />
  return item ? (
    <EventForm event={item} />
  ) : (
    <>
      <h1>Event unavailable</h1>
      <Link to="/admin/events">Manage events</Link>
    </>
  )
}
export function Manage() {
  const list = useList<EventItem>('/events'),
    api = useApi()
  const [action, setAction] = useState<{
    item: EventItem
    remove: boolean
  } | null>(null)
  const [notice, setNotice] = useState(''),
    [busy, setBusy] = useState(false)
  async function apply(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!action || busy) return
    const seats = Number(new FormData(e.currentTarget).get('seats'))
    setBusy(true)
    try {
      const path = '/events/' + action.item.id
      if (action.remove) await api(path, 'DELETE')
      else await api(path + '/add-seats', 'POST', { seats })
      setNotice(action.remove ? 'Event deleted' : 'Seats added')
    } catch (e) {
      setNotice(message(e))
    } finally {
      setBusy(false)
      setAction(null)
      list.reload()
    }
  }
  return (
    <>
      <div className="page-heading">
        <h1>Manage events</h1>
        <Link className="button" to="/admin/events/new">
          New event
        </Link>
      </div>
      {notice && <p role="status">{notice}</p>}
      <ListState list={list} empty="No upcoming events" />
      <div className="rows">
        {list.items.map((item) => (
          <article key={item.id} className="row">
            <div>
              <small>
                {item.event_code} · {item.category}
              </small>
              <h2>{item.name}</h2>
              <p>
                {item.venue} · {localTime(item.starts_at)}
              </p>
              <strong>{item.seats_available} available</strong>
            </div>
            <div className="actions">
              <Link to={'/admin/events/' + item.id + '/edit'}>Edit</Link>
              <button onClick={() => setAction({ item, remove: false })}>
                Add seats
              </button>
              <button
                className="quiet"
                onClick={() => setAction({ item, remove: true })}
              >
                Delete
              </button>
            </div>
          </article>
        ))}
      </div>
      {action && (
        <Modal
          close={() => setAction(null)}
          busy={busy}
          title={action.remove ? 'Delete this event?' : 'Add seats'}
        >
          <p>{action.item.name}</p>
          <form onSubmit={apply}>
            {!action.remove && (
              <label>
                Additional seats
                <input
                  name="seats"
                  type="number"
                  min="1"
                  max={2147483647 - action.item.seats_available}
                  step="1"
                  required
                />
              </label>
            )}
            <button disabled={busy}>
              {action.remove ? 'Delete event' : 'Confirm seats'}
            </button>
          </form>
        </Modal>
      )}
    </>
  )
}
