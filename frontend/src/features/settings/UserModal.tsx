import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { X, Eye, EyeOff, LoaderCircle } from 'lucide-react';
import axios from 'axios';

import { useAuth } from '../../hooks/useAuth';
import { createUser, updateUser } from '../../services/users.service';

import type { AuthRole } from '../auth/types/auth.types';
import type { UserProfile } from '../../types/users.types';

interface UserModalProps {
  selectedUser: UserProfile | null;
  onClose: () => void;
  onSuccess: () => void;
}

export default function UserModal({
  selectedUser,
  onClose,
  onSuccess,
}: UserModalProps) {
  const { accessToken, user } = useAuth();

  const isEdit = selectedUser !== null;
  const isSelf = selectedUser?.id === user?.id;

  const [nama, setNama] = useState(selectedUser?.nama ?? '');
  const [email, setEmail] = useState(selectedUser?.email ?? '');
  const [role, setRole] = useState<AuthRole>(
    selectedUser?.role ?? 'kasir'
  );

  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isActive, setIsActive] = useState(
    selectedUser?.is_active ?? true
  );

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    return () => {
      document.body.style.overflow = previous;
    };
  }, []);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !saving) onClose();
    };

    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [onClose, saving]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();

    if (!accessToken || user?.role !== 'owner' || saving) return;

    setError('');
    setSaving(true);

    try {
      if (selectedUser) {
        await updateUser(
          selectedUser.id,
          {
            nama: nama.trim(),
            ...(!isSelf && {
              role,
              is_active: isActive,
            }),
          },
          accessToken
        );
      } else {
        await createUser(
          {
            nama: nama.trim(),
            email: email.trim(),
            password,
            role,
          },
          accessToken
        );
      }

      onSuccess();
    } catch (err) {
      setError(
        axios.isAxiosError(err)
          ? err.response?.data?.error?.message ??
            'Gagal menyimpan pengguna.'
          : 'Terjadi kesalahan saat menyimpan pengguna.'
      );
    } finally {
      setSaving(false);
    }
  };

  const inputClass =
    'mt-2 w-full rounded-xl border border-gray-200 ' +
    'px-4 py-3 text-sm outline-none focus:border-[#A0251B] ' +
    'focus:ring-2 focus:ring-[#A0251B]/10 ' +
    'disabled:bg-gray-100 disabled:text-gray-500';

  return (
    <div className="fixed inset-0 z-[100] flex items-end
                    justify-center sm:items-center sm:p-4">
      <div
        className="absolute inset-0 bg-black/45 backdrop-blur-[2px]"
        onClick={() => !saving && onClose()}
      />

      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="user-modal-title"
        className="relative max-h-[92dvh] w-full max-w-lg
                   overflow-y-auto rounded-t-3xl bg-white
                   shadow-2xl sm:rounded-2xl"
      >
        <div className="flex items-start justify-between gap-4
                        border-b border-gray-100 p-5 sm:p-6">
          <div>
            <h2 id="user-modal-title" className="text-xl font-bold">
              {isEdit ? 'Edit pengguna' : 'Tambah pengguna'}
            </h2>

            <p className="mt-1 text-sm text-gray-500">
              {isEdit
                ? 'Perbarui informasi dan akses pegawai.'
                : 'Buat akun baru untuk pegawai Madani.'}
            </p>
          </div>

          <button
            onClick={onClose}
            disabled={saving}
            aria-label="Tutup modal"
            className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5 p-5 sm:p-6">
          <label className="block text-sm font-medium">
            Nama lengkap <span className="text-red-600">*</span>
            <input
              value={nama}
              onChange={(event) => setNama(event.target.value)}
              placeholder="Masukkan nama lengkap"
              className={inputClass}
              autoFocus
              required
            />
          </label>

          <label className="block text-sm font-medium">
            Email <span className="text-red-600">*</span>
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="nama@madani.id"
              className={inputClass}
              disabled={isEdit}
              required={!isEdit}
            />
          </label>

          <label className="block text-sm font-medium">
            Peran <span className="text-red-600">*</span>
            <select
              value={role}
              onChange={(event) =>
                setRole(event.target.value as AuthRole)
              }
              className={inputClass}
              disabled={isSelf}
            >
              {selectedUser?.role === 'owner' && (
                <option value="owner">Owner</option>
              )}
              <option value="kasir">Kasir</option>
              <option value="staf_dapur">Staf dapur</option>
            </select>
          </label>

          {!isEdit && (
            <div>
              <label
                htmlFor="initial-password"
                className="text-sm font-medium"
              >
                Kata sandi awal *
              </label>

              <div className="relative">
                <input
                  id="initial-password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className={`${inputClass} pr-12`}
                  placeholder="Minimal 8 karakter"
                  autoComplete="new-password"
                  minLength={8}
                  maxLength={72}
                  required
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="Tampilkan atau sembunyikan kata sandi"
                  className="absolute right-4 top-5 text-gray-500"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>
          )}

          {isEdit && (
            <label className="flex items-center justify-between gap-4
                              rounded-xl border border-gray-200 p-4">
              <div>
                <p className="text-sm font-medium">Status akun aktif</p>
                <p className="mt-1 text-xs text-gray-500">
                  {isSelf
                    ? 'Akun sendiri tidak dapat dinonaktifkan.'
                    : 'Izinkan pengguna masuk ke aplikasi.'}
                </p>
              </div>

              <input
                type="checkbox"
                checked={isActive}
                disabled={isSelf}
                onChange={(event) => setIsActive(event.target.checked)}
                className="h-5 w-5 accent-[#A0251B]"
              />
            </label>
          )}

          {error && (
            <p role="alert" className="rounded-xl bg-red-50
                                     p-3 text-sm text-red-700">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-3
                          border-t border-gray-100 pt-5">
            <button
              type="button"
              onClick={onClose}
              disabled={saving}
              className="rounded-xl border border-gray-200
                         px-5 py-3 text-sm font-medium hover:bg-gray-50"
            >
              Batal
            </button>

            <button
              type="submit"
              disabled={saving || !nama.trim()}
              className="flex items-center justify-center gap-2
                         rounded-xl bg-[#A0251B] px-5 py-3
                         text-sm font-semibold text-white
                         hover:bg-[#862017] disabled:opacity-50"
            >
              {saving && (
                <LoaderCircle size={17} className="animate-spin" />
              )}

              {saving
                ? 'Menyimpan...'
                : isEdit
                  ? 'Simpan perubahan'
                  : 'Tambah pengguna'}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}