import React from 'react';
import { systemAPI, agentAPI } from '../services/api';
import useApi from '../hooks/useApi';

const Settings = () => {
  const { data: health, loading } = useApi(systemAPI.check);
  const { data: agentStatus, loading: agentLoading } = useApi(agentAPI.getStatus);

  const StatusBadge = ({ status }) => {
    const isOk = status === 'ok' || status === 'healthy' || status === 'connected' || status === true;
    return (
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${isOk ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
        {isOk ? 'Operational' : 'Issue'}
      </span>
    );
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-800">Settings</h1>
        <p className="text-gray-600">System configuration and status</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* System Status */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-lg font-bold text-gray-800 mb-4 border-b pb-2">System Status</h2>
          
          {loading ? (
            <div className="text-gray-500">Checking system health...</div>
          ) : (
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="font-medium text-gray-700">API Server</span>
                <StatusBadge status={health?.status} />
              </div>
              <div className="flex justify-between items-center">
                <span className="font-medium text-gray-700">Database Connection</span>
                <StatusBadge status={health?.database} />
              </div>
              
              <div className="pt-4 mt-2 border-t">
                <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">ML Models</h3>
                <div className="space-y-3 pl-2">
                  <div className="flex justify-between items-center">
                    <span className="text-gray-700">Segmentation Model</span>
                    <StatusBadge status={health?.ml_models?.segmentation} />
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-700">Prediction Model</span>
                    <StatusBadge status={health?.ml_models?.prediction} />
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-gray-700">Recommendation Engine</span>
                    <StatusBadge status={health?.ml_models?.recommendation} />
                  </div>
                </div>
              </div>

              <div className="pt-4 mt-2 border-t">
                <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">AI Agent</h3>
                {agentLoading ? (
                  <div className="text-sm text-gray-500 pl-2">Checking AI agent status...</div>
                ) : agentStatus ? (
                  <div className="space-y-2 pl-2 text-sm">
                    <div className="flex justify-between items-center">
                      <span className="text-gray-700">Chat Assistant ({agentStatus.mode})</span>
                      <StatusBadge status={agentStatus.available} />
                    </div>
                    <div className="flex justify-between items-center text-xs text-gray-500">
                      <span>Model</span>
                      <span>{agentStatus.model}</span>
                    </div>
                    {agentStatus.blocked_component && (
                      <div className="text-xs text-amber-800 bg-amber-50 border border-amber-100 rounded p-2">
                        Windows policy blocked <span className="font-mono">{agentStatus.blocked_component}</span>.
                        {agentStatus.mode === 'gemini_rest' ? ' Using official Gemini HTTPS REST API.' : ''}
                      </div>
                    )}
                    {!agentStatus.available && agentStatus.reason && (
                      <div className="text-xs text-red-700 bg-red-50 border border-red-100 rounded p-2">
                        {agentStatus.reason}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-sm text-gray-500 pl-2">Unable to fetch AI agent status.</div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* About */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h2 className="text-lg font-bold text-gray-800 mb-4 border-b pb-2">About Platform</h2>
          <div className="space-y-3 text-sm text-gray-700">
            <div className="flex justify-between">
              <span className="font-semibold text-gray-600">Platform Version:</span>
              <span>1.0.0</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold text-gray-600">Dataset:</span>
              <span>Olist Brazilian E-Commerce</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold text-gray-600">Frontend Stack:</span>
              <span>React, Tailwind CSS, Recharts</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold text-gray-600">Backend Stack:</span>
              <span>FastAPI, SQLite, Scikit-learn</span>
            </div>
          </div>
        </div>

        {/* Data Pipeline */}
        <div className="bg-white p-6 rounded-lg shadow md:col-span-2">
          <h2 className="text-lg font-bold text-gray-800 mb-4 border-b pb-2">Data Pipeline</h2>
          <p className="text-sm text-gray-600 mb-4">
            If the system is missing data or models are offline, run the following pipeline scripts from the project root directory to initialize the system:
          </p>
          
          <div className="bg-gray-800 rounded-lg p-4 font-mono text-sm text-green-400 overflow-x-auto">
            <div className="mb-2 text-gray-400"># 1. Download and extract the Kaggle dataset</div>
            <div>python -m scripts.download_dataset</div>
            <br/>
            <div className="mb-2 text-gray-400"># 2. Load CSV data into SQLite database</div>
            <div>python -m scripts.load_data</div>
            <br/>
            <div className="mb-2 text-gray-400"># 3. Clean and preprocess data for ML</div>
            <div>python -m scripts.preprocess</div>
            <br/>
            <div className="mb-2 text-gray-400"># 4. Train ML Models</div>
            <div>python -m scripts.train_segmentation</div>
            <div>python -m scripts.train_prediction</div>
            <div>python -m scripts.build_recommendations</div>
            <div>python -m scripts.run_nlp</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;
