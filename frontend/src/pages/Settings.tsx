import { useState } from 'react'
import { BookOpen, Check, ShieldCheck } from 'lucide-react'
import { api } from '../shared/api'
import type { Config, Session } from '../shared/api'
import { bytes, err } from '../shared/format'
import { ErrorBox, PageTitle } from '../components/common'

export function Settings({
  session,
  config,
  refresh,
}: {
  session: Session
  config: Config | null
  refresh: () => void
}) {
  const [error, setError] = useState(''),
    [saved, setSaved] = useState(false)
  return (
    <>
      <PageTitle eyebrow="MAKE IT YOURS" title="A thoughtful setup.">
        Your profile, intelligence mode, and workspace limits.
      </PageTitle>
      <ErrorBox text={error} />
      <div className="settings-grid">
        <section className="panel settings-panel">
          <h2>Your profile</h2>
          <p>The name your teammates see.</p>
          <form
            onSubmit={async (e) => {
              e.preventDefault()
              try {
                await api('auth/me/', 'PATCH', Object.fromEntries(new FormData(e.currentTarget)))
                setSaved(true)
                refresh()
              } catch (e) {
                setError(err(e))
              }
            }}
          >
            <label>
              Display name
              <input name="name" defaultValue={session.user.name} maxLength={150} required />
            </label>
            <label>
              Email address
              <input value={session.user.email} readOnly />
            </label>
            <button className="primary">
              Save profile
              <Check size={16} />
            </button>
            {saved && (
              <span role="status" className="feedback-note">
                Profile saved.
              </span>
            )}
          </form>
        </section>
        <section className="panel settings-panel">
          <div className="panel-heading">
            <h2>Intelligence</h2>
            <span className="mode-pill">{config?.mode || 'Loading…'}</span>
          </div>
          <p>
            {config?.mode === 'demo'
              ? 'Deterministic search and verbatim extracts. No language model or paid API calls.'
              : 'Answers generated from retrieved evidence using the configured AI provider.'}
          </p>
          <dl>
            <div>
              <dt>Answer model</dt>
              <dd>{config?.model || '—'}</dd>
            </div>
            <div>
              <dt>Embedding model</dt>
              <dd>{config?.embedding_model || '—'}</dd>
            </div>
            <div>
              <dt>Maximum response</dt>
              <dd>{config?.max_output_tokens} tokens</dd>
            </div>
            <div>
              <dt>Provider timeout</dt>
              <dd>{config?.provider_timeout_seconds} seconds</dd>
            </div>
          </dl>
          <div className="soft-note">
            <ShieldCheck size={17} />
            <span>
              AI mode and provider credentials are managed by your administrator. API keys are never
              displayed here.
            </span>
          </div>
        </section>
        <section className="panel settings-panel">
          <h2>Usage guardrails</h2>
          <p>Configured per workspace to keep processing predictable.</p>
          <dl>
            <div>
              <dt>Documents used</dt>
              <dd>{config ? `${config.documents_used} / ${config.max_documents}` : '—'}</dd>
            </div>
            <div>
              <dt>Questions today</dt>
              <dd>
                {config ? `${config.questions_today} / ${config.max_questions_per_day}` : '—'}
              </dd>
            </div>
            <div>
              <dt>Maximum file size</dt>
              <dd>{config && bytes(config.max_upload_bytes)}</dd>
            </div>
          </dl>
          <small>
            The question count resets at midnight UTC. Submitted questions count even if the
            provider fails.
          </small>
        </section>
        <section className="panel settings-panel">
          <h2>Built on evidence</h2>
          <p>
            Responses include links to the passages used. When supporting information is missing,
            DocuMind says so.
          </p>
          <div className="soft-note">
            <BookOpen size={18} />
            <span>Always review the original source before making an important decision.</span>
          </div>
        </section>
      </div>
    </>
  )
}
