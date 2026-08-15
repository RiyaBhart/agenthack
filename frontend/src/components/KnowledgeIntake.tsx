import { useState, useEffect } from 'react'

type KnowledgeData = {
  services: string[]
  target_industries: string[]
  case_studies: Record<string, string>[]
  pricing: Record<string, string>[]
  tech_integrations: string[]
  exclusions: string[]
}

type KnowledgeState = {
  structured: KnowledgeData | null
  chunk_count: number
}

export function KnowledgeIntake() {
  const [state, setState] = useState<KnowledgeState | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [textInput, setTextInput] = useState('')
  const [mode, setMode] = useState<'view' | 'edit'>('view')

  const fetchKnowledge = async () => {
    try {
      const res = await fetch('/api/knowledge')
      if (res.ok) {
        const data = await res.json()
        setState(data)
        if (!data.structured) setMode('edit')
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchKnowledge()
  }, [])

  const handleTextSubmit = async () => {
    if (!textInput.trim()) return
    setUploading(true)
    const formData = new FormData()
    formData.append('text', textInput)
    try {
      const res = await fetch('/api/knowledge/upload', {
        method: 'POST',
        body: formData,
      })
      if (res.ok) {
        setTextInput('')
        setMode('view')
        await fetchKnowledge()
      }
    } catch (e) {
      console.error(e)
    } finally {
      setUploading(false)
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    const formData = new FormData()
    formData.append('file', file)
    try {
      const res = await fetch('/api/knowledge/upload', {
        method: 'POST',
        body: formData,
      })
      if (res.ok) {
        setMode('view')
        await fetchKnowledge()
      }
    } catch (err) {
      console.error(err)
    } finally {
      setUploading(false)
    }
  }

  if (loading) return <div className="glass-card p-6 animate-pulse bg-white/5 h-32 rounded-xl"></div>

  return (
    <div className="glass-card p-6 relative overflow-hidden group transition-all duration-300 hover:glow-brand">
      <div className="flex justify-between items-start mb-6">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl flex items-center justify-center text-xl" style={{ background: 'var(--color-brand-600)' }}>
            📄
          </div>
          <div>
            <h3 className="text-lg font-bold" style={{ color: 'var(--color-text-primary)' }}>Company Knowledge</h3>
            <p className="text-sm" style={{ color: 'var(--color-text-muted)' }}>
              {state?.structured ? `${state.chunk_count} vectors indexed` : 'Upload company context'}
            </p>
          </div>
        </div>
        {state?.structured && mode === 'view' && (
          <button 
            onClick={() => setMode('edit')}
            className="text-xs px-3 py-1.5 rounded-md hover:bg-white/10 transition-colors cursor-pointer"
          >
            Update
          </button>
        )}
      </div>

      {mode === 'edit' ? (
        <div className="space-y-4 animate-fade-in">
          <div className="relative">
            <textarea
              className="w-full bg-black/20 border border-white/10 rounded-lg p-3 text-sm min-h-[120px] focus:outline-none focus:border-white/20 transition-colors resize-none placeholder:text-white/30"
              placeholder="Paste company info, services, pricing, or target market details..."
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
            />
            <div className="absolute bottom-3 right-3">
              <button 
                onClick={handleTextSubmit}
                disabled={uploading || !textInput.trim()}
                className="bg-white/10 hover:bg-white/20 px-3 py-1.5 rounded text-xs transition-colors disabled:opacity-50 cursor-pointer"
              >
                {uploading ? 'Processing...' : 'Save Text'}
              </button>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <div className="h-px flex-1 bg-white/10"></div>
            <span className="text-xs text-white/30 uppercase tracking-widest">or</span>
            <div className="h-px flex-1 bg-white/10"></div>
          </div>

          <label className="block w-full border-2 border-dashed border-white/10 hover:border-white/20 rounded-lg p-6 text-center cursor-pointer transition-colors">
            <span className="block text-xl mb-2">📁</span>
            <span className="block text-sm" style={{ color: 'var(--color-text-secondary)' }}>
              {uploading ? 'Extracting text and building RAG...' : 'Click to upload PDF'}
            </span>
            <input 
              type="file" 
              accept="application/pdf" 
              className="hidden" 
              onChange={handleFileUpload} 
              disabled={uploading}
            />
          </label>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-x-8 gap-y-6 animate-fade-in text-sm">
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-2">Core Services</h4>
            <ul className="space-y-1">
              {state?.structured?.services.map((s, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-brand-400">▹</span>
                  <span className="text-white/80">{s}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-2">Target Industries</h4>
            <div className="flex flex-wrap gap-2">
              {state?.structured?.target_industries.map((ind, i) => (
                <span key={i} className="px-2 py-1 rounded-md bg-white/5 text-white/70 text-xs border border-white/5">
                  {ind}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
