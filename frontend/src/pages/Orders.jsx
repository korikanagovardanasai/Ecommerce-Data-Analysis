import React, { useEffect } from 'react';
import { AreaChart, Area, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { analyticsAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { useChartTheme } from '../themes/ThemeContext';
import { formatNumber } from '../utils/formatters';

const Orders = () => {
  const chartTheme = useChartTheme();
  const { data, loading, error } = useApi(analyticsAPI.getOrders);

  const formatPeriod = (val) => {
    if (!val || typeof val !== 'string') return '';
    const parts = val.split('-');
    if (parts.length >= 2) return `${Number(parts[1])}/${parts[0]}`;
    return val;
  };

  const statusColors = {
    'delivered': '#10b981',
    'shipped': '#3b82f6',
    'canceled': '#ef4444',
    'invoiced': '#8b5cf6',
    'processing': '#f59e0b',
    'unavailable': '#6b7280',
    'approved': '#0ea5e9'
  };

  const renderStatusPieLabel = ({ name, percent }) => {
    if (percent < 0.05) return null;
    return `${name} ${(percent * 100).toFixed(1)}%`;
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">Orders Analytics</h1>
      </div>

      {loading ? (
        <div className="flex justify-center p-12 text-gray-500">Loading orders data...</div>
      ) : error ? (
        <div className="bg-red-50 text-red-700 p-4 rounded-lg">Failed to load orders data.</div>
      ) : data ? (
        <div className="space-y-6">
          {/* Stat Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-lg shadow border-l-4 border-blue-500">
              <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Total Orders</h3>
              <p className="text-3xl font-bold text-gray-800">{formatNumber(data.stats?.total_orders || 0)}</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow border-l-4 border-green-500">
              <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Delivered</h3>
              <p className="text-3xl font-bold text-gray-800">{formatNumber(data.stats?.delivered_orders || 0)}</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow border-l-4 border-red-500">
              <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Canceled</h3>
              <p className="text-3xl font-bold text-gray-800">{formatNumber(data.stats?.canceled_orders || 0)}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Orders Over Time */}
            <div className="bg-white p-6 rounded-lg shadow lg:col-span-2">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Orders Over Time</h2>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.timeline || []} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorOrders" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor={chartTheme.colors[0]} stopOpacity={0.55}/>
                        <stop offset="95%" stopColor={chartTheme.colors[0]} stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                    <XAxis 
                      dataKey="date" 
                      tick={{ fontSize: 12, fill: chartTheme.axis }} 
                      tickFormatter={formatPeriod} 
                    />
                    <YAxis tick={{ fill: chartTheme.axis }} />
                    <Tooltip 
                      contentStyle={chartTheme.tooltipStyle}
                      labelFormatter={formatPeriod}
                      formatter={(value) => [formatNumber(value), 'Orders']}
                    />
                    <Area type="monotone" dataKey="count" stroke={chartTheme.colors[0]} strokeWidth={2} fillOpacity={1} fill="url(#colorOrders)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Status Distribution */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Order Status Distribution</h2>
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.status_distribution || []}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={renderStatusPieLabel}
                      outerRadius={100}
                      fill="#8884d8"
                      dataKey="count"
                      nameKey="status"
                    >
                      {(data.status_distribution || []).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={chartTheme.colors[index % chartTheme.colors.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => formatNumber(value)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default Orders;
