import { useEffect, useState } from 'react';
import { ShieldCheck, UserRound } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { getUsers, updateUser } from '../../services/users.service';
import { ROLE_LABELS } from '../../types/users.types';

export default function ProfileSettings() {
  const { user, accessToken, updateCurrentUser } = useAuth();

  const [nama, setNama] = useState(user?.nama ?? '');
  const [email, setEmail] = useState('');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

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
    'w-full whitespace-nowrap rounded-xl bg-[#A0251B] px-5 py-3 ' +
    'text-sm font-semibold text-white hover:bg-[#862017] ' +
    'disabled:opacity-50 @md:w-auto';

  return (
    // Satu kolom di area konten sempit, dua kolom jika konten >= 768px
    <div className="grid items-start gap-5 @3xl:grid-cols-2 @3xl:gap-6">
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

        <div className="mt-6 space-y-5">
          {[
            'Kata sandi lama',
            'Kata sandi baru',
            'Konfirmasi kata sandi baru',
          ].map((label) => (
            <label key={label} className="block text-sm font-medium">
              {label}
              <input
                type="password"
                className={inputClass}
                placeholder="••••••••"
                disabled
              />
            </label>
          ))}

          <p className="rounded-lg bg-amber-50 p-3 text-xs leading-relaxed text-amber-800">
            Fitur perubahan kata sandi belum tersedia.
          </p>

          <div className="flex @md:justify-end">
            <button disabled className={primaryButton}>
              Ubah kata sandi
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}