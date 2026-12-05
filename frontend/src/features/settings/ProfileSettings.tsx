import { useEffect, useState } from 'react';
import axios from 'axios';
import { authService } from '../auth/services/auth.service';
import { ShieldCheck, UserRound } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { getUsers, updateUser } from '../../services/users.service';
import { ROLE_LABELS } from '../../types/users.types';

export default function ProfileSettings() {
  const { user, accessToken, updateCurrentUser, logout } = useAuth();

  const [nama, setNama] = useState(user?.nama ?? '');
  const [email, setEmail] = useState('');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordBusy, setPasswordBusy] = useState(false);
  const [passwordError, setPasswordError] = useState('');
  const isOwner = user?.role === 'owner';

  useEffect(() => {
    if (!accessToken || !isOwner || !user) return;

    let active = true;

    getUsers(accessToken)
      .then((users) => {
        if (!active) return;

        const profile = users.find((item) => item.id === user.id);
        setEmail(profile?.email ?? '');
      })
      .catch(() => {
        if (active) setError('Gagal mengambil informasi akun.');
      });

    return () => {
      active = false;
    };
  }, [accessToken, isOwner, user]);

  if (!user) return null;

  const handleSave = async () => {
    if (!accessToken || !isOwner || !nama.trim()) return;

    setSaving(true);
    setMessage('');
    setError('');

    try {
      const result = await updateUser(
        user.id,
        { nama: nama.trim() },
        accessToken
      );

      updateCurrentUser({
        id: result.id,
        nama: result.nama,
        role: result.role,
      });

      setMessage('Informasi akun berhasil diperbarui.');
    } catch {
      setError('Gagal menyimpan informasi akun.');
    } finally {
      setSaving(false);
    }
  };

  const inputClass =
    'mt-2 block h-12 w-full min-w-0 rounded-xl border border-gray-200 ' +
    'bg-white px-4 text-sm outline-none transition-colors ' +
    'focus:border-[#A0251B] focus:ring-2 focus:ring-[#A0251B]/10 ' +
    'disabled:bg-gray-100 disabled:text-gray-500';

  const cardClass =
    'min-w-0 rounded-2xl border border-gray-200 bg-white ' +
    'p-4 @lg:p-6';

  const primaryButton =
    'w-full min-w-0 rounded-xl bg-[#A0251B] px-5 py-3 ' +
    'text-sm font-semibold text-white hover:bg-[#862017] ' +
    'disabled:opacity-50 @md:w-auto';

  return (
    // Satu kolom di area konten sempit, dua kolom jika konten >= 768px
    <div className="grid min-w-0 grid-cols-1 items-start gap-5 @3xl:grid-cols-2 @3xl:gap-6">
      {/* Informasi akun */}
      <div className={cardClass}>
        <div className="flex items-center gap-3">
          <div className="shrink-0 rounded-xl bg-red-50 p-3 text-[#A0251B]">
            <UserRound size={21} />
          </div>

          <div className="min-w-0">
            <h2 className="font-semibold text-gray-900">Informasi akun</h2>
            <p className="text-xs text-gray-500">
              Informasi pribadi pengguna aplikasi.
            </p>
          </div>
        </div>

        <form
          className="mt-6 space-y-5"
          onSubmit={(event) => {
            event.preventDefault();
            void handleSave();
          }}
        >
          <label className="block text-sm font-medium">
            Nama lengkap
            <input
              className={inputClass}
              value={nama}
              onChange={(event) => setNama(event.target.value)}
              disabled={!isOwner || saving}
              required
            />
          </label>

          <label className="block text-sm font-medium">
            Email
            <input
              className={inputClass}
              value={email}
              placeholder="Email belum tersedia"
              disabled
            />
          </label>

          <label className="block text-sm font-medium">
            Peran
            <input
              className={inputClass}
              value={ROLE_LABELS[user.role]}
              disabled
            />
          </label>

          {message && (
            <p
              role="status"
              className="rounded-lg bg-green-50 p-3 text-sm text-green-700"
            >
              {message}
            </p>
          )}

          {error && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </p>
          )}

          {isOwner && (
            <div className="flex @md:justify-end">
              <button
                type="submit"
                disabled={saving || !nama.trim() || nama === user.nama}
                className={primaryButton}
              >
                {saving ? 'Menyimpan...' : 'Simpan perubahan'}
              </button>
            </div>
          )}
        </form>
      </div>

      {/* Keamanan akun */}
      <div className={cardClass}>
        <div className="flex items-center gap-3">
          <div className="shrink-0 rounded-xl bg-red-50 p-3 text-[#A0251B]">
            <ShieldCheck size={21} />
          </div>

          <div className="min-w-0">
            <h2 className="font-semibold text-gray-900">Keamanan akun</h2>
            <p className="text-xs text-gray-500">
              Kelola keamanan kata sandi akun.
            </p>
          </div>
        </div>

        <form className="mt-6 space-y-5" onSubmit={async (event) => {
          event.preventDefault();
          if (passwordBusy) return;
          setPasswordError('');
          if (newPassword !== confirmPassword || newPassword === oldPassword) {
            setPasswordError('Konfirmasi harus sama dan kata sandi baru harus berbeda.'); return;
          }
          setPasswordBusy(true);
          try { await authService.changePassword(oldPassword, newPassword); logout(); }
          catch (err) { setPasswordError(axios.isAxiosError(err) ? err.response?.data?.error?.message ?? 'Gagal mengubah kata sandi.' : 'Gagal mengubah kata sandi.'); }
          finally { setPasswordBusy(false); }
        }}>
          {([
            ['Kata sandi lama', oldPassword, setOldPassword, 'current-password'],
            ['Kata sandi baru', newPassword, setNewPassword, 'new-password'],
            ['Konfirmasi kata sandi baru', confirmPassword, setConfirmPassword, 'new-password'],
          ] as const).map(([label, value, setter, autocomplete]) => (
            <label key={label} className="block min-w-0 text-sm font-medium">
              {label}<input type="password" className={inputClass} value={value} onChange={e => setter(e.target.value)} autoComplete={autocomplete} minLength={8} maxLength={72} required disabled={passwordBusy} />
            </label>
          ))}
          {passwordError && <p role="alert" className="text-sm text-red-700">{passwordError}</p>}
          <p className="text-xs text-gray-500">Anda akan diminta login kembali setelah kata sandi diubah.</p>
          <button type="submit" disabled={passwordBusy} className={primaryButton}>{passwordBusy ? 'Menyimpan...' : 'Ubah kata sandi'}</button>
        </form>
      </div>
    </div>
  );
}