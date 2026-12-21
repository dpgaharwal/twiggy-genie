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
    <div className="mx-auto grid min-h-full w-full max-w-[1040px] items-center gap-10 px-6 py-12 lg:grid-cols-[1.05fr_0.95fr] lg:gap-20">
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ type: 'spring', stiffness: 200, damping: 26 }}
        className="order-2 w-full lg:order-1"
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

        <h2 className="text-[44px] leading-[1.03] font-semibold tracking-[-0.03em] lg:text-[54px]">
          Order food by
          <br />
          <span className="text-flame-500">talking to it.</span>
        </h2>
        <p className="mt-5 max-w-[42ch] text-[15px] leading-relaxed text-mist-400">
          Genie searches Twiggy, respects your diet and allergens, and places the order only after you
          confirm.
        </p>

        <ul className="mt-8 hidden space-y-3 lg:block">
          {[
            'Same tools any AI assistant gets, over MCP',
            'Allergen and diet checks run in code, not in a prompt',
            'Nothing is ordered without a confirmation id',
          ].map((line) => (
            <li key={line} className="flex items-center gap-3 text-[13px] text-mist-400">
              <span className="h-1.5 w-1.5 rounded-full bg-flame-500" />
              {line}
            </li>
          ))}
        </ul>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ type: 'spring', stiffness: 200, damping: 26, delay: 0.05 }}
        className="order-1 w-full lg:order-2"
      >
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
