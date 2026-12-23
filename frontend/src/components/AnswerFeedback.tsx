import { useState } from 'react'
import type { FormEvent } from 'react'
import { ThumbsDown, ThumbsUp } from 'lucide-react'
import { api } from '../shared/api'
import type { Answer } from '../shared/api'

type Props = {
  answer: Answer
  onSaved: (answerId: string, helpful: boolean) => void
}

export function AnswerFeedback({ answer, onSaved }: Props) {
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)

  async function save(helpful: boolean, reason = '') {
    if (saving) return
    setSaving(true)
    setError('')
    setSaved(false)
    try {
      await api(`answers/${answer.id}/feedback/`, 'POST', { helpful, reason })
      onSaved(answer.id, helpful)
      setEditing(false)
      setSaved(true)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not save feedback.')
    } finally {
      setSaving(false)
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void save(false, String(new FormData(event.currentTarget).get('reason') ?? '').trim())
  }

  return (
    <div className="answer-feedback">
      <div role="group" aria-label="Rate this answer">
        <span>Helpful?</span>
        <button
          className="icon-button"
          aria-label="Helpful answer"
          disabled={saving}
          aria-pressed={answer.my_feedback === true}
          onClick={() => void save(true)}
        >
          <ThumbsUp size={16} />
        </button>
        <button
          className="icon-button"
          aria-label="Unhelpful answer"
          disabled={saving}
          aria-pressed={answer.my_feedback === false}
          aria-expanded={editing}
          onClick={() => {
            setEditing(true)
            setSaved(false)
            setError('')
          }}
        >
          <ThumbsDown size={16} />
        </button>
      </div>
      {editing && (
        <form onSubmit={submit}>
          <label>
            What could be better? (optional)
            <textarea name="reason" rows={3} maxLength={500} autoFocus disabled={saving} />
          </label>
          <div>
            <button
              type="button"
              className="secondary"
              disabled={saving}
              onClick={() => {
                setEditing(false)
                setError('')
              }}
            >
              Cancel
            </button>
            <button className="primary" disabled={saving}>
              Save feedback
            </button>
          </div>
        </form>
      )}
      {saved && (
        <p className="feedback-note" role="status">
          Feedback saved.
        </p>
      )}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
