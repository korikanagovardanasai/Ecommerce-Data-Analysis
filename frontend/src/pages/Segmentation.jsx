import React, { useState, useEffect } from 'react';
import { 
  PieChart, Pie, Cell, BarChart, Bar, 
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer 
} from 'recharts';
import { segmentsAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { useChartTheme } from '../themes/ThemeContext.jsx';
import { formatCurrency, formatNumber } from '../utils/formatters.js';
import {
  PageHeader, StatCard, ChartCard, LoadingSkeleton, ErrorState, EmptyState, DataTable
} from '../components';

const Segmentation = () => {
  const chartTheme = useChartTheme();
  const chartColors = chartTheme.colors;
  const [segments, setSegments] = useState([]);
  
  const { execute, loading, error } = useApi(async () => {
    const response = await segmentsAPI.getAll();
    setSegments(response.data || response || []);
  }, null, false);

  useEffect(() => {
    execute().catch(() => {});
  }, [execute]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorState message={typeof error === 'string' ? error : error.message} onRetry={execute} />;
  if (!segments.length) {
    return (
      <div className="space-y-6">
        <PageHeader title="Customer Segmentation" subtitle="Insights from K-Means clustering model" />
        <EmptyState message="No customer segments found in the database yet. Run scripts/preprocess.py and scripts/train_segmentation.py to populate customer_segments." />
      </div>
    );
  }

  const totalCustomers = segments.reduce((sum, s) => sum + (s.customer_count || 0), 0);
  
  const columns = [
    { key: 'segment_id', label: 'ID' },
    { key: 'label', label: 'Segment Name', render: (val) => <span className="font-semibold">{val}</span> },
    { key: 'customer_count', label: 'Customers', render: (val) => formatNumber(val) },
    { key: 'avg_recency', label: 'Avg Recency', render: (val) => val ? val.toFixed(1) : '-' },
    { key: 'avg_frequency', label: 'Avg Frequency', render: (val) => val ? val.toFixed(1) : '-' },
    { key: 'avg_monetary', label: 'Avg Monetary', render: (val) => formatCurrency(val) },
    { key: 'avg_order_value', label: 'Avg Order Value', render: (val) => formatCurrency(val) }
  ];

  return (
    <div className="space-y-6">
      <PageHeader title="Customer Segmentation" subtitle="Insights from K-Means clustering model" />
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <StatCard title="Total Segments" value={segments.length} />
        <StatCard title="Total Customers" value={formatNumber(totalCustomers)} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <ChartCard title="Cluster Distribution">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie data={segments} dataKey="customer_count" nameKey="label" cx="50%" cy="50%" outerRadius={100} label>
                {segments.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={chartColors[index % chartColors.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => formatNumber(value)} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Segment Revenue" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={segments}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
              <XAxis dataKey="label" tick={{ fill: chartTheme.axis }} />
              <YAxis tick={{ fill: chartTheme.axis }} tickFormatter={(val) => `R$ ${val}`} />
              <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => formatCurrency(value)} />
              <Bar dataKey="avg_monetary" fill={chartColors[1]} radius={[4, 4, 0, 0]} name="Avg Monetary Value" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="RFM Comparison" className="lg:col-span-3">
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={segments}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
              <XAxis dataKey="label" tick={{ fill: chartTheme.axis }} />
              <YAxis tick={{ fill: chartTheme.axis }} />
              <Tooltip contentStyle={chartTheme.tooltipStyle} />
              <Legend />
              <Bar dataKey="avg_recency" fill={chartColors[0]} name="Avg Recency" />
              <Bar dataKey="avg_frequency" fill={chartColors[2]} name="Avg Frequency" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      <div className="bg-white rounded shadow-sm border border-gray-100 p-4">
        <h3 className="text-lg font-semibold mb-4">Segment Details</h3>
        <DataTable columns={columns} data={segments} />
      </div>
    </div>
  );
};

export default Segmentation;
