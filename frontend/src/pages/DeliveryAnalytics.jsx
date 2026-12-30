import React, { useEffect, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { analyticsAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { useChartTheme } from '../themes/ThemeContext';
import { formatNumber } from '../utils/formatters';

const DeliveryAnalytics = () => {
  const chartTheme = useChartTheme();
  const { data: rawData, loading, error } = useApi(analyticsAPI.getDelivery);

  // Backend returns a flat array: [{ state, order_count }, ...]
  const deliveryData = useMemo(() => {
    const arr = Array.isArray(rawData) ? rawData : [];
    return arr;
  }, [rawData]);

  const totalDelivered = useMemo(() => {
    return deliveryData.reduce((sum, d) => sum + (d.order_count || 0), 0);
  }, [deliveryData]);

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">Delivery Analytics</h1>
        <p className="text-gray-600">Performance of logistics and delivery across states</p>
      </div>

      {loading ? (
        <div className="flex justify-center p-12 text-gray-500">Loading delivery data...</div>
      ) : error ? (
        <div className="bg-red-50 text-red-700 p-4 rounded-lg">Failed to load delivery data.</div>
      ) : deliveryData.length > 0 ? (
        <div className="space-y-8">
          {/* Stat Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Total Delivered Orders</h3>
              <p className="text-3xl font-bold text-gray-800">{formatNumber(totalDelivered)}</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">States Covered</h3>
              <p className="text-3xl font-bold text-gray-800">{deliveryData.length}</p>
            </div>
          </div>

          {/* Delivery by State */}
          <div className="bg-white p-6 rounded-lg shadow">
            <h2 className="text-lg font-bold text-gray-800 mb-4">Delivered Orders by State</h2>
            <div className="h-[600px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={deliveryData} layout="vertical" margin={{ top: 5, right: 30, left: 40, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={chartTheme.grid} />
                  <XAxis type="number" tick={{ fill: chartTheme.axis }} />
                  <YAxis dataKey="state" type="category" tick={{ fill: chartTheme.axis }} />
                  <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => [formatNumber(value), 'Orders']} />
                  <Bar dataKey="order_count" fill={chartTheme.colors[0]} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      ) : (
        <div className="text-center text-gray-500 p-12">No delivery data available.</div>
      )}
    </div>
  );
};

export default DeliveryAnalytics;
