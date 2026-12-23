import { useState } from 'react'
import { FolderOpen, Trash2 } from 'lucide-react'
import { api } from '../shared/api'
import { err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { ErrorBox } from './common'

type Collection = { id: string; name: string; document_ids: string[] }

export function Collections({
  selected,
  select,
}: {
  selected: string[]
  select: (ids: string[]) => void
}) {
  const collections = useLoad<Collection[]>('collections/')
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function change(collection?: Collection) {
    if (
      collection &&
      !confirm(`Delete collection “${collection.name}”? Your documents will be kept.`)
    )
      return
    setBusy(true)
    setError('')
    try {
      if (collection) {
        await api(`collections/${collection.id}/`, 'DELETE')
      } else {
        await api('collections/', 'POST', { name, document_ids: selected })
        setName('')
      }
      collections.refresh()
    } catch (e) {
      setError(err(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="collections" aria-label="My collections">
      {collections.data?.map((collection) => (
        <div key={collection.id}>
          <button
            type="button"
            className="secondary"
            disabled={!collection.document_ids.length}
            onClick={() => select(collection.document_ids)}
          >
            <FolderOpen size={15} /> {collection.name} ({collection.document_ids.length})
          </button>
          <button
            type="button"
            className="icon-button"
            aria-label={`Delete collection ${collection.name}`}
            disabled={busy}
            onClick={() => void change(collection)}
          >
            <Trash2 size={15} />
          </button>
        </div>
      ))}
      {selected.length > 0 && (
        <div>
          <input
            aria-label="Collection name"
            placeholder="Name this selection"
            maxLength={80}
            value={name}
            disabled={busy}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault()
                if (name.trim() && !busy) void change()
              }
            }}
          />
          <button
            type="button"
            className="secondary"
            disabled={busy || !name.trim()}
            onClick={() => void change()}
          >
            Save collection
          </button>
          <button type="button" className="secondary" onClick={() => select([])}>
            Clear selection
          </button>
        </div>
      )}
      <ErrorBox text={error || collections.error} />
    </section>
  )
}
