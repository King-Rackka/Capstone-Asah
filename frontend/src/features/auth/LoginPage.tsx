import { useState } from 'react';
import type { FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

import {
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  LoaderCircle,
  AlertCircle,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { getDashboardRoute } from '../../routes/roleRoutes';

import type { ApiErrorResponse } from './types/auth.types';

// Assets
import madaniLogo from '../../assets/images/madani-logo.png';
import chickenDecoration from '../../assets/images/fried-chicken-decoration.png';
import chickenPattern from '../../assets/images/chicken-pattern.png';

// Styling
import './LoginPage.css';

export default function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  // =========================================
  // AUTHENTICATION
  // =========================================

  const handleLogin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (isLoading) return;

    setError('');

    if (!email.trim() || !password) {
      setError('Email dan password wajib diisi.');
      return;
    }

    if (password.length < 8 || password.length > 72) {
      setError('Password harus terdiri dari 8–72 karakter.');
      return;
    }

    try {
      setIsLoading(true);

      const user = await login({
        email: email.trim(),
        password,
      });

      // Redirect berdasarkan role dari backend
      navigate(getDashboardRoute(user.role), {
        replace: true,
      });
    } catch (err) {
      if (axios.isAxiosError<ApiErrorResponse>(err)) {
        setError(
          err.response?.data?.error?.message ||
            'Tidak dapat terhubung ke server.'
        );
      } else {
        setError('Terjadi kesalahan. Silakan coba lagi.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  // =========================================
  // INPUT STYLING
  // =========================================

  const inputClass = `
    h-[52px] w-full min-w-0
    rounded-xl border border-[#E5E1DC]
    bg-white pl-11 pr-4
    text-base text-[#292524]
    placeholder:text-stone-400
    outline-none transition-all duration-200
    hover:border-stone-400
    focus:border-[#A0251B]
    focus:ring-4 focus:ring-[#A0251B]/10
    disabled:opacity-60
  `;

  return (
    <main className="madani-login">
      {/* =====================================
          BRANDING SECTION
          ===================================== */}

      <section className="madani-brand">
        <img
          src={chickenDecoration}
          alt=""
          aria-hidden="true"
          className="madani-decoration"
        />

        <div className="madani-brand-content">
          <img
            src={madaniLogo}
            alt="Logo Madani Fried Chicken"
            className="madani-logo"
          />

          <h1 className="madani-brand-title">
            Madani
            <span className="madani-brand-subtitle">Fried Chicken</span>
          </h1>

          <div className="madani-brand-divider" />

          <p className="madani-brand-description">
            Kelola penjualan dan persediaan dengan lebih mudah dalam satu
            sistem.
          </p>
        </div>
      </section>

      {/* =====================================
          LOGIN SECTION
          ===================================== */}

      <section className="madani-login-panel">
        <img
          src={chickenPattern}
          alt=""
          aria-hidden="true"
          className="madani-pattern"
        />

        <div className="madani-login-card">
          {/* Heading */}
          <header className="mb-8">
            <h2
              className="
                text-[26px] font-extrabold
                leading-tight tracking-tight
                text-[#292524] lg:text-[28px]
              "
            >
              Selamat datang kembali
            </h2>

            <p className="mt-2 text-sm leading-relaxed text-stone-500">
              Masuk untuk mengelola penjualan dan stok.
            </p>
          </header>

          {/* Error message */}
          {error && (
            <div
              role="alert"
              className="
                mb-6 flex items-start gap-3
                rounded-xl border border-red-200
                bg-red-50 p-3.5
                text-sm text-red-700
              "
            >
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* LOGIN FORM */}
          <form
            onSubmit={handleLogin}
            className="space-y-6"
            aria-busy={isLoading}
          >
            {/* Email */}
            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-semibold text-[#292524]"
              >
                Email
              </label>

              <div className="relative">
                <Mail
                  size={19}
                  className="
                    pointer-events-none absolute
                    left-3.5 top-1/2
                    -translate-y-1/2 text-stone-400
                  "
                />

                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  placeholder="nama@email.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={isLoading}
                  required
                  className={inputClass}
                />
              </div>
            </div>

            {/* Password */}
            <div>
              <label
                htmlFor="password"
                className="mb-2 block text-sm font-semibold text-[#292524]"
              >
                Password
              </label>

              <div className="relative">
                <LockKeyhole
                  size={19}
                  className="
                    pointer-events-none absolute
                    left-3.5 top-1/2
                    -translate-y-1/2 text-stone-400
                  "
                />

                <input
                  id="password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Masukkan password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={isLoading}
                  required
                  className={`${inputClass} pr-12!`}
                />

                <button
                  type="button"
                  aria-label={
                    showPassword
                      ? 'Sembunyikan password'
                      : 'Tampilkan password'
                  }
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="
                    absolute right-1.5 top-1/2
                    flex h-10 w-10 -translate-y-1/2
                    items-center justify-center
                    rounded-lg text-stone-400
                    transition-colors
                    hover:bg-stone-100
                    hover:text-[#A0251B]
                  "
                >
                  {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
                </button>
              </div>
            </div>

            {/* Login button */}
            <button
              type="submit"
              disabled={isLoading}
              className="
                group mt-2 flex min-h-[52px] w-full
                items-center justify-center gap-2
                rounded-xl bg-[#A0251B]
                px-5 py-3.5
                text-[15px] font-bold text-white
                shadow-md shadow-[#A0251B]/20
                transition-all duration-200
                hover:bg-[#801E16] hover:shadow-lg
                active:scale-[0.98]
                focus-visible:outline-2
                focus-visible:outline-offset-4
                focus-visible:outline-[#A0251B]
                disabled:cursor-not-allowed
                disabled:opacity-60
              "
            >
              {isLoading ? (
                <>
                  <LoaderCircle size={19} className="animate-spin" />
                  Sedang masuk...
                </>
              ) : (
                <>
                  Masuk
                  <ArrowRight
                    size={18}
                    className="transition-transform group-hover:translate-x-1"
                  />
                </>
              )}
            </button>
          </form>

          {/* Footer */}
          <footer className="mt-8 flex flex-col items-center gap-2 text-center">
            <div className="flex items-center gap-1.5 text-xs text-stone-500">
              <ShieldCheck size={14} />
              <span>Akses khusus pengguna terdaftar</span>
            </div>

            <p className="text-[11px] text-stone-400">
              © {new Date().getFullYear()} Madani Fried Chicken
            </p>
          </footer>
        </div>
      </section>
    </main>
  );
}