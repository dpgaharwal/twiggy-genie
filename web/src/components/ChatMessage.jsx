import { motion } from 'framer-motion'
import ToolTimeline from './ToolTimeline.jsx'
import OrderCard from './OrderCard.jsx'

export default function ChatMessage({ message }) {
  const mine = message.role === 'user'
  const order = message.order

  if (mine) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10, scale: 0.985 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ type: 'spring', stiffness: 340, damping: 30 }}
        className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-gradient-to-b from-flame-500 to-flame-600 px-4 py-2.5 text-[14.5px] leading-relaxed text-white shadow-[0_16px_40px_-24px_rgba(255,90,31,0.9)]"
      >
        {message.text}
      </motion.div>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: 'spring', stiffness: 320, damping: 30 }}
      className="max-w-[92%]"
    >
      {message.tools?.length > 0 && <ToolTimeline tools={message.tools} />}
      {message.text && (
        <p className={['text-[14.5px] leading-relaxed text-mist-100', message.done ? '' : 'caret'].join(' ')}>
          {message.text}
        </p>
      )}
      {!message.text && !message.done && (
        <div className="flex items-center gap-1.5 py-1">
          {[0, 1, 2].map((dot) => (
            <motion.span
              key={dot}
              className="h-1.5 w-1.5 rounded-full bg-mist-500"
              animate={{ opacity: [0.25, 1, 0.25], y: [0, -2, 0] }}
              transition={{ duration: 1.1, repeat: Infinity, delay: dot * 0.15 }}
            />
          ))}
        </div>
      )}
      {message.failed && (
        <p className="mt-1 text-[12.5px] text-red-300/90">{message.errorText}</p>
      )}
      {order && <OrderCard order={order} />}
    </motion.div>
  )
}
