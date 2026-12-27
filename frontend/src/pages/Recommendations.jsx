import React, { useState } from 'react';
import { Search } from 'lucide-react';
import { customersAPI } from '../services/api.js';
import { 
  PageHeader, LoadingSkeleton, ErrorState, EmptyState, Badge 
} from '../components';
import { formatNumber } from '../utils/formatters.js';

const Recommendations = () => {
  const [customerId, setCustomerId] = useState('');
  const [topN, setTopN] = useState(10);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);

  const runSearch = async (id, limit) => {
    const trimmed = id.trim();
    if (!trimmed) return;

    setLoading(true);
    setError(null);
    try {
      const [profileRes, recsRes] = await Promise.all([
        customersAPI.getProfile(trimmed),
        customersAPI.getRecommendations(trimmed, { top_n: limit })
      ]);

      const raw = profileRes.data || profileRes;
      const customer = raw.customer || raw;
      const features = raw.features || {};
      const segment = raw.segment;

      setData({
        profile: {
          customer_id: customer.customer_id,
          total_orders: features.total_orders ?? raw.total_orders ?? 0,
          segment: segment?.segment_label ?? (typeof segment === 'string' ? segment : null),
        },
        recommendations: (recsRes.data || recsRes)?.items || []
      });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to fetch recommendations');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    runSearch(customerId, topN);
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Product Recommendations" subtitle="Personalized suggestions based on purchase history" />
      
      <div className="bg-white p-6 rounded shadow-sm border border-gray-100">
        <form onSubmit={handleSearch} className="flex flex-col md:flex-row gap-4 items-end">
          <div className="flex-grow w-full">
            <label className="block text-sm font-medium text-gray-700 mb-1">Customer ID</label>
            <div className="relative">
              <input 
                type="text" 
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                placeholder="Enter Customer ID..."
                className="w-full p-2 pl-10 border border-gray-300 rounded focus:ring-blue-500 focus:border-blue-500"
              />
              <Search className="w-5 h-5 absolute left-3 top-2.5 text-gray-400" />
            </div>
          </div>
          
          <div className="w-full md:w-48">
            <label className="block text-sm font-medium text-gray-700 mb-1">Top N</label>
            <div className="flex bg-gray-100 p-1 rounded">
              {[5, 10, 20].map(n => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setTopN(n)}
                  className={`flex-1 py-1 text-sm rounded ${topN === n ? 'bg-white shadow text-blue-600 font-medium' : 'text-gray-600'}`}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
          
          <button 
            type="submit"
            disabled={loading || !customerId.trim()}
            className="w-full md:w-auto px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Searching...' : 'Get Recommendations'}
          </button>
        </form>
      </div>

      {loading && <LoadingSkeleton />}
      
      {error && <ErrorState message={error} onRetry={() => runSearch(customerId, topN)} />}
      
      {!loading && !error && !data && (
        <EmptyState message="Enter a Customer ID above to generate personalized product recommendations." />
      )}

      {data && data.profile && (
        <div className="space-y-6">
          <div className="bg-blue-50 p-4 rounded border border-blue-100 flex justify-between items-center flex-wrap gap-4">
            <div>
              <div className="text-sm text-blue-600 mb-1">Customer Profile</div>
              <div className="font-bold text-lg text-blue-900">{data.profile.customer_id}</div>
            </div>
            <div className="flex gap-4">
              <div className="text-center">
                <div className="text-xs text-blue-500">Total Orders</div>
                <div className="font-semibold text-blue-800">{formatNumber(data.profile.total_orders || 0)}</div>
              </div>
              {data.profile.segment && (
                <div className="text-center">
                  <div className="text-xs text-blue-500 mb-1">Segment</div>
                  <Badge className="bg-blue-200 text-blue-800">
                    {typeof data.profile.segment === 'object' ? data.profile.segment.segment_label : data.profile.segment}
                  </Badge>
                </div>
              )}
            </div>
          </div>
          
          <h3 className="text-xl font-bold mt-8 mb-4 border-b pb-2">Top {topN} Suggested Products</h3>
          
          {data.recommendations.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
              {data.recommendations.map((rec, idx) => (
                <div key={idx} className="bg-white p-4 rounded shadow hover:shadow-md transition-shadow border border-gray-100 relative overflow-hidden">
                  <div className="absolute top-0 right-0 bg-blue-600 text-white w-8 h-8 flex items-center justify-center font-bold text-sm rounded-bl-lg">
                    {idx + 1}
                  </div>
                  <div className="text-xs text-gray-500 mb-1 truncate pr-8" title={rec.product_id}>{rec.product_id}</div>
                  <div className="mb-3 mt-2">
                    <Badge>{rec.category || 'Product'}</Badge>
                  </div>
                  <div className="mb-2">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-gray-600">Match Score</span>
                      <span className="font-medium">{((rec.score ?? 0) * 100).toFixed(0)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-1.5">
                      <div className="bg-green-500 h-1.5 rounded-full" style={{ width: `${Math.min((rec.score ?? 0) * 100, 100)}%` }}></div>
                    </div>
                  </div>
                  <div className="text-xs text-gray-500 mt-3 pt-3 border-t border-gray-50">
                    {rec.reason || 'Recommended based on similar customers'}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState message="No recommendations found for this customer yet. Run scripts/build_recommendations.py to generate personalized recommendations." />
          )}
        </div>
      )}
    </div>
  );
};

export default Recommendations;
