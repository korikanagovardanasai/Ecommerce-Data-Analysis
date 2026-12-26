import { Suspense, lazy } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import MainLayout from './layouts/MainLayout'
import { ChatAgent, LoadingSkeleton } from './components'

const Dashboard = lazy(() => import('./pages/Dashboard'))
const CustomerIntelligence = lazy(() => import('./pages/CustomerIntelligence'))
const CustomerDetail = lazy(() => import('./pages/CustomerDetail'))
const Segmentation = lazy(() => import('./pages/Segmentation'))
const MLInsights = lazy(() => import('./pages/MLInsights'))
const Recommendations = lazy(() => import('./pages/Recommendations'))
const Products = lazy(() => import('./pages/Products'))
const ProductDetail = lazy(() => import('./pages/ProductDetail'))
const ProductAnalytics = lazy(() => import('./pages/ProductAnalytics'))
const Orders = lazy(() => import('./pages/Orders'))
const Reviews = lazy(() => import('./pages/Reviews'))
const DeliveryAnalytics = lazy(() => import('./pages/DeliveryAnalytics'))
const AIInsights = lazy(() => import('./pages/AIInsights'))
const Settings = lazy(() => import('./pages/Settings'))

export default function App() {
  return (
    <>
      <Toaster position="top-right" />
      <ChatAgent />
      <Suspense fallback={<div className="p-6"><LoadingSkeleton /></div>}>
        <Routes>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/customers" element={<CustomerIntelligence />} />
            <Route path="/customers/:customerId" element={<CustomerDetail />} />
            <Route path="/segmentation" element={<Segmentation />} />
            <Route path="/ml-insights" element={<MLInsights />} />
            <Route path="/recommendations" element={<Recommendations />} />
            <Route path="/products" element={<Products />} />
            <Route path="/products/:productId" element={<ProductDetail />} />
            <Route path="/product-analytics" element={<ProductAnalytics />} />
            <Route path="/orders" element={<Orders />} />
            <Route path="/reviews" element={<Reviews />} />
            <Route path="/delivery" element={<DeliveryAnalytics />} />
            <Route path="/ai-insights" element={<AIInsights />} />
            <Route path="/settings" element={<Settings />} />
          </Route>
        </Routes>
      </Suspense>
    </>
  )
}
