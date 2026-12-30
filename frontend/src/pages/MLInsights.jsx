import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { mlAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { useChartTheme } from '../themes/ThemeContext.jsx';
import { formatPercent } from '../utils/formatters.js';
import { 
  PageHeader, ChartCard, LoadingSkeleton, ErrorState, EmptyState 
} from '../components';

const MLInsights = () => {
  const chartTheme = useChartTheme();
  const [models, setModels] = useState(null);
  
  const { execute, loading, error } = useApi(async () => {
    const response = await mlAPI.getModelPerformance();
    const raw = response.data || response;
    
    // Backend returns { status, models: [{ model_name, metrics, parameters, ... }] }
    const modelsArr = raw.models || [];
    
    const segEntry = modelsArr.find(m => m.model_name?.includes('segmentation') || m.model_type === 'segmentation');
    const predEntry = modelsArr.find(m => m.model_name?.includes('prediction') || m.model_type === 'prediction');
    
    const parseJson = (str) => {
      if (!str) return {};
      if (typeof str === 'object') return str;
      try { return JSON.parse(str); } catch { return {}; }
    };
    
    const result = {};
    if (segEntry) {
      const metrics = parseJson(segEntry.metrics);
      const params = parseJson(segEntry.parameters);
      result.segmentation = {
        name: params.model_type || 'K-Means Clustering',
        k_value: metrics.best_k ?? params.n_clusters ?? null,
        silhouette_score: metrics.silhouette_score ?? null,
        parameters: params,
      };
    }
    if (predEntry) {
      const metrics = parseJson(predEntry.metrics);
      const params = parseJson(predEntry.parameters);
      result.prediction = {
        name: params.model_type || 'Random Forest Classifier',
        accuracy: metrics.accuracy,
        precision: metrics.precision,
        recall: metrics.recall,
        f1_score: metrics.f1_score,
        roc_auc: metrics.roc_auc,
        confusion_matrix: Array.isArray(metrics.confusion_matrix) ? metrics.confusion_matrix : null,
        feature_importance: Array.isArray(metrics.feature_importance) ? metrics.feature_importance : null,
      };
    }
    
    setModels(result);
  }, null, false);

  useEffect(() => {
    execute().catch(() => {});
  }, [execute]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorState message={typeof error === 'string' ? error : error?.message} onRetry={execute} />;
  if (!models || (!models.segmentation && !models.prediction)) {
    return (
      <div className="space-y-6">
        <PageHeader title="ML Insights" subtitle="Model Performance & Predictions" />
        <EmptyState message="No trained model metadata found in the database yet. Run scripts/train_segmentation.py and scripts/train_prediction.py to populate model_metadata." />
      </div>
    );
  }

  const { segmentation, prediction } = models;
  const toPercent = (val) => (val == null ? 'N/A' : formatPercent(val <= 1 ? val * 100 : val));

  const confusionMatrix = prediction?.confusion_matrix;
  const featureImportance = prediction?.feature_importance;

  return (
    <div className="space-y-6">
      <PageHeader title="ML Insights" subtitle="Model Performance & Predictions" />
      
      {segmentation && (
        <div className="bg-white rounded shadow-sm border border-gray-100 p-6">
          <h2 className="text-xl font-bold mb-4 border-b pb-2 text-gray-800">Segmentation Model</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-blue-50 p-4 rounded border border-blue-100">
              <div className="text-sm text-blue-600 mb-1 font-semibold">Model Type</div>
              <div className="text-lg">{segmentation.name || 'K-Means Clustering'}</div>
            </div>
            <div className="bg-blue-50 p-4 rounded border border-blue-100">
              <div className="text-sm text-blue-600 mb-1 font-semibold">K Value (Clusters)</div>
              <div className="text-lg font-bold">{segmentation.k_value ?? 'N/A'}</div>
            </div>
            <div className="bg-blue-50 p-4 rounded border border-blue-100">
              <div className="text-sm text-blue-600 mb-1 font-semibold">Silhouette Score</div>
              <div className="text-lg font-bold">
                {segmentation.silhouette_score != null ? Number(segmentation.silhouette_score).toFixed(3) : 'N/A'}
              </div>
            </div>
          </div>
          <div className="mt-4 text-sm text-gray-500">
            <strong>Parameters:</strong> {JSON.stringify(segmentation.parameters || {})}
          </div>
        </div>
      )}

      {prediction && (
        <div className="bg-white rounded shadow-sm border border-gray-100 p-6">
          <h2 className="text-xl font-bold mb-4 border-b pb-2 text-gray-800">Prediction Model (Churn)</h2>
          <div className="mb-4">
            <span className="font-semibold text-gray-700">Algorithm: </span>
            <span className="text-gray-600">{prediction.name || 'Random Forest Classifier'}</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
            <div className="bg-green-50 p-3 rounded text-center border border-green-100">
              <div className="text-xs text-green-700 mb-1 font-bold">Accuracy</div>
              <div className="text-xl">{toPercent(prediction.accuracy)}</div>
            </div>
            <div className="bg-green-50 p-3 rounded text-center border border-green-100">
              <div className="text-xs text-green-700 mb-1 font-bold">Precision</div>
              <div className="text-xl">{toPercent(prediction.precision)}</div>
            </div>
            <div className="bg-green-50 p-3 rounded text-center border border-green-100">
              <div className="text-xs text-green-700 mb-1 font-bold">Recall</div>
              <div className="text-xl">{toPercent(prediction.recall)}</div>
            </div>
            <div className="bg-green-50 p-3 rounded text-center border border-green-100">
              <div className="text-xs text-green-700 mb-1 font-bold">F1-Score</div>
              <div className="text-xl">{toPercent(prediction.f1_score)}</div>
            </div>
            <div className="bg-green-50 p-3 rounded text-center border border-green-100">
              <div className="text-xs text-green-700 mb-1 font-bold">ROC-AUC</div>
              <div className="text-xl">{toPercent(prediction.roc_auc)}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <div>
              <h3 className="text-lg font-semibold mb-4 text-center">Confusion Matrix</h3>
              {confusionMatrix ? (
                <div className="grid grid-cols-2 gap-2 max-w-xs mx-auto">
                  <div className="bg-blue-100 p-6 flex flex-col items-center justify-center rounded border border-blue-200">
                    <span className="text-sm text-blue-800">True Negative</span>
                    <span className="text-2xl font-bold text-blue-900">{confusionMatrix[0][0]}</span>
                  </div>
                  <div className="bg-red-100 p-6 flex flex-col items-center justify-center rounded border border-red-200">
                    <span className="text-sm text-red-800">False Positive</span>
                    <span className="text-2xl font-bold text-red-900">{confusionMatrix[0][1]}</span>
                  </div>
                  <div className="bg-red-100 p-6 flex flex-col items-center justify-center rounded border border-red-200">
                    <span className="text-sm text-red-800">False Negative</span>
                    <span className="text-2xl font-bold text-red-900">{confusionMatrix[1][0]}</span>
                  </div>
                  <div className="bg-blue-100 p-6 flex flex-col items-center justify-center rounded border border-blue-200">
                    <span className="text-sm text-blue-800">True Positive</span>
                    <span className="text-2xl font-bold text-blue-900">{confusionMatrix[1][1]}</span>
                  </div>
                </div>
              ) : (
                <EmptyState message="Confusion matrix not recorded for this model run." />
              )}
            </div>

            <ChartCard title="Feature Importance">
              {featureImportance && featureImportance.length > 0 ? (
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={featureImportance} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={chartTheme.grid} />
                    <XAxis type="number" domain={[0, 'dataMax']} tick={{ fill: chartTheme.axis }} />
                    <YAxis dataKey="name" type="category" width={140} tick={{ fontSize: 12, fill: chartTheme.axis }} />
                    <Tooltip contentStyle={chartTheme.tooltipStyle} />
                    <Bar dataKey="value" fill={chartTheme.colors[0]} radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState message="Feature importance not recorded for this model run." />
              )}
            </ChartCard>
          </div>
        </div>
      )}
    </div>
  );
};

export default MLInsights;
