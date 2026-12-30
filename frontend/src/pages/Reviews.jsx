import React, { useEffect, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { analyticsAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { useChartTheme } from '../themes/ThemeContext';
import { formatNumber } from '../utils/formatters';

const Reviews = () => {
  const chartTheme = useChartTheme();
  const { data: rawData, loading, error } = useApi(analyticsAPI.getReviews);

  // Backend returns a flat array: [{ score, count }, ...]
  // Compute stats and distribution from the raw data
  const { stats, distribution } = useMemo(() => {
    const arr = Array.isArray(rawData) ? rawData : [];
    if (arr.length === 0) return { stats: null, distribution: [] };

    const totalReviews = arr.reduce((sum, r) => sum + (r.count || 0), 0);
    const weightedSum = arr.reduce((sum, r) => sum + (r.score || 0) * (r.count || 0), 0);
    const avgScore = totalReviews > 0 ? weightedSum / totalReviews : 0;

    return {
      stats: { avg_score: avgScore, total_reviews: totalReviews },
      distribution: arr
    };
  }, [rawData]);

  const scoreColors = {
    '5': '#10b981', // green
    '4': '#84cc16', // light green
    '3': '#eab308', // yellow
    '2': '#f97316', // orange
    '1': '#ef4444'  // red
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">Review Analytics</h1>
      </div>

      {loading ? (
        <div className="flex justify-center p-12 text-gray-500">Loading review data...</div>
      ) : error ? (
        <div className="bg-red-50 text-red-700 p-4 rounded-lg">Failed to load review data.</div>
      ) : stats ? (
        <div className="space-y-8">
          {/* Stat Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="bg-white p-6 rounded-lg shadow flex items-center">
              <div className="p-4 rounded-full bg-yellow-100 text-yellow-500 mr-4">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8" viewBox="0 0 20 20" fill="currentColor">
                  <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                </svg>
              </div>
              <div>
                <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Average Score</h3>
                <p className="text-3xl font-bold text-gray-800">{stats.avg_score?.toFixed(2) || 'N/A'}</p>
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-lg shadow flex items-center">
              <div className="p-4 rounded-full bg-blue-100 text-blue-500 mr-4">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                </svg>
              </div>
              <div>
                <h3 className="text-gray-500 text-sm font-medium uppercase tracking-wider mb-1">Total Reviews</h3>
                <p className="text-3xl font-bold text-gray-800">{formatNumber(stats.total_reviews || 0)}</p>
              </div>
            </div>
          </div>

          {/* Distribution Chart */}
          <div className="bg-white p-6 rounded-lg shadow">
            <h2 className="text-lg font-bold text-gray-800 mb-4">Review Score Distribution</h2>
            <div className="h-96">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distribution} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                  <XAxis dataKey="score" tick={{ fill: chartTheme.axis }} tickFormatter={(val) => `${val} Stars`} />
                  <YAxis tick={{ fill: chartTheme.axis }} />
                  <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(value) => [formatNumber(value), 'Reviews']} />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {distribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={chartTheme.colors[index % chartTheme.colors.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
};

export default Reviews;
