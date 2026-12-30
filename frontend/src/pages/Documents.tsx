import { useRef, useState } from 'react'
import { Check, Plus, Search, ShieldCheck, UploadCloud, X } from 'lucide-react'
import { api } from '../shared/api'
import type { Doc, Org } from '../shared/api'
import { bytes, err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { ErrorBox, Empty, PageTitle } from '../components/common'
import { DocumentTable } from '../components/DocumentTable'

import { uploadForm } from '../shared/upload'
import { DocumentDetail } from '../components/DocumentDetail'

export function Documents({ org, maxBytes }: { maxBytes?: number; org: Org }) {
  const { data, error, refresh } = useLoad<Doc[]>('documents/', true),
    [restricted, setRestricted] = useState(false),
    [filter, setFilter] = useState(''),
    [status, setStatus] = useState('all'),
    [selected, setSelected] = useState<Doc | null>(null),
    [uploadError, setUploadError] = useState(''),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(''),
    [dragging, setDragging] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  async function upload(files: FileList | null) {
    if (!files?.length || busy) return
    setBusy(true)
    setUploadError('')
    setNotice('')
    const failures: string[] = []
    let uploaded = 0
    let duplicates = 0
    try {
      for (const file of Array.from(files)) {
        try {
          const form = uploadForm(file, maxBytes)
          if (restricted) form.set('restricted', 'true')
          const result = await api<Doc & { deduplicated: boolean }>(
            'documents/',
            'POST',
            form,
          )
          if (result.deduplicated) duplicates++
          else uploaded++
        } catch (e) {
          failures.push(`${file.name} — ${err(e)}`)
        }
      }
      const messages = []
      if (uploaded) {
        messages.push(uploaded === 1 ? 'Document uploaded.' : `${uploaded} documents uploaded.`)
        refresh()
      }
      if (duplicates) messages.push(`${duplicates} already in your workspace.`)
      setNotice(messages.join(' '))
      setUploadError(failures.join(' '))
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }
  const filtered =
    data?.filter(
      (d) =>
        d.title.toLowerCase().includes(filter.toLowerCase()) &&
        (status === 'all' || d.latest_version?.status === status),
    ) || []
  return (
    <>
      <PageTitle
        eyebrow="YOUR SHARED KNOWLEDGE"
        title="A home for every document."
        action={
          org.role !== 'viewer' && (
            <button className="primary" disabled={busy} onClick={() => input.current?.click()}>
              <Plus size={17} />
              Upload document
            </button>
          )
        }
      >
        Add, organize, and explore the information that matters.
      </PageTitle>
      <ErrorBox text={error || uploadError} />
      {org.role === 'owner' && (
        <p><label>
          <input type="checkbox" checked={restricted} disabled={busy}
            onChange={e => setRestricted(e.target.checked)} />
          Limit new uploads to workspace owners
        </label></p>
      )}
      {notice && (
        <div className="notice" role="status">
          <Check size={16} />
          {notice}
          <button
            className="icon-button"
            aria-label="Dismiss notification"
            onClick={() => setNotice('')}
          >
            <X size={14} />
          </button>
        </div>
      )}
      {org.role !== 'viewer' && (
        <div
          className={'dropzone ' + (dragging ? 'dragging' : '')}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            if (!busy) void upload(e.dataTransfer.files)
          }}
        >
          <div className="upload-icon">
            <UploadCloud size={26} />
          </div>
          <div>
            <strong>{busy ? 'Uploading your document…' : 'Drop your documents here'}</strong>
            <p>PDF, DOCX or TXT{maxBytes != null && ` · Up to ${bytes(maxBytes)} per file`}</p>
          </div>
          <button className="secondary" onClick={() => input.current?.click()} disabled={busy}>
            Browse files
            <Plus size={16} />
          </button>
          <input
            ref={input}
            hidden
            aria-label="Upload document file"
            type="file"
            accept=".pdf,.docx,.txt"
            multiple
            onChange={(e) => void upload(e.target.files)}
          />
        </div>
      )}
      <section className="panel">
        <div className="panel-head document-toolbar">
          <div className="tabs">
            <button
              aria-pressed={status === 'all'}
              className={status === 'all' ? 'selected' : ''}
              onClick={() => setStatus('all')}
            >
              All documents <span>{data?.length || 0}</span>
            </button>
            <button
              aria-pressed={status === 'READY'}
              className={status === 'READY' ? 'selected' : ''}
              onClick={() => setStatus('READY')}
            >
              Ready
            </button>
            <button
              aria-pressed={status === 'FAILED'}
              className={status === 'FAILED' ? 'selected' : ''}
              onClick={() => setStatus('FAILED')}
            >
              Needs attention
            </button>
          </div>
          <label className="search-input">
            <Search size={16} />
            <input
              aria-label="Search documents"
              placeholder="Search documents…"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </label>
        </div>
        {filtered.length ? (
          <DocumentTable documents={filtered} open={setSelected} />
        ) : (
          <Empty title={data ? 'No documents here yet.' : 'Loading documents…'}>
            {filter ? 'Try another search.' : 'Upload your first document to make it searchable.'}
          </Empty>
        )}
        <div className="table-footer">
          {filtered.length} document{filtered.length !== 1 ? 's' : ''}
          <span>
            <ShieldCheck size={13} />
            Visible only to this workspace
          </span>
        </div>
      </section>
      {selected && (
        <DocumentDetail
          maxBytes={maxBytes}
          document={selected}
          org={org}
          close={() => setSelected(null)}
          changed={() => {
            setSelected(null)
            refresh()
          }}
        />
      )}
    </>
  )
}
