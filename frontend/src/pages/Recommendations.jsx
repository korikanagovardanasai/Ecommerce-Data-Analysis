import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Info } from 'lucide-react';
import { customersAPI } from '../services/api.js';
import { 
  PageHeader, LoadingSkeleton, ErrorState, EmptyState, Badge, ProductImage 
} from '../components';
import { formatNumber } from '../utils/formatters.js';
import { formatCategoryLabel } from '../utils/productImages.js';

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
          
          <div className="flex flex-wrap items-center justify-between gap-2 mt-8 mb-4 pb-2" style={{ borderBottom: '1px solid var(--border-color)' }}>
            <h3 className="text-xl font-bold" style={{ color: 'var(--text-primary)' }}>Top {topN} Suggested Products</h3>
            <span className="text-xs flex items-center gap-1" style={{ color: 'var(--text-muted)' }}>
              <Info className="w-3.5 h-3.5 shrink-0" />
              Representative category illustrations (not verified SKU photos)
            </span>
          </div>
          
          {data.recommendations.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
              {data.recommendations.map((rec, idx) => (
                <Link
                  key={rec.product_id || idx}
                  to={rec.product_id ? `/products/${rec.product_id}` : '#'}
                  className="theme-card-3d group p-3 relative overflow-hidden flex flex-col gap-2.5"
                >
                  <div
                    className="absolute top-3 right-3 z-10 w-7 h-7 flex items-center justify-center font-bold text-xs rounded-full shadow-md"
                    style={{
                      background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
                      color: 'var(--text-on-accent)',
                    }}
                  >
                    #{idx + 1}
                  </div>
                  <ProductImage
                    category={rec.category_raw || rec.category}
                    className="w-full aspect-[16/11]"
                    showLabel
                  />
                  <div className="px-1 flex-1 flex flex-col justify-between gap-2">
                    <div>
                      <div className="text-[11px] font-mono mb-1.5 truncate" style={{ color: 'var(--text-muted)' }} title={rec.product_id}>
                        {rec.product_id}
                      </div>
                      <Badge variant="primary">{formatCategoryLabel(rec.category)}</Badge>
                    </div>
                    <div>
                      <div className="flex justify-between text-xs mb-1">
                        <span style={{ color: 'var(--text-muted)' }}>Match Score</span>
                        <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>{((rec.score ?? 0) * 100).toFixed(0)}%</span>
                      </div>
                      <div className="w-full rounded-full h-1.5" style={{ background: 'var(--skeleton-base)' }}>
                        <div
                          className="h-1.5 rounded-full"
                          style={{
                            width: `${Math.min((rec.score ?? 0) * 100, 100)}%`,
                            background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))',
                          }}
                        />
                      </div>
                      <div className="text-xs mt-2 pt-2 line-clamp-2" style={{ color: 'var(--text-muted)', borderTop: '1px solid var(--border-color)' }}>
                        {rec.reason || 'Recommended based on similar customers'}
                      </div>
                    </div>
                  </div>
                </Link>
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
