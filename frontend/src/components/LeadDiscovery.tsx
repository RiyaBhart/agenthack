import { useState } from 'react'

export function LeadDiscovery({ onDiscover }: { onDiscover?: () => void }) {
  const [discovering, setDiscovering] = useState(false)
  const [result, setResult] = useState<{ discovered?: number, error?: string } | null>(null)

  const handleDiscover = async () => {
    setDiscovering(true)
    setResult(null)
    try {
      const res = await fetch('/api/leads/discover', { method: 'POST' })
      if (res.ok) {
        const data = await res.json()
        setResult({ discovered: data.discovered_count })
        if (onDiscover) onDiscover()
      } else {
        const errorText = await res.text()
        setResult({ error: errorText || 'Discovery failed' })
      }
    } catch (e: any) {
      setResult({ error: e.message })
    } finally {
      setDiscovering(false)
    }
  }

  return (
    <div className="glass-card p-6 relative overflow-hidden group transition-all duration-300 hover:glow-brand">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-12 h-12 rounded-xl flex items-center justify-center text-xl" style={{ background: 'var(--color-brand-600)' }}>
          🔍
        </div>
        <div>
          <h3 className="text-lg font-bold" style={{ color: 'var(--color-text-primary)' }}>Lead Discovery</h3>
          <p className="text-sm" style={{ color: 'var(--color-text-muted)' }}>Find matches for your ICP</p>
        </div>
      </div>
      
      <p className="text-xs mb-4" style={{ color: 'var(--color-text-secondary)' }}>
        Agent will search the web using Tavily for companies matching the active ICP and apply a fast rule-based filter.
      </p>

      <button 
        onClick={handleDiscover}
        disabled={discovering}
        className="w-full py-2.5 rounded-lg text-sm font-semibold transition-colors cursor-pointer flex justify-center items-center gap-2"
        style={{ 
          background: discovering ? 'rgba(255,255,255,0.1)' : 'var(--color-brand-500)', 
          color: discovering ? '#999' : '#fff' 
        }}
      >
        {discovering ? (
          <>
            <span className="animate-spin text-lg">⏳</span> Searching...
          </>
        ) : (
          <>
            <span className="text-lg">⚡</span> Run Discovery
          </>
        )}
      </button>

      {result && (
        <div className={`mt-3 text-xs text-center p-2 rounded-md ${result.error ? 'bg-red-500/10 text-red-400' : 'bg-green-500/10 text-green-400'}`}>
          {result.error ? result.error : `Discovered ${result.discovered} new leads. They are now being filtered.`}
        </div>
      )}
    </div>
  )
}
