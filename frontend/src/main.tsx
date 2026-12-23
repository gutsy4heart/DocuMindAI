import { StrictMode, useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, Check, CheckCheck, ChevronDown, CircleHelp, Clock3, FileText, FolderOpen, Layers3, LayoutDashboard, LogOut, Menu, MessageSquareText, Plus, Search, Settings2, ShieldCheck, Sparkles, ThumbsDown, ThumbsUp, Trash2, UploadCloud, Users, X } from 'lucide-react'
import { api, ask, bootstrap } from './api'
import type { Answer, Config, Doc, Org, Session } from './api'
import './styles.css'

const navigation = [{ id: 'dashboard', label: 'Overview', icon: LayoutDashboard }, { id: 'documents', label: 'Documents', icon: FolderOpen }, { id: 'ask', label: 'Ask AI', icon: Sparkles }, { id: 'organization', label: 'Organization', icon: Users }, { id: 'settings', label: 'Settings', icon: Settings2 }]
const bytes = (n: number) => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB'
const date = (s: string) => new Date(s).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
const err = (e: unknown) => e instanceof Error ? e.message : 'Please try again.'
function useLoad<T>(path: string, poll = false) {
  const [data, setData] = useState<T | null>(null), [error, setError] = useState(''), [revision, bump] = useState(0)
  const refresh = useCallback(() => bump(n => n + 1), [])
  useEffect(() => {
    let active = true
    const load = () => api<T>(path).then(d => { if (active) { setData(d); setError('') } }).catch(e => { if (active) setError(err(e)) })
    void load()
    const timer = poll ? setInterval(load, 3000) : undefined
    return () => { active = false; clearInterval(timer) }
  }, [path, poll, revision])
  return { data, error, refresh }
}
function Brand() { return <div className="brand"><span className="brand-icon"><Layers3 size={23}/></span>DocuMind<span className="brand-ai">AI</span></div> }
function Status({ value }: { value: string }) { return <span className={'status status-' + value.toLowerCase()}><span/>{value === 'READY' ? 'Ready' : value.toLowerCase().replace(/^./, c => c.toUpperCase())}</span> }
function ErrorBox({ text }: { text: string }) { return text ? <div className="error" role="alert">{text}</div> : null }
function Empty({ title, children }: { title: string; children: ReactNode }) { return <div className="empty"><FolderOpen size={32}/><h3>{title}</h3><p>{children}</p></div> }
function PageTitle({ eyebrow, title, children, action }: { eyebrow: string; title: string; children: ReactNode; action?: ReactNode }) { return <div className="page-title"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{children}</p></div>{action}</div> }
function Modal({ title, children, close }: { title: string; children: ReactNode; close: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { ref.current?.showModal(); return () => ref.current?.close() }, [])
  return <dialog ref={ref} onCancel={close}><div className="modal-head"><h2>{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={close}><X/></button></div>{children}</dialog>
}
function Auth({ done }: { done: () => void }) {
  const [signup, setSignup] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState(''), [demo, setDemo] = useState(false)
  useEffect(() => { bootstrap().then(setDemo).catch(e => setError(err(e))) }, [])
  async function submit(e?: FormEvent<HTMLFormElement>) {
    e?.preventDefault(); setBusy(true); setError('')
    const values = e ? Object.fromEntries(new FormData(e.currentTarget)) : { email: 'demo@documind.local', password: 'Demo-DocuMind-2026!' }
    try { await api('auth/' + (e && signup ? 'register/' : 'login/'), 'POST', values); done() } catch (e) { setError(err(e)) } finally { setBusy(false) }
  }
  return <div className="auth-layout"><section className="auth-story"><Brand/><div className="story-copy"><div className="eyebrow">LESS SEARCHING. MORE KNOWING.</div><h1>Your documents.<br/>A clearer perspective.</h1><p>Turn scattered information into answers you can trace. A shared space for your team's collective knowledge.</p><div className="story-art" aria-hidden="true"><div className="paper p-one"><FileText/><i/><i/><i/></div><div className="paper p-two"><ShieldCheck/><i/><i/><i/></div><div className="art-answer"><Sparkles/><span>Every answer starts<br/>with your evidence.</span><CheckCheck/></div></div><div className="story-proof"><ShieldCheck size={18}/> Private workspaces <span>·</span> Verifiable sources</div></div><small>KNOWLEDGE, WITH CONTEXT.</small></section><section className="auth-form"><div className="auth-inner"><span className="eyebrow">YOUR KNOWLEDGE WORKSPACE</span><h2>{signup ? 'Make room for clarity.' : 'Welcome back.'}</h2><p>{signup ? 'Create an account. Build your first workspace.' : 'A little less searching. A lot more understanding.'}</p><ErrorBox text={error}/><form onSubmit={submit}>{signup && <label>Full name<input name="name" autoComplete="name" required maxLength={150}/></label>}<label>Email address<input name="email" type="email" autoComplete="email" placeholder="you@company.com" required/></label><label>Password<input name="password" type="password" autoComplete={signup ? 'new-password' : 'current-password'} minLength={signup ? 10 : undefined} required/></label><button className="primary full" disabled={busy}>{busy ? 'Connecting…' : signup ? 'Create account' : 'Log in'}<ArrowRight size={17}/></button></form><p className="auth-switch">{signup ? 'Already have an account?' : 'New to DocuMind?'} <button className="text-button" onClick={() => setSignup(!signup)}>{signup ? 'Log in' : 'Create an account'}</button></p>{demo && <div className="demo-entry"><span>JUST LOOKING AROUND?</span><button className="secondary full" disabled={busy} onClick={() => void submit()}><Sparkles size={16}/>Explore demo workspace<ArrowUpRight size={16}/></button><small>Synthetic documents. No paid AI calls.</small></div>}</div></section></div>
}
function CreateOrg({ done, close }: { done: () => void; close: () => void }) {
  const [error, setError] = useState(''), [busy, setBusy] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); try { await api('organizations/', 'POST', Object.fromEntries(new FormData(e.currentTarget))); done(); close() } catch (e) { setError(err(e)) } finally { setBusy(false) } }
  return <Modal title="Create a workspace" close={close}><p>Keep your documents and conversations together. Only members can access this workspace.</p><ErrorBox text={error}/><form onSubmit={submit}><label>Workspace name<input autoFocus name="name" placeholder="e.g. Northstar team" maxLength={120} required/></label><button className="primary" disabled={busy}>Create workspace<ArrowRight size={16}/></button></form></Modal>
}
function App() {
  const [session, setSession] = useState<Session | null>(null), [loading, setLoading] = useState(true), [page, setPage] = useState(location.hash.slice(1) || 'dashboard'), [create, setCreate] = useState(false), [mobile, setMobile] = useState(false), [error, setError] = useState('')
  const refresh = useCallback(() => { api<Session>('auth/me/').then(setSession).catch(() => setSession(null)).finally(() => setLoading(false)) }, [])
  useEffect(refresh, [refresh])
  useEffect(() => { const onHash = () => { setPage(location.hash.slice(1) || 'dashboard'); setMobile(false) }; window.addEventListener('hashchange', onHash); return () => window.removeEventListener('hashchange', onHash) }, [])
  if (loading) return <div className="loading-screen"><Brand/><p>Opening your workspace…</p></div>
  if (!session) return <Auth done={refresh}/>
  const org = session.organizations.find(o => o.id === session.active_organization)
  async function switchOrg(id: string) { try { await api(`organizations/${id}/`, 'POST'); refresh() } catch (e) { setError(err(e)) } }
  return <div className="app"><aside className={'sidebar ' + (mobile ? 'mobile-open' : '')}><a href="#dashboard" className="brand-link"><Brand/></a><div className="workspace-switch"><div className="workspace-avatar">{org?.name[0] || 'W'}</div><label><span>WORKSPACE</span><select aria-label="Active workspace" value={org?.id || ''} onChange={e => void switchOrg(e.target.value)}><option disabled value="">Select workspace</option>{session.organizations.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}</select></label><ChevronDown size={14}/></div><div className="nav-caption">WORKSPACE</div><nav>{navigation.map(n => <a key={n.id} href={'#' + n.id} className={page === n.id ? 'active' : ''}><n.icon size={19}/>{n.label}{n.id === 'ask' && <span className="nav-new">AI</span>}</a>)}</nav><button className="new-workspace" onClick={() => setCreate(true)}><Plus size={17}/>New workspace</button><div className="sidebar-bottom"><div className="sidebar-note"><div><ShieldCheck size={18}/><strong>Your knowledge stays yours.</strong></div><p>Answers are grounded in the documents shared with this workspace.</p><a href="#settings">Workspace details<ArrowUpRight size={14}/></a></div><button className="user-button" onClick={() => { api('auth/logout/', 'POST').then(refresh).catch(e => setError(err(e))) }} title="Log out"><span className="avatar">{(session.user.name || session.user.email)[0].toUpperCase()}</span><span><strong>{session.user.name || 'Your account'}</strong><small>{org?.role || 'Member'}</small></span><LogOut size={17}/></button></div></aside><div className="main-shell"><header className="topbar"><button className="icon-button mobile-toggle" aria-label="Toggle navigation" onClick={() => setMobile(!mobile)}><Menu/></button><div className="breadcrumb">Workspace<span>/</span><strong>{navigation.find(n => n.id === page)?.label || 'Overview'}</strong></div><div className="topbar-right"><span className="private-label"><ShieldCheck size={14}/>Private workspace</span><span className="avatar small">{(session.user.name || 'U')[0]}</span></div></header><main><ErrorBox text={error}/>{org ? <Workspace key={org.id} page={page} org={org} session={session} refreshSession={refresh}/> : <Empty title="Your next chapter starts here.">Create a workspace to upload your first document.<br/><button className="primary" onClick={() => setCreate(true)}>Create workspace<Plus size={16}/></button></Empty>}</main><footer>DocuMind AI <span>Built around your knowledge.</span><span className="footer-right"><span className="green-dot"/>Evidence comes first</span></footer></div>{create && <CreateOrg done={refresh} close={() => setCreate(false)}/>}</div>
}
function Workspace({ page, org, session, refreshSession }: { page: string; org: Org; session: Session; refreshSession: () => void }) {
  const config = useLoad<Config>('settings/', page === 'settings')
  return <>{config.data?.mode === 'demo' && <div className="mode-banner"><Sparkles size={14}/><strong>Demo workspace</strong><span>Explore document search and cited extracts. Responses are not generated by an LLM.</span><a href="#settings">About this mode<ArrowUpRight size={13}/></a></div>}{page === 'documents' ? <Documents maxBytes={config.data?.max_upload_bytes} org={org}/> : page === 'ask' ? <Ask config={config.data}/> : page === 'organization' ? <Organization org={org} refresh={refreshSession}/> : page === 'settings' ? <><ErrorBox text={config.error}/><Settings session={session} config={config.data} refresh={refreshSession}/></> : <Dashboard maxBytes={config.data?.max_upload_bytes} name={session.user.name} org={org}/>}</>
}
function DocumentTable({ documents, open }: { documents: Doc[]; open: (doc: Doc) => void }) {
  return <div className="table-wrap"><table><thead><tr><th>Document name</th><th>Status</th><th>Size</th><th>Added</th><th><span className="sr-only">Open</span></th></tr></thead><tbody>{documents.map(doc => <tr key={doc.id}><td><button className="document-name" onClick={() => open(doc)}><span className={'file-icon ' + (doc.latest_version?.filename.endsWith('.pdf') ? 'pdf' : '')}><FileText size={20}/></span><span><strong>{doc.title}</strong><small>{doc.latest_version?.filename.split('.').pop()?.toUpperCase()}<span>·</span>Version {doc.latest_version?.number}</small></span></button></td><td><Status value={doc.latest_version?.status || 'UPLOADED'}/></td><td className="muted">{bytes(doc.latest_version?.size || 0)}</td><td className="muted">{date(doc.created_at)}</td><td><button className="icon-button" aria-label={'Open ' + doc.title} onClick={() => open(doc)}><ArrowUpRight size={18}/></button></td></tr>)}</tbody></table></div>
}
function Dashboard({ name, org, maxBytes }: { maxBytes?: number; name: string; org: Org }) {
  const { data, error } = useLoad<{ documents: number; ready: number; failed: number; questions: number; insufficient_evidence: number; recent_documents: Doc[] }>('dashboard/', true)
  const [selected, setSelected] = useState<Doc | null>(null)
  return <><PageTitle eyebrow="YOUR WORKSPACE, AT A GLANCE" title={`A little more clarity${name ? ', ' + name.split(' ')[0] : ''}.`} action={<a className="primary" href="#documents"><Plus size={17}/>Upload document</a>}>Everything your team knows, ready to work for you.</PageTitle><ErrorBox text={error}/><div className="hero"><div className="hero-copy"><span className="eyebrow">FROM INFORMATION TO UNDERSTANDING</span><h2>Good questions deserve<br/>grounded answers.</h2><p>Your next insight is already in your documents.<br/>Bring it to the surface, with the sources to back it up.</p><a className="lime-button" href="#ask">Ask your knowledge base<ArrowRight size={17}/></a></div><div className="knowledge-art" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="art-file art-file-one"><FileText/><span>POLICIES</span><i/><i/></div><div className="art-core"><Sparkles size={32}/></div><div className="art-file art-file-two"><BookOpen/><span>HANDBOOKS</span><i/><i/></div><div className="art-label"><CheckCheck size={14}/>Connected to your sources</div></div></div><div className="stats">{[{ label: 'Total documents', value: data?.documents, icon: FileText, sub: 'Your shared knowledge' }, { label: 'Ready to explore', value: data?.ready, icon: CheckCheck, sub: 'Indexed and searchable' }, { label: 'Questions asked', value: data?.questions, icon: MessageSquareText, sub: 'Curiosity, put to work' }, { label: 'Needs attention', value: data?.failed, icon: CircleHelp, sub: 'Documents to review' }].map(s => <div className="stat" key={s.label}><div><span>{s.label}</span><s.icon size={18}/></div><strong>{s.value ?? '—'}</strong><small>{s.sub}</small></div>)}</div><div className="dashboard-grid"><section className="panel recent"><div className="panel-head"><div><h2>Your knowledge library</h2><p>The latest additions to your workspace.</p></div><a className="text-link" href="#documents">View all<ArrowRight size={15}/></a></div>{data?.recent_documents.length ? <DocumentTable documents={data.recent_documents} open={setSelected}/> : <Empty title={data ? 'A fresh start.' : 'Loading your library…'}>Add a document to start connecting the dots.</Empty>}</section><section className="panel start-panel"><span className="round-icon"><Sparkles size={21}/></span><h2>Start with a question.</h2><p>Find the detail you need, without reading every page.</p>{['How many days of annual leave do employees receive?', 'What is the return window?', 'What are the password requirements?'].map(q => <a key={q} href={'#ask?question=' + encodeURIComponent(q)} onClick={e => { e.preventDefault(); sessionStorage.setItem('suggestedQuestion', q); location.hash = 'ask' }}>{q}<ArrowUpRight size={16}/></a>)}<div className="source-note"><ShieldCheck size={16}/><span>Every answer links back to its source.</span></div></section></div>{selected && <DocumentDetail maxBytes={maxBytes} document={selected} org={org} close={() => setSelected(null)} changed={() => setSelected(null)}/>}</>
}
function uploadForm(file: File, maxBytes?: number) {
  if (!file.size) throw new Error('This file is empty.')
  if (maxBytes != null && file.size > maxBytes) {
    throw new Error(`File exceeds the ${bytes(maxBytes)} upload limit.`)
  }
  const form = new FormData()
  form.append('file', file)
  return form
}

function Documents({ org, maxBytes }: { maxBytes?: number; org: Org }) {
  const { data, error, refresh } = useLoad<Doc[]>('documents/', true), [filter, setFilter] = useState(''), [status, setStatus] = useState('all'), [selected, setSelected] = useState<Doc | null>(null), [uploadError, setUploadError] = useState(''), [busy, setBusy] = useState(false), [notice, setNotice] = useState(''), [dragging, setDragging] = useState(false)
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
          const result = await api<Doc & { deduplicated: boolean }>(
            'documents/', 'POST', uploadForm(file, maxBytes),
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
  const filtered = data?.filter(d => d.title.toLowerCase().includes(filter.toLowerCase()) && (status === 'all' || d.latest_version?.status === status)) || []
  return <><PageTitle eyebrow="YOUR SHARED KNOWLEDGE" title="A home for every document." action={org.role !== 'viewer' && <button className="primary" disabled={busy} onClick={() => input.current?.click()}><Plus size={17}/>Upload document</button>}>Add, organize, and explore the information that matters.</PageTitle><ErrorBox text={error || uploadError}/>{notice && <div className="notice" role="status"><Check size={16}/>{notice}<button className="icon-button" aria-label="Dismiss notification" onClick={() => setNotice('')}><X size={14}/></button></div>}{org.role !== 'viewer' && <div className={'dropzone ' + (dragging ? 'dragging' : '')} onDragOver={e => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={e => { e.preventDefault(); setDragging(false); if (!busy) void upload(e.dataTransfer.files) }}><div className="upload-icon"><UploadCloud size={26}/></div><div><strong>{busy ? 'Uploading your document…' : 'Drop your documents here'}</strong><p>PDF, DOCX or TXT{maxBytes != null && ` · Up to ${bytes(maxBytes)} per file`}</p></div><button className="secondary" onClick={() => input.current?.click()} disabled={busy}>Browse files<Plus size={16}/></button><input ref={input} className="sr-only" aria-label="Upload document file" type="file" accept=".pdf,.docx,.txt" multiple onChange={e => void upload(e.target.files)}/></div>}<section className="panel"><div className="panel-head document-toolbar"><div className="tabs"><button className={status === 'all' ? 'selected' : ''} onClick={() => setStatus('all')}>All documents <span>{data?.length || 0}</span></button><button className={status === 'READY' ? 'selected' : ''} onClick={() => setStatus('READY')}>Ready</button><button className={status === 'FAILED' ? 'selected' : ''} onClick={() => setStatus('FAILED')}>Needs attention</button></div><label className="search-input"><Search size={16}/><input aria-label="Search documents" placeholder="Search documents…" value={filter} onChange={e => setFilter(e.target.value)}/></label></div>{filtered.length ? <DocumentTable documents={filtered} open={setSelected}/> : <Empty title={data ? 'No documents here yet.' : 'Loading documents…'}>{filter ? 'Try another search.' : 'Upload your first document to make it searchable.'}</Empty>}<div className="table-footer">{filtered.length} document{filtered.length !== 1 ? 's' : ''}<span><ShieldCheck size={13}/>Visible only to this workspace</span></div></section>{selected && <DocumentDetail maxBytes={maxBytes} document={selected} org={org} close={() => setSelected(null)} changed={() => { setSelected(null); refresh() }}/>}</>
}
function DocumentDetail({ document, org, close, changed, maxBytes }: { maxBytes?: number; document: Doc; org: Org; close: () => void; changed: () => void }) {
  const { data, error, refresh } = useLoad<Doc>(`documents/${document.id}/`, true), [actionError, setActionError] = useState(''), [busy, setBusy] = useState(false)
  async function action(work: () => Promise<unknown>) { setActionError(''); setBusy(true); try { await work(); refresh() } catch (e) { setActionError(err(e)) } finally { setBusy(false) } }
  return <Modal title={document.title} close={close}><ErrorBox text={error || actionError}/><p>Active version: <strong>{data?.active_version || 'Waiting for first index'}</strong>. A new version becomes active when indexing completes.</p>{data?.versions?.map(v => <div className="version" key={v.id}><div className="version-row"><span className="file-icon"><FileText size={20}/></span><div><strong>Version {v.number} · {v.filename}</strong><small>{bytes(v.size)} · {date(v.created_at)}</small></div><Status value={v.status}/></div>{v.status === 'PROCESSING' || v.status === 'QUEUED' ? <progress value={v.progress} max={100} aria-label="Indexing progress"/> : null}{v.error && <ErrorBox text={v.error}/>}<div className="version-bottom"><a className="text-link" href={`/api/v1/documents/${document.id}/versions/${v.number}/download/`} target="_blank" rel="noreferrer"><ArrowDownToLine size={14}/>Open source file</a><small>SHA-256 {v.checksum.slice(0, 12)}…</small></div></div>)}{org.role !== 'viewer' && <div className="modal-actions"><label className="secondary file-label">Upload new version<input aria-label="Upload new version" type="file" accept=".pdf,.docx,.txt" disabled={busy} onChange={e => { const file = e.target.files?.[0]; e.target.value = ''; if (file) void action(() => api(`documents/${document.id}/versions/`, 'POST', uploadForm(file, maxBytes))) }}/></label>{data?.latest_version?.status === 'FAILED' && <button className="secondary" disabled={busy} onClick={() => void action(() => api(`documents/${document.id}/status/`, 'POST'))}>Retry indexing</button>}<button className="danger" disabled={busy} onClick={() => { if (confirm('Delete this document and all its versions?')) void action(async () => { await api(`documents/${document.id}/`, 'DELETE'); changed() }) }}><Trash2 size={15}/>Delete</button></div>}</Modal>
}
type Collection = { id: string; name: string; document_ids: string[] }

function Collections({ selected, select }: { selected: string[]; select: (ids: string[]) => void }) {
  const collections = useLoad<Collection[]>('collections/')
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function change(collection?: Collection) {
    if (collection && !confirm(`Delete collection “${collection.name}”? Your documents will be kept.`)) return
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

  return <section className="collections" aria-label="My collections">
    {collections.data?.map(collection => (
      <div key={collection.id}>
        <button type="button" className="secondary" disabled={!collection.document_ids.length}
          onClick={() => select(collection.document_ids)}>
          <FolderOpen size={15}/> {collection.name} ({collection.document_ids.length})
        </button>
        <button type="button" className="icon-button" aria-label={`Delete collection ${collection.name}`}
          disabled={busy} onClick={() => void change(collection)}><Trash2 size={15}/></button>
      </div>
    ))}
    {selected.length > 0 && <div>
      <input aria-label="Collection name" placeholder="Name this selection" maxLength={80}
        value={name} disabled={busy} onChange={e => setName(e.target.value)}
        onKeyDown={e => {
          if (e.key === 'Enter') {
            e.preventDefault()
            if (name.trim() && !busy) void change()
          }
        }}/>
      <button type="button" className="secondary" disabled={busy || !name.trim()}
        onClick={() => void change()}>Save collection</button>
      <button type="button" className="secondary" onClick={() => select([])}>Clear selection</button>
    </div>}
    <ErrorBox text={error || collections.error}/>
  </section>
}

function Ask({ config }: { config: Config | null }) {
  const [question, setQuestion] = useState(() => { const q = sessionStorage.getItem('suggestedQuestion') || ''; sessionStorage.removeItem('suggestedQuestion'); return q }), [currentQuestion, setCurrentQuestion] = useState(''), [answer, setAnswer] = useState<Answer | null>(null), [busy, setBusy] = useState(false), [error, setError] = useState(''), [feedback, setFeedback] = useState('')
  const history = useLoad<Answer[]>('questions/')
  const documents = useLoad<Doc[]>('documents/')
  const [selected, setSelected] = useState<string[]>([])
  const [draft, setDraft] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    setFeedback('')
    setCurrentQuestion(question)
    setAnswer(null)
    setDraft('')
    try {
      const result = await ask({ question, document_ids: selected.length ? selected : undefined }, setDraft)
      setAnswer(result)
      history.refresh()
    } catch (e) {
      setError(err(e))
    } finally {
      setDraft('')
      setBusy(false)
    }
  }
  async function rate(helpful: boolean) { if (!answer) return; const reason = !helpful ? prompt('What could be better? (optional)') || '' : ''; try { await api(`answers/${answer.id}/feedback/`, 'POST', { helpful, reason }); setFeedback('Thanks. Your feedback has been saved.') } catch (e) { setError(err(e)) } }
  return <><PageTitle eyebrow="ANSWERS WITH A PAPER TRAIL" title="Ask. Understand. Explore." action={<span className="mode-pill"><Sparkles size={14}/>{config?.mode === 'real' ? 'Real AI' : 'Demo mode'}</span>}>A conversation with your knowledge, grounded in your sources.</PageTitle><div className="ask-layout"><section className="ask-main"><form className="question-form" onSubmit={submit}><label htmlFor="question">What would you like to know?</label><details className="source-selector">
      <summary>{selected.length ? `Selected documents (${selected.length})` : 'Search all documents'}</summary>
      <ErrorBox text={documents.error}/>
      {documents.data?.filter(doc => doc.active_version).map(doc =>
        <label key={doc.id}><input type="checkbox" checked={selected.includes(doc.id)}
          onChange={e => setSelected(ids => e.target.checked ? [...ids, doc.id] : ids.filter(id => id !== doc.id))}/>
          {doc.title}</label>)}
      <Collections selected={selected} select={setSelected}/>
    </details><textarea id="question" placeholder="Ask a question about your documents…" value={question} onChange={e => setQuestion(e.target.value)} required minLength={3} maxLength={2000}/><div><span><ShieldCheck size={14}/>Only your workspace documents</span><button className="primary" disabled={busy}>{busy ? 'Finding evidence…' : 'Ask question'}<ArrowRight size={17}/></button></div></form><ErrorBox text={error}/>{busy && draft && <article className="answer-card" aria-busy="true">
      <div className="answer-head"><Sparkles size={18}/>Draft · Checking sources…</div>
      <div className="answer-text">{draft}</div>
    </article>}{busy && !draft && <div className="answer-loading" role="status"><Sparkles size={24}/><h3>Connecting the dots…</h3><p>Searching your documents for supporting evidence.</p></div>}{answer && <article className="answer-card"><div className="answer-question"><MessageSquareText size={18}/><h2>{currentQuestion}</h2></div><div className="answer-head"><span className="round-icon"><Sparkles size={18}/></span><strong>DocuMind</strong><span className="mode-pill">{answer.mode === 'demo' ? 'Demo extract' : answer.used_model}</span></div>{answer.degraded && <div className="notice">AI provider unavailable. Showing a document extract.</div>}<div className="answer-text">{answer.answer}</div>{answer.citations.length > 0 && <><div className="sources-title"><BookOpen size={15}/><strong>Explore the evidence</strong><span>{answer.citations.length} sources</span></div><div className="citations">{answer.citations.map((c, i) => <a href={c.url} target="_blank" rel="noreferrer" className="citation" key={c.chunk_id}><div><span className="citation-number">{i + 1}</span><strong>{c.document_title}</strong><ArrowUpRight size={15}/></div><span className="citation-location">{c.page_or_section} · Version {c.version}</span><p>“{c.snippet}”</p></a>)}</div></>}<div className="answer-footer"><span><Clock3 size={13}/>{answer.latency_ms} ms · {answer.used_model}</span><div><span>Helpful?</span><button className="icon-button" aria-label="Helpful answer" onClick={() => void rate(true)}><ThumbsUp size={16}/></button><button className="icon-button" aria-label="Unhelpful answer" onClick={() => void rate(false)}><ThumbsDown size={16}/></button></div></div>{feedback && <p className="feedback-note" role="status">{feedback}</p>}</article>}{!answer && !busy && <div className="ask-empty"><div className="ask-emblem"><Sparkles size={38}/></div><h2>Knowledge is better with context.</h2><p>Ask a specific question. We'll find the relevant passages<br/>and show you exactly where they came from.</p><div><span><Check size={14}/>Sources included</span><span><Check size={14}/>Workspace scoped</span></div></div>}</section><aside className="panel history"><div className="panel-head"><h2>Recent questions</h2><Clock3 size={17}/></div><ErrorBox text={history.error}/>{history.data?.length ? history.data.map(h => <button disabled={busy} key={h.id} className={'history-item ' + (answer?.id === h.id ? 'selected' : '')} onClick={() => { setAnswer(h); setCurrentQuestion(h.question || ''); setFeedback(''); setError('') }}><MessageSquareText size={15}/><span>{h.question}<small>{h.created_at && date(h.created_at)}</small></span><ArrowUpRight size={14}/></button>) : <p className="history-empty">Your conversations will appear here. Start with something you're curious about.</p>}<div className="history-tip"><BookOpen size={18}/><strong>A useful starting point</strong><p>Try a focused question such as “How many days of annual leave do employees receive?”</p></div></aside></div></>
}
function Organization({ org, refresh }: { org: Org; refresh: () => void }) {
  const members = useLoad<{ id: number; name: string; email: string; role: string }[]>(`organizations/${org.id}/members/`), [error, setError] = useState(''), [notice, setNotice] = useState('')
  async function change(work: () => Promise<unknown>) { try { await work(); setError(''); setNotice('Workspace updated.'); members.refresh(); refresh() } catch (e) { setError(err(e)) } }
  return <><PageTitle eyebrow="BETTER TOGETHER" title="Your people. Shared understanding.">Manage access to {org.name}. Your role is {org.role}.</PageTitle><ErrorBox text={error || members.error}/>{notice && <div className="notice" role="status">{notice}</div>}<section className="panel settings-panel"><h2>Workspace details</h2><form onSubmit={e => { e.preventDefault(); const name = new FormData(e.currentTarget).get('name'); void change(() => api(`organizations/${org.id}/`, 'PATCH', { name })) }}><label>Workspace name<input name="name" defaultValue={org.name} maxLength={120} required disabled={org.role !== 'owner'}/></label>{org.role === 'owner' && <button className="primary">Save changes<Check size={16}/></button>}</form></section><section className="panel"><div className="panel-head"><div><h2>Workspace members</h2><p>Owners manage access. Editors manage documents. Viewers ask and explore.</p></div><Users size={20}/></div><div className="members">{members.data?.map(m => <div className="member" key={m.id}><span className="avatar">{(m.name || m.email)[0].toUpperCase()}</span><div><strong>{m.name || m.email}</strong><small>{m.email}</small></div>{org.role === 'owner' ? <><select aria-label={'Role for ' + m.email} value={m.role} onChange={e => void change(() => api(`organizations/${org.id}/members/`, 'POST', { email: m.email, role: e.target.value }))}>{['owner', 'editor', 'viewer'].map(role => <option key={role}>{role}</option>)}</select><button className="icon-button" aria-label={'Remove ' + m.email} onClick={() => { if (confirm('Remove this member from the workspace?')) void change(() => api(`organizations/${org.id}/members/${m.id}/`, 'DELETE')) }}><X size={16}/></button></> : <span className="role-label">{m.role}</span>}</div>)}</div>{org.role === 'owner' && <form className="member-form" onSubmit={e => { e.preventDefault(); const data = Object.fromEntries(new FormData(e.currentTarget)); void change(() => api(`organizations/${org.id}/members/`, 'POST', data)) }}><label>Add an existing account<input name="email" type="email" placeholder="teammate@company.com" required/></label><label>Role<select name="role"><option value="viewer">Viewer</option><option value="editor">Editor</option><option value="owner">Owner</option></select></label><button className="primary">Add member<Plus size={16}/></button><small>Ask your teammate to create an account before adding them.</small></form>}</section>{org.role === 'owner' && <div className="danger-zone"><div><h3>Delete workspace</h3><p>Permanently remove its documents, index, members, and conversations.</p></div><button className="danger" onClick={() => { if (confirm(`Permanently delete ${org.name} and all its data?`)) void change(() => api(`organizations/${org.id}/`, 'DELETE')) }}>Delete workspace</button></div>}</>
}
function Settings({ session, config, refresh }: { session: Session; config: Config | null; refresh: () => void }) {
  const [error, setError] = useState(''), [saved, setSaved] = useState(false)
  return <><PageTitle eyebrow="MAKE IT YOURS" title="A thoughtful setup.">Your profile, intelligence mode, and workspace limits.</PageTitle><ErrorBox text={error}/><div className="settings-grid"><section className="panel settings-panel"><h2>Your profile</h2><p>The name your teammates see.</p><form onSubmit={async e => { e.preventDefault(); try { await api('auth/me/', 'PATCH', Object.fromEntries(new FormData(e.currentTarget))); setSaved(true); refresh() } catch (e) { setError(err(e)) } }}><label>Display name<input name="name" defaultValue={session.user.name} maxLength={150} required/></label><label>Email address<input value={session.user.email} readOnly/></label><button className="primary">Save profile<Check size={16}/></button>{saved && <span role="status" className="feedback-note">Profile saved.</span>}</form></section><section className="panel settings-panel"><div className="panel-heading"><h2>Intelligence</h2><span className="mode-pill">{config?.mode || 'Loading…'}</span></div><p>{config?.mode === 'demo' ? 'Deterministic search and verbatim extracts. No language model or paid API calls.' : 'Answers generated from retrieved evidence using the configured AI provider.'}</p><dl><div><dt>Answer model</dt><dd>{config?.model || '—'}</dd></div><div><dt>Embedding model</dt><dd>{config?.embedding_model || '—'}</dd></div><div><dt>Maximum response</dt><dd>{config?.max_output_tokens} tokens</dd></div><div><dt>Provider timeout</dt><dd>{config?.provider_timeout_seconds} seconds</dd></div></dl><div className="soft-note"><ShieldCheck size={17}/><span>AI mode and provider credentials are managed by your administrator. API keys are never displayed here.</span></div></section><section className="panel settings-panel"><h2>Usage guardrails</h2><p>Configured per workspace to keep processing predictable.</p><dl><div><dt>Documents used</dt><dd>{config ? `${config.documents_used} / ${config.max_documents}` : '—'}</dd></div><div><dt>Questions today</dt><dd>{config ? `${config.questions_today} / ${config.max_questions_per_day}` : '—'}</dd></div><div><dt>Maximum file size</dt><dd>{config && bytes(config.max_upload_bytes)}</dd></div></dl><small>The question count resets at midnight UTC. Submitted questions count even if the provider fails.</small></section><section className="panel settings-panel"><h2>Built on evidence</h2><p>Responses include links to the passages used. When supporting information is missing, DocuMind says so.</p><div className="soft-note"><BookOpen size={18}/><span>Always review the original source before making an important decision.</span></div></section></div></>
}

createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)
