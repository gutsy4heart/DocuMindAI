import { useState } from 'react'
import { Check, Plus, Users, X } from 'lucide-react'
import { api } from '../shared/api'
import type { Org } from '../shared/api'
import { err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { ErrorBox, PageTitle } from '../components/common'

export function Organization({ org, refresh }: { org: Org; refresh: () => void }) {
  const members = useLoad<{ id: number; name: string; email: string; role: string }[]>(
      `organizations/${org.id}/members/`,
    ),
    [error, setError] = useState(''),
    [notice, setNotice] = useState('')
  async function change(work: () => Promise<unknown>) {
    try {
      await work()
      setError('')
      setNotice('Workspace updated.')
      members.refresh()
      refresh()
    } catch (e) {
      setError(err(e))
    }
  }
  return (
    <>
      <PageTitle eyebrow="BETTER TOGETHER" title="Your people. Shared understanding.">
        Manage access to {org.name}. Your role is {org.role}.
      </PageTitle>
      <ErrorBox text={error || members.error} />
      {notice && (
        <div className="notice" role="status">
          {notice}
        </div>
      )}
      <section className="panel settings-panel">
        <h2>Workspace details</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            const name = new FormData(e.currentTarget).get('name')
            void change(() => api(`organizations/${org.id}/`, 'PATCH', { name }))
          }}
        >
          <label>
            Workspace name
            <input
              name="name"
              defaultValue={org.name}
              maxLength={120}
              required
              disabled={org.role !== 'owner'}
            />
          </label>
          {org.role === 'owner' && (
            <button className="primary">
              Save changes
              <Check size={16} />
            </button>
          )}
        </form>
      </section>
      <section className="panel">
        <div className="panel-head">
          <div>
            <h2>Workspace members</h2>
            <p>Owners manage access. Editors manage documents. Viewers ask and explore.</p>
          </div>
          <Users size={20} />
        </div>
        <div className="members">
          {members.data?.map((m) => (
            <div className="member" key={m.id}>
              <span className="avatar">{(m.name || m.email)[0].toUpperCase()}</span>
              <div>
                <strong>{m.name || m.email}</strong>
                <small>{m.email}</small>
              </div>
              {org.role === 'owner' ? (
                <>
                  <select
                    aria-label={'Role for ' + m.email}
                    value={m.role}
                    onChange={(e) =>
                      void change(() =>
                        api(`organizations/${org.id}/members/`, 'POST', {
                          email: m.email,
                          role: e.target.value,
                        }),
                      )
                    }
                  >
                    {['owner', 'editor', 'viewer'].map((role) => (
                      <option key={role}>{role}</option>
                    ))}
                  </select>
                  <button
                    className="icon-button"
                    aria-label={'Remove ' + m.email}
                    onClick={() => {
                      if (confirm('Remove this member from the workspace?'))
                        void change(() => api(`organizations/${org.id}/members/${m.id}/`, 'DELETE'))
                    }}
                  >
                    <X size={16} />
                  </button>
                </>
              ) : (
                <span className="role-label">{m.role}</span>
              )}
            </div>
          ))}
        </div>
        {org.role === 'owner' && (
          <form
            className="member-form"
            onSubmit={(e) => {
              e.preventDefault()
              const data = Object.fromEntries(new FormData(e.currentTarget))
              void change(() => api(`organizations/${org.id}/members/`, 'POST', data))
            }}
          >
            <label>
              Add an existing account
              <input name="email" type="email" placeholder="teammate@company.com" required />
            </label>
            <label>
              Role
              <select name="role">
                <option value="viewer">Viewer</option>
                <option value="editor">Editor</option>
                <option value="owner">Owner</option>
              </select>
            </label>
            <button className="primary">
              Add member
              <Plus size={16} />
            </button>
            <small>Ask your teammate to create an account before adding them.</small>
          </form>
        )}
      </section>
      {org.role === 'owner' && (
        <div className="danger-zone">
          <div>
            <h3>Delete workspace</h3>
            <p>Permanently remove its documents, index, members, and conversations.</p>
          </div>
          <button
            className="danger"
            onClick={() => {
              if (confirm(`Permanently delete ${org.name} and all its data?`))
                void change(() => api(`organizations/${org.id}/`, 'DELETE'))
            }}
          >
            Delete workspace
          </button>
        </div>
      )}
    </>
  )
}
