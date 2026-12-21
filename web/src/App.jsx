import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import StartScreen from './components/StartScreen.jsx'
import ChatMessage from './components/ChatMessage.jsx'
import CartPanel from './components/CartPanel.jsx'
import Composer from './components/Composer.jsx'
import { savedProfile, savedToken, signOut, startSession, streamChat } from './api.js'

const GREETING =
  "Tell me what you feel like eating. I'll search Twiggy, keep your diet and allergens in mind, and place the order only once you confirm."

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
  const [showCart, setShowCart] = useState(false)
  const [atBottom, setAtBottom] = useState(true)
  const thread = useRef(null)
  const anchor = useRef(null)

  useEffect(() => {
    if (token && messages.length === 0) {
      setMessages([{ id: nextId(), role: 'assistant', text: GREETING, tools: [], done: true }])
    }
  }, [token, messages.length])

  useEffect(() => {
    if (atBottom) anchor.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, atBottom])

  const onScroll = () => {
    const node = thread.current
    if (!node) return
    setAtBottom(node.scrollHeight - node.scrollTop - node.clientHeight < 80)
  }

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
            const order = event.type === 'tool_result' && event.name === 'place_order' ? event.data : null
            return { ...message, tools, order: order || message.order }
          }
          case 'error':
            return { ...message, failed: true, errorText: event.message }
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
    setAtBottom(true)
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

  const count = cart?.items?.reduce((total, item) => total + item.quantity, 0) || 0

  return (
    <div className="flex h-full flex-col">
      <header className="sticky top-0 z-20 border-b border-ink-700/70 bg-ink-950/70 backdrop-blur-xl">
        <div className="mx-auto flex w-full max-w-[1240px] items-center justify-between px-5 py-3.5">
          <div className="flex items-center gap-3">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-flame-400 to-flame-600 text-[15px] font-bold text-white shadow-[0_10px_24px_-14px_rgba(255,90,31,1)]">
              T
            </span>
            <div className="leading-tight">
              <p className="text-[15px] font-semibold tracking-tight">Genie</p>
              <p className="text-[11.5px] text-mist-500">Twiggy ordering agent</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="hidden rounded-full border border-ink-700 bg-ink-850/70 px-2.5 py-1 text-[11.5px] capitalize text-mist-300 sm:inline">
              {profile?.diet || 'veg'}
            </span>
            <span className="hidden rounded-full border border-ink-700 bg-ink-850/70 px-2.5 py-1 text-[11.5px] text-mist-400 sm:inline">
              {profile?.city || 'Bengaluru'}
            </span>
            <button
              onClick={() => setShowCart(true)}
              className="flex items-center gap-1.5 rounded-full border border-ink-700 px-3 py-1 text-[11.5px] text-mist-300 transition hover:border-flame-500/50 hover:text-mist-100 lg:hidden"
            >
              Cart
              {count > 0 && (
                <span className="grid h-4 min-w-4 place-items-center rounded-full bg-flame-500 px-1 text-[10px] font-semibold text-white">
                  {count}
                </span>
              )}
            </button>
            <button
              onClick={reset}
              className="rounded-full border border-ink-700 px-3 py-1 text-[11.5px] text-mist-400 transition hover:border-flame-500/50 hover:text-mist-100"
            >
              New session
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-[1240px] flex-1 grid-cols-1 gap-6 px-5 py-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <section className="flex min-h-0 flex-col">
          <div
            ref={thread}
            onScroll={onScroll}
            className="flex-1 space-y-5 overflow-y-auto no-scrollbar pb-2"
            style={{ maxHeight: 'calc(100vh - 220px)' }}
          >
            <div className="mx-auto w-full max-w-[720px] space-y-5">
              <AnimatePresence initial={false}>
                {messages.map((message) => (
                  <ChatMessage key={message.id} message={message} />
                ))}
              </AnimatePresence>
              <div ref={anchor} />
            </div>
          </div>

          {!atBottom && (
            <button
              onClick={() => {
                setAtBottom(true)
                anchor.current?.scrollIntoView({ behavior: 'smooth' })
              }}
              className="mx-auto mb-2 rounded-full border border-ink-700 bg-ink-850/90 px-3 py-1 text-[11.5px] text-mist-400"
            >
              Jump to latest
            </button>
          )}

          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="mb-2 rounded-xl border border-red-400/25 bg-red-400/10 px-3 py-2 text-[12.5px] text-red-300"
              >
                {error}
              </motion.div>
            )}
          </AnimatePresence>

          <div className="mx-auto w-full max-w-[720px]">
            <Composer onSend={send} busy={busy} />
          </div>
        </section>

        <aside className="hidden lg:block">
          <div className="sticky top-[84px] h-[calc(100vh-116px)]">
            <CartPanel cart={cart} profile={profile} />
          </div>
        </aside>
      </main>

      <AnimatePresence>
        {showCart && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
            onClick={() => setShowCart(false)}
          >
            <motion.div
              initial={{ y: '100%' }}
              animate={{ y: 0 }}
              exit={{ y: '100%' }}
              transition={{ type: 'spring', stiffness: 260, damping: 30 }}
              className="absolute inset-x-0 bottom-0 h-[70vh] p-3"
              onClick={(event) => event.stopPropagation()}
            >
              <CartPanel cart={cart} profile={profile} floating onClose={() => setShowCart(false)} />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
