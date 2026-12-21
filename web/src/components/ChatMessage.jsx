import { motion } from 'framer-motion'
import ToolTrace from './ToolTrace.jsx'

export default function ChatMessage({ message }) {
  const mine = message.role === 'user'
  return (
    <motion.div
      className={mine ? 'bubble mine' : 'bubble theirs'}
      initial={{ opacity: 0, y: 12, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
    >
      {!mine && message.tools?.length > 0 && <ToolTrace tools={message.tools} />}
      {message.text ? (
        <p>
          {message.text}
          {!message.done && !mine && <span className="caret" />}
        </p>
      ) : (
        !mine && !message.done && <span className="typing"><i /><i /><i /></span>
      )}
    </motion.div>
  )
}
