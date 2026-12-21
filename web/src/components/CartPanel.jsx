import { AnimatePresence, motion } from 'framer-motion'
import AnimatedNumber from './AnimatedNumber.jsx'

export default function CartPanel({ cart, profile, onClose, floating = false }) {
  const items = cart?.items || []
  const budget = Number(profile?.budget) || 500
  const spent = cart?.subtotal || 0
  const ratio = Math.min(1, budget ? spent / budget : 0)

  return (
    <div
      className={[
        'flex h-full flex-col rounded-3xl border border-ink-700/80 bg-ink-850/90 shadow-[0_40px_80px_-60px_rgba(0,0,0,0.9)] backdrop-blur-xl',
        floating ? 'p-5' : 'p-5',
      ].join(' ')}
    >
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-[13px] font-medium uppercase tracking-[0.16em] text-mist-500">Your cart</h2>
          <p className="mt-1 text-[15px] font-medium tracking-tight text-mist-100">
            {cart?.restaurant_name || 'Nothing yet'}
          </p>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="rounded-lg border border-ink-700 px-2 py-1 text-[12px] text-mist-500 lg:hidden"
          >
            Close
          </button>
        )}
      </div>

      <div className="mt-5 flex-1 space-y-3 overflow-y-auto no-scrollbar">
        <AnimatePresence initial={false}>
          {items.map((item) => (
            <motion.div
              key={item.item_id}
              layout
              initial={{ opacity: 0, x: 12 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -12, height: 0 }}
              transition={{ type: 'spring', stiffness: 300, damping: 28 }}
              className="flex items-start justify-between gap-3 rounded-xl border border-ink-700/60 bg-ink-800/60 px-3 py-2.5"
            >
              <div className="min-w-0">
                <p className="truncate text-[13.5px] text-mist-100">{item.name}</p>
                <p className="mt-0.5 text-[11.5px] text-mist-500">
                  {item.quantity} × ₹{item.price}
                </p>
              </div>
              <span className="text-[13px] tabular-nums text-mist-300">₹{item.line_total}</span>
            </motion.div>
          ))}
        </AnimatePresence>

        {items.length === 0 && (
          <div className="rounded-2xl border border-dashed border-ink-700 px-4 py-8 text-center">
            <p className="text-[13px] text-mist-400">No items yet</p>
            <p className="mt-1 text-[12px] leading-relaxed text-mist-600">
              Ask Genie for something and the cart fills itself.
            </p>
          </div>
        )}
      </div>

      <div className="mt-5 border-t border-ink-700/70 pt-4">
        <div className="flex items-baseline justify-between">
          <span className="text-[12.5px] text-mist-500">Subtotal</span>
          <AnimatedNumber value={spent} className="text-[20px] font-semibold tracking-tight text-mist-100" />
        </div>

        <div className="mt-3">
          <div className="flex items-center justify-between text-[11.5px] text-mist-600">
            <span>Budget</span>
            <span>₹{budget}</span>
          </div>
          <div className="mt-1.5 h-1 overflow-hidden rounded-full bg-ink-700">
            <motion.div
              className={ratio > 0.95 ? 'h-full bg-red-400' : 'h-full bg-flame-500'}
              initial={false}
              animate={{ width: `${ratio * 100}%` }}
              transition={{ type: 'spring', stiffness: 120, damping: 20 }}
            />
          </div>
        </div>
      </div>
    </div>
  )
}
