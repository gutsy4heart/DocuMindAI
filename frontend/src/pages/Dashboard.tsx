import { useState } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  CheckCheck,
  CircleHelp,
  FileText,
  MessageSquareText,
  Plus,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import type { Doc, Org } from '../shared/api'
import { useLoad } from '../shared/useLoad'
import { ErrorBox, Empty, PageTitle } from '../components/common'
import { DocumentTable } from '../components/DocumentTable'
import { DocumentDetail } from '../components/DocumentDetail'

export function Dashboard({ name, org, maxBytes }: { maxBytes?: number; name: string; org: Org }) {
  const { data, error } = useLoad<{
    documents: number
    ready: number
    failed: number
    questions: number
    insufficient_evidence: number
    recent_documents: Doc[]
  }>('dashboard/', true)
  const [selected, setSelected] = useState<Doc | null>(null)
  return (
    <>
      <PageTitle
        eyebrow="YOUR WORKSPACE, AT A GLANCE"
        title={`A little more clarity${name ? ', ' + name.split(' ')[0] : ''}.`}
        action={
          org.role !== 'viewer' && (
            <a className="primary" href="#documents">
              <Plus size={17} />
              Upload document
            </a>
          )
        }
      >
        Everything your team knows, ready to work for you.
      </PageTitle>
      <ErrorBox text={error} />
      <div className="hero">
        <div className="hero-copy">
          <span className="eyebrow">FROM INFORMATION TO UNDERSTANDING</span>
          <h2>
            Good questions deserve
            <br />
            grounded answers.
          </h2>
          <p>
            Your next insight is already in your documents.
            <br />
            Bring it to the surface, with the sources to back it up.
          </p>
          <a className="lime-button" href="#ask">
            Ask your knowledge base
            <ArrowRight size={17} />
          </a>
        </div>
        <div className="knowledge-art" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="art-file art-file-one">
            <FileText />
            <span>POLICIES</span>
            <i />
            <i />
          </div>
          <div className="art-core">
            <Sparkles size={32} />
          </div>
          <div className="art-file art-file-two">
            <BookOpen />
            <span>HANDBOOKS</span>
            <i />
            <i />
          </div>
          <div className="art-label">
            <CheckCheck size={14} />
            Connected to your sources
          </div>
        </div>
      </div>
      <div className="stats">
        {[
          {
            label: 'Total documents',
            value: data?.documents,
            icon: FileText,
            sub: 'Your shared knowledge',
          },
          {
            label: 'Ready to explore',
            value: data?.ready,
            icon: CheckCheck,
            sub: 'Indexed and searchable',
          },
          {
            label: 'Questions asked',
            value: data?.questions,
            icon: MessageSquareText,
            sub: 'Curiosity, put to work',
          },
          {
            label: 'Needs attention',
            value: data?.failed,
            icon: CircleHelp,
            sub: 'Documents to review',
          },
        ].map((s) => (
          <div className="stat" key={s.label}>
            <div>
              <span>{s.label}</span>
              <s.icon size={18} />
            </div>
            <strong>{s.value ?? '—'}</strong>
            <small>{s.sub}</small>
          </div>
        ))}
      </div>
      <div className="dashboard-grid">
        <section className="panel recent">
          <div className="panel-head">
            <div>
              <h2>Your knowledge library</h2>
              <p>The latest additions to your workspace.</p>
            </div>
            <a className="text-link" href="#documents">
              View all
              <ArrowRight size={15} />
            </a>
          </div>
          {data?.recent_documents.length ? (
            <DocumentTable documents={data.recent_documents} open={setSelected} />
          ) : (
            <Empty title={data ? 'A fresh start.' : 'Loading your library…'}>
              {org.role === 'viewer'
                ? 'Your team has not added any documents yet.'
                : 'Add a document to start connecting the dots.'}
            </Empty>
          )}
        </section>
        <section className="panel start-panel">
          <span className="round-icon">
            <Sparkles size={21} />
          </span>
          <h2>Start with a question.</h2>
          <p>Find the detail you need, without reading every page.</p>
          {[
            'How many days of annual leave do employees receive?',
            'What is the return window?',
            'What are the password requirements?',
          ].map((q) => (
            <a
              key={q}
              href={'#ask?question=' + encodeURIComponent(q)}
              onClick={(e) => {
                e.preventDefault()
                sessionStorage.setItem('suggestedQuestion', q)
                location.hash = 'ask'
              }}
            >
              {q}
              <ArrowUpRight size={16} />
            </a>
          ))}
          <div className="source-note">
            <ShieldCheck size={16} />
            <span>Every answer links back to its source.</span>
          </div>
        </section>
      </div>
      {selected && (
        <DocumentDetail
          maxBytes={maxBytes}
          document={selected}
          org={org}
          close={() => setSelected(null)}
          changed={() => setSelected(null)}
        />
      )}
    </>
  )
}
