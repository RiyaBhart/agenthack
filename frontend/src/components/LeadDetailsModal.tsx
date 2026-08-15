import React, { useState } from 'react'

export function LeadDetailsModal({ lead, onClose, onRefresh }: { lead: any, onClose: () => void, onRefresh?: () => void }) {
  if (!lead) return null

  const research = lead.research_data
  const score = lead.qualification_score
  const reasoning = lead.qualification_reasoning

  const [replyBody, setReplyBody] = useState('')
  const [simulating, setSimulating] = useState(false)
  const [replyResult, setReplyResult] = useState<string | null>(null)
  const [booking, setBooking] = useState(false)
  const [bookingResult, setBookingResult] = useState<string | null>(null)

  const handleSimulateReply = async () => {
    if (!replyBody) return
    setSimulating(true)
    try {
      const res = await fetch(`/api/leads/${lead.id}/mock_reply`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email_body: replyBody,
          contact_email: lead.contacts?.[0]?.email || 'test@example.com'
        })
      })
      const data = await res.json()
      setReplyResult(`Classified state: ${data.pipeline_state}`)
      if (onRefresh) setTimeout(onRefresh, 1000)
    } catch (e) {
      console.error(e)
    } finally {
      setSimulating(false)
    }
  }

  const handleSimulateBooking = async () => {
    setBooking(true)
    setBookingResult(null)
    try {
      const res = await fetch(`/api/leads/${lead.id}/meeting_booked`, { method: 'POST' })
      const data = await res.json()
      setBookingResult(`✅ Meeting booked! State → ${data.pipeline_state}`)
      if (onRefresh) setTimeout(onRefresh, 1000)
    } catch (e) {
      console.error(e)
      setBookingResult('❌ Error booking meeting')
    } finally {
      setBooking(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 animate-fade-in" onClick={onClose}>
      <div 
        className="glass-card w-full max-w-3xl max-h-[90vh] overflow-y-auto flex flex-col"
        onClick={e => e.stopPropagation()}
      >
        <div className="sticky top-0 bg-black/80 backdrop-blur-md p-6 border-b border-white/10 flex justify-between items-start z-10">
          <div>
            <h2 className="text-2xl font-bold text-white/90">{lead.company_name}</h2>
            {lead.company_url && (
              <a href={lead.company_url} target="_blank" rel="noreferrer" className="text-sm text-brand-400 hover:underline">
                {lead.company_url}
              </a>
            )}
            <div className="mt-2 flex gap-2">
              <span className="px-2 py-1 bg-white/10 rounded text-xs font-mono text-white/60">
                State: {lead.pipeline_state}
              </span>
              <span className="px-2 py-1 bg-white/10 rounded text-xs font-mono text-white/60">
                ICP v{lead.icp_version}
              </span>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 flex items-center justify-center rounded-full bg-white/10 hover:bg-white/20 transition-colors">
            ✕
          </button>
        </div>

        <div className="p-6 space-y-8">
          {/* Qualification Section */}
          <section>
            <h3 className="text-sm uppercase tracking-wider text-white/40 mb-3 border-b border-white/10 pb-2">Qualification</h3>
            {score !== null ? (
              <div className="flex gap-6 items-start bg-black/20 p-4 rounded-lg border border-white/5">
                <div className="flex-shrink-0 flex flex-col items-center">
                  <div className={`w-16 h-16 rounded-full flex items-center justify-center text-2xl font-bold border-4 ${score >= 70 ? 'border-green-500 text-green-400' : 'border-red-500 text-red-400'}`}>
                    {score}
                  </div>
                  <span className="text-[10px] uppercase mt-2 text-white/40">Score</span>
                </div>
                <div className="flex-1">
                  <p className="text-sm text-white/80 leading-relaxed">
                    {reasoning}
                  </p>
                </div>
              </div>
            ) : (
              <p className="text-sm text-white/40 italic">Not yet qualified.</p>
            )}
          </section>

          {/* Matched Service Section */}
          {lead.matched_service && (
            <section>
              <h3 className="text-sm uppercase tracking-wider text-white/40 mb-3 border-b border-white/10 pb-2">Service Match</h3>
              <div className="bg-brand-500/10 border border-brand-500/20 p-4 rounded-lg">
                <h4 className="text-brand-400 font-bold mb-2">Selected: {lead.matched_service}</h4>
                <p className="text-sm text-white/80">{lead.matched_service_reasoning}</p>
              </div>
            </section>
          )}

          {/* Contacts Section */}
          {lead.contacts && lead.contacts.length > 0 && (
            <section>
              <h3 className="text-sm uppercase tracking-wider text-white/40 mb-3 border-b border-white/10 pb-2">Decision Makers</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {lead.contacts.map((contact: any, idx: number) => (
                  <div key={idx} className="bg-black/30 border border-white/10 p-4 rounded-lg flex flex-col">
                    <span className="font-bold text-white/90">{contact.name}</span>
                    <span className="text-xs text-brand-300 mb-2">{contact.role}</span>
                    <a href={`mailto:${contact.email}`} className="text-sm text-white/60 hover:text-white transition-colors">{contact.email}</a>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* Simulate Reply Section */}
          {(lead.pipeline_state === 'contacted' || lead.pipeline_state === 'interested' || lead.pipeline_state === 'not_interested') && (
            <section className="bg-brand-900/20 border border-brand-500/30 p-4 rounded-lg mt-4">
              <h3 className="text-sm font-bold text-brand-400 mb-2 flex items-center gap-2">
                <span>🤖</span> Simulate Prospect Actions
              </h3>
              <p className="text-xs text-white/50 mb-4">Test the AI classifier or simulate the prospect booking a meeting.</p>
              
              {/* Meeting Booking Simulator */}
              <div className="mb-4 p-3 bg-green-500/10 border border-green-500/20 rounded-lg">
                <p className="text-xs font-semibold text-green-400 mb-2">📅 Calendly Booking Simulator</p>
                <div className="flex items-center gap-3">
                  <button
                    onClick={handleSimulateBooking}
                    disabled={booking}
                    className="px-4 py-2 bg-green-700 hover:bg-green-600 disabled:opacity-50 text-white text-xs font-bold rounded transition-colors"
                  >
                    {booking ? 'Booking...' : '✓ Simulate Meeting Booked'}
                  </button>
                  {bookingResult && <span className="text-xs font-mono text-green-400">{bookingResult}</span>}
                </div>
              </div>

              {/* Reply Classifier */}
              <p className="text-xs font-semibold text-white/50 mb-2">💬 Email Reply Classifier</p>
              <textarea 
                className="w-full bg-black/40 border border-white/10 rounded p-3 text-sm text-white placeholder-white/30 focus:outline-none focus:border-brand-500 mb-3"
                rows={3}
                placeholder="e.g. Sounds interesting, how much does it cost?"
                value={replyBody}
                onChange={(e) => setReplyBody(e.target.value)}
              />
              <div className="flex items-center gap-3">
                <button 
                  onClick={handleSimulateReply}
                  disabled={simulating || !replyBody}
                  className="px-4 py-2 bg-brand-600 hover:bg-brand-500 disabled:opacity-50 text-white text-xs font-bold rounded transition-colors"
                >
                  {simulating ? 'Classifying...' : 'Classify Reply'}
                </button>
                {replyResult && <span className="text-xs font-mono text-green-400">{replyResult}</span>}
              </div>
            </section>
          )}

          {/* Research Facts Section */}
          <section>
            <h3 className="text-sm uppercase tracking-wider text-white/40 mb-3 border-b border-white/10 pb-2">Deep Research Evidence</h3>
            {research?.facts?.length > 0 ? (
              <ul className="space-y-4">
                {research.facts.map((fact: any, idx: number) => (
                  <li key={idx} className="bg-white/5 p-3 rounded border border-white/5 relative group">
                    <p className="text-sm text-white/90 mb-2 pr-4">{fact.claim}</p>
                    <a href={fact.source_url} target="_blank" rel="noreferrer" className="text-xs text-brand-400 hover:underline flex items-center gap-1">
                      <span>🔗</span> Source
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-white/40 italic">No deep research facts available.</p>
            )}
            
            {research?.business_problems?.length > 0 && (
              <div className="mt-4">
                <h4 className="text-xs uppercase tracking-wider text-white/30 mb-2">Identified Problems</h4>
                <ul className="list-disc list-inside text-sm text-white/70 space-y-1">
                  {research.business_problems.map((prob: string, idx: number) => (
                    <li key={idx}>{prob}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* Initial Discovery Snippet */}
          <section>
            <h3 className="text-sm uppercase tracking-wider text-white/40 mb-3 border-b border-white/10 pb-2">Initial Discovery Snippet</h3>
            <p className="text-sm text-white/60 bg-black/30 p-3 rounded italic">
              {lead.discovery_data?.content || 'No snippet available.'}
            </p>
          </section>
        </div>
      </div>
    </div>
  )
}
