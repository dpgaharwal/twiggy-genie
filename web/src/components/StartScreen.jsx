import { useState } from 'react'
import { motion } from 'framer-motion'

const DIETS = ['veg', 'nonveg', 'eggetarian', 'jain']
const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']

export default function StartScreen({ onStart, busy, error }) {
  const [diet, setDiet] = useState('veg')
  const [city, setCity] = useState('Bengaluru')
  const [budget, setBudget] = useState(500)
  const [allergens, setAllergens] = useState('peanut')

  const submit = (event) => {
    event.preventDefault()
    onStart({
      diet,
      city,
      budget: Number(budget) || 500,
      allergens: allergens
        .split(',')
        .map((item) => item.trim().toLowerCase())
        .filter(Boolean),
    })
  }

  return (
    <div className="grid min-h-full place-items-center px-5 py-10">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ type: 'spring', stiffness: 200, damping: 26 }}
        className="w-full max-w-[460px]"
      >
        <div className="mb-7 flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-gradient-to-br from-flame-400 to-flame-600 text-[18px] font-bold text-white shadow-[0_16px_32px_-18px_rgba(255,90,31,1)]">
            T
          </span>
          <div>
            <h1 className="text-[20px] font-semibold tracking-tight">Genie</h1>
            <p className="text-[12.5px] text-mist-500">Twiggy ordering agent</p>
          </div>
        </div>

        <h2 className="text-[30px] leading-[1.1] font-semibold tracking-[-0.02em]">
          Order food by
          <br />
          talking to it.
        </h2>
        <p className="mt-3 max-w-[38ch] text-[14px] leading-relaxed text-mist-400">
          Genie searches Twiggy, respects your diet and allergens, and places the order only after you
          confirm. Set your profile once and start.
        </p>

        <form onSubmit={submit} className="mt-7 rounded-3xl border border-ink-700/80 bg-ink-850/80 p-5 backdrop-blur-xl">
          <label className="text-[11px] uppercase tracking-[0.14em] text-mist-500">Diet</label>
          <div className="mt-2 flex flex-wrap gap-2">
            {DIETS.map((option) => (
              <button
                type="button"
                key={option}
                onClick={() => setDiet(option)}
                className={[
                  'rounded-full border px-3 py-1.5 text-[12.5px] capitalize transition',
                  option === diet
                    ? 'border-flame-500/60 bg-flame-500/15 text-flame-400'
                    : 'border-ink-700 text-mist-400 hover:border-ink-600 hover:text-mist-200',
                ].join(' ')}
              >
                {option}
              </button>
            ))}
          </div>

          <label className="mt-5 block text-[11px] uppercase tracking-[0.14em] text-mist-500">Allergens</label>
          <input
            value={allergens}
            onChange={(event) => setAllergens(event.target.value)}
            placeholder="peanut, dairy"
            className="mt-2 h-10 w-full rounded-xl border border-ink-700 bg-ink-900/80 px-3 text-[13.5px] text-mist-100 placeholder:text-mist-600 focus:border-flame-500/50 focus:outline-none"
          />

          <div className="mt-5 grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-mist-500">City</label>
              <select
                value={city}
                onChange={(event) => setCity(event.target.value)}
                className="mt-2 h-10 w-full rounded-xl border border-ink-700 bg-ink-900/80 px-2 text-[13.5px] text-mist-100 focus:border-flame-500/50 focus:outline-none"
              >
                {CITIES.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-mist-500">Budget</label>
              <input
                type="number"
                min="100"
                step="50"
                value={budget}
                onChange={(event) => setBudget(event.target.value)}
                className="mt-2 h-10 w-full rounded-xl border border-ink-700 bg-ink-900/80 px-3 text-[13.5px] text-mist-100 focus:border-flame-500/50 focus:outline-none"
              />
            </div>
          </div>

          {error && (
            <p className="mt-4 rounded-lg border border-red-400/25 bg-red-400/10 px-3 py-2 text-[12.5px] text-red-300">
              {error}
            </p>
          )}

          <motion.button
            type="submit"
            disabled={busy}
            whileTap={{ scale: 0.985 }}
            className="mt-6 w-full rounded-xl bg-flame-500 py-3 text-[14px] font-semibold text-white transition hover:bg-flame-600 disabled:opacity-60"
          >
            {busy ? 'Setting up…' : 'Start ordering'}
          </motion.button>
        </form>
      </motion.div>
    </div>
  )
}
