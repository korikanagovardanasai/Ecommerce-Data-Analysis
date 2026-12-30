import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { customersAPI } from '../services/api.js';
import { useApi } from '../hooks/useApi.js';
import { 
  PageHeader, SearchBar, DataTable, Badge, LoadingSkeleton, ErrorState, ProductImage 
} from '../components';
import { formatCategoryLabel } from '../utils/productImages.js';

const BRAZIL_STATES = [
  'AC','AL','AM','AP','BA','CE','DF','ES','GO','MA','MG','MS','MT',
  'PA','PB','PE','PI','PR','RJ','RN','RO','RR','RS','SC','SE','SP','TO'
];

const CustomerIntelligence = () => {
  const navigate = useNavigate();
  const [params, setParams] = useState({ page: 1, page_size: 10, search: '', state: '' });
  const [data, setData] = useState({ customers: [], total: 0 });
  
  const { execute, loading, error } = useApi(async (queryParams) => {
    const response = await customersAPI.getAll(queryParams);
    setData({
      customers: response.data?.items || response.items || [],
      total: response.data?.total || response.total || 0
    });
  }, null, false);

  useEffect(() => {
    execute(params).catch(() => {});
  }, [params.page, params.page_size, params.search, params.state, execute]);

  const handleSearch = useCallback((searchTerm) => {
    setParams((prev) => (prev.search === searchTerm ? prev : { ...prev, search: searchTerm, page: 1 }));
  }, []);
  const handleFilter = useCallback((e) => {
    const state = e.target.value;
    setParams((prev) => ({ ...prev, state, page: 1 }));
  }, []);
  const handleRowClick = useCallback((row) => navigate(`/customers/${row.customer_id}`), [navigate]);

  const columns = useMemo(() => [
    {
      key: 'customer_id',
      label: 'Customer ID',
      render: (val) => (
        <span className="text-blue-600 hover:underline cursor-pointer truncate max-w-xs block font-mono text-xs">
          {val}
        </span>
      )
    },
    {
      key: 'preferred_category',
      label: 'Preferred Category',
      render: (val) => (
        <div className="flex items-center gap-2.5">
          <ProductImage
            category={val}
            className="w-11 h-8 shrink-0"
            rounded="rounded-md"
          />
          <span className="text-xs truncate max-w-[140px]" style={{ color: 'var(--text-secondary)' }}>
            {val ? formatCategoryLabel(val) : 'General'}
          </span>
        </div>
      )
    },
    { key: 'customer_city', label: 'City' },
    { key: 'customer_state', label: 'State' },
    { key: 'total_orders', label: 'Total Orders', render: (val) => val ?? '-' },
    { key: 'segment', label: 'Segment', render: (val) => val ? <Badge variant="primary">{val}</Badge> : '-' }
  ], []);

  if (error && !data.customers.length) return <ErrorState message={typeof error === 'string' ? error : error?.message} onRetry={() => execute(params)} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Customer Intelligence" />
      
      <div className="flex flex-col md:flex-row justify-between items-center gap-4 bg-white p-4 rounded shadow-sm border border-gray-100">
        <div className="w-full md:w-1/3">
          <SearchBar onSearch={handleSearch} placeholder="Search customers by ID or city..." />
        </div>
        <div className="w-full md:w-1/4">
          <select 
            className="w-full p-2 border border-gray-300 rounded focus:ring-blue-500 focus:border-blue-500"
            value={params.state}
            onChange={handleFilter}
          >
            <option value="">All States</option>
            {BRAZIL_STATES.map((st) => (
              <option key={st} value={st}>{st}</option>
            ))}
          </select>
        </div>
      </div>

      {loading && data.customers.length === 0 ? (
        <LoadingSkeleton />
      ) : (
        <div className="bg-white rounded shadow-sm border border-gray-100 overflow-hidden">
          <DataTable 
            columns={columns} 
            data={data.customers} 
            loading={loading}
            onRowClick={handleRowClick}
          />
          <div className="p-4 border-t border-gray-100 flex justify-between items-center text-sm text-gray-600">
            <div>
              Showing {(params.page - 1) * params.page_size + 1} to {Math.min(params.page * params.page_size, data.total)} of {data.total}
            </div>
            <div className="flex gap-2">
              <button 
                disabled={params.page === 1}
                onClick={() => setParams({ ...params, page: params.page - 1 })}
                className="px-3 py-1 border rounded disabled:opacity-50"
              >
                Previous
              </button>
              <button 
                disabled={params.page * params.page_size >= data.total}
                onClick={() => setParams({ ...params, page: params.page + 1 })}
                className="px-3 py-1 border rounded disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default CustomerIntelligence;
