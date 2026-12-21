import { useState } from 'react'
import { motion } from 'framer-motion'

const SUGGESTIONS = [
  'Something spicy and vegetarian under ₹300',
  'Biryani for two, no peanuts',
  'What is quick and close by?',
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
    <div className="composer-wrap">
      {!busy && (
        <div className="suggestions">
          {SUGGESTIONS.map((suggestion) => (
            <button key={suggestion} className="suggestion" onClick={() => onSend(suggestion)}>
              {suggestion}
            </button>
          ))}
        </div>
      )}
      <form className="composer" onSubmit={submit}>
        <input
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Tell Genie what you want to eat…"
          autoFocus
        />
        <motion.button type="submit" className="send" disabled={busy || !text.trim()} whileTap={{ scale: 0.94 }}>
          {busy ? '···' : 'Send'}
        </motion.button>
      </form>
    </div>
  )
}
