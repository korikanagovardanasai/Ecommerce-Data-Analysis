import React, { useState, useEffect } from 'react';
import { 
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell, 
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer 
} from 'recharts';
import { DollarSign, ShoppingCart, Users, TrendingUp, Repeat, Star } from 'lucide-react';
import { analyticsAPI, segmentsAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { formatCurrency, formatNumber, formatPercent } from '../utils/formatters.js';
import { 
  PageHeader, StatCard, ChartCard, LoadingSkeleton, ErrorState 
} from '../components';

const CHART_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#6366f1', '#14b8a6'];

const Dashboard = () => {
  const [data, setData] = useState({
    overview: null,
    revenue: [],
    orders: [],
    categories: [],
    payments: [],
    reviews: [],
    segments: []
  });
  
  const { execute, loading, error } = useApi(async () => {
    const [overview, revenue, orders, categories, payments, reviews, segments] = await Promise.all([
      analyticsAPI.getOverview(),
      analyticsAPI.getRevenue(),
      analyticsAPI.getOrders(),
      analyticsAPI.getCategories(),
      analyticsAPI.getPayments(),
      analyticsAPI.getReviews(),
      segmentsAPI.getAll()
    ]);
    
    const overviewData = overview.data || overview;
    const revenueRaw = revenue.data || revenue;
    const ordersRaw = orders.data || orders;
    const categoriesRaw = categories.data || categories;
    const paymentsRaw = payments.data || payments;
    const reviewsRaw = reviews.data || reviews;
    const segmentsRaw = segments.data || segments;

    setData({
      overview: overviewData,
      revenue: (Array.isArray(revenueRaw) ? revenueRaw : []).map(r => ({ date: r.period, value: r.value })),
      orders: (Array.isArray(ordersRaw) ? ordersRaw : (ordersRaw.timeline || [])).map(r => ({ date: r.date || r.period, value: r.count || r.value })),
      categories: (categoriesRaw.top10 || categoriesRaw.top || []).map(c => ({ category: c.category, value: c.revenue || c.quantity })),
      payments: (paymentsRaw.methods || []).map(p => ({ method: p.method, value: p.count })),
      reviews: Array.isArray(reviewsRaw) ? reviewsRaw : [],
      segments: Array.isArray(segmentsRaw) ? segmentsRaw : []
    });
  }, null, false);

  useEffect(() => {
    execute().catch(() => {});
  }, [execute]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorState message={typeof error === 'string' ? error : (error?.message || "Failed to load dashboard")} onRetry={execute} />;
  if (!data.overview) return null;

  return (
    <div className="space-y-6">
      <PageHeader title="Dashboard" subtitle="Overview of your e-commerce analytics" />
      
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatCard title="Total Revenue" value={formatCurrency(data.overview.total_revenue || 0)} icon={<DollarSign className="w-5 h-5" />} />
        <StatCard title="Total Orders" value={formatNumber(data.overview.total_orders || 0)} icon={<ShoppingCart className="w-5 h-5" />} />
        <StatCard title="Total Customers" value={formatNumber(data.overview.total_customers || 0)} icon={<Users className="w-5 h-5" />} />
        <StatCard title="Average Order Value" value={formatCurrency(data.overview.average_order_value || 0)} icon={<TrendingUp className="w-5 h-5" />} />
        <StatCard title="Repeat Customer Rate" value={formatPercent(data.overview.repeat_customer_rate || 0)} icon={<Repeat className="w-5 h-5" />} />
        <StatCard title="Average Review Score" value={(data.overview.average_review_score || 0).toFixed(1)} icon={<Star className="w-5 h-5" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard title="Revenue Over Time">
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={data.revenue}>
              <defs>
                <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" />
              <YAxis tickFormatter={(val) => `R$ ${val >= 1000 ? `${(val/1000).toFixed(0)}k` : val}`} />
              <Tooltip formatter={(value) => formatCurrency(value)} />
              <Area type="monotone" dataKey="value" stroke="#3b82f6" fill="url(#colorRevenue)" />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Orders Over Time">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.orders}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Customer Segments">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie data={data.segments} dataKey="customer_count" nameKey="label" cx="50%" cy="50%" outerRadius={100} label>
                {data.segments.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Top Categories">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.categories} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" />
              <YAxis dataKey="category" type="category" width={100} />
              <Tooltip />
              <Bar dataKey="value" fill="#8b5cf6" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Payment Methods">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie data={data.payments} dataKey="value" nameKey="method" cx="50%" cy="50%" innerRadius={60} outerRadius={100} label>
                {data.payments.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Review Distribution">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.reviews}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="score" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="count" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
};

export default Dashboard;
