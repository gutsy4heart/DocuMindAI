import { useState } from 'react'
import { ArrowDownToLine, FileText, Trash2 } from 'lucide-react'
import { api } from '../shared/api'
import type { Doc, Org } from '../shared/api'
import { bytes, date, err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { Status, ErrorBox, Modal } from './common'

import { DocumentAccess } from './DocumentAccess'
import { uploadForm } from '../shared/upload'

export function DocumentDetail({
  document,
  org,
  close,
  changed,
  maxBytes,
}: {
  maxBytes?: number
  document: Doc
  org: Org
  close: () => void
  changed: () => void
}) {
  const { data, error, refresh } = useLoad<Doc>(`documents/${document.id}/`, true),
    [actionError, setActionError] = useState(''),
    [busy, setBusy] = useState(false)
  async function action(work: () => Promise<unknown>) {
    setActionError('')
    setBusy(true)
    try {
      await work()
      refresh()
    } catch (e) {
      setActionError(err(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal title={document.title} close={close}>
      <ErrorBox text={error || actionError} />
      <p>
        Active version: <strong>{data?.active_version || 'Waiting for first index'}</strong>. A new
        version becomes active when indexing completes.
      </p>
      {data?.versions?.map((v) => (
        <div className="version" key={v.id}>
          <div className="version-row">
            <span className="file-icon">
              <FileText size={20} />
            </span>
            <div>
              <strong>
                Version {v.number} · {v.filename}
              </strong>
              <small>
                {bytes(v.size)} · {date(v.created_at)}
              </small>
            </div>
            <Status value={v.status} />
          </div>
          {v.status === 'PROCESSING' || v.status === 'QUEUED' ? (
            <progress value={v.progress} max={100} aria-label="Indexing progress" />
          ) : null}
          {v.error && <ErrorBox text={v.error} />}
          <div className="version-bottom">
            <a
              className="text-link"
              href={`/api/v1/documents/${document.id}/versions/${v.number}/download/`}
              target="_blank"
              rel="noreferrer"
            >
              <ArrowDownToLine size={14} />
              Open source file
            </a>
            <small>SHA-256 {v.checksum.slice(0, 12)}…</small>
          </div>
        </div>
      ))}
      {org.role === 'owner' && <DocumentAccess id={document.id} orgId={org.id} saved={changed} />}
      {data?.can_write && !error && (
        <div className="modal-actions">
          <label className="secondary file-label">
            Upload new version
            <input
              aria-label="Upload new version"
              type="file"
              accept=".pdf,.docx,.txt"
              disabled={busy}
              onChange={(e) => {
                const file = e.target.files?.[0]
                e.target.value = ''
                if (file)
                  void action(() =>
                    api(`documents/${document.id}/versions/`, 'POST', uploadForm(file, maxBytes)),
                  )
              }}
            />
          </label>
          {data?.latest_version?.status === 'FAILED' && (
            <button
              className="secondary"
              disabled={busy}
              onClick={() => void action(() => api(`documents/${document.id}/status/`, 'POST'))}
            >
              Retry indexing
            </button>
          )}
          <button
            className="danger"
            disabled={busy}
            onClick={() => {
              if (confirm('Delete all versions and all questions and answers citing this document?'))
                void action(async () => {
                  await api(`documents/${document.id}/`, 'DELETE')
                  changed()
                })
            }}
          >
            <Trash2 size={15} />
            Delete
          </button>
        </div>
      )}
    </Modal>
  )
}
