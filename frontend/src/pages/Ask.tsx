import { useState } from 'react'
import type { FormEvent } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Check,
  Clock3,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { ask } from '../shared/api'
import type { Answer, Config, Doc } from '../shared/api'
import { AnswerFeedback } from '../components/AnswerFeedback'
import { date, err } from '../shared/format'
import { useLoad } from '../shared/useLoad'
import { ErrorBox, PageTitle } from '../components/common'
import { Collections } from '../components/Collections'

export function Ask({ config }: { config: Config | null }) {
  const [question, setQuestion] = useState(() => {
      const q = sessionStorage.getItem('suggestedQuestion') || ''
      sessionStorage.removeItem('suggestedQuestion')
      return q
    }),
    [currentQuestion, setCurrentQuestion] = useState(''),
    [answer, setAnswer] = useState<Answer | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const history = useLoad<Answer[]>('questions/')
  const documents = useLoad<Doc[]>('documents/')
  const [selected, setSelected] = useState<string[]>([])
  const [draft, setDraft] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    setCurrentQuestion(question)
    setAnswer(null)
    setDraft('')
    try {
      const result = await ask(
        { question, document_ids: selected.length ? selected : undefined },
        setDraft,
      )
      setAnswer(result)
      history.refresh()
    } catch (e) {
      setError(err(e))
    } finally {
      setDraft('')
      setBusy(false)
    }
  }
  function recordFeedback(answerId: string, helpful: boolean) {
    setAnswer((current) =>
      current?.id === answerId ? { ...current, my_feedback: helpful } : current,
    )
    history.refresh()
  }
  return (
    <>
      <PageTitle
        eyebrow="ANSWERS WITH A PAPER TRAIL"
        title="Ask. Understand. Explore."
        action={
          <span className="mode-pill">
            <Sparkles size={14} />
            {config?.mode === 'real' ? 'Real AI' : 'Demo mode'}
          </span>
        }
      >
        A conversation with your knowledge, grounded in your sources.
      </PageTitle>
      <div className="ask-layout">
        <section className="ask-main">
          <form className="question-form" onSubmit={submit}>
            <label htmlFor="question">What would you like to know?</label>
            <details className="source-selector">
              <summary>
                {selected.length
                  ? `Selected documents (${selected.length})`
                  : 'Search all documents'}
              </summary>
              <ErrorBox text={documents.error} />
              {documents.data
                ?.filter((doc) => doc.active_version)
                .map((doc) => (
                  <label key={doc.id}>
                    <input
                      type="checkbox"
                      checked={selected.includes(doc.id)}
                      onChange={(e) =>
                        setSelected((ids) =>
                          e.target.checked ? [...ids, doc.id] : ids.filter((id) => id !== doc.id),
                        )
                      }
                    />
                    {doc.title}
                  </label>
                ))}
              <Collections selected={selected} select={setSelected} />
            </details>
            <textarea
              id="question"
              placeholder="Ask a question about your documents…"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              required
              minLength={3}
              maxLength={2000}
            />
            <div>
              <span>
                <ShieldCheck size={14} />
                Only your workspace documents
              </span>
              <button className="primary" disabled={busy}>
                {busy ? 'Finding evidence…' : 'Ask question'}
                <ArrowRight size={17} />
              </button>
            </div>
          </form>
          <ErrorBox text={error} />
          {busy && draft && (
            <article className="answer-card" aria-busy="true">
              <div className="answer-head">
                <Sparkles size={18} />
                Draft · Checking sources…
              </div>
              <div className="answer-text">{draft}</div>
            </article>
          )}
          {busy && !draft && (
            <div className="answer-loading" role="status">
              <Sparkles size={24} />
              <h3>Connecting the dots…</h3>
              <p>Searching your documents for supporting evidence.</p>
            </div>
          )}
          {answer && (
            <article className="answer-card">
              <div className="answer-question">
                <MessageSquareText size={18} />
                <h2>{currentQuestion}</h2>
              </div>
              <div className="answer-head">
                <span className="round-icon">
                  <Sparkles size={18} />
                </span>
                <strong>DocuMind</strong>
                <span className="mode-pill">
                  {answer.mode === 'demo' ? 'Demo extract' : answer.used_model}
                </span>
              </div>
              {answer.degraded && (
                <div className="notice">AI provider unavailable. Showing a document extract.</div>
              )}
              <div className="answer-text">{answer.answer}</div>
              {answer.citations.length > 0 && (
                <>
                  <div className="sources-title">
                    <BookOpen size={15} />
                    <strong>Explore the evidence</strong>
                    <span>{answer.citations.length} sources</span>
                  </div>
                  <div className="citations">
                    {answer.citations.map((c, i) => (
                      <a
                        href={c.url}
                        target="_blank"
                        rel="noreferrer"
                        className="citation"
                        key={c.chunk_id}
                      >
                        <div>
                          <span className="citation-number">{i + 1}</span>
                          <strong>{c.document_title}</strong>
                          <ArrowUpRight size={15} />
                        </div>
                        <span className="citation-location">
                          {c.page_or_section} · Version {c.version}
                        </span>
                        <p>“{c.snippet}”</p>
                      </a>
                    ))}
                  </div>
                </>
              )}
              <div className="answer-footer">
                <span>
                  <Clock3 size={13} />
                  {answer.latency_ms} ms · {answer.used_model}
                </span>
              </div>
              <AnswerFeedback key={answer.id} answer={answer} onSaved={recordFeedback} />
            </article>
          )}
          {!answer && !busy && (
            <div className="ask-empty">
              <div className="ask-emblem">
                <Sparkles size={38} />
              </div>
              <h2>Knowledge is better with context.</h2>
              <p>
                Ask a specific question. We'll find the relevant passages
                <br />
                and show you exactly where they came from.
              </p>
              <div>
                <span>
                  <Check size={14} />
                  Sources included
                </span>
                <span>
                  <Check size={14} />
                  Workspace scoped
                </span>
              </div>
            </div>
          )}
        </section>
        <aside className="panel history">
          <div className="panel-head">
            <h2>Recent questions</h2>
            <Clock3 size={17} />
          </div>
          <ErrorBox text={history.error} />
          {history.data?.length ? (
            history.data.map((h) => (
              <button
                disabled={busy}
                key={h.id}
                className={'history-item ' + (answer?.id === h.id ? 'selected' : '')}
                onClick={() => {
                  setAnswer(h)
                  setCurrentQuestion(h.question || '')
                  setError('')
                }}
              >
                <MessageSquareText size={15} />
                <span>
                  {h.question}
                  <small>{h.created_at && date(h.created_at)}</small>
                </span>
                <ArrowUpRight size={14} />
              </button>
            ))
          ) : (
            <p className="history-empty">
              Your conversations will appear here. Start with something you're curious about.
            </p>
          )}
          <div className="history-tip">
            <BookOpen size={18} />
            <strong>A useful starting point</strong>
            <p>
              Try a focused question such as “How many days of annual leave do employees receive?”
            </p>
          </div>
        </aside>
      </div>
    </>
  )
}
