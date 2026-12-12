import { useEffect, useId, useRef, type ReactNode } from 'react'

export function Modal({
  title,
  close,
  busy,
  children,
}: {
  title: string
  close: () => void
  busy: boolean
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null),
    id = useId()
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    const dialog = ref.current
    if (dialog?.showModal) dialog.showModal()
    else dialog?.setAttribute('open', '')
    return () => {
      dialog?.close?.()
      previous?.focus()
    }
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) close()
      }}
    >
      <h2 id={id}>{title}</h2>
      {children}
      <button type="button" className="quiet" disabled={busy} onClick={close}>
        Close
      </button>
    </dialog>
  )
}
export function ListState({
  list,
  empty,
}: {
  list: {
    loading: boolean
    error: string
    items: unknown[]
    reload: () => void
  }
  empty: string
}) {
  if (list.loading)
    return (
      <p className="skeleton" role="status">
        Loading…
      </p>
    )
  if (list.error)
    return (
      <div role="alert">
        {list.error} <button onClick={list.reload}>Retry</button>
      </div>
    )
  return list.items.length ? null : <h2 className="empty">{empty}</h2>
}
