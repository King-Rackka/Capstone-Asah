
import {
  LayoutDashboard,
  ReceiptText,
  Utensils,
  Package,
  ChartNoAxesColumn,
  Settings,
  LogOut,
  X,
} from 'lucide-react';

import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS } from '../../types/users.types';

import logo from '../../assets/images/madani-logo.png';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

const menus = [
  {
    label: 'Dashboard',
    path: 'dashboard',
    icon: LayoutDashboard,
    roles: ['owner', 'kasir', 'staf_dapur'],
  },
  {
    label: 'Pesanan',
    path: 'orders',
    icon: ReceiptText,
    roles: ['owner', 'kasir'],
  },
  {
    label: 'Menu makanan',
    path: 'menu',
    icon: Utensils,
    roles: ['owner'],
  },
  {
    label: 'Persediaan',
    path: 'inventory',
    icon: Package,
    roles: ['owner', 'staf_dapur'],
  },
  {
    label: 'Laporan',
    path: 'reports',
    icon: ChartNoAxesColumn,
    roles: ['owner'],
  },
];

export default function Sidebar({
  isOpen,
  onClose,
}: SidebarProps) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  if (!user) return null;

  const basePath = `/${user.role.replaceAll('_', '-')}`;

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `flex min-h-11 items-center gap-3 rounded-xl
     px-3 py-2.5 text-sm font-medium
     transition-colors
     md:justify-center xl:justify-start
     focus-visible:outline-2 focus-visible:outline-[#F9DB48]
     ${
       isActive
         ? 'bg-white text-[#A0251B]'
         : 'text-white/90 hover:bg-white/10 hover:text-white'
     }`;

  const labelClass = 'md:hidden xl:block';

  return (
    <>
      {isOpen && (
        <button
          type="button"
          className="fixed inset-0 z-40 bg-black/40 md:hidden"
          onClick={onClose}
          aria-label="Tutup navigasi"
        />
      )}

      <aside
        className={`
          fixed inset-y-0 left-0 z-50
          flex h-dvh w-[248px] max-w-[85vw] flex-col
          bg-[#A0251B] text-white
          transition-transform duration-300
          md:visible md:w-[76px] md:translate-x-0
          xl:w-[248px]
          ${
            isOpen
              ? 'visible translate-x-0'
              : 'invisible -translate-x-full'
          }
        `}
      >
        {/* Brand */}
        <div
          className="flex shrink-0 items-center gap-3
                     px-5 py-6
                     md:justify-center md:px-2
                     xl:justify-start xl:px-5"
        >
          <img
            src={logo}
            alt="Madani Fried Chicken"
            className="h-12 w-12 shrink-0
                       rounded-xl object-cover"
          />

          <div className={labelClass}>
            <h1 className="text-lg font-bold leading-tight">
              Madani
            </h1>
            <p className="mt-1 text-xs text-white/80">
              Fried Chicken
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="ml-auto rounded-lg p-1.5
                       hover:bg-white/10 md:hidden"
            aria-label="Tutup navigasi"
          >
            <X size={21} />
          </button>
        </div>

        {/* Navigation */}
        <nav
          aria-label="Navigasi utama"
          className="sidebar-scroll min-h-0 flex-1
                     overflow-y-auto px-3 pb-4"
        >
          <p
            className="mb-3 px-3 text-[10px] font-semibold
                       tracking-widest text-white/60
                       md:hidden xl:block"
          >
            MENU UTAMA
          </p>

          <div className="space-y-1">
            {menus
              .filter((menu) => menu.roles.includes(user.role))
              .map((menu) => (
                <NavLink
                  key={menu.path}
                  to={`${basePath}/${menu.path}`}
                  className={linkClass}
                  onClick={onClose}
                  title={menu.label}
                  aria-label={menu.label}
                >
                  <menu.icon
                    size={20}
                    strokeWidth={1.8}
                    className="shrink-0"
                  />

                  <span className={labelClass}>
                    {menu.label}
                  </span>
                </NavLink>
              ))}
          </div>

          <div className="my-5 border-t border-white/15" />

          <p
            className="mb-3 px-3 text-[10px] font-semibold
                       tracking-widest text-white/60
                       md:hidden xl:block"
          >
            PREFERENSI
          </p>

          <NavLink
            to={`${basePath}/settings`}
            className={linkClass}
            onClick={onClose}
            title="Pengaturan"
            aria-label="Pengaturan"
          >
            <Settings size={20} className="shrink-0" />
            <span className={labelClass}>Pengaturan</span>
          </NavLink>
        </nav>

        {/* Account */}
        <div
          className="mx-3 shrink-0 border-t
                     border-white/20 py-4"
        >
          <div
            className="flex items-center gap-3 px-1
                       md:flex-col xl:flex-row"
          >
            <div
              className="flex h-10 w-10 shrink-0
                         items-center justify-center
                         rounded-full bg-[#F9DB48]
                         text-sm font-bold text-[#A0251B]"
              title={user.nama}
            >
              {user.nama.charAt(0).toUpperCase()}
            </div>

            <div className="min-w-0 flex-1 md:hidden xl:block">
              <p className="truncate text-sm font-semibold">
                {user.nama}
              </p>

              <p className="mt-0.5 text-xs text-white/70">
                {ROLE_LABELS[user.role]}
              </p>
            </div>

            <button
              type="button"
              onClick={handleLogout}
              title="Keluar"
              aria-label="Keluar dari akun"
              className="shrink-0 rounded-lg p-2.5
                         transition-colors hover:bg-white/10"
            >
              <LogOut size={19} />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}