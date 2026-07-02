'use client'

import { useEffect, useMemo, useState, useRef} from 'react'
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts'

const C = {
  bg: '#0A0F1E',
  surface: '#111827',
  surface2: '#1C2537',
  border: '#1E2D45',
  blue: '#3B8EE8',
  teal: '#00D4AA',
  warning: '#F59E0B',
  danger: '#EF4444',
  success: '#10B981',
  textPrimary: '#F1F5F9',
  textSecondary: '#CBD5E1',
  textMuted: '#64748B',
}

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Summary {
  total_skus: number
  total_stock: number
  low_stock_count: number
  excess_stock_count: number
  optimal_count: number
  avg_safety_stock: number
  total_inventory_value: number
}

interface StockStatusItem {
  stock_status: string
  count: number
  total_units: number
}

interface AbcItem {
  category: string
  revenue: number
  product_count: number
}

interface SeasonItem {
  weather_condition: string
  avg_units_sold: number
  avg_inventory: number
  avg_forecast: number
}

interface InventoryRecord {
  date: string
  sku_id: number
  product_name: string
  warehouse_id: number
  current_stock: number
  safety_stock: number
  avg_daily_sales: number
  inventory_value: number
  stock_status: string
}

type RecordView = 'all' | 'value' | 'low' | 'excess' | 'optimal' | 'safety'

function Skeleton({ style }: { style?: React.CSSProperties }) {
  return (
    <div style={{
      background: `linear-gradient(90deg, ${C.surface2} 25%, #243047 50%, ${C.surface2} 75%)`,
      backgroundSize: '200% 100%',
      animation: 'shimmer 1.5s infinite',
      borderRadius: 8,
      ...style,
    }} />
  )
}

function KpiCard({ label, value, sub, accent, loading, selected, onClick }: {
  label: string; value: string; sub?: string; accent: string; loading: boolean
  selected: boolean; onClick: () => void
}) {
  return (
    <button type="button" onClick={onClick} aria-pressed={selected} style={{
      width: '100%',
      textAlign: 'left',
      cursor: 'pointer',
      background: C.surface,
      border: `1px solid ${selected ? accent : C.border}`,
      borderRadius: 12,
      padding: '16px 18px',
      position: 'relative',
      overflow: 'hidden',
      boxShadow: selected ? `0 0 0 1px ${accent}35, 0 8px 24px rgba(0,0,0,0.28)` : '0 4px 18px rgba(0,0,0,0.28)',
      transition: 'transform 160ms ease, border-color 160ms ease, box-shadow 160ms ease',
    }}>
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: accent }} />
      <p style={{ color: C.textMuted, fontSize: 11, fontWeight: 600, letterSpacing: 1, textTransform: 'uppercase', marginBottom: 8 }}>{label}</p>
      {loading ? (
        <>
          <Skeleton style={{ height: 28, width: '60%', marginBottom: 8 }} />
          <Skeleton style={{ height: 14, width: '40%' }} />
        </>
      ) : (
        <>
          <p style={{ color: C.textPrimary, fontSize: 24, fontWeight: 700, marginBottom: 3 }}>{value}</p>
          {sub && <p style={{ color: C.textMuted, fontSize: 12 }}>{sub}</p>}
        </>
      )}
    </button>
  )
}

function Card({ children, title, style = {} }: { children: React.ReactNode; title?: string; style?: React.CSSProperties }) {
  return (
    <div style={{
      background: C.surface,
      border: `1px solid ${C.border}`,
      borderRadius: 16,
      padding: 24,
      boxShadow: '0 4px 24px rgba(0,0,0,0.3)',
      ...style,
    }}>
      {title && <p style={{ color: C.textPrimary, fontSize: 15, fontWeight: 700, marginBottom: 20 }}>{title}</p>}
      {children}
    </div>
  )
}

const PIE_COLORS = ['#10B981', '#F59E0B', '#EF4444', '#3B8EE8', '#00D4AA']
const TT_STYLE: React.CSSProperties = {
  background: '#1C2537',
  border: '1px solid #1E2D45',
  borderRadius: 10,
  padding: '10px 14px',
  color: '#F1F5F9',
  fontSize: 13,
}

export default function InventoryPage() {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [stockStatus, setStockStatus] = useState<StockStatusItem[]>([])
  const [abcData, setAbcData] = useState<AbcItem[]>([])
  const [seasonality, setSeasonality] = useState<SeasonItem[]>([])
  const [recordView, setRecordView] = useState<RecordView>('all')
  const [records, setRecords] = useState<InventoryRecord[]>([])
  const [recordsLoading, setRecordsLoading] = useState(false)
  const [recordsError, setRecordsError] = useState<string | null>(null)
  const [recordSearch, setRecordSearch] = useState('')
  const [regionFilter, setRegionFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const recordViewRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const fetchAll = async () => {
      try {
        setLoading(true)
        setError(null)
        const [r1, r2, r3, r4] = await Promise.all([
          fetch(`${API}/api/inventory/summary`),
          fetch(`${API}/api/inventory/stock-status-distribution`),
          fetch(`${API}/api/inventory/abc-analysis`),
          fetch(`${API}/api/inventory/seasonality-trend`),
        ])
        if (!r1.ok || !r2.ok || !r3.ok || !r4.ok)
          throw new Error('One or more API endpoints returned an error.')
        const [s, ss, abc, sea] = await Promise.all([
          r1.json(), r2.json(), r3.json(), r4.json(),
        ])
        setSummary(s)
        setStockStatus(ss)
        setAbcData(abc)
        setSeasonality(sea)
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to fetch data.')
      } finally {
        setLoading(false)
      }
    }
    fetchAll()
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    const fetchRecords = async () => {
      try {
        setRecordsLoading(true)
        setRecordsError(null)
        const status = recordView === 'low'
          ? 'low'
          : recordView === 'excess'
            ? 'excess'
            : recordView === 'optimal'
              ? 'optimal'
              : undefined
        const query = new URLSearchParams({ limit: '200' })
        if (status) query.set('status', status)
        const response = await fetch(`${API}/api/inventory/records?${query.toString()}`, { signal: controller.signal })
        if (!response.ok) throw new Error(`Inventory records request failed (${response.status}).`)
        const data: unknown = await response.json()
        if (!Array.isArray(data)) throw new Error('Inventory records API returned an unexpected response format.')
        setRecords(data as InventoryRecord[])
      } catch (err: unknown) {
        if (err instanceof DOMException && err.name === 'AbortError') return
        setRecords([])
        setRecordsError(err instanceof Error ? err.message : 'Failed to load inventory records.')
      } finally {
        if (!controller.signal.aborted) setRecordsLoading(false)
      }
    }

    fetchRecords()
    return () => controller.abort()
  }, [recordView])

  const fmt = (n: number) =>
    n >= 1_000_000 ? `$${(n / 1_000_000).toFixed(1)}M`
    : n >= 1_000 ? `$${(n / 1_000).toFixed(0)}K`
    : `$${n}`

  const activeRecords = records

  const warehouses = Array.from(new Set(activeRecords.map(record => String(record.warehouse_id)))).sort()
  const filteredRecords = useMemo(() => {
    const search = recordSearch.trim().toLowerCase()
    const filtered = activeRecords.filter(record => {
      const matchesSearch = !search || [String(record.sku_id), String(record.warehouse_id), record.stock_status]
        .some(value => value.toLowerCase().includes(search))
      return matchesSearch
        && (regionFilter === 'all' || String(record.warehouse_id) === regionFilter)
    })

    if (recordView === 'value') return [...filtered].sort((a, b) => b.inventory_value - a.inventory_value)
    if (recordView === 'safety') return [...filtered].sort((a, b) => b.safety_stock - a.safety_stock)
    return filtered
  }, [activeRecords, regionFilter, recordSearch, recordView])

  const selectRecordView = (view: RecordView) => {
    setRecordView(view)
    setRecordSearch('')
    setRegionFilter('all')

    setTimeout(() => {
      recordViewRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    }, 100)
  }

  return (
    <div style={{ minHeight: '100vh', background: C.bg, padding: '32px 40px', fontFamily: "'Inter', sans-serif" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        @keyframes shimmer { 0%{background-position:200% 0} 100%{background-position:-200% 0} }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #0A0F1E; }
        ::-webkit-scrollbar-thumb { background: #1E2D45; border-radius: 3px; }
        .inventory-kpi:hover { transform: translateY(-2px); border-color: #3B8EE8 !important; }
        .inventory-kpi:focus-visible { outline: 2px solid #00D4AA; outline-offset: 3px; }
        .inventory-record-row:hover { background: #1C2537; }
        .inventory-filter { background: #1C2537; border: 1px solid #1E2D45; border-radius: 8px; padding: 9px 12px; color: #F1F5F9; font-size: 13px; }
        @media (max-width: 900px) { .inventory-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; } }
        @media (max-width: 560px) { .inventory-kpi-grid { grid-template-columns: minmax(0, 1fr) !important; } }
      `}</style>

      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 36 }}>
        <div>
          <h1 style={{ color: C.textPrimary, fontSize: 28, fontWeight: 800, marginBottom: 6 }}>Inventory Intelligence</h1>
          <p style={{ color: C.textMuted, fontSize: 14 }}>Real-time stock levels, ABC analysis, and demand signals</p>
        </div>
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          background: 'rgba(16,185,129,0.12)',
          border: '1px solid rgba(16,185,129,0.35)',
          borderRadius: 20, padding: '6px 14px',
        }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: C.success, boxShadow: `0 0 8px ${C.success}` }} />
          <span style={{ color: C.success, fontSize: 12, fontWeight: 700, letterSpacing: 1 }}>LIVE DATA</span>
        </div>
      </div>

      {/* Error State */}
      {error && (
        <div style={{
          background: 'rgba(239,68,68,0.1)',
          border: '1px solid rgba(239,68,68,0.35)',
          borderRadius: 12, padding: '20px 24px', marginBottom: 28,
          display: 'flex', alignItems: 'center', gap: 14,
        }}>
          <span style={{ fontSize: 22 }}>⚠️</span>
          <div>
            <p style={{ color: C.danger, fontWeight: 700, fontSize: 15 }}>API Connection Error</p>
            <p style={{ color: C.textMuted, fontSize: 13, marginTop: 4 }}>
              {error} — Ensure FastAPI backend is running at {API}
            </p>
          </div>
        </div>
      )}

      {/* KPI Cards */}
      <div className="inventory-kpi-grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 14, marginBottom: 28 }}>
        <div className="inventory-kpi"><KpiCard label="Total SKUs" value={summary ? summary.total_skus.toLocaleString() : '—'} sub="Active products" accent={C.blue} loading={loading && !error} selected={recordView === 'all'} onClick={() => selectRecordView('all')} /></div>
        <div className="inventory-kpi"><KpiCard label="Inventory Value" value={summary ? fmt(summary.total_inventory_value) : '—'} sub="Total stock value" accent={C.teal} loading={loading && !error} selected={recordView === 'value'} onClick={() => selectRecordView('value')} /></div>
        <div className="inventory-kpi"><KpiCard label="Low Stock Items" value={summary ? summary.low_stock_count.toLocaleString() : '—'} sub="Below target" accent={C.warning} loading={loading && !error} selected={recordView === 'low'} onClick={() => selectRecordView('low')} /></div>
        <div className="inventory-kpi"><KpiCard label="Excess Stock" value={summary ? summary.excess_stock_count.toLocaleString() : '—'} sub="Above target" accent={C.danger} loading={loading && !error} selected={recordView === 'excess'} onClick={() => selectRecordView('excess')} /></div>
        <div className="inventory-kpi"><KpiCard label="Optimal Stock" value={summary ? summary.optimal_count.toLocaleString() : '—'} sub="Within target" accent={C.success} loading={loading && !error} selected={recordView === 'optimal'} onClick={() => selectRecordView('optimal')} /></div>
        <div className="inventory-kpi"><KpiCard label="Avg Safety Stock" value={summary ? summary.avg_safety_stock.toFixed(1) : '—'} sub="Average units" accent={C.blue} loading={loading && !error} selected={recordView === 'safety'} onClick={() => selectRecordView('safety')} /></div>
      </div>

      
      {/* Charts Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, marginBottom: 24 }}>
        <Card title="Stock Status Distribution">
          {loading && !error ? (
            <Skeleton style={{ height: 260 }} />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie
                  data={stockStatus}
                  dataKey="count"
                  nameKey="stock_status"
                  cx="50%"
                  cy="50%"
                  outerRadius={95}
                  innerRadius={55}
                  paddingAngle={3}
                >
                  {stockStatus.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TT_STYLE} cursor={false} />
                <Legend wrapperStyle={{ color: C.textSecondary, fontSize: 13 }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>

        <Card title="ABC Analysis — Revenue vs Products">
          {loading && !error ? (
            <Skeleton style={{ height: 260 }} />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={abcData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
                <XAxis
                  dataKey="category"
                  tick={{ fill: C.textMuted, fontSize: 13 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: C.textMuted, fontSize: 12 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip contentStyle={TT_STYLE} cursor={false} />
                <Legend wrapperStyle={{ color: C.textSecondary, fontSize: 13 }} />
                <Bar
                  dataKey="product_count"
                  name="Products"
                  fill={C.blue}
                  radius={[6, 6, 0, 0]}
                />
                <Bar
                  dataKey="revenue"
                  name="Revenue"
                  fill={C.teal}
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      {/* Seasonality */}
      <Card title="Seasonality Trend — Inventory & Demand" style={{ marginBottom: 24 }}>
        {loading && !error ? (
          <Skeleton style={{ height: 220 }} />
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <BarChart
              data={seasonality}
              margin={{ top: 8, right: 16, left: 0, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={C.border} />
              <XAxis
                dataKey="weather_condition"
                tick={{ fill: C.textMuted, fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: C.textMuted, fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip contentStyle={TT_STYLE} cursor={false} />
              <Legend wrapperStyle={{ color: C.textSecondary, fontSize: 13 }} />
              <Bar
                dataKey="avg_units_sold"
                name="Avg Units Sold"
                fill={C.blue}
                radius={[6, 6, 0, 0]}
              />
              <Bar
                dataKey="avg_inventory"
                name="Avg Inventory"
                fill={C.teal}
                radius={[6, 6, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </Card>

      {/* Inventory Records */}
      <div ref={recordViewRef}></div>
        <Card title="Inventory Records" style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 18 }}>
            {[
              ['all', 'All SKUs'],
              ['value', 'Inventory Value'],
              ['low', 'Low Stock'],
              ['excess', 'Excess Stock'],
              ['optimal', 'Optimal Stock'],
              ['safety', 'Safety Stock'],
            ].map(([view, label]) => (
              <button
                key={view}
                type="button"
                onClick={() => selectRecordView(view as RecordView)}
                aria-pressed={recordView === view}
                style={{
                  border: `1px solid ${recordView === view ? C.blue : C.border}`,
                  background: recordView === view ? `${C.blue}22` : C.surface2,
                  color: recordView === view ? C.textPrimary : C.textMuted,
                  borderRadius: 8,
                  padding: '8px 12px',
                  fontSize: 12,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                {label}
              </button>
            ))}
          </div>

          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 18 }}>
            <input
              value={recordSearch}
              onChange={event => setRecordSearch(event.target.value)}
              placeholder="Search SKU, warehouse, or status..."
              aria-label="Search inventory records"
              className="inventory-filter"
              style={{ flex: '1 1 240px', minWidth: 200 }}
            />
            <select value={regionFilter} onChange={event => setRegionFilter(event.target.value)} aria-label="Filter by warehouse" className="inventory-filter">
              <option value="all">All warehouses</option>
              {warehouses.map(warehouse => <option key={warehouse} value={warehouse}>{warehouse}</option>)}
            </select>
          </div>

          {recordView === 'value' && summary && (
            <div style={{ marginBottom: 16, padding: '10px 14px', background: `${C.teal}12`, border: `1px solid ${C.teal}30`, borderRadius: 8, color: C.teal, fontSize: 13 }}>
              Total inventory value: <strong>{fmt(summary.total_inventory_value)}</strong>
            </div>
          )}

          {((loading && !error) || recordsLoading) ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {[...Array(6)].map((_, i) => <Skeleton key={i} style={{ height: 42 }} />)}
            </div>
          ) : (recordsError && recordView !== 'low') ? (
            <p style={{ color: C.danger, padding: 18, margin: 0 }}>{recordsError}</p>
          ) : filteredRecords.length === 0 ? (
            <p style={{ color: C.textMuted, textAlign: 'center', padding: 32, margin: 0 }}>No inventory records match the current filters.</p>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13, minWidth: 760 }}>
                <thead>
                  <tr>
                    {['SKU ID', 'Product Name', 'Warehouse ID', 'Date', 'Current Stock', 'Safety Stock', 'Daily Sales', 'Inventory Value', 'Status'].map(heading => (
                      <th key={heading} style={{ color: C.textMuted, fontWeight: 600, padding: '10px 12px', textAlign: 'left', borderBottom: `1px solid ${C.border}`, whiteSpace: 'nowrap' }}>{heading}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filteredRecords.map(record => {
                    const critical = record.stock_status.toLowerCase() === 'low' && record.current_stock < record.safety_stock * 0.5
                    return (
                      <tr key={`${record.date}-${record.sku_id}-${record.warehouse_id}`} className="inventory-record-row" style={{ borderBottom: `1px solid ${C.border}`, transition: 'background 0.15s' }}>
                        <td style={{ padding: '10px 12px', color: C.textPrimary, fontWeight: 600 }}>{record.sku_id}</td>
                        <td style={{ padding: '10px 12px', color: C.textPrimary, fontWeight: 600 }}>{record.product_name}</td>
                        <td style={{ padding: '10px 12px', color: C.textMuted }}>{record.warehouse_id}</td>
                        <td style={{ padding: '10px 12px', color: C.textMuted }}>{record.date}</td>
                        <td style={{ padding: '10px 12px', color: critical ? C.danger : C.textSecondary, fontWeight: 700 }}>{record.current_stock.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                        <td style={{ padding: '10px 12px', color: C.textSecondary }}>{record.safety_stock.toLocaleString(undefined, { maximumFractionDigits: 1 })}</td>
                        <td style={{ padding: '10px 12px', color: C.textSecondary }}>{record.avg_daily_sales.toLocaleString(undefined, { maximumFractionDigits: 1 })}</td>
                        <td style={{ padding: '10px 12px', color: C.teal, fontWeight: 600 }}>{record.inventory_value ? fmt(record.inventory_value) : '—'}</td>
                        <td style={{ padding: '10px 12px' }}><span style={{ background: critical ? `${C.danger}22` : `${C.blue}18`, color: critical ? C.danger : C.textSecondary, borderRadius: 6, padding: '3px 8px', fontWeight: 600, fontSize: 12 }}>{record.stock_status}</span></td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          <p style={{ color: C.textMuted, fontSize: 11, margin: '14px 0 0' }}>Showing {filteredRecords.length} of {activeRecords.length} loaded records, more records might be available.</p>
        </Card>


    </div>
  )
}
