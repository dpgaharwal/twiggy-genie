import { motion } from 'framer-motion'

export default function OrderCard({ order }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ type: 'spring', stiffness: 280, damping: 24 }}
      className="mt-3 rounded-2xl border border-emerald-400/25 bg-emerald-400/[0.06] p-4"
    >
      <div className="flex items-center justify-between">
        <span className="text-[12px] uppercase tracking-[0.14em] text-emerald-300/80">Order placed</span>
        <span className="rounded-full bg-emerald-400/15 px-2.5 py-0.5 text-[11px] font-medium text-emerald-300">
          {order.status}
        </span>
      </div>
      <p className="mt-2 text-[13px] text-mist-300">
        {order.restaurant_name} · arrives in about {order.eta_minutes} min
      </p>
      <p className="mt-1 font-mono text-[11.5px] text-mist-500">#{String(order.order_id).slice(0, 8)}</p>
    </motion.div>
  )
}
