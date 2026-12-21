import { AnimatePresence, motion } from 'framer-motion'

export default function CartPanel({ cart, profile }) {
  const items = cart?.items || []
  return (
    <aside className="cart">
      <div className="cart-head">
        <h2>Cart</h2>
        {cart?.restaurant_name && <p>{cart.restaurant_name}</p>}
      </div>

      <div className="cart-items">
        <AnimatePresence initial={false}>
          {items.map((item) => (
            <motion.div
              key={item.item_id}
              className="cart-item"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
            >
              <div>
                <strong>{item.name}</strong>
                <span>×{item.quantity}</span>
              </div>
              <span className="amount">₹{item.line_total}</span>
            </motion.div>
          ))}
        </AnimatePresence>

        {items.length === 0 && (
          <div className="cart-empty">
            <p>Nothing here yet.</p>
            <span>Ask Genie for something and it will build the cart.</span>
          </div>
        )}
      </div>

      <div className="cart-foot">
        <div className="line">
          <span>Subtotal</span>
          <strong>₹{cart?.subtotal || 0}</strong>
        </div>
        <div className="line muted">
          <span>Budget</span>
          <span>₹{profile?.budget || 500}</span>
        </div>
      </div>
    </aside>
  )
}
