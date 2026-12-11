import {
  Routes,
  Route,
  Navigate,
} from 'react-router-dom';

import LoginPage from '../features/auth/LoginPage';
import DashboardPage from '../features/dashboard/DashboardPage';
import SettingsPage from '../features/settings/SettingsPage';
import OrdersPage from '../features/orders/OrdersPage';
import MenuPage from '../features/menu/MenuPage';
import InventoryPage from '../features/inventory/InventoryPage';

import DashboardLayout from '../layouts/DashboardLayout';

import ProtectedRoute from './ProtectedRoute';
import { getDashboardRoute } from './roleRoutes';
import { useAuth } from '../hooks/useAuth';

function ComingSoon({ title }: { title: string }) {
  return (
    <section>
      <h1 className="text-2xl font-bold text-gray-900">
        {title}
      </h1>

      <div className="mt-6 rounded-2xl border border-gray-200
                      bg-white p-12 text-center">
        <h2 className="font-semibold text-gray-700">
          Halaman sedang dikembangkan
        </h2>
        <p className="mt-2 text-sm text-gray-500">
          Fitur ini akan tersedia pada tahap berikutnya.
        </p>
      </div>
    </section>
  );
}

export default function AppRoutes() {
  const { user } = useAuth();

  const homeRoute = user
    ? getDashboardRoute(user.role)
    : '/login';

  return (
    <Routes>
      <Route
        path="/"
        element={<Navigate to={homeRoute} replace />}
      />

      <Route
        path="/login"
        element={
          user
            ? <Navigate to={homeRoute} replace />
            : <LoginPage />
        }
      />

      {/* Owner */}
      <Route element={<ProtectedRoute allowedRoles={['owner']} />}>
        <Route path="/owner" element={<DashboardLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />

          <Route path="dashboard" element={<DashboardPage />} />

          <Route
            path="orders"
            element={<OrdersPage />}
          />

          <Route path="menu" element={<MenuPage />} />

          <Route
            path="inventory"
            element={<InventoryPage />}
          />

          <Route
            path="reports"
            element={<ComingSoon title="Laporan" />}
          />

          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Route>

      {/* Kasir */}
      <Route element={<ProtectedRoute allowedRoles={['kasir']} />}>
        <Route path="/kasir" element={<DashboardLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />

          <Route path="dashboard" element={<DashboardPage />} />

          <Route
            path="orders"
            element={<OrdersPage />}
          />

          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Route>

      {/* Staf dapur */}
      <Route element={<ProtectedRoute allowedRoles={['staf_dapur']} />}>
        <Route path="/staf-dapur" element={<DashboardLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />

          <Route path="dashboard" element={<DashboardPage />} />

          <Route
            path="inventory"
            element={<InventoryPage />}
          />

          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Route>

      <Route
        path="/dashboard"
        element={<Navigate to={homeRoute} replace />}
      />

      <Route
        path="*"
        element={<Navigate to={homeRoute} replace />}
      />
    </Routes>
  );
}