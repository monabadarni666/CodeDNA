import { useEffect, useState, type ComponentType, type FormEvent, type ReactNode } from 'react'
import {
  Activity, ArrowRight, ArrowUpRight, Bot, Check, ChevronRight,
  Clipboard, Cloud, Code2, Download, FileCode2, FileDiff, GitBranch, GitFork,
  Github, HeartPulse, Layers3, Loader2, Menu, MessageCircle, Play, RefreshCw,
  Search, Send, Sparkles, Terminal, WandSparkles, X, Zap,
} from 'lucide-react'
import GraphCanvas from './components/GraphCanvas'
import StatusBadge from './components/StatusBadge'
import { codedna, type AIRequest, type Revisions } from './lib/api'
import { riskScore, shortPath, shortSha } from './lib/graph'
import { sampleAnalysis, sampleAnswer, sampleGraph, sampleReview, sampleTests } from './fixtures/sample'
import type { AIReview, AskResult, ChatMessage, Commit, DependencyGraph, FullAnalysis, Tab, TestDrafts } from './lib/types'

type Mode = 'sample' | 'live'
type Busy = 'import' | 'analyze' | 'review' | 'tests' | 'ask' | null

const navItems: Array<{ id: Tab; label: string; icon: ComponentType<{ size?: number; className?: string }>; index: string }> = [
  { id: 'overview', label: 'Overview', icon: Layers3, index: '01' },
  { id: 'graph', label: 'Dependency graph', icon: GitFork, index: '02' },
  { id: 'review', label: 'AI Code Review', icon: BrainIcon, index: '03' },
  { id: 'tests', label: 'Test generation', icon: FileCode2, index: '04' },
  { id: 'ask', label: 'Ask CodeDNA', icon: MessageCircle, index: '05' },
]

function BrainIcon({ size = 18, ...props }: { size?: number; className?: string }) { return <WandSparkles size={size} {...props} /> }
function Card({ children, className = '' }: { children: ReactNode; className?: string }) { return <section className={`panel ${className}`}>{children}</section> }
function Spinner({ text }: { text: string }) { return <><Loader2 className="spin" size={15} /> {text}</> }
function IconTitle({ icon: Icon, eyebrow, title, aside }: { icon: ComponentType<{ size?: number; className?: string }>; eyebrow: string; title: string; aside?: ReactNode }) {
  return <div className="section-title"><div><div className="eyebrow"><Icon size={13}/> {eyebrow}</div><h2>{title}</h2></div>{aside}</div>
}
function DetailEmpty({ title, subtitle }: { title: string; subtitle: string }) { return <div className="detail-empty"><Sparkles size={28}/><strong>{title}</strong><p>{subtitle}</p></div> }

export default function App() {
  const [tab, setTab] = useState<Tab>('overview')
  const [mode, setMode] = useState<Mode>('sample')
  const [mobileMenu, setMobileMenu] = useState(false)
  const [repository, setRepository] = useState('ai-review-demo')
  const [githubUrl, setGithubUrl] = useState('')
  const [commits, setCommits] = useState<Commit[]>([])
  const [base, setBase] = useState('HEAD~1')
  const [target, setTarget] = useState('HEAD')
  const [health, setHealth] = useState<'connecting' | 'online' | 'offline'>('connecting')
  const [busy, setBusy] = useState<Busy>(null)
  const [notice, setNotice] = useState<{ type: 'error' | 'success' | 'info'; message: string } | null>(null)
  const [consent, setConsent] = useState(false)
  const [analysis, setAnalysis] = useState<FullAnalysis | null>(sampleAnalysis)
  const [graph, setGraph] = useState<DependencyGraph | null>(sampleGraph)
  const [review, setReview] = useState<AIReview | null>(sampleReview)
  const [tests, setTests] = useState<TestDrafts | null>(sampleTests)
  const [chat, setChat] = useState<ChatMessage[]>([])
  const [question, setQuestion] = useState('')
  const [lastAnswer, setLastAnswer] = useState<AskResult | null>(sampleAnswer)
  const [copied, setCopied] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    codedna.health().then(() => { if (active) setHealth('online') }).catch(() => { if (active) setHealth('offline') })
    return () => { active = false }
  }, [])

  function switchMode(next: Mode) {
    setMode(next)
    setNotice(null)
    setConsent(false)
    setChat([])
    if (next === 'sample') {
      setAnalysis(sampleAnalysis); setGraph(sampleGraph); setReview(sampleReview)
      setTests(sampleTests); setLastAnswer(sampleAnswer)
    } else {
      setAnalysis(null); setGraph(null); setReview(null); setTests(null); setLastAnswer(null)
    }
  }

  const revisions = (): Revisions => ({ repository: repository.trim(), base_revision: base.trim(), target_revision: target.trim() })
  const consentBody = (): AIRequest => ({ ...revisions(), confirm_external_processing: true })
  function validateSelection(): boolean {
    if (!repository.trim() || !base.trim() || !target.trim()) {
      setNotice({ type: 'error', message: 'Enter a workspace repository and both Git revisions.' })
      return false
    }
    if (mode !== 'live') {
      setNotice({ type: 'info', message: 'Switch to Live mode to analyze your repository. The sample preview is not a real analysis.' })
      return false
    }
    return true
  }
  function validateAI(): boolean {
    if (!validateSelection()) return false
    if (!consent) { setNotice({ type: 'error', message: 'Tick the external AI consent checkbox before sending code evidence.' }); return false }
    return true
  }

  async function importRepo(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !githubUrl.trim()) return
    setBusy('import'); setNotice(null)
    try {
      const result = await codedna.importGitHub(githubUrl.trim())
      switchMode('live')
      setRepository(result.repository)
      setCommits(result.commits)
      setTarget(result.commits[0]?.sha ?? 'HEAD')
      setBase(result.commits[1]?.sha ?? 'HEAD~1')
      setNotice({ type: 'success', message: `${result.reused ? 'Reused' : 'Imported'} ${result.repository}. Select revisions, then click Analyze changes.` })
    } catch (error) { setNotice({ type: 'error', message: (error as Error).message }) }
    finally { setBusy(null) }
  }

  async function useWorkspaceRepo(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!repository.trim() || busy) return
    switchMode('live'); setCommits([]); setNotice(null)
    try {
      const results = await codedna.commits(repository.trim())
      setCommits(results.commits)
      setTarget(results.commits[0]?.sha ?? 'HEAD')
      setBase(results.commits[1]?.sha ?? 'HEAD~1')
    } catch {
      setBase('HEAD~1'); setTarget('HEAD')
      setNotice({ type: 'info', message: 'Using local Git revisions HEAD~1 and HEAD. This workspace repository can be analyzed without importing from GitHub.' })
    }
  }

  async function analyze() {
    if (busy || !validateSelection()) return
    setBusy('analyze'); setNotice(null)
    try {
      const data = await codedna.analyze(revisions())
      setAnalysis(data)
      setReview(null); setTests(null); setLastAnswer(null); setChat([])
      try {
        const gr = await codedna.graph(repository.trim())
        setGraph(gr)
        setNotice({ type: 'success', message: `Analyzed ${data.summary.changed_file_count} changed files and ${data.summary.changed_symbol_count} symbols at ${shortSha(data.target_commit)}.` })
      } catch (err) {
        setGraph(null)
        setNotice({ type: 'info', message: `Change analysis succeeded, but dependency graph could not load: ${(err as Error).message}` })
      }
      setTab('overview')
    } catch (error) { setNotice({ type: 'error', message: (error as Error).message }) }
    finally { setBusy(null) }
  }

  async function runReview() {
    if (busy || !validateAI()) return
    setBusy('review'); setNotice(null)
    try { setReview(await codedna.review(consentBody())); setNotice({ type: 'success', message: 'AI review returned. Findings are hypotheses: verify them against your code.' }) }
    catch (error) { setNotice({ type: 'error', message: (error as Error).message }) }
    finally { setBusy(null) }
  }
  async function runTests() {
    if (busy || !validateAI()) return
    setBusy('tests'); setNotice(null)
    try { setTests(await codedna.tests(consentBody())); setNotice({ type: 'success', message: 'Test drafts received. Inspect and adapt them; none were executed.' }) }
    catch (error) { setNotice({ type: 'error', message: (error as Error).message }) }
    finally { setBusy(null) }
  }
  async function sendQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const prompt = question.trim()
    if (!prompt || busy || !validateAI()) return
    if (prompt.length < 3 || prompt.length > 700) { setNotice({ type: 'error', message: 'Question length must be 3–700 characters.' }); return }
    setBusy('ask'); setNotice(null)
    try {
      const result = await codedna.ask({ ...consentBody(), question: prompt, history: chat.slice(-6) })
      setLastAnswer(result)
      setChat(history => [...history, { role: 'user' as const, content: prompt }, { role: 'assistant' as const, content: result.answer }].slice(-6))
      setQuestion('')
    } catch (error) { setNotice({ type: 'error', message: (error as Error).message }) }
    finally { setBusy(null) }
  }
  async function copyCode(value: string, id: string) {
    try { await navigator.clipboard.writeText(value); setCopied(id); window.setTimeout(() => setCopied(null), 1800) }
    catch { setNotice({ type: 'error', message: 'Clipboard permission denied. Select the code manually to copy it.' }) }
  }
  function exportAnalysis() {
    if (!analysis) return
    const file = new Blob([JSON.stringify({ analysis, review, tests }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(file)
    const link = document.createElement('a'); link.href = url; link.download = `codedna-${analysis.repository}-analysis.json`; link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const summary = analysis?.summary
  const changes = analysis?.symbols ?? []
  const activeNav = navItems.find(item => item.id === tab)
  const aiDisabled = mode === 'sample' || busy !== null
  const aiExplanation = mode === 'sample' ? 'Switch to Live mode to use AI.' : !consent ? 'Consent is required before sending code evidence.' : 'The AI request may consume API credits.'

  function consentControl() {
    return <label className="consent-check"><input type="checkbox" checked={consent} onChange={(event: { target: { checked: boolean } }) => setConsent(event.target.checked)} disabled={mode === 'sample'} /><span>I authorize sending the selected code evidence to an external AI provider. This may incur API charges.</span></label>
  }

  function ReviewContent({ compact = false }: { compact?: boolean }) {
    if (!review) return <DetailEmpty title="No AI review yet" subtitle="Select a Git revision range, authorize external processing and run the review." />
    return <div className="review-content"><p className="review-summary">{review.summary}</p>
      <div className="report-meta"><span><Bot size={13}/> {review.model}</span><span><FileCode2 size={13}/> {review.evidence_count} evidence items</span></div>
      {review.findings.length === 0 && <p className="muted">No model findings. This is not proof that the change is defect-free.</p>}
      {review.findings.slice(0, compact ? 1 : undefined).map((finding, index) => <article className="finding" key={`${finding.title}-${index}`}>
        <div className="finding-head"><span className="finding-number">{String(index + 1).padStart(2, '0')}</span><h3>{finding.title}</h3><StatusBadge level={finding.severity}/></div>
        {!compact && <><p>{finding.explanation}</p><p className="finding-tip"><Sparkles size={14}/> {finding.test_recommendation}</p></>}
        <div className="evidence-list">{finding.evidence_ids.map(e => <span key={e}>{e}</span>)}</div>
      </article>)}
      {!compact && <><div className="recommendation"><strong>Recommended next step</strong><p>{review.overall_recommendation}</p></div><p className="micro-note">{review.warning}</p></>}
    </div>
  }
  function TestsContent({ compact = false }: { compact?: boolean }) {
    if (!tests) return <DetailEmpty title="No generated tests yet" subtitle="Generate suggested Pytest drafts from your chosen changes. They will never be executed automatically." />
    return <div className="tests-content"><p className="review-summary">{tests.summary}</p>
      {tests.drafts.length === 0 && <p className="muted">No drafts suggested for the available evidence.</p>}
      {tests.drafts.slice(0, compact ? 1 : undefined).map((draft, index) => <article className="draft" key={`${draft.title}-${index}`}>
        <div className="draft-header"><div><span className="code-label">TEST DRAFT {String(index + 1).padStart(2, '0')}</span><h3>{draft.title}</h3></div><span className="syntax-label"><Check size={13}/> {draft.syntax_valid ? 'Syntax checked' : 'Syntax unverified'}</span></div>
        {!compact && <p>{draft.rationale}</p>}
        <div className="code-window"><div className="code-top"><span><i className="terminal-dots" /> pytest · Python</span><button type="button" onClick={() => void copyCode(draft.pytest_code, `draft-${index}`)}><Clipboard size={14}/> {copied === `draft-${index}` ? 'Copied' : 'Copy'}</button></div><pre><code>{draft.pytest_code}</code></pre></div>
        {!compact && <><p className="assumption"><strong>Assumptions:</strong> {draft.assumptions}</p><div className="evidence-list">{draft.evidence_ids.map(e => <span key={e}>{e}</span>)}</div></>}
      </article>)}
      {!compact && <p className="micro-note">{tests.warning}</p>}
    </div>
  }

  return <div className="app-shell">
    <div className="glitter-overlay" aria-hidden="true" />
    <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
      <div className="brand"><div className="brand-mark"><GitBranch size={24}/><i /></div><div><strong>Code<span>DNA</span><span className="brand-sparkle">✦</span></strong><small>CODE INTELLIGENCE PLATFORM</small></div></div>
      <button className="mobile-close" aria-label="Close navigation" onClick={() => setMobileMenu(false)}><X size={20}/></button>
      <div className="sidebar-group-caption">WORKSPACE</div>
      <nav aria-label="Main navigation" className="sidebar-nav">
        {navItems.map(item => <button type="button" key={item.id} className={tab === item.id ? 'nav-item selected' : 'nav-item'} onClick={() => { setTab(item.id); setMobileMenu(false) }}><item.icon size={18}/><span>{item.label}</span><span className="nav-index">{item.index}</span></button>)}
      </nav>
      <div className="sidebar-spacer" />
      <div className="sidebar-feature"><div className="feature-icon"><Sparkles size={19}/></div><strong>Less guessing.<br/>Better shipping.</strong><p>Understand every change before it becomes a problem.</p><span>POWERED BY EVIDENCE <ArrowUpRight size={12}/></span></div>
      <div className="sidebar-footer"><span className={`connection-dot ${health}`} /><div><strong>API {health === 'online' ? 'connected' : health === 'connecting' ? 'connecting' : 'offline'}</strong><small>Local development · Phase 14</small></div><button aria-label="Refresh backend status" title="Refresh backend status" onClick={() => { setHealth('connecting'); codedna.health().then(() => setHealth('online')).catch(() => setHealth('offline')) }}><RefreshCw size={14}/></button></div>
    </aside>

    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><button className="menu-trigger" aria-label="Open menu" onClick={() => setMobileMenu(true)}><Menu size={21}/></button><span className="breadcrumb">Workspace</span><ChevronRight size={15}/><strong>{activeNav?.label}</strong></div><div className="topbar-right"><span className="topbar-chip"><span className={`connection-dot ${health}`}/> {health === 'online' ? 'API ONLINE' : health === 'offline' ? 'API OFFLINE' : 'CHECKING API'}</span><span className="avatar">CD</span></div></header>
      <div className="content-wrap">
        {notice && <div role="alert" className={`notice notice-${notice.type}`}><span>{notice.message}</span><button type="button" aria-label="Dismiss notification" onClick={() => setNotice(null)}><X size={16}/></button></div>}
        <div className="page-topline"><span className="eyebrow"><Sparkles size={13}/> {mode === 'sample' ? 'INTERACTIVE SAMPLE PREVIEW' : 'LIVE REPOSITORY INTELLIGENCE'}</span><div className="mode-switch" aria-label="Display mode"><button type="button" className={mode === 'sample' ? 'active' : ''} onClick={() => switchMode('sample')}>Sample</button><button type="button" className={mode === 'live' ? 'active' : ''} onClick={() => switchMode('live')}>Live</button></div></div>
        <section className="hero"><div className="hero-stars" aria-hidden="true">✦ <span>✧</span> ✳</div><div className="hero-content"><div className="hero-pill"><span className="pink-pulse" /> AI-POWERED CODE INTELLIGENCE <Sparkles size={12}/></div><h1>See the impact.<br/><em>Own the change.</em></h1><p>Trace dependencies, surface risk, and make every code change a little more brilliant.</p><div className="hero-actions"><button className="btn btn-primary" type="button" onClick={() => { document.getElementById('repository-setup')?.scrollIntoView({ behavior: 'smooth' }) }}><Play size={16} fill="currentColor" /> Start analyzing <ArrowRight size={17}/></button><button className="btn btn-glass" type="button" onClick={() => setTab('graph')}><GitFork size={17}/> Explore graph</button></div></div><div className="hero-orb" aria-hidden="true"><div className="orb-outline orb-one"/><div className="orb-outline orb-two"/><div className="orb-center"><GitBranch size={63}/></div><span className="orbit-dot dot-a"/><span className="orbit-dot dot-b"/><span className="orbit-dot dot-c"/></div></section>

        <section id="repository-setup" className="workspace-panel">
          <div className="workspace-top"><div><div className="eyebrow"><Cloud size={14}/> REPOSITORY CONNECTION</div><h2>Choose your codebase</h2><p>Import a public GitHub repo or select a repository in your local CodeDNA workspace.</p></div><div className="setup-mode"><span className={mode === 'sample' ? 'sample-label' : 'live-label'}>{mode === 'sample' ? '✦ SAMPLE DATA' : '● LIVE WORKSPACE'}</span></div></div>
          <div className="setup-grid"><form onSubmit={importRepo} className="setup-form"><label htmlFor="github-url"><Github size={15}/> PUBLIC GITHUB URL</label><div className="input-action"><input id="github-url" type="url" value={githubUrl} placeholder="https://github.com/owner/repository" onChange={(e: { target: { value: string } }) => setGithubUrl(e.target.value)} /><button type="submit" disabled={!!busy || !githubUrl.trim()}>{busy === 'import' ? <Spinner text="Importing"/> : <>Import <ArrowRight size={14}/></>}</button></div></form><form onSubmit={useWorkspaceRepo} className="setup-form"><label htmlFor="repo-name"><Terminal size={15}/> LOCAL WORKSPACE REPOSITORY</label><div className="input-action"><input id="repo-name" value={repository} onChange={(e: { target: { value: string } }) => setRepository(e.target.value)} placeholder="ai-review-demo" maxLength={128}/><button type="submit" disabled={!!busy || !repository.trim()}>Use repo <ArrowRight size={14}/></button></div></form></div>
          <div className="revisions"><div className="rev-item"><label htmlFor="base-revision"><GitBranch size={14}/> BASE REVISION</label><input id="base-revision" list="commit-shas" value={base} onChange={(e: { target: { value: string } }) => setBase(e.target.value)} placeholder="HEAD~1" /></div><div className="revision-arrow"><ArrowRight size={19}/></div><div className="rev-item"><label htmlFor="target-revision"><GitBranch size={14}/> TARGET REVISION</label><input id="target-revision" list="commit-shas" value={target} onChange={(e: { target: { value: string } }) => setTarget(e.target.value)} placeholder="HEAD" /></div><datalist id="commit-shas">{commits.map(c => <option key={c.sha} value={c.sha}>{c.subject}</option>)}</datalist><button className="btn btn-analyze" type="button" onClick={() => void analyze()} disabled={!!busy || mode === 'sample'}>{busy === 'analyze' ? <Spinner text="Analyzing"/> : <><Activity size={16}/> Analyze changes <ArrowRight size={16}/></>}</button></div>
          {commits.length > 0 && <div className="commit-hint"><GitBranch size={13}/> {commits.length} commits loaded. Pick SHAs from the revision suggestions or type HEAD / HEAD~1.</div>}
          {mode === 'sample' && <div className="sample-hint"><Sparkles size={15}/> Viewing an illustrative demo. Select <strong>Live</strong>, import from GitHub, or click <strong>Use repo</strong> to analyze real code.</div>}
        </section>

        {(tab === 'overview' || tab === 'graph') && <>
          <div className="metrics-row"><div className="metric"><div className="metric-icon"><FileDiff size={20}/></div><span>CHANGED FILES</span><strong>{summary?.changed_file_count ?? '—'}</strong><small>Across selected commits</small></div><div className="metric"><div className="metric-icon"><Code2 size={20}/></div><span>CHANGED SYMBOLS</span><strong>{summary?.changed_symbol_count ?? '—'}</strong><small>Functions & methods</small></div><div className="metric"><div className="metric-icon"><GitFork size={20}/></div><span>DEPENDENCIES</span><strong>{graph?.edge_count ?? '—'}</strong><small>Candidate call links</small></div><div className="metric"><div className="metric-icon"><Zap size={20}/></div><span>HIGHEST RISK</span><strong className="metric-risk">{summary?.highest_level.toUpperCase() ?? '—'}</strong><small>Heuristic, not probability</small></div></div>
          <div className={`content-grid ${tab === 'graph' ? 'content-grid-full' : ''}`}>
            <Card className="graph-card"><IconTitle icon={GitFork} eyebrow="ARCHITECTURE INTELLIGENCE" title="Dependency universe" aside={<span className="subtle-chip">INTERACTIVE GRAPH <ArrowUpRight size={12}/></span>}/><p className="panel-intro">Follow the connections. Click any symbol to inspect its code location and callers.</p><GraphCanvas data={graph} sample={mode === 'sample'} /></Card>
            {tab === 'overview' && <Card className="risk-card"><IconTitle icon={Activity} eyebrow="CHANGE INTELLIGENCE" title="Risk radar" aside={<span className="subtle-chip">{changes.length} SYMBOLS</span>}/><p className="panel-intro">A heuristic signal of what deserves your attention.</p><div className="risk-list">{changes.length === 0 && <DetailEmpty title="No changes yet" subtitle="Run a real analysis to populate the risk radar."/>}{changes.slice(0, 5).map((change, index) => <div className="risk-item" key={`${change.qualified_name}-${index}`}><div className="risk-item-top"><div><span className="risk-file"><Code2 size={13}/>{shortPath(change.new_path ?? change.old_path ?? '')}</span><strong>{change.qualified_name}</strong></div><StatusBadge level={change.level}/></div><div className="risk-progress"><span style={{ width: `${change.score ?? 0}%` }}/></div><div className="risk-item-bottom"><span>{riskScore(change.score)}</span><span>{change.direct_count} direct · {change.indirect_count} indirect</span></div></div>)}</div><button type="button" className="text-link" onClick={() => setTab('graph')}>Explore dependency graph <ArrowRight size={15}/></button></Card>}
          </div>
          {tab === 'overview' && <div className="bottom-grid"><Card className="compact-card"><IconTitle icon={WandSparkles} eyebrow="AI INSIGHTS" title="Review spotlight" aside={<button type="button" className="mini-link" onClick={() => setTab('review')}>View all <ArrowRight size={13}/></button>}/><ReviewContent compact /></Card><Card className="compact-card"><IconTitle icon={FileCode2} eyebrow="TEST INTELLIGENCE" title="Suggested coverage" aside={<button type="button" className="mini-link" onClick={() => setTab('tests')}>View tests <ArrowRight size={13}/></button>}/><TestsContent compact /></Card></div>}
          {tab === 'graph' && <Card className="symbols-card"><IconTitle icon={Code2} eyebrow="CODE LOCATIONS" title="Detected symbols"/><div className="symbol-table" role="table" aria-label="Repository symbols"><div className="symbol-row symbol-head" role="row"><span>SYMBOL</span><span>FILE</span><span>KIND</span><span>LINE</span></div>{(graph?.nodes ?? []).slice(0, 60).map(node => <div className="symbol-row" role="row" key={node.id}><strong>{node.qualified_name}</strong><span title={node.file}>{shortPath(node.file, 47)}</span><span>{node.kind}</span><span>{node.line}</span></div>)}</div></Card>}
        </>}

        {tab === 'review' && <Card className="full-report-card"><IconTitle icon={WandSparkles} eyebrow="AI CHANGE INTELLIGENCE" title="AI Code Review" aside={<span className="subtle-chip">EVIDENCE-GROUNDED</span>}/><p className="panel-intro">A review grounded in real changed code and dependency evidence. Findings are hypotheses until verified.</p><div className="ai-action-bar">{consentControl()}<button className="btn btn-primary" type="button" disabled={aiDisabled} onClick={() => void runReview()}>{busy === 'review' ? <Spinner text="Reviewing"/> : <><Sparkles size={16}/> Run AI review <ArrowRight size={16}/></>}</button></div><p className="action-hint">{aiExplanation}</p><ReviewContent /></Card>}
        {tab === 'tests' && <Card className="full-report-card"><IconTitle icon={FileCode2} eyebrow="GENERATIVE TEST INTELLIGENCE" title="AI Test Generation" aside={<span className="subtle-chip">PYTEST DRAFTS ONLY</span>}/><p className="panel-intro">Generate Python test drafts for the selected changes. Code is syntax-checked, not executed.</p><div className="ai-action-bar">{consentControl()}<button className="btn btn-primary" type="button" disabled={aiDisabled} onClick={() => void runTests()}>{busy === 'tests' ? <Spinner text="Generating"/> : <><WandSparkles size={16}/> Generate tests <ArrowRight size={16}/></>}</button></div><p className="action-hint">{aiExplanation}</p><TestsContent /></Card>}
        {tab === 'ask' && <Card className="chat-card"><IconTitle icon={MessageCircle} eyebrow="CONVERSATIONAL CODE INTELLIGENCE" title="Ask CodeDNA" aside={<span className="subtle-chip">CONTEXTUAL ANSWERS</span>}/><p className="panel-intro">Ask about the selected code changes and see cited evidence from the repository.</p><div className="chat-messages" aria-live="polite">{mode === 'sample' ? <><div className="chat-bubble user"><span>YOU · EXAMPLE QUESTION</span><p>{sampleAnswer.question}</p></div><div className="chat-bubble assistant"><span><Bot size={14}/> CODEDNA · SAMPLE ANSWER</span><p>{sampleAnswer.answer}</p></div></> : chat.length === 0 ? <div className="chat-welcome"><div className="chat-welcome-icon"><Bot size={31}/></div><h3>Curiosity looks good on your code.</h3><p>Run your analysis, then ask about impact, callers, and regression risk. Answers are limited to supplied evidence.</p></div> : chat.map((message, i) => <div className={`chat-bubble ${message.role}`} key={i}><span>{message.role === 'user' ? 'YOU' : <><Bot size={14}/> CODEDNA AI</>}</span><p>{message.content}</p></div>)}</div>
          {lastAnswer && <div className="citation-box"><div className="eyebrow"><FileCode2 size={13}/> CITED CODE EVIDENCE {mode === 'sample' ? '· EXAMPLE' : ''}</div><div className="citation-list">{lastAnswer.citations.map(citation => <details key={`${citation.evidence_id}-${citation.path}`}><summary><span>{citation.evidence_id}</span><strong>{citation.path}:{citation.start_line}–{citation.end_line}</strong><ChevronRight size={14}/></summary><pre>{citation.snippet}</pre></details>)}{lastAnswer.citations.length === 0 && <span className="muted">No supporting citations returned.</span>}</div><p className="micro-note">{lastAnswer.limitations}</p></div>}
          <form className="ask-form" onSubmit={(e: FormEvent<HTMLFormElement>) => void sendQuestion(e)}>{consentControl()}<div className="chat-input-wrap"><Search size={20}/><input aria-label="Ask a question about your code changes" placeholder="What might break if I change this function?" value={question} onChange={(e: { target: { value: string } }) => setQuestion(e.target.value)} minLength={3} maxLength={700} disabled={mode === 'sample' || !!busy}/><button aria-label="Send question" type="submit" disabled={mode === 'sample' || !!busy || !question.trim() || !consent}>{busy === 'ask' ? <Loader2 className="spin" size={18}/> : <Send size={18}/>}</button></div><p className="action-hint">{aiExplanation} History is limited to the last six messages.</p></form>{lastAnswer && lastAnswer.suggested_questions.length > 0 && <div className="suggestions">{lastAnswer.suggested_questions.map(s => <button key={s} type="button" onClick={() => setQuestion(s)} disabled={mode === 'sample'}><Sparkles size={12}/> {s}</button>)}</div>}</Card>}

        <footer className="footer"><span><HeartPulse size={14}/> CodeDNA · Intelligent code change analysis</span><div><span>Evidence first. Always.</span><span>·</span>{analysis && <button type="button" onClick={exportAnalysis}><Download size={13}/> Export report</button>}<a href="https://github.com/monabadarni666/CodeDNA" target="_blank" rel="noreferrer"><Github size={14}/> GitHub <ArrowUpRight size={13}/></a></div></footer>
      </div>
    </main>
  </div>
}
