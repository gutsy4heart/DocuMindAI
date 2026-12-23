import { useId, useLayoutEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import { FolderOpen, Layers3, X } from 'lucide-react'

export function Brand() {
  return (
    <div className="brand">
      <span className="brand-icon">
        <Layers3 size={23} />
      </span>
      DocuMind<span className="brand-ai">AI</span>
    </div>
  )
}
export function Status({ value }: { value: string }) {
  return (
    <span className={'status status-' + value.toLowerCase()}>
      <span />
      {value === 'READY' ? 'Ready' : value.toLowerCase().replace(/^./, (c) => c.toUpperCase())}
    </span>
  )
}
export function ErrorBox({ text }: { text: string }) {
  return text ? (
    <div className="error" role="alert">
      {text}
    </div>
  ) : null
}
export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="empty">
      <FolderOpen size={32} />
      <h3>{title}</h3>
      <p>{children}</p>
    </div>
  )
}
export function PageTitle({
  eyebrow,
  title,
  children,
  action,
}: {
  eyebrow: string
  title: string
  children: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="page-title">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{children}</p>
      </div>
      {action}
    </div>
  )
}
export function Modal({
  title,
  children,
  close,
}: {
  title: string
  children: ReactNode
  close: () => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useLayoutEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    dialog.querySelector<HTMLElement>('[data-initial-focus]')?.focus()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} aria-labelledby={titleId} onCancel={close}>
      <div className="modal-head">
        <h2 id={titleId}>{title}</h2>
        <button className="icon-button" aria-label="Close dialog" onClick={close}>
          <X />
        </button>
      </div>
      {children}
    </dialog>
  )
}
