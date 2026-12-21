import { useState } from 'react'
import { motion } from 'framer-motion'

const SUGGESTIONS = [
  'Something spicy and vegetarian under ₹300',
  'Biryani for two, no peanuts',
  'Quick and close by, under 20 minutes',
]

export default function Composer({ onSend, busy }) {
  const [text, setText] = useState('')

  const submit = (event) => {
    event.preventDefault()
    if (!text.trim() || busy) return
    onSend(text)
    setText('')
  }

  return (
    <div className="sticky bottom-0 z-10 bg-gradient-to-t from-ink-950 via-ink-950/95 to-transparent pb-5 pt-6">
      {!busy && (
        <div className="mb-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((suggestion) => (
            <button
              key={suggestion}
              onClick={() => onSend(suggestion)}
              className="rounded-full border border-ink-700 bg-ink-850/60 px-3 py-1.5 text-[12px] text-mist-400 transition hover:border-flame-500/50 hover:text-mist-100"
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}
      <form
        onSubmit={submit}
        className="flex items-center gap-2 rounded-2xl border border-ink-700/80 bg-ink-850/90 p-2 pl-4 shadow-[0_30px_60px_-40px_rgba(0,0,0,1)] backdrop-blur-xl focus-within:border-flame-500/50"
      >
        <input
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Tell Genie what you feel like eating…"
          className="h-10 flex-1 bg-transparent text-[14px] text-mist-100 placeholder:text-mist-600 focus:outline-none"
        />
        <motion.button
          type="submit"
          disabled={busy || !text.trim()}
          whileTap={{ scale: 0.96 }}
          className="rounded-xl bg-flame-500 px-4 py-2 text-[13px] font-semibold text-white transition disabled:cursor-not-allowed disabled:bg-ink-700 disabled:text-mist-600"
        >
          {busy ? 'Thinking' : 'Send'}
        </motion.button>
      </form>
    </div>
  )
}
