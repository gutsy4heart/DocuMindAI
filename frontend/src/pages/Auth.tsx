import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight, ArrowUpRight, CheckCheck, FileText, ShieldCheck, Sparkles } from 'lucide-react'
import { api, bootstrap } from '../shared/api'
import { err } from '../shared/format'
import { Brand, ErrorBox } from '../components/common'

export function Auth({ done }: { done: () => void }) {
  const [signup, setSignup] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(''),
    [demo, setDemo] = useState(false)
  useEffect(() => {
    bootstrap()
      .then(setDemo)
      .catch((e) => setError(err(e)))
  }, [])
  async function submit(e?: FormEvent<HTMLFormElement>) {
    e?.preventDefault()
    setBusy(true)
    setError('')
    const values = e
      ? Object.fromEntries(new FormData(e.currentTarget))
      : { email: 'demo@documind.local', password: 'Demo-DocuMind-2026!' }
    try {
      await api('auth/' + (e && signup ? 'register/' : 'login/'), 'POST', values)
      done()
    } catch (e) {
      setError(err(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="auth-layout">
      <section className="auth-story">
        <Brand />
        <div className="story-copy">
          <div className="eyebrow">LESS SEARCHING. MORE KNOWING.</div>
          <h1>
            Your documents.
            <br />A clearer perspective.
          </h1>
          <p>
            Turn scattered information into answers you can trace. A shared space for your team's
            collective knowledge.
          </p>
          <div className="story-art" aria-hidden="true">
            <div className="paper p-one">
              <FileText />
              <i />
              <i />
              <i />
            </div>
            <div className="paper p-two">
              <ShieldCheck />
              <i />
              <i />
              <i />
            </div>
            <div className="art-answer">
              <Sparkles />
              <span>
                Every answer starts
                <br />
                with your evidence.
              </span>
              <CheckCheck />
            </div>
          </div>
          <div className="story-proof">
            <ShieldCheck size={18} /> Private workspaces <span>·</span> Verifiable sources
          </div>
        </div>
        <small>KNOWLEDGE, WITH CONTEXT.</small>
      </section>
      <section className="auth-form">
        <div className="auth-inner">
          <span className="eyebrow">YOUR KNOWLEDGE WORKSPACE</span>
          <h2>{signup ? 'Make room for clarity.' : 'Welcome back.'}</h2>
          <p>
            {signup
              ? 'Create an account. Build your first workspace.'
              : 'A little less searching. A lot more understanding.'}
          </p>
          <ErrorBox text={error} />
          <form onSubmit={submit}>
            {signup && (
              <label>
                Full name
                <input name="name" autoComplete="name" required maxLength={150} />
              </label>
            )}
            <label>
              Email address
              <input
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@company.com"
                required
              />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                autoComplete={signup ? 'new-password' : 'current-password'}
                minLength={signup ? 10 : undefined}
                required
              />
            </label>
            <button className="primary full" disabled={busy}>
              {busy ? 'Connecting…' : signup ? 'Create account' : 'Log in'}
              <ArrowRight size={17} />
            </button>
          </form>
          <p className="auth-switch">
            {signup ? 'Already have an account?' : 'New to DocuMind?'}{' '}
            <button className="text-button" onClick={() => setSignup(!signup)}>
              {signup ? 'Log in' : 'Create an account'}
            </button>
          </p>
          {demo && (
            <div className="demo-entry">
              <span>JUST LOOKING AROUND?</span>
              <button className="secondary full" disabled={busy} onClick={() => void submit()}>
                <Sparkles size={16} />
                Explore demo workspace
                <ArrowUpRight size={16} />
              </button>
              <small>Synthetic documents. No paid AI calls.</small>
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
