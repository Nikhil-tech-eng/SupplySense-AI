'use client';

import React from 'react';
import { PageHeader } from '@/components/ui/page-header';
import { ChartWrapper } from '@/components/ui/chart-wrapper';
import { Badge } from '@/components/ui/badge';
import {
  BarChart,
  Bar,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

type SummaryStatsResponse = {
  columns: string[];
  stats: Record<string, Record<string, number>>;
  row_count: number;
};

type CorrelationMatrixResponse = {
  columns: string[];
  matrix: Array<[number, number, number | null]>;
  row_count: number;
};

type SummaryMetric = {
  key: string;
  label: string;
  mean: number | null;
  median: number | null;
  min: number | null;
  max: number | null;
};

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const KPI_LABELS: Record<string, string> = {
  opening_inventory: 'Opening Inventory',
  inbound_units: 'Inbound Units',
  units_sold: 'Units Sold',
  closing_inventory: 'Closing Inventory',
  inventory_turnover: 'Inventory Turnover',
  days_of_inventory: 'Days of Inventory',
  stockout_units: 'Stockout Units',
  inventory_value: 'Inventory Value',
  safety_stock: 'Safety Stock',
  reorder_point: 'Reorder Point',
};

const numberFormatter = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const compactNumberFormatter = new Intl.NumberFormat('en-US', {
  notation: 'compact',
  maximumFractionDigits: 2,
});

const formatMetricValue = (value: number | null | undefined, compact = false) => {
  if (value === null || value === undefined || Number.isNaN(value) || !Number.isFinite(value)) {
    return '—';
  }

  return (compact ? compactNumberFormatter : numberFormatter).format(value);
};

const toDisplayLabel = (key: string) => KPI_LABELS[key] ?? key.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());

const extractSummaryMetrics = (
  stats: Record<string, Record<string, number>> | undefined,
  keys: string[]
): SummaryMetric[] => {
  return keys
    .map((key) => {
      const metric = stats?.[key];
      return {
        key,
        label: toDisplayLabel(key),
        mean: typeof metric?.mean === 'number' ? metric.mean : null,
        median: typeof metric?.['50%'] === 'number' ? metric['50%'] : null,
        min: typeof metric?.min === 'number' ? metric.min : null,
        max: typeof metric?.max === 'number' ? metric.max : null,
      };
    })
    .filter((metric) => metric.mean !== null || metric.median !== null || metric.min !== null || metric.max !== null);
};

const buildCorrelationChartData = (correlation: CorrelationMatrixResponse | null) => {
  if (!correlation?.columns?.length || !correlation?.matrix?.length) {
    return [] as Array<{ name: string; value: number }>;
  }

  const { columns, matrix } = correlation;
  const correlationLookup = new Map<string, Record<string, number>>();

  columns.forEach((rowKey, rowIndex) => {
    const row: Record<string, number> = {};
    columns.forEach((columnKey, columnIndex) => {
      const cell = matrix[rowIndex * columns.length + columnIndex];
      const value = Array.isArray(cell) ? Number(cell[2] ?? 0) : Number(cell ?? 0);
      row[columnKey] = Number.isFinite(value) ? value : 0;
    });
    correlationLookup.set(rowKey, row);
  });

  const referenceKey = 'units_sold';

  return columns
    .filter((column) => column !== referenceKey)
    .map((column) => ({
      name: toDisplayLabel(column),
      value: Number(correlationLookup.get(column)?.[referenceKey] ?? 0),
    }))
    .filter((point) => Number.isFinite(point.value));
};

export default function AnalyticsPage() {
  const [summary, setSummary] = React.useState<SummaryStatsResponse | null>(null);
  const [correlation, setCorrelation] = React.useState<CorrelationMatrixResponse | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    let active = true;

    const loadAnalytics = async () => {
      setLoading(true);
      setError(null);

      try {
        const [summaryResponse, correlationResponse] = await Promise.all([
          fetch(`${API}/api/analytics/summary-stats`),
          fetch(`${API}/api/analytics/correlation-matrix`),
        ]);

        if (!summaryResponse.ok || !correlationResponse.ok) {
          throw new Error('Analytics API request failed.');
        }

        const [summaryData, correlationData] = await Promise.all([
          summaryResponse.json() as Promise<SummaryStatsResponse>,
          correlationResponse.json() as Promise<CorrelationMatrixResponse>,
        ]);

        if (!active) {
          return;
        }

        setSummary(summaryData);
        setCorrelation(correlationData);
      } catch (fetchError) {
        if (!active) {
          return;
        }

        setSummary(null);
        setCorrelation(null);
        setError(fetchError instanceof Error ? fetchError.message : 'Unable to load analytics data.');
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    loadAnalytics();
    return () => {
      active = false;
    };
  }, []);

  const primaryKpis = extractSummaryMetrics(summary?.stats, [
    'opening_inventory',
    'inbound_units',
    'units_sold',
    'closing_inventory',
  ]);

  const correlationSeries = buildCorrelationChartData(correlation);
  const detailedRecords = primaryKpis.length
    ? primaryKpis
    : extractSummaryMetrics(summary?.stats, summary?.columns ?? []).slice(0, 8);

  const renderErrorState = () => (
    <div className="rounded-xl border border-red-500/30 bg-red-500/5 p-6 text-sm text-red-200">
      {error || 'Analytics data is unavailable right now.'}
    </div>
  );

  const renderEmptyState = (label: string) => (
    <div className="flex h-full min-h-[220px] items-center justify-center rounded-xl border border-dashed border-[#1E2D45] text-sm text-slate-400">
      No {label} data available.
    </div>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics Lab"
        subtitle="Operational metrics and KPI analysis"
        badge={<Badge variant="HIGH">Live</Badge>}
      />

      {loading ? (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="h-32 animate-pulse rounded-xl border border-[#1E2D45] bg-[#111827]" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {Array.from({ length: 2 }).map((_, index) => (
              <div key={index} className="h-[320px] animate-pulse rounded-xl border border-[#1E2D45] bg-[#111827]" />
            ))}
          </div>
        </div>
      ) : error ? (
        renderErrorState()
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {primaryKpis.map((metric) => (
              <div key={metric.key} className="rounded-xl border border-[#1E2D45] bg-[#111827] p-4">
                <div className="text-sm text-slate-400">{metric.label}</div>
                <div className="mt-2 text-2xl font-bold text-white">{formatMetricValue(metric.mean)}</div>
                <div className="mt-2 text-xs text-slate-500">Median: {formatMetricValue(metric.median)}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ChartWrapper title="Primary Analysis" subtitle="Mean metric values across operational inventory data" minHeight="320px">
              {primaryKpis.length ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={primaryKpis.map((metric) => ({ name: metric.label, value: metric.mean ?? 0 }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E2D45" vertical={false} />
                    <XAxis dataKey="name" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip
                      formatter={(value: number) => [formatMetricValue(value), 'Mean']} cursor={false}
                      contentStyle={{ background: '#111827', border: '1px solid #1E2D45', borderRadius: 12 }}
                    />
                    <Bar dataKey="value" fill="#3B8EE8" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                renderEmptyState('chart')
              )}
            </ChartWrapper>

            <ChartWrapper title="Secondary Trends" subtitle="Correlation with units sold" minHeight="320px">
              {correlationSeries.length ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={correlationSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E2D45" vertical={false} />
                    <XAxis dataKey="name" tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} angle={-20} textAnchor="end" height={70} />
                    <YAxis tick={{ fill: '#94A3B8', fontSize: 11 }} axisLine={false} tickLine={false} domain={[-1, 1]} />
                    <Tooltip
                      formatter={(value: number) => [Number(value).toFixed(3), 'Correlation']}
                      contentStyle={{ background: '#111827', border: '1px solid #1E2D45', borderRadius: 12 }}
                    />
                    <Line type="monotone" dataKey="value" stroke="#10B981" strokeWidth={3} dot={{ r: 4, fill: '#10B981' }} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                renderEmptyState('trend')
              )}
            </ChartWrapper>
          </div>

          <ChartWrapper title="Detailed Records" subtitle={`${summary?.row_count ?? detailedRecords.length} rows analyzed`} minHeight="320px">
            {detailedRecords.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-[#1E2D45] text-slate-400">
                      <th className="px-4 py-3 font-medium">Metric</th>
                      <th className="px-4 py-3 font-medium">Average</th>
                      <th className="px-4 py-3 font-medium">Median</th>
                      <th className="px-4 py-3 font-medium">Range</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detailedRecords.map((metric) => (
                      <tr key={metric.key} className="border-b border-[#1E2D45]/50 text-slate-300">
                        <td className="px-4 py-3">{metric.label}</td>
                        <td className="px-4 py-3">{formatMetricValue(metric.mean)}</td>
                        <td className="px-4 py-3">{formatMetricValue(metric.median)}</td>
                        <td className="px-4 py-3">
                          {metric.min !== null && metric.max !== null ? `${formatMetricValue(metric.min)} – ${formatMetricValue(metric.max)}` : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              renderEmptyState('record')
            )}
          </ChartWrapper>
        </>
      )}
    </div>
  );
}
