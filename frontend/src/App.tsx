import { useState, useEffect } from 'react'
import { KnowledgeIntake } from './components/KnowledgeIntake'
import { ICPIntake } from './components/ICPIntake'
import { LeadDiscovery } from './components/LeadDiscovery'
import { LeadDetailsModal } from './components/LeadDetailsModal'

/* ── Pipeline state definitions ──────────────────────────────────────── */
const PIPELINE_STATES = [
  { key: 'discovered', label: 'Discovered', emoji: '🔍', color: 'var(--color-brand-400)' },
  { key: 'potential', label: 'Potential', emoji: '💡', color: 'var(--color-info)' },
  { key: 'researching', label: 'Researching', emoji: '🔬', color: 'var(--color-warning)' },
  { key: 'qualified', label: 'Qualified', emoji: '✅', color: 'var(--color-success)' },
  { key: 'contacted', label: 'Contacted', emoji: '📧', color: 'var(--color-brand-300)' },
  { key: 'interested', label: 'Interested', emoji: '🤝', color: 'var(--color-brand-500)' },
  { key: 'meeting_scheduled', label: 'Meeting', emoji: '📅', color: 'oklch(0.75 0.15 300)' },
  { key: 'converted', label: 'Converted', emoji: '🎉', color: 'oklch(0.80 0.20 155)' },
] as const

const TERMINAL_STATES = [
  { key: 'not_qualified', label: 'Not Qualified', emoji: '❌' },
  { key: 'not_interested', label: 'Not Interested', emoji: '👎' },
  { key: 'do_not_contact', label: 'Do Not Contact', emoji: '🚫' },
] as const

type HealthStatus = {
  status: string
  db: string
  redis: string
  pgvector: boolean
}

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)
  const [pipelineStats, setPipelineStats] = useState<Record<string, number>>({})
  const [leads, setLeads] = useState<any[]>([])
  
  const [selectedLead, setSelectedLead] = useState<any | null>(null)
  const [researching, setResearching] = useState(false)
  const [matching, setMatching] = useState(false)
  const [sending, setSending] = useState(false)

  const handleBatchResearch = async () => {
    setResearching(true)
    try {
      await fetch('/api/leads/batch_research', { method: 'POST' })
      refreshPipeline()
    } catch (e) {
      console.error(e)
    } finally {
      setResearching(false)
    }
  }

  const handleBatchMatch = async () => {
    setMatching(true)
    try {
      await fetch('/api/leads/batch_match_contacts', { method: 'POST' })
      refreshPipeline()
    } catch (e) {
      console.error(e)
    } finally {
      setMatching(false)
    }
  }

  const handleBatchOutreach = async () => {
    setSending(true)
    try {
      await fetch('/api/leads/batch_outreach', { method: 'POST' })
      refreshPipeline()
    } catch (e) {
      console.error(e)
    } finally {
      setSending(false)
    }
  }

  const refreshPipeline = async () => {
    try {
      const [statsRes, leadsRes] = await Promise.all([
        fetch('/health'),
        fetch('/api/leads')
      ])
      
      if (statsRes.ok) {
        const data = await statsRes.json()
        setHealth(data)
        setHealthError(null)
        if (data.pipeline_counts) setPipelineStats(data.pipeline_counts)
      } else {
        setHealthError(`HTTP ${statsRes.status}`)
      }
      
      if (leadsRes.ok) {
        const data = await leadsRes.json()
        setLeads(data.data || [])
      }
    } catch (e) {
      console.error("Failed to fetch pipeline data", e)
      setHealthError('Backend unreachable')
    }
  }

  useEffect(() => {
    refreshPipeline()
    const interval = setInterval(refreshPipeline, 5000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="min-h-screen" style={{ background: 'var(--color-surface-0)' }}>
      {/* ── Header ────────────────────────────────────────────────────── */}
      <header
        className="sticky top-0 z-50 border-b"
        style={{
          background: 'oklch(0.13 0.01 260 / 0.8)',
          backdropFilter: 'blur(16px)',
          borderColor: 'oklch(1 0 0 / 0.06)',
        }}
      >
        <div className="max-w-[1600px] mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div
              className="w-9 h-9 rounded-lg flex items-center justify-center text-lg font-bold glow-brand"
              style={{ background: 'var(--color-brand-600)' }}
            >
              S
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight" style={{ color: 'var(--color-text-primary)' }}>
                SalesPilot
              </h1>
              <p className="text-xs" style={{ color: 'var(--color-text-muted)' }}>
                Autonomous AI Sales Agent
              </p>
            </div>
          </div>

          {/* System status indicator */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 text-xs" style={{ color: 'var(--color-text-secondary)' }}>
              <span
                className="w-2 h-2 rounded-full"
                style={{
                  background: health?.status === 'ok' ? 'var(--color-success)' : healthError ? 'var(--color-error)' : 'var(--color-warning)',
                  boxShadow: health?.status === 'ok' ? '0 0 8px var(--color-success)' : undefined,
                }}
              />
              {health?.status === 'ok' ? 'All systems online' : healthError || 'Connecting...'}
            </div>
          </div>
        </div>
      </header>

      {/* ── Main Content ──────────────────────────────────────────────── */}
      <main className="max-w-[1600px] mx-auto px-6 py-8">
        {/* Pipeline Kanban Board */}
        <section className="animate-fade-in">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-xl font-semibold" style={{ color: 'var(--color-text-primary)' }}>
                Pipeline Board
              </h2>
              <p className="text-sm mt-1" style={{ color: 'var(--color-text-muted)' }}>
                Track leads from discovery to conversion
              </p>
            </div>
            <div className="flex gap-2">
              {TERMINAL_STATES.map((s) => (
                <span
                  key={s.key}
                  className="px-3 py-1 rounded-full text-xs font-medium"
                  style={{
                    background: 'var(--color-surface-2)',
                    color: 'var(--color-text-muted)',
                  }}
                >
                  {s.emoji} {s.label}: 0
                </span>
              ))}
            </div>
          </div>

          {/* Kanban columns */}
          <div className="grid gap-4" style={{ gridTemplateColumns: `repeat(${PIPELINE_STATES.length}, minmax(160px, 1fr))` }}>
            {PIPELINE_STATES.map((state, i) => (
              <div
                key={state.key}
                className="glass-card p-4 animate-fade-in"
                style={{ animationDelay: `${i * 0.05}s`, animationFillMode: 'backwards' }}
              >
                {/* Column header */}
                <div className="flex items-center gap-2 mb-4 pb-3" style={{ borderBottom: '1px solid oklch(1 0 0 / 0.06)' }}>
                  <span className="text-base">{state.emoji}</span>
                  <span className="text-sm font-semibold" style={{ color: 'var(--color-text-primary)' }}>
                    {state.label}
                  </span>
                  <span
                    className="ml-auto text-[10px] font-bold bg-black/30 px-2 py-0.5 rounded-full text-white/50"
                  >
                    {pipelineStats[state.key] || 0}
                  </span>
                </div>

                <div className="p-3 space-y-3 min-h-[100px]">
                  {leads.filter(l => l.pipeline_state === state.key).map(lead => (
                    <div 
                      key={lead.id} 
                      onClick={() => setSelectedLead(lead)}
                      className="bg-black/20 border border-white/5 rounded-md p-3 hover:border-white/20 transition-colors cursor-pointer group"
                    >
                      <p className="text-sm font-semibold text-white/90 truncate group-hover:text-brand-400 transition-colors">
                        {lead.company_name}
                      </p>
                      {lead.company_url && (
                        <p className="text-xs text-white/40 truncate mt-1">{lead.company_url}</p>
                      )}
                      <p className="text-[10px] text-white/30 mt-2 flex justify-between">
                        <span>{new Date(lead.created_at).toLocaleDateString()}</span>
                        {lead.qualification_score !== null && (
                          <span className={`${lead.qualification_score >= 70 ? 'text-green-400' : 'text-red-400'}`}>
                            Score: {lead.qualification_score}
                          </span>
                        )}
                      </p>
                    </div>
                  ))}
                  
                  {leads.filter(l => l.pipeline_state === state.key).length === 0 && (
                    <div className="text-xs text-center text-white/20 pt-4 pb-2 italic">
                      Empty
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* ── Quick Stats ───────────────────────────────────────────────── */}
        <section className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6 animate-fade-in" style={{ animationDelay: '0.4s', animationFillMode: 'backwards' }}>
          <KnowledgeIntake />
          <ICPIntake />
          <div className="flex flex-col gap-4">
            <LeadDiscovery onDiscover={refreshPipeline} />
            <button 
              onClick={handleBatchResearch}
              disabled={researching || !pipelineStats['potential']}
              className="glass-card w-full p-4 flex items-center justify-center gap-2 hover:bg-white/5 transition-colors disabled:opacity-50 cursor-pointer"
            >
              <span>🔬</span> 
              <span className="text-sm font-semibold">{researching ? 'Researching...' : 'Batch Research Potential Leads'}</span>
            </button>
            <button 
              onClick={handleBatchMatch}
              disabled={matching || !pipelineStats['qualified']}
              className="glass-card w-full p-4 flex items-center justify-center gap-2 hover:bg-white/5 transition-colors disabled:opacity-50 cursor-pointer"
              style={{ borderColor: pipelineStats['qualified'] ? 'var(--color-brand-600)' : undefined }}
            >
              <span>🎯</span> 
              <span className="text-sm font-semibold">{matching ? 'Matching...' : 'Match Services to Qualified Leads'}</span>
            </button>
            <button 
              onClick={handleBatchOutreach}
              disabled={sending || (!pipelineStats['qualified'] && !pipelineStats['contacted'])}
              className="glass-card w-full p-4 flex items-center justify-center gap-2 hover:bg-white/5 transition-colors disabled:opacity-50 cursor-pointer"
              style={{ borderColor: pipelineStats['qualified'] ? 'var(--color-brand-600)' : undefined }}
            >
              <span>✉️</span> 
              <span className="text-sm font-semibold">{sending ? 'Sending...' : 'Send Outreach (Batch)'}</span>
            </button>
          </div>
        </section>
      </main>

      {selectedLead && (
        <LeadDetailsModal lead={selectedLead} onClose={() => setSelectedLead(null)} onRefresh={refreshPipeline} />
      )}
    </div>
  )
}

function HealthIndicator({ label, status }: { label: string; status?: string | boolean }) {
  const isOk = status === 'connected' || status === true
  return (
    <div className="flex items-center justify-between text-xs">
      <span style={{ color: 'var(--color-text-secondary)' }}>{label}</span>
      <span className="flex items-center gap-1.5">
        <span
          className="w-1.5 h-1.5 rounded-full"
          style={{ background: isOk ? 'var(--color-success)' : 'var(--color-error)' }}
        />
        <span style={{ color: isOk ? 'var(--color-success)' : 'var(--color-error)' }}>
          {status === undefined ? '...' : isOk ? 'OK' : String(status)}
        </span>
      </span>
    </div>
  )
}

export default App
