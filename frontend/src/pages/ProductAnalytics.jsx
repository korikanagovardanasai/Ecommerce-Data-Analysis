import React, { useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { analyticsAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { useChartTheme } from '../themes/ThemeContext';
import { formatCurrency } from '../utils/formatters';

const ProductAnalytics = () => {
  const chartTheme = useChartTheme();
  const { data: categories, loading: categoriesLoading, error: categoriesError } = useApi(analyticsAPI.getCategories);
  const { data: products, loading: productsLoading, error: productsError } = useApi(analyticsAPI.getProducts);

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-3 border border-gray-200 shadow-md rounded">
          <p className="font-semibold mb-1">{label}</p>
          <p className="text-blue-600">Revenue: {formatCurrency(payload[0].value)}</p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">Product Analytics</h1>
        <p className="text-gray-600">Performance and trends across categories and products</p>
      </div>

      <div className="space-y-8">
        {/* Top 10 Categories */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-lg font-bold text-gray-800 mb-4">Top 10 Categories by Revenue</h2>
          {categoriesLoading ? (
            <div className="h-80 flex items-center justify-center text-gray-500">Loading data...</div>
          ) : categoriesError ? (
            <div className="h-80 flex items-center justify-center text-red-500">Failed to load category data: {String(categoriesError)}</div>
          ) : !(categories?.top10?.length) ? (
            <div className="h-80 flex items-center justify-center text-gray-500">No category revenue data available yet.</div>
          ) : (
            <div className="h-96">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categories.top10} layout="vertical" margin={{ top: 5, right: 30, left: 100, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={chartTheme.grid} />
                  <XAxis type="number" tick={{ fill: chartTheme.axis }} tickFormatter={(value) => `R$ ${(value/1000).toFixed(0)}k`} />
                  <YAxis dataKey="category" type="category" tick={{ fontSize: 12, fill: chartTheme.axis }} width={120} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="revenue" fill={chartTheme.colors[0]} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Top 10 Products */}
          <div className="bg-white p-6 rounded-lg shadow">
            <h2 className="text-lg font-bold text-gray-800 mb-4">Top 10 Products by Revenue</h2>
            {productsLoading ? (
              <div className="h-80 flex items-center justify-center text-gray-500">Loading data...</div>
            ) : productsError ? (
              <div className="h-80 flex items-center justify-center text-red-500">Failed to load product data: {String(productsError)}</div>
            ) : !(products?.top10?.length) ? (
              <div className="h-80 flex items-center justify-center text-gray-500">No product revenue data available yet.</div>
            ) : (
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={products.top10} margin={{ top: 5, right: 30, left: 20, bottom: 25 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                    <XAxis 
                      dataKey="product_id" 
                      tickFormatter={(val) => val.substring(0, 5) + '...'} 
                      tick={{ fontSize: 12, fill: chartTheme.axis }} 
                      angle={-45} 
                      textAnchor="end" 
                    />
                    <YAxis tick={{ fill: chartTheme.axis }} tickFormatter={(value) => `R$ ${(value/1000).toFixed(0)}k`} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="revenue" fill={chartTheme.colors[1]} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Bottom 10 Categories */}
          <div className="bg-white p-6 rounded-lg shadow">
            <h2 className="text-lg font-bold text-gray-800 mb-4">Bottom 10 Categories by Revenue</h2>
            {categoriesLoading ? (
              <div className="h-80 flex items-center justify-center text-gray-500">Loading data...</div>
            ) : categoriesError ? (
              <div className="h-80 flex items-center justify-center text-red-500">Failed to load category data: {String(categoriesError)}</div>
            ) : !(categories?.bottom10?.length) ? (
              <div className="h-80 flex items-center justify-center text-gray-500">No category revenue data available yet.</div>
            ) : (
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categories.bottom10} margin={{ top: 5, right: 30, left: 20, bottom: 45 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={chartTheme.grid} />
                    <XAxis 
                      dataKey="category" 
                      tick={{ fontSize: 12, fill: chartTheme.axis }} 
                      angle={-45} 
                      textAnchor="end" 
                    />
                    <YAxis tick={{ fill: chartTheme.axis }} tickFormatter={(value) => `R$ ${value}`} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="revenue" fill={chartTheme.colors[3]} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProductAnalytics;
