const TOKEN_KEY = 'twiggy.token'
const PROFILE_KEY = 'twiggy.profile'

export function savedToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function saveSession(token, profile) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile))
}

export function savedProfile() {
  try {
    return JSON.parse(localStorage.getItem(PROFILE_KEY) || 'null')
  } catch {
    return null
  }
}

export function signOut() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(PROFILE_KEY)
}

export async function startSession(profile) {
  const response = await fetch('/api/eval/token', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(profile),
  })
  if (!response.ok) throw new Error('Could not start a session')
  const data = await response.json()
  saveSession(data.token, profile)
  return data.token
}

export async function streamChat({ message, history, token, onEvent }) {
  const response = await fetch('/api/genie/chat', {
    method: 'POST',
    headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
    body: JSON.stringify({ message, history }),
  })
  if (!response.ok || !response.body) {
    throw new Error(`The agent is not answering (${response.status})`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const frames = buffer.split('\n\n')
    buffer = frames.pop() || ''
    for (const frame of frames) {
      const line = frame.split('\n').find((row) => row.startsWith('data:'))
      if (!line) continue
      try {
        onEvent(JSON.parse(line.slice(5).trim()))
      } catch {
        /* a partial frame, ignore */
      }
    }
  }
}
