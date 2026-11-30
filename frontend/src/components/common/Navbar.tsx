
import { useEffect, useState } from 'react';

import {
  Menu,
  Bell,
  BellOff,
  MessageSquareText,
  Bot,
  X,
  Send,
} from 'lucide-react';

import { useLocation } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS } from '../../types/users.types';

interface NavbarProps {
  onMenuClick: () => void;
}

type ActivePanel = 'notification' | 'assistant' | null;

const PAGE_LABELS: Record<string, string> = {
  dashboard: 'Dashboard',
  orders: 'Pesanan',
  menu: 'Menu makanan',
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

  const segment = location.pathname.split('/').pop() ?? '';

  const togglePanel = (panel: ActivePanel) => {
    setActivePanel((current) =>
      current === panel ? null : panel
    );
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
                       md:hidden"
          >
            <Menu size={23} />
          </button>

          <div className="min-w-0">
            <p className="hidden text-xs text-gray-400 sm:block">
              Madani POS & Stok
            </p>

            <p
              className="truncate text-sm font-semibold
                         text-gray-800"
            >
              {PAGE_LABELS[segment] ?? 'Dashboard'}
            </p>
          </div>
        </div>

        {/* Right section */}
        <div className="flex shrink-0 items-center gap-2 sm:gap-3">

          {/* AI Assistant */}
          {user?.role === 'owner' && (
            <button
              type="button"
              onClick={() => togglePanel('assistant')}
              aria-label="Buka Asisten Madani AI"
              aria-expanded={activePanel === 'assistant'}
              aria-controls="assistant-panel"
              title="Asisten Madani AI"
              className={`
                flex h-10 items-center justify-center
                gap-2 rounded-xl px-2.5
                text-sm font-semibold
                transition-all duration-200
                active:scale-95
                focus-visible:ring-2 focus-visible:ring-brand
                xl:px-3
                ${
                  activePanel === 'assistant'
                    ? 'bg-brand-accent text-brand-dark'
                    : 'bg-accent-soft text-gray-800 hover:bg-brand-accent'
                }
              `}
            >
              <MessageSquareText size={19} />

              <span className="hidden xl:inline">
                Asisten Madani AI
              </span>
            </button>
          )}

          {/* Notification */}
          <button
            type="button"
            onClick={() => togglePanel('notification')}
            aria-label="Buka notifikasi"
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
                Notifikasi terbaru akan ditampilkan di sini.
              </p>
            </div>
          </section>
        )}

        {/* AI Assistant panel */}
        {activePanel === 'assistant' && user?.role === 'owner' && (
          <section
            id="assistant-panel"
            aria-label="Asisten Madani AI"
            className="absolute right-3 top-[calc(100%+10px)]
                       flex h-[500px] max-h-[calc(100dvh-90px)]
                       w-[calc(100vw-24px)] max-w-[380px]
                       flex-col overflow-hidden rounded-2xl
                       border border-gray-200 bg-white
                       shadow-2xl sm:right-5"
          >
            {/* Header chatbot */}
            <div
              className="flex shrink-0 items-center gap-3
                         border-b border-gray-100 p-4"
            >
              <div
                className="flex h-11 w-11 shrink-0
                           items-center justify-center
                           rounded-xl bg-brand-accent
                           text-brand-dark"
              >
                <Bot size={23} />
              </div>

              <div className="min-w-0 flex-1">
                <h2 className="text-sm font-bold">
                  Asisten Madani AI
                </h2>

                <p className="mt-1 text-xs text-gray-500">
                  Asisten operasional bisnis
                </p>
              </div>

              <button
                type="button"
                onClick={closePanel}
                aria-label="Tutup asisten AI"
                className="rounded-lg p-2 text-gray-500
                           hover:bg-gray-100"
              >
                <X size={20} />
              </button>
            </div>

            {/* Chat content */}
            <div
              className="min-h-0 flex-1 overflow-y-auto
                         bg-gray-50 p-4"
            >
              <div
                className="rounded-2xl rounded-tl-sm
                           border border-gray-200 bg-white
                           p-4 text-sm leading-relaxed"
              >
                <p className="font-semibold text-brand">
                  Halo, {user.nama}!
                </p>

                <p className="mt-2 text-gray-600">
                  Saya Asisten Madani AI. Nantinya saya dapat
                  membantu Anda mengetahui informasi stok,
                  penjualan, dan operasional bisnis Madani.
                </p>
              </div>

              <p
                className="mt-4 rounded-xl bg-accent-soft
                           p-3 text-xs leading-relaxed
                           text-gray-600"
              >
                Layanan AI sedang dalam tahap pengembangan.
              </p>
            </div>

            {/* Chat input */}
            <div className="shrink-0 border-t border-gray-200 p-3">
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  disabled
                  placeholder="Tulis pesan..."
                  aria-label="Pesan untuk asisten AI"
                  className="min-w-0 flex-1 rounded-xl
                             border border-gray-200
                             bg-gray-100 px-3 py-3
                             text-sm outline-none"
                />

                <button
                  type="button"
                  disabled
                  aria-label="Kirim pesan"
                  className="flex h-11 w-11 shrink-0
                             items-center justify-center
                             rounded-xl bg-brand text-white
                             disabled:opacity-40"
                >
                  <Send size={18} />
                </button>
              </div>
            </div>
          </section>
        )}
      </header>
    </>
  );
}