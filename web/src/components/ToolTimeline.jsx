import { AnimatePresence, motion } from 'framer-motion'

const LABELS = {
  search_restaurants: 'Searching restaurants',
  get_menu: 'Reading the menu',
  add_to_cart: 'Adding to cart',
  view_cart: 'Checking the cart',
  preview_order: 'Pricing the order',
  place_order: 'Placing the order',
  track_order: 'Tracking the order',
  cancel_order: 'Cancelling the order',
}

export default function ToolTimeline({ tools }) {
  return (
    <div className="mb-3 space-y-0">
      <AnimatePresence initial={false}>
        {tools.map((tool, index) => {
          const running = tool.status === 'running'
          const failed = tool.status === 'error'
          return (
            <motion.div
              key={`${tool.name}-${index}`}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ type: 'spring', stiffness: 320, damping: 28 }}
              className="relative flex gap-3 pb-3 last:pb-0"
            >
              <div className="relative flex w-4 justify-center">
                <span
                  className={[
                    'z-10 mt-1.5 h-2 w-2 rounded-full ring-4 ring-ink-850',
                    running ? 'bg-flame-500' : failed ? 'bg-red-400' : 'bg-emerald-400',
                  ].join(' ')}
                />
                {index < tools.length - 1 && (
                  <span className="absolute top-3 bottom-0 w-px bg-ink-600" aria-hidden />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline gap-2">
                  <span
                    className={[
                      'text-[12.5px] font-medium tracking-tight',
                      running ? 'text-mist-100' : failed ? 'text-red-300' : 'text-mist-300',
                    ].join(' ')}
                  >
                    {LABELS[tool.name] || tool.name}
                  </span>
                  {running && (
                    <span className="h-1 w-14 overflow-hidden rounded-full bg-ink-700">
                      <span className="block h-full w-full shimmer" />
                    </span>
                  )}
                </div>
                {tool.summary && (
                  <p className="mt-0.5 truncate text-[12px] text-mist-500">{tool.summary}</p>
                )}
                {failed && tool.summary && (
                  <p className="mt-0.5 text-[12px] text-red-300/90">{tool.summary}</p>
                )}
              </div>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}
