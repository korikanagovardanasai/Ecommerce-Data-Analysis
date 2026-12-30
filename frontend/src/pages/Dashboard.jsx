import React, { useState, useEffect } from 'react';
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import { DollarSign, ShoppingCart, Users, TrendingUp, Repeat, Star, AlertTriangle } from 'lucide-react';
import { analyticsAPI, segmentsAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { useChartTheme } from '../themes/ThemeContext.jsx';
import { formatCurrency, formatNumber, formatPercent } from '../utils/formatters.js';
import {
  PageHeader, StatCard, ChartCard, LoadingSkeleton, ErrorState, EmptyState
} from '../components';

const unwrap = (settled) => (settled.status === 'fulfilled' ? (settled.value?.data || settled.value) : null);

const Dashboard = () => {
  const chartTheme = useChartTheme();
  const chartColors = chartTheme.colors;
  const [data, setData] = useState({
    overview: null,
    revenue: [],
    orders: [],
    categories: [],
    payments: [],
    reviews: [],
    segments: [],
  });
  const [partialErrors, setPartialErrors] = useState([]);

  const { execute, loading, error } = useApi(async () => {
    const names = ['overview', 'revenue', 'orders', 'categories', 'payments', 'reviews', 'segments'];
    const results = await Promise.allSettled([
      analyticsAPI.getOverview(),
      analyticsAPI.getRevenue(),
      analyticsAPI.getOrders(),
      analyticsAPI.getCategories(),
      analyticsAPI.getPayments(),
      analyticsAPI.getReviews(),
      segmentsAPI.getAll(),
    ]);

    const failed = names.filter((_, i) => results[i].status === 'rejected');
    if (failed.length === names.length) {
      const firstErr = results[0].reason;
      throw new Error(firstErr?.response?.data?.detail || firstErr?.message || 'Failed to load dashboard');
    }
    setPartialErrors(failed);

    const overviewData = unwrap(results[0]);
    const revenueRaw = unwrap(results[1]);
    const ordersRaw = unwrap(results[2]);
    const categoriesRaw = unwrap(results[3]);
    const paymentsRaw = unwrap(results[4]);
    const reviewsRaw = unwrap(results[5]);
    const segmentsRaw = unwrap(results[6]);

    setData({
      overview: overviewData,
      revenue: (Array.isArray(revenueRaw) ? revenueRaw : []).map((r) => ({ date: r.period, value: r.value })),
      orders: (Array.isArray(ordersRaw) ? ordersRaw : (ordersRaw?.timeline || [])).map((r) => ({
        date: r.date || r.period,
        value: r.count || r.value,
      })),
      categories: (categoriesRaw?.top10 || categoriesRaw?.top || []).map((c) => ({
        category: c.category,
        value: c.revenue || c.quantity,
      })),
      payments: (paymentsRaw?.methods || []).map((p) => ({ method: p.method, value: p.count })),
      reviews: Array.isArray(reviewsRaw) ? reviewsRaw : [],
      segments: Array.isArray(segmentsRaw) ? segmentsRaw : [],
    });
  }, null, false);

  useEffect(() => {
    execute().catch(() => {});
  }, [execute]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorState message={typeof error === 'string' ? error : (error?.message || 'Failed to load dashboard')} onRetry={execute} />;

  const overview = data.overview || {};

  return (
    <div className="space-y-6">
      <PageHeader title="Dashboard" subtitle="Overview of your e-commerce analytics" />

      {partialErrors.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 text-amber-800 px-4 py-3 rounded-lg text-sm flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>Some dashboard sections failed to load ({partialErrors.join(', ')}). Showing available data.</span>
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard title="Total Revenue" value={formatCurrency(overview.total_revenue || 0)} icon={<DollarSign className="w-5 h-5" />} />
        <StatCard title="Total Orders" value={formatNumber(overview.total_orders || 0)} icon={<ShoppingCart className="w-5 h-5" />} />
        <StatCard title="Total Customers" value={formatNumber(overview.total_customers || 0)} icon={<Users className="w-5 h-5" />} />
        <StatCard title="Average Order Value" value={formatCurrency(overview.average_order_value || 0)} icon={<TrendingUp className="w-5 h-5" />} />
        <StatCard title="Repeat Customer Rate" value={formatPercent(overview.repeat_customer_rate || 0)} icon={<Repeat className="w-5 h-5" />} />
        <StatCard title="Average Review Score" value={(overview.average_review_score || 0).toFixed(1)} icon={<Star className="w-5 h-5" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard title="Revenue Over Time">
          {data.revenue.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={data.revenue}>
                <defs>
                  <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={chartColors[0]} stopOpacity={0.38} />
                    <stop offset="95%" stopColor={chartColors[0]} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                <XAxis dataKey="date" tick={{ fill: chartTheme.axis }} />
                <YAxis tick={{ fill: chartTheme.axis }} tickFormatter={(val) => `R$ ${val >= 1000 ? `${(val / 1000).toFixed(0)}k` : val}`} />
                <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => formatCurrency(value)} />
                <Area type="monotone" dataKey="value" stroke={chartColors[0]} strokeWidth={2} fill="url(#colorRevenue)" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="No revenue data available yet." />
          )}
        </ChartCard>

        <ChartCard title="Orders Over Time">
          {data.orders.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.orders}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                <XAxis dataKey="date" tick={{ fill: chartTheme.axis }} />
                <YAxis tick={{ fill: chartTheme.axis }} />
                <Tooltip contentStyle={chartTheme.tooltipStyle} />
                <Bar dataKey="value" fill={chartColors[1]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="No order timeline data available yet." />
          )}
        </ChartCard>

        <ChartCard title="Customer Segments">
          {data.segments.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={data.segments} dataKey="customer_count" nameKey="label" cx="50%" cy="50%" outerRadius={100} label>
                  {data.segments.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={chartColors[index % chartColors.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={chartTheme.tooltipStyle} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="Customer segments have not been generated yet. Run preprocess.py and train_segmentation.py." />
          )}
        </ChartCard>

        <ChartCard title="Top Categories">
          {data.categories.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.categories} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={chartTheme.grid} />
                <XAxis type="number" tick={{ fill: chartTheme.axis }} />
                <YAxis dataKey="category" type="category" width={120} tick={{ fill: chartTheme.axis }} />
                <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => formatCurrency(value)} />
                <Bar dataKey="value" fill={chartColors[2]} radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="No category analytics available yet." />
          )}
        </ChartCard>

        <ChartCard title="Payment Methods">
          {data.payments.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={data.payments} dataKey="value" nameKey="method" cx="50%" cy="50%" innerRadius={60} outerRadius={100} label>
                  {data.payments.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={chartColors[index % chartColors.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={chartTheme.tooltipStyle} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="No payment data available yet." />
          )}
        </ChartCard>

        <ChartCard title="Review Distribution">
          {data.reviews.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.reviews}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                <XAxis dataKey="score" tick={{ fill: chartTheme.axis }} />
                <YAxis tick={{ fill: chartTheme.axis }} />
                <Tooltip contentStyle={chartTheme.tooltipStyle} />
                <Bar dataKey="count" fill={chartColors[3]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="No review data available yet." />
          )}
        </ChartCard>
      </div>
    </div>
  );
};

export default Dashboard;
