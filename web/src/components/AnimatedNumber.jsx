import { useEffect, useRef, useState } from 'react'

export default function AnimatedNumber({ value = 0, className = '' }) {
  const [shown, setShown] = useState(value)
  const from = useRef(value)
  const frame = useRef(0)

  useEffect(() => {
    const start = performance.now()
    const origin = from.current
    const delta = value - origin
    if (delta === 0) return

    const tick = (now) => {
      const progress = Math.min(1, (now - start) / 520)
      const eased = 1 - Math.pow(1 - progress, 3)
      setShown(Math.round(origin + delta * eased))
      if (progress < 1) frame.current = requestAnimationFrame(tick)
      else from.current = value
    }
    frame.current = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame.current)
  }, [value])

  return <span className={className}>₹{shown.toLocaleString('en-IN')}</span>
}
