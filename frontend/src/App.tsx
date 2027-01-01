import { useCallback, useEffect, useState } from 'react'
import './App.css'

type Stats = {
  total_predictions: number
  failures: number
  normal_predictions: number
  failure_rate: number
  average_failure_probability: number
}

type Prediction = {
  id: number
  air_temperature: number
  process_temperature: number
  rotational_speed: number
  torque: number
  tool_wear: number
  machine_type: string
  failure_prediction: boolean
  failure_probability: number
  created_at: string
}

type PredictionResult = {
  failure_detected: boolean
  failure_prediction: number
  failure_probability: number
}

const initialForm = {
  airTemperature: '300',
  processTemperature: '310',
  rotationalSpeed: '1500',
  torque: '40',
  toolWear: '100',
  machineType: 'L',
}

function App() {
  const [health, setHealth] = useState('Checking...')
  const [stats, setStats] = useState<Stats | null>(null)
  const [history, setHistory] = useState<Prediction[]>([])
  const [form, setForm] = useState(initialForm)
  const [result, setResult] = useState<PredictionResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const loadDashboard = useCallback(async () => {
    try {
      const [healthResponse, statsResponse, historyResponse] =
        await Promise.all([
          fetch('/health'),
          fetch('/api/v1/predictions/stats'),
          fetch('/api/v1/predictions/history?limit=20'),
        ])

      if (!healthResponse.ok || !statsResponse.ok || !historyResponse.ok) {
        throw new Error('One or more API requests failed.')
      }

      const healthData = await healthResponse.json()
      const statsData = await statsResponse.json()
      const historyData = await historyResponse.json()

      setHealth(healthData.status)
      setStats(statsData)
      setHistory(historyData.items)
      setError('')
    } catch {
      setHealth('Unavailable')
      setError('Cannot connect to the API. Check that the FastAPI backend is running.')
    }
  }, [])

  useEffect(() => {
    void loadDashboard()
  }, [loadDashboard])

  function updateField(field: keyof typeof initialForm, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function submitPrediction(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    const payload = {
      'Air temperature [K]': Number(form.airTemperature),
      'Process temperature [K]': Number(form.processTemperature),
      'Rotational speed [rpm]': Number(form.rotationalSpeed),
      'Torque [Nm]': Number(form.torque),
      'Tool wear [min]': Number(form.toolWear),
      Type: form.machineType,
    }

    try {
      const response = await fetch('/api/v1/predictions/failure', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Prediction request failed.')
      }

      setResult(data)
      await loadDashboard()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="dashboard">
      <header className="topbar">
        <div>
          <h1>PredictOps</h1>
          <p>Predictive Maintenance Platform</p>
        </div>
        <div className="health">
          <span className={health === 'healthy' ? 'dot online' : 'dot'} />
          API: {health}
        </div>
      </header>

      {error && <div className="error">{error}</div>}

      <section className="stats-grid">
        <article className="stat-card">
          <span>Total predictions</span>
          <strong>{stats?.total_predictions ?? '—'}</strong>
        </article>
        <article className="stat-card">
          <span>Failures detected</span>
          <strong>{stats?.failures ?? '—'}</strong>
        </article>
        <article className="stat-card">
          <span>Normal predictions</span>
          <strong>{stats?.normal_predictions ?? '—'}</strong>
        </article>
        <article className="stat-card">
          <span>Failure rate</span>
          <strong>
            {stats ? `${(stats.failure_rate * 100).toFixed(2)}%` : '—'}
          </strong>
        </article>
        <article className="stat-card">
          <span>Average failure probability</span>
          <strong>
            {stats
              ? `${(stats.average_failure_probability * 100).toFixed(2)}%`
              : '—'}
          </strong>
        </article>
      </section>

      <section className="panel">
        <h2>Run a prediction</h2>
        <p>Enter machine sensor readings to evaluate failure risk.</p>

        <form onSubmit={submitPrediction}>
          <div className="form-grid">
            <label>
              Air temperature (K)
              <input
                type="number"
                step="any"
                min="0.01"
                required
                value={form.airTemperature}
                onChange={(e) => updateField('airTemperature', e.target.value)}
              />
            </label>

            <label>
              Process temperature (K)
              <input
                type="number"
                step="any"
                min="0.01"
                required
                value={form.processTemperature}
                onChange={(e) => updateField('processTemperature', e.target.value)}
              />
            </label>

            <label>
              Rotational speed (rpm)
              <input
                type="number"
                step="any"
                min="0.01"
                required
                value={form.rotationalSpeed}
                onChange={(e) => updateField('rotationalSpeed', e.target.value)}
              />
            </label>

            <label>
              Torque (Nm)
              <input
                type="number"
                step="any"
                min="0"
                required
                value={form.torque}
                onChange={(e) => updateField('torque', e.target.value)}
              />
            </label>

            <label>
              Tool wear (min)
              <input
                type="number"
                step="any"
                min="0"
                required
                value={form.toolWear}
                onChange={(e) => updateField('toolWear', e.target.value)}
              />
            </label>

            <label>
              Machine type
              <select
                value={form.machineType}
                onChange={(e) => updateField('machineType', e.target.value)}
              >
                <option value="L">L</option>
                <option value="M">M</option>
                <option value="H">H</option>
              </select>
            </label>
          </div>

          <button type="submit" disabled={loading}>
            {loading ? 'Predicting...' : 'Predict failure risk'}
          </button>
        </form>

        {result && (
          <div className="result">
            <h3>Prediction result</h3>
            <p>
              Status:{' '}
              <strong>
                {result.failure_detected ? 'Failure predicted' : 'Normal'}
              </strong>
            </p>
            <p>
              Failure probability:{' '}
              <strong>{(result.failure_probability * 100).toFixed(2)}%</strong>
            </p>
          </div>
        )}
      </section>

      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>Prediction history</h2>
            <p>Latest records saved in the database.</p>
          </div>
          <button type="button" className="secondary" onClick={() => void loadDashboard()}>
            Refresh
          </button>
        </div>

        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Machine type</th>
                <th>Air temp (K)</th>
                <th>Speed (rpm)</th>
                <th>Torque (Nm)</th>
                <th>Tool wear (min)</th>
                <th>Prediction</th>
                <th>Probability</th>
                <th>Created at</th>
              </tr>
            </thead>
            <tbody>
              {history.map((item) => (
                <tr key={item.id}>
                  <td>{item.id}</td>
                  <td>{item.machine_type}</td>
                  <td>{item.air_temperature.toFixed(1)}</td>
                  <td>{item.rotational_speed}</td>
                  <td>{item.torque.toFixed(1)}</td>
                  <td>{item.tool_wear}</td>
                  <td>{item.failure_prediction ? 'Failure' : 'Normal'}</td>
                  <td>{(item.failure_probability * 100).toFixed(2)}%</td>
                  <td>{new Date(item.created_at).toLocaleString()}</td>
                </tr>
              ))}
              {history.length === 0 && (
                <tr>
                  <td colSpan={9}>No prediction records found.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  )
}

export default App
