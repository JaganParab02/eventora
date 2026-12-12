import { useState, type FormEvent } from 'react'
import {
  ApiError,
  localTime,
  message,
  useApi,
  useClock,
  useList,
  type Booking,
  type EventItem,
} from './api'
import { ListState, Modal } from './components'

const filters = [
  ['name', 'Event name', 'search'],
  ['venue', 'Venue', 'search'],
  ['category', 'Category', 'search'],
  ['date_from', 'From', 'datetime-local'],
  ['date_to', 'Until', 'datetime-local'],
  ['min_price', 'Minimum price', 'number'],
  ['max_price', 'Maximum price', 'number'],
]

function Book({
  event,
  close,
  finish,
}: {
  event: EventItem
  close: () => void
  finish: (notice: string) => void
}) {
  const api = useApi(),
    now = useClock()
  const [quantity, setQuantity] = useState('1'),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const count = Number(quantity),
    valid = /^[1-9]\d*$/.test(quantity) && count <= event.seats_available
  const cents = valid
    ? BigInt(event.ticket_price.replace('.', '')) * BigInt(count)
    : 0n
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!valid || busy || Date.parse(event.starts_at) <= Date.now()) return
    setBusy(true)
    setError('')
    try {
      const booking = await api<Booking>(
        '/events/' + event.id + '/book',
        'POST',
        { tickets: count },
      )
      finish('Booked · Total ' + booking.total_price)
    } catch (e) {
      if (e instanceof ApiError && [404, 409].includes(e.status))
        finish(e.message)
      else setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal title={'Book ' + event.name} close={close} busy={busy}>
      <p>
        {localTime(event.starts_at)} · {event.venue}
      </p>
      <form onSubmit={submit}>
        <label>
          Tickets
          <input
            type="number"
            required
            min="1"
            step="1"
            max={event.seats_available}
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
          />
        </label>
        <p>
          Estimated total{' '}
          <strong>
            {valid
              ? String(cents / 100n) +
                '.' +
                String(cents % 100n).padStart(2, '0')
              : '—'}
          </strong>
        </p>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy || !valid || Date.parse(event.starts_at) <= now}>
          {busy ? 'Booking…' : 'Confirm booking'}
        </button>
      </form>
    </Modal>
  )
}
export function Discovery() {
  const [query, setQuery] = useState(''),
    [selected, select] = useState<EventItem | null>(null),
    [notice, setNotice] = useState('')
  const list = useList<EventItem>(
      query ? '/events/search?' + query : '/events',
    ),
    now = useClock()
  function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const params = new URLSearchParams()
    for (const [key, v] of new FormData(e.currentTarget)) {
      const value = String(v).trim()
      if (value)
        params.set(
          key,
          key.startsWith('date_') ? new Date(value).toISOString() : value,
        )
    }
    setNotice('')
    setQuery(params.toString())
  }
  return (
    <>
      <h1>Discover events</h1>
      <details className="filters" open>
        <summary>Search &amp; filters</summary>
        <form
          onSubmit={search}
          onReset={() => {
            setQuery('')
            setNotice('')
          }}
        >
          <div className="fields">
            {filters.map(([key, label, type]) => (
              <label key={key}>
                {label}
                <input
                  name={key}
                  type={type}
                  min={type === 'number' ? 0 : undefined}
                  step={type === 'number' ? '.01' : undefined}
                />
              </label>
            ))}
          </div>
          <div className="actions">
            <button>Search</button>
            <button className="quiet" type="reset">
              Clear filters
            </button>
          </div>
        </form>
      </details>
      {notice && <p role="status">{notice}</p>}
      <ListState
        list={list}
        empty={query ? 'No matching events' : 'No upcoming events'}
      />
      <section className="cards">
        {list.items.map((event, index) => {
          const unavailable =
            Date.parse(event.starts_at) <= now
              ? 'Event started'
              : !event.seats_available
                ? 'Sold out'
                : ''
          return (
            <article key={event.id}>
              <div className={'card-art tone-' + (index % 3)}>
                <span>{event.category}</span>
                <b>
                  {new Date(event.starts_at).toLocaleDateString(undefined, {
                    month: 'short',
                    day: 'numeric',
                  })}
                </b>
              </div>
              <div className="card-body">
                <small>{event.event_code}</small>
                <h2>{event.name}</h2>
                <p>{event.venue}</p>
                <p>{localTime(event.starts_at)}</p>
                <div className="price">
                  <strong>{event.ticket_price}</strong> / ticket ·{' '}
                  {event.seats_available} available
                </div>
                <button disabled={!!unavailable} onClick={() => select(event)}>
                  {unavailable || 'Book tickets'}
                </button>
              </div>
            </article>
          )
        })}
      </section>
      {selected && (
        <Book
          event={selected}
          close={() => select(null)}
          finish={(msg) => {
            select(null)
            setNotice(msg)
            list.reload()
          }}
        />
      )}
    </>
  )
}
