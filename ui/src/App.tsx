import { useEffect, useState, type FormEvent } from 'react'
import {
  API_BASE_URL,
  askAssistant,
  checkAccessWindow,
  fetchExamples,
  fetchGuide,
  fetchHealth,
} from './api'
import type {
  AccessStatus,
  AssistantResponse,
  ExamplePrompt,
  GuideSection,
} from './types'

const URGENCY_STYLES: Record<AccessStatus['urgency'], string> = {
  healthy: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  watch: 'border-amber-200 bg-amber-50 text-amber-900',
  urgent: 'border-rose-300 bg-rose-50 text-rose-900',
  expired: 'border-red-300 bg-red-50 text-red-900',
}

const URGENCY_BADGE_STYLES: Record<AccessStatus['urgency'], string> = {
  healthy: 'bg-emerald-100 text-emerald-800',
  watch: 'bg-amber-100 text-amber-800',
  urgent: 'bg-rose-100 text-rose-800',
  expired: 'bg-red-100 text-red-800',
}

export function App() {
  const [question, setQuestion] = useState('')
  const [history, setHistory] = useState<AssistantResponse[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [apiMode, setApiMode] = useState<string>('grounded')
  const [guideSections, setGuideSections] = useState<GuideSection[]>([])
  const [examples, setExamples] = useState<ExamplePrompt[]>([])
  const [highlightedSection, setHighlightedSection] = useState<string | null>(null)

  // Proactive Access & Deadline Advisor state
  const [enrolmentDate, setEnrolmentDate] = useState('')
  const [extensionUsed, setExtensionUsed] = useState(false)
  const [accessStatus, setAccessStatus] = useState<AccessStatus | null>(null)
  const [accessError, setAccessError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    async function loadInitial() {
      try {
        const [healthRes, guideRes, examplesRes] = await Promise.all([
          fetchHealth(),
          fetchGuide(),
          fetchExamples(),
        ])
        if (!active) return
        setApiStatus(healthRes.status === 'ok' ? 'online' : 'offline')
        setApiMode(healthRes.mode)
        setGuideSections(guideRes.sections)
        setExamples(examplesRes.examples)
      } catch {
        if (!active) return
        setApiStatus('offline')
      }
    }
    void loadInitial()
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!enrolmentDate) return
    let active = true
    async function runAccessCheck() {
      try {
        const res = await checkAccessWindow({
          enrolment_date: enrolmentDate,
          extension_used: extensionUsed,
        })
        if (!active) return
        setAccessStatus(res)
        setAccessError(null)
      } catch {
        if (!active) return
        setAccessError('Could not calculate access window. Check API connection.')
      }
    }
    void runAccessCheck()
    return () => {
      active = false
    }
  }, [enrolmentDate, extensionUsed])

  const displayedAccessStatus = enrolmentDate ? accessStatus : null
  const displayedAccessError = enrolmentDate ? accessError : null
  const latestCitations = history[0]?.citations ?? []

  async function submitQuestion(text: string) {
    const trimmed = text.trim()
    if (!trimmed || loading) return

    setLoading(true)
    setError(null)
    try {
      const response = await askAssistant({
        question: trimmed,
        enrolment_date: enrolmentDate || null,
        extension_used: extensionUsed,
      })
      setHistory((prev) => [response, ...prev])
      setQuestion('')
      setHighlightedSection(response.citations[0] ?? null)
    } catch {
      setError(
        `Could not reach the Course Assistant API at ${API_BASE_URL}. Make sure FastAPI is running.`
      )
    } finally {
      setLoading(false)
    }
  }

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    void submitQuestion(question)
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-700 ring-1 ring-inset ring-indigo-200">
                §1–§6 Grounded
              </span>
              <span className="text-xs font-medium text-slate-500">
                Mode: {apiMode}
              </span>
            </div>
            <h1 className="mt-1 text-xl font-semibold tracking-tight text-slate-900 sm:text-2xl">
              Data Literacy for Managers — Course Assistant
            </h1>
            <p className="text-sm text-slate-600">
              Answers learner questions strictly from the official course guide (§1–§6) and cites every section.
            </p>
          </div>

          <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium">
            <span
              className={`h-2 w-2 rounded-full ${
                apiStatus === 'online'
                  ? 'bg-emerald-500'
                  : apiStatus === 'offline'
                    ? 'bg-rose-500'
                    : 'bg-amber-400'
              }`}
            />
            <span className="text-slate-700">
              API: {apiStatus === 'online' ? 'Connected' : apiStatus === 'offline' ? 'Offline' : 'Checking...'}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12">
        {/* Left column: Q&A Assistant */}
        <section className="space-y-5 lg:col-span-7">
          {apiStatus === 'offline' && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              <p className="font-semibold">Backend API is not running at {API_BASE_URL}</p>
              <p className="mt-1 text-amber-800">
                Start the FastAPI server from <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs">api/</code> using{' '}
                <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs">
                  uvicorn app.main:app --reload
                </code>{' '}
                and refresh this page.
              </p>
            </div>
          )}

          {/* Ask form */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <form onSubmit={handleSubmit} className="space-y-3">
              <label htmlFor="question-input" className="block text-sm font-medium text-slate-800">
                Ask a question about the course
              </label>
              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  id="question-input"
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="e.g. What score passes the quiz, or can I get an extension?"
                  className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={loading || !question.trim()}
                  className="inline-flex shrink-0 cursor-pointer items-center justify-center rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                >
                  {loading ? 'Checking guide...' : 'Ask'}
                </button>
              </div>
            </form>

            {error && (
              <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
                {error}
              </p>
            )}

            {examples.length > 0 && (
              <div className="mt-4 border-t border-slate-100 pt-3">
                <p className="text-xs font-medium text-slate-500">Try an example question:</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {examples.map((ex) => (
                    <button
                      key={ex.label}
                      type="button"
                      onClick={() => void submitQuestion(ex.question)}
                      className={`cursor-pointer rounded-full border px-2.5 py-1 text-xs font-medium transition ${
                        ex.kind === 'out_of_scope'
                          ? 'border-amber-200 bg-amber-50/70 text-amber-800 hover:bg-amber-100'
                          : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      {ex.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Conversation / Answer cards */}
          <div className="space-y-4">
            {history.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 p-8 text-center">
                <p className="text-sm font-medium text-slate-700">
                  No questions asked yet.
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Ask about modules, quizzes, the final project, certificates, extensions, or getting help — or test an out-of-scope question like price or refunds to verify the assistant refuses to guess.
                </p>
              </div>
            ) : (
              history.map((item, idx) => (
                <article
                  key={`${item.question}-${idx}`}
                  className={`rounded-2xl border bg-white p-5 shadow-xs ${
                    item.answered ? 'border-slate-200' : 'border-amber-200'
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <p className="text-xs font-semibold tracking-wide text-slate-500 uppercase">
                      Learner question
                    </p>
                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        item.answered
                          ? 'bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200'
                          : 'bg-amber-50 text-amber-800 ring-1 ring-inset ring-amber-200'
                      }`}
                    >
                      {item.answered ? 'Answered from guide' : 'Not covered in guide'}
                    </span>
                  </div>

                  <p className="mt-1 text-sm font-medium text-slate-900">{item.question}</p>

                  <div className="mt-3 rounded-xl bg-slate-50 p-3.5 text-sm leading-relaxed text-slate-800">
                    {item.answer}
                  </div>

                  {item.citations.length > 0 && (
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <span className="text-xs font-medium text-slate-500">Sources:</span>
                      {item.citations.map((cit) => (
                        <button
                          key={cit}
                          type="button"
                          onClick={() => setHighlightedSection(cit)}
                          className="cursor-pointer rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-700 ring-1 ring-inset ring-indigo-200 hover:bg-indigo-100"
                        >
                          {cit}
                        </button>
                      ))}
                    </div>
                  )}

                  {item.matched_sections.length > 0 && (
                    <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
                      <p className="text-xs font-medium text-slate-500">
                        Exact guide text to verify:
                      </p>
                      {item.matched_sections.map((sec) => (
                        <div
                          key={sec.section_id}
                          className="rounded-lg border border-slate-200/80 bg-slate-50/70 px-3 py-2 text-xs text-slate-600"
                        >
                          <span className="font-semibold text-slate-800">
                            {sec.section_id} {sec.title}:
                          </span>{' '}
                          {sec.text}
                        </div>
                      ))}
                    </div>
                  )}

                  {item.proactive_alert && (
                    <div
                      className={`mt-3 rounded-xl border p-3.5 text-xs ${URGENCY_STYLES[item.proactive_alert.urgency]}`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold">
                          Proactive Access Check: {item.proactive_alert.headline}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${URGENCY_BADGE_STYLES[item.proactive_alert.urgency]}`}
                        >
                          {item.proactive_alert.urgency}
                        </span>
                      </div>
                      <p className="mt-1 leading-relaxed">{item.proactive_alert.guidance}</p>
                    </div>
                  )}
                </article>
              ))
            )}
          </div>
        </section>

        {/* Right column: Proactive Access Window + Course Guide §1–§6 */}
        <aside className="space-y-5 lg:col-span-5">
          {/* Make It Yours: Proactive Access & Deadline Advisor */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-900">
                My Access Window Advisor
              </h2>
              <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700">
                §1, §3, §5, §6
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Enter your enrolment date to check your 12-week deadline before the extension cutoff (§5).
            </p>

            <div className="mt-3 space-y-3">
              <div>
                <label htmlFor="enrolment-date" className="block text-xs font-medium text-slate-700">
                  Enrolment date (optional)
                </label>
                <div className="mt-1 flex items-center gap-2">
                  <input
                    id="enrolment-date"
                    type="date"
                    value={enrolmentDate}
                    onChange={(e) => setEnrolmentDate(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
                  />
                  {enrolmentDate && (
                    <button
                      type="button"
                      onClick={() => {
                        setEnrolmentDate('')
                        setExtensionUsed(false)
                      }}
                      className="cursor-pointer rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>

              <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={extensionUsed}
                  onChange={(e) => setExtensionUsed(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                I have already used my one-time 4-week extension
              </label>
            </div>

            {displayedAccessError && (
              <p className="mt-3 text-xs text-rose-700">{displayedAccessError}</p>
            )}

            {displayedAccessStatus && (
              <div className={`mt-4 rounded-xl border p-3.5 text-xs ${URGENCY_STYLES[displayedAccessStatus.urgency]}`}>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold">{displayedAccessStatus.headline}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${URGENCY_BADGE_STYLES[displayedAccessStatus.urgency]}`}
                  >
                    {displayedAccessStatus.urgency}
                  </span>
                </div>
                <p className="mt-1.5 leading-relaxed">{displayedAccessStatus.guidance}</p>
                <div className="mt-2.5 grid grid-cols-2 gap-2 border-t border-current/15 pt-2 text-[11px]">
                  <div>
                    <span className="opacity-75">12-week end:</span>{' '}
                    <span className="font-semibold">{displayedAccessStatus.initial_end_date}</span>
                  </div>
                  <div>
                    <span className="opacity-75">Max w/ extension:</span>{' '}
                    <span className="font-semibold">{displayedAccessStatus.extended_end_date}</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Full Course Guide Reference */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-sm font-semibold text-slate-900">
              Course Guide Reference (§1–§6)
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              The assistant’s only source of knowledge. Cited sections highlight automatically.
            </p>

            <div className="mt-3 space-y-2.5">
              {guideSections.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Guide sections will load once the API is connected.
                </p>
              ) : (
                guideSections.map((sec) => {
                  const isCited =
                    highlightedSection === sec.section_id ||
                    latestCitations.includes(sec.section_id)
                  return (
                    <div
                      key={sec.section_id}
                      className={`rounded-xl border p-3 text-xs transition ${
                        isCited
                          ? 'border-indigo-300 bg-indigo-50/60 ring-1 ring-indigo-200'
                          : 'border-slate-200 bg-slate-50/50'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-900">
                          {sec.section_id} {sec.title}
                        </span>
                        {isCited && (
                          <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-700">
                            Cited
                          </span>
                        )}
                      </div>
                      <p className="mt-1 leading-relaxed text-slate-600">{sec.text}</p>
                    </div>
                  )
                })
              )}
            </div>
          </div>
        </aside>
      </main>
    </div>
  )
}

export default App
