import React, { useState } from 'react';
import { customersAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { formatCurrency } from '../utils/formatters';

const AIInsights = () => {
  const [customerId, setCustomerId] = useState('');
  const [searchedId, setSearchedId] = useState(null);

  const { data: fullProfile, loading: profileLoading, error: profileError, execute: executeProfile } = useApi(customersAPI.getProfile, null, false);
  const { data: recommendationData, loading: recommendationLoading, execute: executeRecommendation } = useApi(customersAPI.getRecommendations, null, false);

  const handleSearch = (e) => {
    e.preventDefault();
    const trimmed = customerId.trim();
    if (!trimmed) return;

    setSearchedId(trimmed);
    executeProfile(trimmed).catch(() => {});
    executeRecommendation(trimmed, { top_n: 5 }).catch(() => {});
  };

  const profileData = fullProfile?.customer || null;
  const rfmData = fullProfile?.features || null;
  const segmentData = fullProfile?.segment || null;
  const predictionData = fullProfile?.prediction || null;
  const returnProb = predictionData?.probability ?? predictionData?.will_return_probability ?? null;

  const isLoading = profileLoading || recommendationLoading;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">AI Insights</h1>
        <p className="text-gray-600">AI-powered customer analysis</p>
      </div>

      <div className="bg-white p-6 rounded-lg shadow mb-8">
        <form onSubmit={handleSearch} className="flex gap-4">
          <input
            type="text"
            placeholder="Enter Customer ID (e.g., 9ef432eb6251297304e76186b10a928d)"
            value={customerId}
            onChange={(e) => setCustomerId(e.target.value)}
            className="flex-1 border border-gray-300 rounded px-4 py-2"
            required
          />
          <button type="submit" className="bg-indigo-600 text-white px-6 py-2 rounded hover:bg-indigo-700">
            Analyze
          </button>
        </form>
      </div>

      {isLoading ? (
        <div className="flex justify-center p-12 text-gray-500">Generating AI insights...</div>
      ) : profileError ? (
        <div className="bg-red-50 text-red-700 p-4 rounded-lg">Customer not found or error loading data.</div>
      ) : searchedId && profileData ? (
        <div className="space-y-6">
          
          {/* AI Summary */}
          <div className="bg-gradient-to-r from-indigo-50 to-purple-50 p-6 rounded-lg shadow border border-indigo-100">
            <h2 className="text-lg font-bold text-indigo-900 mb-3 flex items-center">
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 mr-2" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M11.3 1.046A1 1 0 0112 2v5h4a1 1 0 01.82 1.573l-7 10A1 1 0 018 18v-5H4a1 1 0 01-.82-1.573l7-10a1 1 0 011.12-.381z" clipRule="evenodd" />
              </svg>
              AI Summary
            </h2>
            <div className="text-indigo-800 leading-relaxed">
              <p>
                This customer is in the <span className="font-semibold">{segmentData?.segment_label || rfmData?.rfm_segment || 'unknown'}</span> segment with <span className="font-semibold">{rfmData?.frequency || rfmData?.total_orders || 0}</span> orders totaling <span className="font-semibold">{formatCurrency(rfmData?.monetary || rfmData?.total_spending || 0)}</span>.{' '}
                They have a <span className="font-semibold">{returnProb !== null ? (returnProb * 100).toFixed(1) : '?'}%</span> chance of returning.{' '}
                Their preferred category is <span className="font-semibold">{rfmData?.preferred_product_category || 'not established'}</span>.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Profile */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Customer Profile</h2>
              <div className="space-y-3">
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">ID</span>
                  <span className="text-gray-900 font-medium truncate max-w-xs">{profileData.customer_id}</span>
                </div>
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">Location</span>
                  <span className="text-gray-900">{profileData.customer_city}, {profileData.customer_state}</span>
                </div>
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">Total Orders</span>
                  <span className="text-gray-900">{rfmData?.total_orders || 0}</span>
                </div>
              </div>
            </div>

            {/* RFM */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-bold text-gray-800 mb-4">RFM Analysis</h2>
              <div className="space-y-3">
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">Segment</span>
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800 uppercase">
                    {rfmData?.rfm_segment || segmentData?.segment_label || 'Unknown'}
                  </span>
                </div>
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">Recency</span>
                  <span className="text-gray-900">{rfmData?.recency != null ? `${rfmData.recency} days ago` : 'N/A'}</span>
                </div>
                <div className="flex justify-between border-b pb-2">
                  <span className="text-gray-600">Monetary Value</span>
                  <span className="text-gray-900">{formatCurrency(rfmData?.monetary || 0)}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Prediction */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Purchase Prediction</h2>
              <div className="flex flex-col items-center justify-center py-6">
                <div className="relative w-32 h-32 flex items-center justify-center rounded-full border-8 border-gray-100">
                  <svg className="absolute w-full h-full transform -rotate-90" viewBox="0 0 128 128">
                    <circle 
                      cx="64" cy="64" r="56" 
                      fill="transparent" 
                      stroke={(returnProb ?? 0) > 0.5 ? '#10b981' : '#f59e0b'} 
                      strokeWidth="8" 
                      strokeDasharray="351.8" 
                      strokeDashoffset={351.8 - (351.8 * (returnProb ?? 0))} 
                    />
                  </svg>
                  <span className="text-2xl font-bold text-gray-800">
                    {returnProb !== null ? `${(returnProb * 100).toFixed(0)}%` : 'N/A'}
                  </span>
                </div>
                <p className="mt-4 text-center text-gray-600">Probability of making another purchase</p>
              </div>
            </div>

            {/* Recommendations */}
            <div className="bg-white p-6 rounded-lg shadow">
              <h2 className="text-lg font-bold text-gray-800 mb-4">Product Recommendations</h2>
              {(recommendationData?.items || []).length > 0 ? (
                <ul className="divide-y divide-gray-200">
                  {(recommendationData.items).map((rec, idx) => (
                    <li key={idx} className="py-3 flex justify-between items-center">
                      <div className="flex items-center">
                        <span className="text-sm font-medium text-gray-900 mr-2">#{idx + 1}</span>
                        <div>
                          <p className="text-sm text-gray-800 font-medium">{rec.category || 'Product'}</p>
                          <p className="text-xs text-gray-500 font-mono">{rec.product_id?.substring(0, 8)}...</p>
                        </div>
                      </div>
                      <span className="text-xs text-green-600 font-medium bg-green-50 px-2 py-1 rounded">Score: {((rec.score ?? 0) * 100).toFixed(0)}%</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="py-8 text-center text-gray-500">No recommendations available for this customer.</div>
              )}
            </div>
          </div>

        </div>
      ) : null}
    </div>
  );
};

export default AIInsights;
