import { useState } from 'react'
import { api } from '../shared/api'
import { err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { ErrorBox } from './common'

type Access = { restricted: boolean; grants: { user_id: number; can_write: boolean }[] }
type Member = { id: number; role: string; email: string }

export function DocumentAccess({ id, orgId, saved }: {
  id: string
  orgId: string
  saved: () => void
}) {
  const path = `documents/${id}/access/`
  const access = useLoad<Access>(path)
  const members = useLoad<Member[]>(`organizations/${orgId}/members/`)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  if (access.error || members.error) return <ErrorBox text={access.error || members.error} />
  if (!access.data || !members.data) return <p>Loading access settings…</p>
  const people = members.data.filter(m => m.role !== 'owner')
  async function save(form: FormData) {
    const restricted = form.has('restricted')
    if (!restricted && access.data?.restricted && !confirm('Share all versions with the entire workspace?')) return
    const grants = people.flatMap(m => {
      const value = form.get(String(m.id))
      return restricted && (value === 'read' || value === 'write')
        ? [{ user_id: m.id, can_write: value === 'write' }] : []
    })
    setBusy(true)
    try {
      await api(path, 'PUT', { restricted, grants })
      saved()
    } catch (e) {
      setError(err(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <details className="version">
      <summary>Manage access · {access.data.restricted ? 'Restricted' : 'Workspace'}</summary>
      <form onSubmit={e => { e.preventDefault(); void save(new FormData(e.currentTarget)) }}>
        <p><label>
          <input type="checkbox" name="restricted" defaultChecked={access.data.restricted} />
          Restrict all versions to workspace owners and selected members
        </label></p>
        {people.map(m => {
          const grant = access.data?.grants.find(g => g.user_id === m.id)
          return (
            <label className="version-bottom" key={m.id}>
              {m.email}
              <select name={String(m.id)} defaultValue={!grant ? 'none' : grant.can_write && m.role === 'editor' ? 'write' : 'read'}>
                <option value="none">No access</option>
                <option value="read">Read</option>
                {m.role === 'editor' && <option value="write">Read and edit</option>}
              </select>
            </label>
          )
        })}
        <ErrorBox text={error} />
        <button className="secondary" disabled={busy}>Save access</button>
      </form>
    </details>
  )
}
