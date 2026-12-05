import { useAuth } from '../../hooks/useAuth';
import { ROLE_LABELS } from '../../types/users.types';
import logo from '../../assets/images/madani-logo.png';

export default function DashboardPage() {
  const { user } = useAuth();

  if (!user) return null;

  return (
    <section>
      <h1 className="text-2xl font-bold tracking-tight text-gray-900">
        Dashboard
      </h1>

      <p className="mt-1 text-sm text-gray-500">
        Selamat datang di Madani POS & Stok.
      </p>

      <div className="relative mt-6 overflow-hidden rounded-2xl
                      bg-[#A0251B] p-6 text-white sm:p-8">
        <div className="absolute -right-16 -top-24 h-72 w-72
                        rounded-full bg-white/5" />

        <div className="relative flex flex-col items-start
                        justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <span className="inline-flex rounded-full bg-[#F9DB48]
                             px-3 py-1 text-xs font-semibold
                             text-[#A0251B]">
              {ROLE_LABELS[user.role]}
            </span>

            <h2 className="mt-4 text-2xl font-bold sm:text-3xl">
              Halo, {user.nama}!
            </h2>

            <p className="mt-2 max-w-md text-sm leading-relaxed
                          text-white/80">
              Kelola aktivitas operasional Madani Fried Chicken
              dengan mudah melalui satu sistem.
            </p>
          </div>

          <img
            src={logo}
            alt="Madani"
            className="h-24 w-24 rounded-2xl sm:h-28 sm:w-28"
          />
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-gray-200
                      bg-white p-8 text-center">
        <h3 className="font-semibold text-gray-700">
          Dashboard sedang dikembangkan
        </h3>
        <p className="mt-2 text-sm text-gray-500">
          Informasi operasional akan tersedia pada tahap berikutnya.
        </p>
      </div>
    </section>
  );
}