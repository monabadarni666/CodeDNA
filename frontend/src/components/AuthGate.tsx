import { useState, type FormEvent, type ReactNode } from 'react'
import { clearSessionAuth, setSessionAuth } from '../lib/sessionAuth'
import { codedna } from '../lib/api'

/** Public-build-only login. For actual multiuser auth use an IdP in a later release. */
export default function AuthGate({ children }: { children: ReactNode }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [authenticated, setAuthenticated] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (import.meta.env.VITE_CODEDNA_REQUIRE_LOGIN !== 'true') return <>{children}</>
  if (authenticated) return <>{children}</>

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !username.trim() || !password) return
    setBusy(true)
    setError('')
    setSessionAuth(username.trim(), password)
    try {
      await codedna.health()
      setPassword('')
      setAuthenticated(true)
    } catch {
      clearSessionAuth()
      setError('Could not sign in. Check your credentials and connection.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="codedna-login">
      <form className="codedna-login-panel" onSubmit={submit}>
        <div className="codedna-login-sparkle">✦</div>
        <h1>Code<span>DNA</span></h1>
        <p>Private workspace · Pink Glitter Edition</p>
        <label htmlFor="codedna-user">Username</label>
        <input id="codedna-user" value={username} autoComplete="username" onChange={e => setUsername(e.target.value)} required />
        <label htmlFor="codedna-pass">Password</label>
        <input id="codedna-pass" type="password" value={password} autoComplete="current-password" onChange={e => setPassword(e.target.value)} required />
        {error && <p role="alert">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Signing in…' : 'Enter CodeDNA ✦'}</button>
        <small>Use a private HTTPS connection. No credentials are stored in localStorage.</small>
      </form>
    </div>
  )
}
