import { useEffect, useRef, useSyncExternalStore } from 'react'
import type { ReactNode } from 'react'
import {
  ArrowUpRight,
  BookOpen,
  ChevronDown,
  FolderOpen,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Settings2,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react'
import type { Org, Session } from '../shared/api'

export const navigation = [
  { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
  { id: 'documents', label: 'Documents', icon: FolderOpen },
  { id: 'ask', label: 'Ask AI', icon: BookOpen },
  { id: 'organization', label: 'Organization', icon: Users },
  { id: 'settings', label: 'Settings', icon: Settings2 },
]

const compact = window.matchMedia('(max-width: 700px)')

function watchWidth(change: () => void) {
  compact.addEventListener('change', change)
  return () => compact.removeEventListener('change', change)
}

type Props = {
  page: string
  session: Session
  org?: Org
  brand: ReactNode
  switchOrg: (id: string) => void
  create: () => void
  logout: () => void
  children: ReactNode
}

export function Navigation({
  page,
  session,
  org,
  brand,
  switchOrg,
  create,
  logout,
  children,
}: Props) {
  const mobile = useSyncExternalStore(watchWidth, () => compact.matches)
  const drawer = useRef<HTMLDialogElement>(null)
  const current = navigation.find((item) => item.id === page) ?? navigation[0]
  function close() {
    drawer.current?.close()
  }
  useEffect(close, [page, org?.id])

  const sidebar = (
    <>
      {mobile && (
        <button aria-label="Close navigation" className="icon-button drawer-close" onClick={close}>
          <X />
        </button>
      )}
      <a href="#dashboard" className="brand-link" onClick={close}>
        {brand}
      </a>
      <div className="workspace-switch">
        <div className="workspace-avatar">{org?.name[0] || 'W'}</div>
        <label>
          <span>WORKSPACE</span>
          <select
            aria-label="Active workspace"
            value={org?.id || ''}
            onChange={(event) => {
              close()
              switchOrg(event.target.value)
            }}
          >
            <option disabled value="">
              Select workspace
            </option>
            {session.organizations.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <ChevronDown size={14} />
      </div>
      <div className="nav-caption">WORKSPACE</div>
      <nav aria-label="Workspace">
        {navigation.map((item) => (
          <a
            key={item.id}
            href={'#' + item.id}
            onClick={close}
            aria-current={current.id === item.id ? 'page' : undefined}
            className={current.id === item.id ? 'active' : ''}
          >
            <item.icon size={19} />
            {item.label}
            {item.id === 'ask' && (
              <span className="nav-new" aria-hidden="true">
                AI
              </span>
            )}
          </a>
        ))}
      </nav>
      <button
        className="new-workspace"
        onClick={() => {
          close()
          create()
        }}
      >
        <Plus size={17} />
        New workspace
      </button>
      <div className="sidebar-bottom">
        <div className="sidebar-note">
          <div>
            <ShieldCheck size={18} />
            <strong>Your knowledge stays yours.</strong>
          </div>
          <p>Answers are grounded in the documents shared with this workspace.</p>
          <a href="#settings" onClick={close}>
            Workspace details
            <ArrowUpRight size={14} />
          </a>
        </div>
        <button
          className="user-button"
          aria-label="Log out"
          onClick={() => {
            close()
            logout()
          }}
          title="Log out"
        >
          <span className="avatar">
            {(session.user.name || session.user.email)[0].toUpperCase()}
          </span>
          <span>
            <strong>{session.user.name || 'Your account'}</strong>
            <small>{org?.role || 'Member'}</small>
          </span>
          <LogOut size={17} />
        </button>
      </div>
    </>
  )

  return (
    <div className="app">
      <a
        href="#content"
        className="skip-link"
        onClick={(event) => {
          event.preventDefault()
          document.getElementById('content')?.focus()
        }}
      >
        Skip to content
      </a>
      {mobile ? (
        <dialog
          ref={drawer}
          id="navigation"
          className="drawer"
          aria-label="Workspace menu"
          onClick={(event) => {
            if (
              event.target === event.currentTarget &&
              event.clientX >= event.currentTarget.getBoundingClientRect().right
            )
              close()
          }}
        >
          {sidebar}
        </dialog>
      ) : (
        <aside className="sidebar">{sidebar}</aside>
      )}
      <div className="main-shell">
        <header className="topbar">
          {mobile && (
            <button
              className="icon-button mobile-toggle"
              aria-label="Open navigation"
              aria-controls="navigation"
              aria-haspopup="dialog"
              onClick={() => drawer.current?.showModal()}
            >
              <Menu />
            </button>
          )}
          <div className="breadcrumb">
            Workspace<span>/</span>
            <strong>{current.label}</strong>
          </div>
          <div className="topbar-right">
            <span className="private-label">
              <ShieldCheck size={14} />
              Private workspace
            </span>
            <span className="avatar small">{(session.user.name || 'U')[0]}</span>
          </div>
        </header>
        <main id="content" tabIndex={-1}>
          {children}
        </main>
        <footer>
          DocuMind AI <span>Built around your knowledge.</span>
          <span className="footer-right">
            <span className="green-dot" />
            Evidence comes first
          </span>
        </footer>
      </div>
    </div>
  )
}
