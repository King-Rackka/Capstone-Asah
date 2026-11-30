import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '../hooks/useAuth';
import { getDashboardRoute } from './roleRoutes';

import type { AuthRole } from
  '../features/auth/types/auth.types';

interface ProtectedRouteProps {
  allowedRoles?: AuthRole[];
}

export default function ProtectedRoute({
  allowedRoles,
}: ProtectedRouteProps) {

  const { user, isAuthenticated } = useAuth();

  // Belum login
  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  // Role tidak sesuai
  if (
    allowedRoles &&
    !allowedRoles.includes(user.role)
  ) {
    return (
      <Navigate
        to={getDashboardRoute(user.role)}
        replace
      />
    );
  }

  // Role sesuai
  return <Outlet />;
}