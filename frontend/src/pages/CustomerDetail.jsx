import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { ArrowLeft } from 'lucide-react';
import { customersAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { useChartTheme } from '../themes/ThemeContext.jsx';
import { formatCurrency, formatNumber } from '../utils/formatters.js';
import { 
  PageHeader, ChartCard, LoadingSkeleton, ErrorState, Badge, DataTable, ProductImage 
} from '../components';
import { formatCategoryLabel } from '../utils/productImages.js';

const CustomerDetail = () => {
  const chartTheme = useChartTheme();
  const { customerId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState({
    profile: null,
    rfm: null,
    segment: null,
    prediction: null,
    recommendations: null
  });
  
  const { execute, loading, error } = useApi(async () => {
    const [profile, recommendations] = await Promise.all([
      customersAPI.getProfile(customerId).catch(() => null),
      customersAPI.getRecommendations(customerId, { top_n: 8 }).catch(() => null)
    ]);

    const profileRaw = profile?.data || profile;
    if (!profileRaw || !profileRaw.customer) {
      setData({ profile: null, rfm: null, segment: null, prediction: null, recommendations: [], categoryPreferences: [] });
      return;
    }

    const customerData = profileRaw.customer;
    const featuresData = profileRaw.features;
    const segmentRaw = profileRaw.segment;
    const predictionRaw = profileRaw.prediction;
    const recsRaw = recommendations?.data || recommendations;

    const repeatProb = predictionRaw?.probability ?? predictionRaw?.will_return_probability ?? null;
    const predFlag = predictionRaw?.prediction ?? predictionRaw?.will_return_prediction;

    setData({
      profile: {
        customer_id: customerData.customer_id,
        customer_city: customerData.customer_city,
        customer_state: customerData.customer_state,
        total_orders: featuresData?.total_orders || 0,
        total_spending: featuresData?.total_spending ?? featuresData?.monetary ?? 0,
        last_purchase_date: featuresData?.last_purchase_date,
      },
      rfm: featuresData ? {
        r_score: featuresData.rfm_r_score ?? featuresData.r_score,
        f_score: featuresData.rfm_f_score ?? featuresData.f_score,
        m_score: featuresData.rfm_m_score ?? featuresData.m_score,
        segment_label: featuresData.rfm_segment ?? featuresData.segment_label,
      } : null,
      segment: segmentRaw ? {
        label: segmentRaw.segment_label ?? segmentRaw.label,
      } : null,
      prediction: predictionRaw && repeatProb !== null ? {
        repeat_probability: Number(repeatProb),
        churn_probability: Math.max(0, Math.min(1, 1 - Number(repeatProb))),
        predicted_class: predFlag === 1 ? 'Repeat Buyer' : 'One-Time / At Risk',
      } : null,
      recommendations: recsRaw?.items || (Array.isArray(recsRaw) ? recsRaw : []),
      categoryPreferences: Array.isArray(profileRaw.category_preferences) ? profileRaw.category_preferences : [],
    });
  }, null, false);

  useEffect(() => {
    if (customerId) execute();
  }, [customerId]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading) return <LoadingSkeleton />;
  if (error || !data.profile) return <ErrorState message="Customer not found or failed to load data." onRetry={execute} />;

  const { profile, rfm, segment, prediction, recommendations, categoryPreferences = [] } = data;

  return (
    <div className="space-y-6">
      <button 
        onClick={() => navigate('/customers')}
        className="flex items-center text-blue-600 hover:text-blue-800 transition-colors text-sm font-medium"
      >
        <ArrowLeft className="w-4 h-4 mr-1" />
        Back to Customers
      </button>

      <div className="bg-white p-6 rounded shadow-sm border border-gray-100 flex justify-between items-center flex-wrap gap-4">
        <div>
          <h2 className="text-xl font-bold text-gray-900 truncate max-w-md">{profile.customer_id}</h2>
          <p className="text-gray-500 text-sm mt-1">{profile.customer_city}, {profile.customer_state}</p>
        </div>
        {segment && (
          <Badge className="text-lg px-3 py-1">{segment.label}</Badge>
        )}
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded shadow-sm border border-gray-100 text-center">
          <div className="text-sm text-gray-500 mb-1">Total Orders</div>
          <div className="text-2xl font-bold">{formatNumber(profile.total_orders || 0)}</div>
        </div>
        <div className="bg-white p-4 rounded shadow-sm border border-gray-100 text-center">
          <div className="text-sm text-gray-500 mb-1">Total Spending</div>
          <div className="text-2xl font-bold">{formatCurrency(profile.total_spending || 0)}</div>
        </div>
        <div className="bg-white p-4 rounded shadow-sm border border-gray-100 text-center">
          <div className="text-sm text-gray-500 mb-1">AOV</div>
          <div className="text-2xl font-bold">{formatCurrency((profile.total_spending || 0) / (profile.total_orders || 1))}</div>
        </div>
        <div className="bg-white p-4 rounded shadow-sm border border-gray-100 text-center">
          <div className="text-sm text-gray-500 mb-1">Last Purchase</div>
          <div className="text-2xl font-bold">{profile.last_purchase_date || '-'}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* RFM Card */}
        {rfm ? (
          <div className="bg-white p-6 rounded shadow-sm border border-gray-100">
            <h3 className="text-lg font-semibold mb-4">RFM Profile</h3>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Recency (R)</span>
                  <span className="font-bold">{rfm.r_score} / 5</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${(rfm.r_score / 5) * 100}%` }}></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Frequency (F)</span>
                  <span className="font-bold">{rfm.f_score} / 5</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-green-500 h-2 rounded-full" style={{ width: `${(rfm.f_score / 5) * 100}%` }}></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Monetary (M)</span>
                  <span className="font-bold">{rfm.m_score} / 5</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div className="bg-purple-500 h-2 rounded-full" style={{ width: `${(rfm.m_score / 5) * 100}%` }}></div>
                </div>
              </div>
              <div className="mt-4 pt-4 border-t border-gray-100 text-sm">
                <span className="text-gray-500">RFM Segment:</span> <span className="font-semibold">{rfm.segment_label || 'Unknown'}</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="bg-white p-6 rounded shadow-sm border border-gray-100 flex items-center justify-center text-gray-500">
            RFM Data Not Available
          </div>
        )}

        {/* Prediction Card */}
        {prediction ? (
          <div className="bg-white p-6 rounded shadow-sm border border-gray-100">
            <h3 className="text-lg font-semibold mb-4">Churn Prediction</h3>
            <div className="flex flex-col items-center justify-center h-32 space-y-4">
              <div className="text-4xl font-bold" style={{ color: prediction.churn_probability > 0.5 ? '#ef4444' : '#10b981' }}>
                {(prediction.churn_probability * 100).toFixed(1)}%
              </div>
              <div className="text-sm text-gray-500">Probability of Churn</div>
              <div className="w-full max-w-xs bg-gray-200 rounded-full h-3 mt-2">
                <div 
                  className={`h-3 rounded-full ${prediction.churn_probability > 0.5 ? 'bg-red-500' : 'bg-green-500'}`} 
                  style={{ width: `${prediction.churn_probability * 100}%` }}
                ></div>
              </div>
            </div>
            <div className="mt-4 pt-4 border-t border-gray-100 text-sm text-center">
              <span className="text-gray-500">Predicted Class:</span> <span className="font-semibold">{prediction.predicted_class}</span>
            </div>
          </div>
        ) : (
          <div className="bg-white p-6 rounded shadow-sm border border-gray-100 flex items-center justify-center text-gray-500">
            Prediction Data Not Available
          </div>
        )}
      </div>

      {recommendations && recommendations.length > 0 && (
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h3 className="text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>Product Recommendations</h3>
            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>Category images are representative illustrations</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {recommendations.map((rec, i) => (
              <div
                key={rec.product_id || i}
                onClick={() => rec.product_id && navigate(`/products/${rec.product_id}`)}
                className="theme-card-3d group p-3 flex flex-col gap-2.5 cursor-pointer"
              >
                <ProductImage
                  category={rec.category_raw || rec.category}
                  className="w-full aspect-[16/10]"
                  showLabel
                />
                <div className="px-1">
                  <div className="text-xs font-mono truncate mb-1" style={{ color: 'var(--text-muted)' }} title={rec.product_id}>{rec.product_id}</div>
                  <div className="font-semibold text-sm mb-2" style={{ color: 'var(--text-primary)' }}>{formatCategoryLabel(rec.category)}</div>
                  <div className="w-full rounded-full h-1.5 mb-2" style={{ background: 'var(--skeleton-base)' }}>
                    <div
                      className="h-1.5 rounded-full"
                      style={{
                        width: `${Math.min((rec.score ?? 0) * 100, 100)}%`,
                        background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))',
                      }}
                    />
                  </div>
                  <div className="text-xs line-clamp-2" style={{ color: 'var(--text-muted)' }}>
                    {rec.reason || 'Recommended based on past purchases'}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {categoryPreferences.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <ChartCard title="Category Preferences">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={categoryPreferences} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={100} label>
                  {categoryPreferences.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={chartTheme.colors[index % chartTheme.colors.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={chartTheme.tooltipStyle} formatter={(val) => formatCurrency(val)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}

    </div>
  );
};

export default CustomerDetail;
