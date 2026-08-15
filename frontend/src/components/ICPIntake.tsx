import { useState, useEffect } from 'react'

type ICPData = {
  version: number
  target_location: string
  target_industry: string
  company_size_band: string
  special_targeting: string | null
}

export function ICPIntake() {
  const [icp, setIcp] = useState<ICPData | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [mode, setMode] = useState<'view' | 'edit'>('view')

  const [formData, setFormData] = useState({
    target_location: '',
    target_industry: '',
    company_size_band: '11-50',
    special_targeting: ''
  })

  const fetchIcp = async () => {
    try {
      const res = await fetch('/api/icp/latest')
      if (res.ok) {
        const json = await res.json()
        if (json.data) {
          setIcp(json.data)
          setFormData({
            target_location: json.data.target_location,
            target_industry: json.data.target_industry,
            company_size_band: json.data.company_size_band,
            special_targeting: json.data.special_targeting || ''
          })
        } else {
          setMode('edit')
        }
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchIcp()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      const res = await fetch('/api/icp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      })
      if (res.ok) {
        await fetchIcp()
        setMode('view')
      }
    } catch (err) {
      console.error(err)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="glass-card p-6 animate-pulse bg-white/5 h-32 rounded-xl"></div>

  return (
    <div className="glass-card p-6 relative overflow-hidden group transition-all duration-300 hover:glow-brand">
      <div className="flex justify-between items-start mb-6">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl flex items-center justify-center text-xl" style={{ background: 'var(--color-success)' }}>
            🎯
          </div>
          <div>
            <h3 className="text-lg font-bold" style={{ color: 'var(--color-text-primary)' }}>Ideal Customer Profile</h3>
            <p className="text-sm" style={{ color: 'var(--color-text-muted)' }}>
              {icp ? `Active Version ${icp.version}` : 'Define targeting criteria'}
            </p>
          </div>
        </div>
        {icp && mode === 'view' && (
          <button 
            onClick={() => setMode('edit')}
            className="text-xs px-3 py-1.5 rounded-md hover:bg-white/10 transition-colors cursor-pointer"
          >
            Update
          </button>
        )}
      </div>

      {mode === 'edit' ? (
        <form onSubmit={handleSubmit} className="space-y-4 animate-fade-in text-sm">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-white/50 mb-1">Target Location</label>
              <input 
                required
                className="w-full bg-black/20 border border-white/10 rounded-md p-2 focus:outline-none focus:border-white/30"
                placeholder="e.g., North America"
                value={formData.target_location}
                onChange={e => setFormData({...formData, target_location: e.target.value})}
              />
            </div>
            <div>
              <label className="block text-xs text-white/50 mb-1">Target Industry</label>
              <input 
                required
                className="w-full bg-black/20 border border-white/10 rounded-md p-2 focus:outline-none focus:border-white/30"
                placeholder="e.g., B2B SaaS"
                value={formData.target_industry}
                onChange={e => setFormData({...formData, target_industry: e.target.value})}
              />
            </div>
          </div>
          
          <div>
            <label className="block text-xs text-white/50 mb-1">Company Size Band</label>
            <select 
              className="w-full bg-black/20 border border-white/10 rounded-md p-2 focus:outline-none focus:border-white/30 text-white"
              value={formData.company_size_band}
              onChange={e => setFormData({...formData, company_size_band: e.target.value})}
            >
              <option value="1-10">1-10 Employees</option>
              <option value="11-50">11-50 Employees</option>
              <option value="51-200">51-200 Employees</option>
              <option value="201-500">201-500 Employees</option>
              <option value="500+">500+ Employees</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-white/50 mb-1">Special Targeting / Buying Signals</label>
            <textarea 
              className="w-full bg-black/20 border border-white/10 rounded-md p-2 min-h-[80px] resize-none focus:outline-none focus:border-white/30"
              placeholder="e.g., Recently raised Series A, or hiring for Sales roles"
              value={formData.special_targeting}
              onChange={e => setFormData({...formData, special_targeting: e.target.value})}
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            {icp && (
              <button 
                type="button" 
                onClick={() => setMode('view')}
                className="px-4 py-2 rounded-md text-xs hover:bg-white/5 transition-colors cursor-pointer"
              >
                Cancel
              </button>
            )}
            <button 
              type="submit" 
              disabled={saving}
              className="px-4 py-2 rounded-md text-xs transition-colors cursor-pointer disabled:opacity-50"
              style={{ background: 'var(--color-success)', color: '#000', fontWeight: 600 }}
            >
              {saving ? 'Saving...' : 'Save Profile'}
            </button>
          </div>
        </form>
      ) : (
        <div className="grid grid-cols-2 gap-y-4 animate-fade-in text-sm">
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-1">Location</h4>
            <p className="text-white/90">{icp?.target_location}</p>
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-1">Industry</h4>
            <p className="text-white/90">{icp?.target_industry}</p>
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-1">Size Band</h4>
            <p className="text-white/90">{icp?.company_size_band}</p>
          </div>
          <div>
            <h4 className="text-xs uppercase tracking-wider text-white/40 mb-1">Special Targeting</h4>
            <p className="text-white/70 italic text-xs mt-1 leading-relaxed line-clamp-2">
              {icp?.special_targeting || 'None specified'}
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
