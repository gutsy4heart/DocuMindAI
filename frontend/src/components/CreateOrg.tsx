import { useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight } from 'lucide-react'
import { api } from '../shared/api'
import { err } from '../shared/format'
import { ErrorBox, Modal } from './common'

export function CreateOrg({ done, close }: { done: () => void; close: () => void }) {
  const [error, setError] = useState(''),
    [busy, setBusy] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setBusy(true)
    try {
      await api('organizations/', 'POST', Object.fromEntries(new FormData(e.currentTarget)))
      done()
      close()
    } catch (e) {
      setError(err(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal title="Create a workspace" close={close}>
      <p>Keep your documents and conversations together. Only members can access this workspace.</p>
      <ErrorBox text={error} />
      <form onSubmit={submit}>
        <label>
          Workspace name
          <input
            data-initial-focus
            name="name"
            placeholder="e.g. Northstar team"
            maxLength={120}
            required
          />
        </label>
        <button className="primary" disabled={busy}>
          Create workspace
          <ArrowRight size={16} />
        </button>
      </form>
    </Modal>
  )
}
