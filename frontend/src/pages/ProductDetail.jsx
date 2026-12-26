import React, { useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { productsAPI } from '../services/api';
import useApi from '../hooks/useApi';
import { formatCurrency, formatNumber } from '../utils/formatters';

const ProductDetail = () => {
  const { productId } = useParams();
  const navigate = useNavigate();
  const { data: rawProduct, loading, error, execute } = useApi(productsAPI.getById, null, false);

  useEffect(() => {
    if (productId) {
      execute(productId);
    }
  }, [productId]);

  // Backend returns { product: {...}, popularity: {...}, category_english }
  // Merge into a flat structure for display
  const product = rawProduct ? {
    ...(rawProduct.product || rawProduct),
    stats: rawProduct.popularity ? {
      total_orders: rawProduct.popularity.total_orders ?? rawProduct.popularity.total_purchases ?? 0,
      revenue: rawProduct.popularity.total_revenue ?? 0,
      avg_price: rawProduct.popularity.average_price ?? (
        (rawProduct.popularity.total_purchases ?? 0) > 0
          ? (rawProduct.popularity.total_revenue ?? 0) / rawProduct.popularity.total_purchases
          : 0
      ),
      avg_review: rawProduct.popularity.average_review_score ?? null,
      rank: rawProduct.popularity.popularity_rank ?? null,
    } : null,
    category_english: rawProduct.category_english,
  } : null;

  if (loading) {
    return <div className="container mx-auto px-4 py-8 text-center text-gray-600">Loading product details...</div>;
  }

  if (error || !product) {
    return (
      <div className="container mx-auto px-4 py-8">
        <button onClick={() => navigate(-1)} className="mb-4 text-blue-600 hover:underline">&larr; Back</button>
        <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-lg">
          Error: Product not found or failed to load.
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <button onClick={() => navigate(-1)} className="mb-4 text-blue-600 hover:underline">&larr; Back</button>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold text-gray-800 mb-4">Product Info</h2>
          <div className="space-y-3">
            <div>
              <span className="font-semibold text-gray-600">ID:</span>
              <span className="ml-2 text-gray-800 break-all">{product.product_id}</span>
            </div>
            <div>
              <span className="font-semibold text-gray-600">Category:</span>
              <span className="ml-2 text-gray-800">{product.product_category_name || 'N/A'}</span>
            </div>
            <div>
              <span className="font-semibold text-gray-600">Weight:</span>
              <span className="ml-2 text-gray-800">{formatNumber(product.product_weight_g)} g</span>
            </div>
            <div>
              <span className="font-semibold text-gray-600">Dimensions (LxWxH):</span>
              <span className="ml-2 text-gray-800">
                {product.product_length_cm || '-'} x {product.product_width_cm || '-'} x {product.product_height_cm || '-'} cm
              </span>
            </div>
            <div>
              <span className="font-semibold text-gray-600">Photos Qty:</span>
              <span className="ml-2 text-gray-800">{product.product_photos_qty || 0}</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold text-gray-800 mb-4">Popularity Stats</h2>
          {product.stats ? (
            <div className="space-y-3">
              <div>
                <span className="font-semibold text-gray-600">Total Orders:</span>
                <span className="ml-2 text-gray-800">{formatNumber(product.stats.total_orders)}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-600">Total Revenue:</span>
                <span className="ml-2 text-gray-800">{formatCurrency(product.stats.revenue)}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-600">Average Price:</span>
                <span className="ml-2 text-gray-800">{formatCurrency(product.stats.avg_price)}</span>
              </div>
              <div>
                <span className="font-semibold text-gray-600">Average Review:</span>
                <span className="ml-2 text-yellow-500 font-medium">{product.stats.avg_review?.toFixed(1) || 'N/A'} ★</span>
              </div>
              {product.stats.rank && (
                <div>
                  <span className="font-semibold text-gray-600">Category Rank:</span>
                  <span className="ml-2 text-gray-800">#{product.stats.rank}</span>
                </div>
              )}
            </div>
          ) : (
            <div className="text-gray-500 italic">Stats not available for this product.</div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ProductDetail;
