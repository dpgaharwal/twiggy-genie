import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import StartScreen from './components/StartScreen.jsx'
import ChatMessage from './components/ChatMessage.jsx'
import CartPanel from './components/CartPanel.jsx'
import Composer from './components/Composer.jsx'
import { savedProfile, savedToken, signOut, startSession, streamChat } from './api.js'

const GREETING =
  "Hi, I'm Genie. Tell me what you feel like eating and I'll find it, build the cart and place the order once you say yes."

let counter = 0
const nextId = () => `m${++counter}`

export default function App() {
  const [token, setToken] = useState(savedToken())
  const [profile, setProfile] = useState(savedProfile())
  const [messages, setMessages] = useState([])
  const [history, setHistory] = useState([])
  const [cart, setCart] = useState(null)
  const [busy, setBusy] = useState(false)
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState('')
  const bottom = useRef(null)

  useEffect(() => {
    if (token && messages.length === 0) {
      setMessages([{ id: nextId(), role: 'assistant', text: GREETING, tools: [], done: true }])
    }
  }, [token, messages.length])

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  const begin = async (form) => {
    setStarting(true)
    setError('')
    try {
      const fresh = await startSession(form)
      setToken(fresh)
      setProfile(form)
      setMessages([])
      setHistory([])
      setCart(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setStarting(false)
    }
  }

  const reset = () => {
    signOut()
    setToken('')
    setProfile(null)
    setMessages([])
    setHistory([])
    setCart(null)
  }

  const applyEvent = useCallback((event, messageId) => {
    setMessages((current) =>
      current.map((message) => {
        if (message.id !== messageId) return message
        const tools = message.tools ? [...message.tools] : []
        switch (event.type) {
          case 'token':
            return { ...message, text: message.text + event.text }
          case 'tool_call':
            tools.push({ name: event.name, args: event.args, status: 'running', summary: '' })
            return { ...message, tools }
          case 'tool_result':
          case 'tool_error': {
            const index = [...tools].reverse().findIndex((tool) => tool.name === event.name)
            if (index >= 0) {
              const real = tools.length - 1 - index
              tools[real] = {
                ...tools[real],
                status: event.type === 'tool_error' ? 'error' : 'done',
                summary: event.summary || event.message || '',
              }
            }
            return { ...message, tools }
          }
          case 'error':
            return { ...message, text: message.text + (message.text ? ' ' : '') + event.message, failed: true }
          default:
            return message
        }
      }),
    )
    if (event.type === 'cart') setCart(event.cart)
    if (event.type === 'done' && event.contents) setHistory(event.contents)
  }, [])

  const send = async (text) => {
    if (!text.trim() || busy) return
    setError('')
    const userMessage = { id: nextId(), role: 'user', text }
    const assistant = { id: nextId(), role: 'assistant', text: '', tools: [], done: false }
    setMessages((current) => [...current, userMessage, assistant])
    setBusy(true)
    try {
      await streamChat({
        message: text,
        history,
        token,
        onEvent: (event) => applyEvent(event, assistant.id),
      })
    } catch (err) {
      setError(err.message)
    } finally {
      setMessages((current) =>
        current.map((message) => (message.id === assistant.id ? { ...message, done: true } : message)),
      )
      setBusy(false)
    }
  }

  if (!token) {
    return <StartScreen onStart={begin} busy={starting} error={error} />
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand">
          <span className="mark">T</span>
          <div>
            <h1>Genie</h1>
            <p>by Twiggy</p>
          </div>
        </div>
        <div className="who">
          <span className="pill">{profile?.diet || 'veg'}</span>
          <span className="pill muted">{profile?.city || 'Bengaluru'}</span>
          <button className="ghost" onClick={reset}>
            Start over
          </button>
        </div>
      </header>

      <main className="layout">
        <section className="chat">
          <div className="thread">
            <AnimatePresence initial={false}>
              {messages.map((message) => (
                <ChatMessage key={message.id} message={message} />
              ))}
            </AnimatePresence>
            <div ref={bottom} />
          </div>
          {error && <div className="error">{error}</div>}
          <Composer onSend={send} busy={busy} />
        </section>

        <CartPanel cart={cart} profile={profile} />
      </main>
    </div>
  )
}
