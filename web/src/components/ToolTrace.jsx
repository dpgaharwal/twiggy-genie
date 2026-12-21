import { AnimatePresence, motion } from 'framer-motion'

const LABELS = {
  search_restaurants: 'searching restaurants',
  get_menu: 'reading menu',
  add_to_cart: 'adding to cart',
  view_cart: 'checking cart',
  preview_order: 'pricing the order',
  place_order: 'placing order',
  track_order: 'tracking order',
  cancel_order: 'cancelling order',
}

export default function ToolTrace({ tools }) {
  return (
    <div className="trace">
      <AnimatePresence initial={false}>
        {tools.map((tool, index) => (
          <motion.div
            key={`${tool.name}-${index}`}
            className={`tool ${tool.status}`}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.22 }}
          >
            <span className="dot" />
            <span className="tool-name">{LABELS[tool.name] || tool.name}</span>
            {tool.summary && <span className="tool-summary">{tool.summary}</span>}
            {tool.status === 'running' && <span className="tool-pending">…</span>}
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  )
}
