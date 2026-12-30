let csrf = ''
export async function bootstrap(): Promise<boolean> {
  const result = await fetch('/api/v1/auth/csrf/', { credentials: 'same-origin' })
  const data = await result.json()
  csrf = data.csrfToken
  return data.demo_enabled === true
}
function message(data: unknown): string {
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.map(message).join(' ')
  if (data && typeof data === 'object') return Object.values(data).map(message).join(' ')
  return 'Something went wrong. Please try again.'
}
async function send(path: string, method: string, body: unknown, stream = false) {
  if (!csrf && method !== 'GET') await bootstrap()
  const form = body instanceof FormData
  const response = await fetch('/api/v1/' + path, {
    method,
    credentials: 'same-origin',
    headers: {
      ...(stream ? { 'X-Answer-Stream': '1' } : {}),
      ...(form ? {} : { 'Content-Type': 'application/json' }),
      ...(method !== 'GET' ? { 'X-CSRFToken': csrf } : {}),
    },
    body: body === undefined ? undefined : form ? body : JSON.stringify(body),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(
      message(data.error || data.detail || 'The service is unavailable. Please retry.'),
    )
  }
  return response
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await send(path, method, body)
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => ({}))
  if (data.csrfToken) csrf = data.csrfToken
  return data as T
}
export type Org = { id: string; name: string; role: 'owner' | 'editor' | 'viewer' }
export type Session = {
  user: { id: number; name: string; email: string }
  organizations: Org[]
  active_organization: string | null
}
export type Version = {
  id: string
  number: number
  filename: string
  size: number
  checksum: string
  status: string
  error: string
  progress: number
  created_at: string
}
export type Doc = {
  restricted: boolean
  can_write?: boolean
  id: string
  title: string
  active_version: number | null
  created_at: string
  latest_version: Version | null
  versions?: Version[]
}
export type Citation = {
  document_id: string
  document_title: string
  version: number
  page_or_section: string
  snippet: string
  chunk_id: string
  url: string
}
export type Answer = {
  my_feedback?: boolean | null
  id: string
  answer: string
  citations: Citation[]
  mode: string
  used_model: string
  latency_ms: number
  insufficient_evidence: boolean
  degraded: boolean
  question?: string
  created_at?: string
}
export type Config = {
  mode: string
  model: string
  embedding_model: string
  max_upload_bytes: number
  documents_used: number
  questions_today: number
  max_documents: number
  max_questions_per_day: number
  max_output_tokens: number
  provider_timeout_seconds: number
}

export async function ask(body: unknown, preview: (text: string) => void): Promise<Answer> {
  const response = await send('ask/', 'POST', body, true)
  const reader = response.body?.pipeThrough(new TextDecoderStream()).getReader()
  if (!reader) throw new Error('No answer stream available.')
  let pending = ''
  let answer: Answer | undefined
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) {
        if (answer) return answer
        throw new Error('Answer interrupted. Please try again.')
      }
      const lines = (pending + value).split('\n')
      pending = lines.pop() ?? ''
      for (const line of lines) {
        const event = JSON.parse(line)
        if (event.error) throw new Error(event.error)
        if (event.result) answer = event.result
        if (event.draft) preview(event.draft)
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
}
