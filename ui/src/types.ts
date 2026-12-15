export interface GuideSection {
  section_id: string
  title: string
  text: string
}

export interface AccessStatus {
  enrolment_date: string | null
  reference_date: string
  initial_end_date: string | null
  extended_end_date: string | null
  effective_end_date: string | null
  days_remaining: number | null
  extension_used: boolean
  extension_eligible: boolean | null
  urgency: 'healthy' | 'watch' | 'urgent' | 'expired'
  headline: string
  guidance: string
  citations: string[]
}

export interface AssistantResponse {
  question: string
  answered: boolean
  answer: string
  citations: string[]
  matched_sections: GuideSection[]
  proactive_alert: AccessStatus | null
  mode: string
  out_of_scope_reason: string | null
}

export interface ExamplePrompt {
  label: string
  question: string
  kind: 'covered' | 'out_of_scope'
}
