
import { useCallback, useEffect, useState } from 'react';

import {
  AlertTriangle,
  Menu,
  Bell,
  BellOff,
  Bot,
  Package,
  RefreshCw,
  Sparkles,
  Store,
  X,
} from 'lucide-react';

import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS } from '../../types/users.types';
import ChatbotPanel from '../../features/chatbot/ChatbotPanel';
import api from '../../services/api';

interface NavbarProps {
  onMenuClick: () => void;
}

type ActivePanel = 'notification' | 'assistant' | null;

type NotificationItem = {
  id: string;
  type: 'stock' | 'store';
  severity: 'critical' | 'warning' | 'info';
  title: string;
  message: string;
  link: string;
};

const PAGE_LABELS: Record<string, string> = {
  dashboard: 'Dashboard',
  orders: 'Pesanan',
  menu: 'Menu Makanan',
  inventory: 'Persediaan',
  reports: 'Laporan',
  settings: 'Pengaturan',
};

export default function Navbar({
  onMenuClick,
}: NavbarProps) {
  const { user } = useAuth();
  const location = useLocation();

  const [activePanel, setActivePanel] =
    useState<ActivePanel>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notificationsLoading, setNotificationsLoading] = useState(false);
  const [notificationsError, setNotificationsError] = useState('');
  const userId = user?.id;
  const actionableCount = notifications.filter((item) => item.severity === 'critical' || item.severity === 'warning').length;

  const loadNotifications = useCallback(async () => {
    setNotificationsLoading(true);
    setNotificationsError('');
    try {
      const response = await api.get<{ success: true; data: { items?: NotificationItem[] } }>('/notifications');
      setNotifications(response.data.data.items ?? []);
    } catch {
      setNotificationsError('Notifikasi gagal dimuat. Coba lagi.');
    } finally {
      setNotificationsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!userId) return;
    // Muat sekali saat sesi halaman dibuka agar badge lonceng langsung akurat.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadNotifications();
  }, [userId, loadNotifications]);

  const segment = location.pathname.split('/').pop() ?? '';

  const togglePanel = (panel: ActivePanel) => {
    const opening = activePanel !== panel;
    setActivePanel((current) =>
      current === panel ? null : panel
    );
    if (opening && panel === 'notification') {
      void loadNotifications();
    }
  };

  const closePanel = () => setActivePanel(null);

  useEffect(() => {
    if (!activePanel) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setActivePanel(null);
      }
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [activePanel]);

  return (
    <>
      {/* Overlay untuk menutup panel */}
      {activePanel && (
        <div
          className="fixed inset-0 z-20"
          onClick={closePanel}
          aria-hidden="true"
        />
      )}

      <header
        className="relative z-30 flex h-[60px] shrink-0
                   items-center justify-between gap-2
                   border-b border-gray-200 bg-white
                   px-3 sm:px-5 md:h-16 xl:px-6"
      >
        {/* Left section */}
        <div className="flex min-w-0 items-center gap-2 sm:gap-3">
          <button
            type="button"
            onClick={() => {
              closePanel();
              onMenuClick();
            }}
            aria-label="Buka navigasi"
            className="flex h-10 w-10 shrink-0
                       items-center justify-center
                       rounded-xl text-brand
                       transition-colors hover:bg-brand-soft
                       xl:hidden"
          >
            <Menu size={23} />
          </button>

          <div className="min-w-0">
            <p
              className="truncate text-sm font-bold
                         text-gray-800"
            >
              {PAGE_LABELS[segment] ?? 'Dashboard'}
            </p>
          </div>
        </div>

        {/* Right section */}
        <div className="flex shrink-0 items-center gap-2 sm:gap-3">

          {/* Notification */}
          <button
            type="button"
            onClick={() => togglePanel('notification')}
            aria-label={actionableCount > 0 ? `Buka notifikasi (${actionableCount})` : 'Buka notifikasi'}
            aria-expanded={activePanel === 'notification'}
            aria-controls="notification-panel"
            title="Notifikasi"
            className={`
              relative flex h-10 w-10 items-center
              justify-center rounded-xl border
              transition-all duration-200 active:scale-95
              focus-visible:ring-2 focus-visible:ring-brand
              ${
                activePanel === 'notification'
                  ? 'border-brand/20 bg-brand-soft text-brand'
                  : 'border-gray-200 bg-white text-gray-500 hover:bg-gray-50 hover:text-brand'
              }
            `}
          >
            <Bell size={19} />
            {actionableCount > 0 && (
              <span
                aria-hidden="true"
                className="absolute -right-1 -top-1 grid min-h-5 min-w-5 place-items-center rounded-full border-2 border-white bg-[#A0251B] px-1 text-[10px] font-bold leading-none text-white"
              >
                {actionableCount > 9 ? '9+' : actionableCount}
              </span>
            )}
          </button>

          {/* Role */}
          {user && (
            <span
              className="hidden whitespace-nowrap rounded-full
                         bg-brand-soft px-3 py-2
                         text-xs font-semibold text-brand
                         lg:inline-flex"
            >
              Akses {ROLE_LABELS[user.role]}
            </span>
          )}
        </div>

        {/* Notification dropdown */}
        {activePanel === 'notification' && (
          <section
            id="notification-panel"
            aria-label="Notifikasi"
            className="absolute right-3 top-[calc(100%+10px)]
                       w-[calc(100vw-24px)] max-w-[340px]
                       overflow-hidden rounded-2xl border
                       border-gray-200 bg-white shadow-xl
                       sm:right-5"
          >
            <div
              className="flex items-center justify-between
                         border-b border-gray-100 p-4"
            >
              <div>
                <h2 className="font-bold text-gray-900">
                  Notifikasi
                </h2>

                <p className="mt-1 text-xs text-gray-500">
                  Informasi terbaru Madani
                </p>
              </div>

              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => void loadNotifications()}
                  disabled={notificationsLoading}
                  aria-label="Muat ulang notifikasi"
                  title="Muat ulang notifikasi"
                  className="rounded-lg p-2 text-gray-500 hover:bg-gray-100 disabled:opacity-50"
                >
                  <RefreshCw size={16} className={notificationsLoading ? 'animate-spin' : ''} />
                </button>

                <button
                  type="button"
                  onClick={closePanel}
                  aria-label="Tutup notifikasi"
                  className="rounded-lg p-2 text-gray-500
                             hover:bg-gray-100"
                >
                  <X size={18} />
                </button>
              </div>
            </div>

            {notificationsLoading && notifications.length === 0 ? (
              <div role="status" className="px-6 py-10 text-center text-sm text-gray-500">
                Memuat notifikasi...
              </div>
            ) : notificationsError ? (
              <div role="alert" className="px-6 py-8 text-center">
                <AlertTriangle size={22} className="mx-auto text-red-600" />
                <p className="mt-2 text-sm text-red-700">{notificationsError}</p>
                <button
                  type="button"
                  onClick={() => void loadNotifications()}
                  className="mt-3 min-h-10 rounded-lg border border-gray-200 px-3 text-xs font-semibold text-gray-700 hover:bg-gray-50"
                >
                  Coba lagi
                </button>
              </div>
            ) : notifications.length === 0 ? (
              <div className="px-6 py-10 text-center">
                <div
                  className="mx-auto flex h-14 w-14
                             items-center justify-center
                             rounded-full bg-gray-100
                             text-gray-400"
                >
                  <BellOff size={24} />
                </div>

                <h3 className="mt-4 text-sm font-semibold">
                  Belum ada notifikasi
                </h3>

                <p className="mt-2 text-xs leading-relaxed text-gray-500">
                  Pemberitahuan stok dan sesi toko akan tampil di sini.
                </p>
              </div>
            ) : (
              <ul className="max-h-[min(60vh,420px)] divide-y divide-gray-100 overflow-y-auto">
                {notifications.map((item) => {
                  const Icon = item.type === 'stock' ? Package : Store;
                  const tone = item.severity === 'critical'
                    ? 'bg-red-100 text-red-700'
                    : item.severity === 'warning'
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-brand-soft text-brand';
                  return (
                    <li key={item.id}>
                      <Link
                        to={item.link}
                        onClick={closePanel}
                        className="flex gap-3 px-4 py-3.5 hover:bg-gray-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand"
                      >
                        <span className={`mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg ${tone}`}>
                          <Icon size={16} aria-hidden="true" />
                        </span>
                        <span className="min-w-0">
                          <span className="block text-sm font-semibold text-gray-900">{item.title}</span>
                          <span className="mt-1 block text-xs leading-relaxed text-gray-600">{item.message}</span>
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        )}

      </header>

      {user?.role === 'owner' && (
        <button
          type="button"
          onClick={() => togglePanel('assistant')}
          aria-label={activePanel === 'assistant' ? 'Asisten Madani AI terbuka' : 'Buka Asisten Madani AI'}
          aria-expanded={activePanel === 'assistant'}
          aria-controls="madani-assistant-panel"
          title="Tanya Asisten Madani AI"
          className="group fixed bottom-[max(1.25rem,env(safe-area-inset-bottom))] right-5 z-40
                     grid h-16 w-16 place-items-center rounded-full
                     border-4 border-white bg-gradient-to-br from-[#C43729] to-[#8F1E17]
                     text-white shadow-[0_8px_28px_rgba(127,29,20,0.4)]
                     ring-2 ring-[#F9DB48] transition duration-200
                     hover:-translate-y-1 hover:shadow-[0_12px_32px_rgba(127,29,20,0.5)]
                     active:scale-95 focus-visible:outline-none focus-visible:ring-4
                     focus-visible:ring-[#F9DB48]/70 sm:bottom-6 sm:right-6"
        >
          <Bot size={28} strokeWidth={2.2} />
          <span className="absolute -right-1 -top-1 grid h-6 min-w-6 place-items-center rounded-full
                           border-2 border-white bg-[#F9DB48] px-1 text-[9px] font-extrabold
                           tracking-wide text-[#6D2119] shadow-sm">
            AI
          </span>
          <span className="absolute -left-36 top-1/2 hidden -translate-y-1/2 items-center gap-1.5
                           whitespace-nowrap rounded-xl bg-white px-3 py-2 text-xs font-semibold
                           text-gray-800 shadow-lg ring-1 ring-gray-200 transition
                           group-hover:flex group-focus-visible:flex">
            <Sparkles size={14} className="text-[#A0251B]" />
            Tanya Asisten AI
          </span>
        </button>
      )}

      {activePanel === 'assistant' && (
        <ChatbotPanel onClose={closePanel} />
      )}
    </>
  );
}
