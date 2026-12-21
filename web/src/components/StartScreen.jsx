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
    <div className="landing">
      <motion.div
        className="card"
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      >
        <div className="brand big">
          <span className="mark">T</span>
          <div>
            <h1>Genie</h1>
            <p>Food ordering that listens</p>
          </div>
        </div>

        <p className="lede">
          Say what you want in your own words. Genie searches Twiggy, respects your diet and allergens,
          and places the order only after you confirm.
        </p>

        <form onSubmit={submit}>
          <label>Diet</label>
          <div className="chips">
            {DIETS.map((option) => (
              <button
                type="button"
                key={option}
                className={option === diet ? 'chip on' : 'chip'}
                onClick={() => setDiet(option)}
              >
                {option}
              </button>
            ))}
          </div>

          <label>Allergens</label>
          <input value={allergens} onChange={(event) => setAllergens(event.target.value)} placeholder="peanut, dairy" />

          <div className="row">
            <div>
              <label>City</label>
              <select value={city} onChange={(event) => setCity(event.target.value)}>
                {CITIES.map((option) => (
                  <option key={option}>{option}</option>
                ))}
              </select>
            </div>
            <div>
              <label>Budget</label>
              <input type="number" min="100" step="50" value={budget} onChange={(event) => setBudget(event.target.value)} />
            </div>
          </div>

          {error && <div className="error">{error}</div>}

          <motion.button className="primary" type="submit" disabled={busy} whileTap={{ scale: 0.98 }}>
            {busy ? 'Setting up…' : 'Start ordering'}
          </motion.button>
        </form>
      </motion.div>
    </div>
  )
}
