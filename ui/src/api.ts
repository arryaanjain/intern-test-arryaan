import type { AccessStatus, AssistantResponse, ExamplePrompt, GuideSection } from './types'

const rawApiUrl = (import.meta.env.VITE_API_URL as string | undefined)?.trim()
export const API_BASE_URL = rawApiUrl && rawApiUrl.length > 0 ? rawApiUrl.replace(/\/$/, '') : 'http://localhost:8000'

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  })
  if (!res.ok) {
    throw new Error(`API error (${res.status})`)
  }
  return (await res.json()) as T
}

export async function fetchHealth(): Promise<{ status: string; mode: string }> {
  return requestJson('/health')
}

export async function fetchGuide(): Promise<{ course_title: string; sections: GuideSection[] }> {
  return requestJson('/api/guide')
}

export async function fetchExamples(): Promise<{ examples: ExamplePrompt[] }> {
  return requestJson('/api/examples')
}

export async function askAssistant(payload: {
  question: string
  enrolment_date?: string | null
  extension_used?: boolean
}): Promise<AssistantResponse> {
  return requestJson('/api/ask', {
    method: 'POST',
    body: JSON.stringify({
      question: payload.question,
      enrolment_date: payload.enrolment_date || null,
      extension_used: Boolean(payload.extension_used),
    }),
  })
}

export async function checkAccessWindow(payload: {
  enrolment_date: string
  extension_used: boolean
}): Promise<AccessStatus> {
  return requestJson('/api/access-check', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}
