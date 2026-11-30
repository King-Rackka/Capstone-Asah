import { useCallback, useEffect, useState } from 'react';
import {
  Plus,
  Search,
  Pencil,
  UsersRound,
  RefreshCw,
} from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { getUsers } from '../../services/users.service';
import { ROLE_LABELS } from '../../types/users.types';
import type { UserProfile } from '../../types/users.types';

import UserModal from './UserModal';

export default function UserManagement() {
  const { accessToken, user } = useAuth();

  const [users, setUsers] = useState<UserProfile[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [selectedUser, setSelectedUser] =
    useState<UserProfile | null>(null);

  const [reloadKey, setReloadKey] = useState(0);

  const loadUsers = useCallback(() => {
    setLoading(true);
    setError('');
    setReloadKey((previous) => previous + 1);
  }, []);

  useEffect(() => {
    if (!accessToken || user?.role !== 'owner') return;

    let active = true;

    getUsers(accessToken)
      .then((data) => {
        if (!active) return;
        setUsers(data);
        setError('');
      })
      .catch(() => {
        if (!active) return;
        setError('Gagal mengambil daftar pengguna.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [accessToken, user?.role, reloadKey]);

  if (user?.role !== 'owner') return null;

  const filteredUsers = users.filter((item) =>
    `${item.nama} ${item.email ?? ''} ${ROLE_LABELS[item.role]}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const openModal = (item: UserProfile | null) => {
    setSelectedUser(item);
    setModalOpen(true);
  };

  return (
    <>
      <div className="min-w-0 overflow-hidden rounded-2xl border border-gray-200 bg-white">
        {/* Header */}
        <div
          className="flex flex-col gap-4 border-b border-gray-100 p-4
                     @lg:flex-row @lg:items-center @lg:justify-between @lg:p-6"
        >
          <div className="flex min-w-0 items-center gap-3">
            <div className="shrink-0 rounded-xl bg-red-50 p-3 text-[#A0251B]">
              <UsersRound size={21} />
            </div>

            <div className="min-w-0">
              <h2 className="font-semibold">Pengguna</h2>
              <p className="text-xs text-gray-500">
                {users.length} pengguna terdaftar
              </p>
            </div>
          </div>

          <button
            onClick={() => openModal(null)}
            className="flex shrink-0 items-center justify-center gap-2
                       whitespace-nowrap rounded-xl bg-[#A0251B]
                       px-4 py-3 text-sm font-semibold text-white
                       hover:bg-[#862017]"
          >
            <Plus size={18} />
            Tambah pengguna
          </button>
        </div>

        {/* Search */}
        <div className="flex items-center gap-3 p-4 @lg:p-5">
          <div className="relative min-w-0 flex-1 @lg:max-w-sm">
            <Search
              size={18}
              className="pointer-events-none absolute left-3 top-1/2
                         -translate-y-1/2 text-gray-400"
            />

            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Cari nama atau email..."
              className="h-12 w-full min-w-0 rounded-xl border border-gray-200
                         pl-10 pr-4 text-sm outline-none
                         focus:border-[#A0251B]
                         focus:ring-2 focus:ring-[#A0251B]/10"
            />
          </div>

          <button
            onClick={loadUsers}
            disabled={loading}
            aria-label="Muat ulang pengguna"
            className="flex h-12 w-12 shrink-0 items-center justify-center
                       rounded-xl border border-gray-200 text-gray-500
                       hover:bg-gray-50"
          >
            <RefreshCw
              size={18}
              className={loading ? 'animate-spin' : ''}
            />
          </button>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-gray-500">
            Memuat daftar pengguna...
          </div>
        ) : error ? (
          <div role="alert" className="p-8 text-center text-red-600">
            {error}
          </div>
        ) : filteredUsers.length === 0 ? (
          <div className="p-12 text-center text-sm text-gray-500">
            Tidak ada pengguna ditemukan.
          </div>
        ) : (
          <>
            {/* Tabel: tampil jika area konten >= 672px */}
            <div className="hidden overflow-x-auto @2xl:block">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-xs text-gray-500">
                  <tr>
                    {['Nama', 'Email', 'Peran', 'Status', 'Aksi'].map(
                      (label) => (
                        <th
                          key={label}
                          className="whitespace-nowrap px-5 py-4 font-medium"
                        >
                          {label}
                        </th>
                      )
                    )}
                  </tr>
                </thead>

                <tbody>
                  {filteredUsers.map((item) => (
                    <tr
                      key={item.id}
                      className="border-b border-gray-100
                                 last:border-0 hover:bg-gray-50"
                    >
                      <td className="px-5 py-4">
                        <div className="flex items-center gap-3">
                          <Avatar nama={item.nama} />
                          <span className="font-medium">{item.nama}</span>
                        </div>
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        <span className="break-all">
                          {item.email ?? '-'}
                        </span>
                      </td>

                      <td className="px-5 py-4">
                        <RoleBadge role={item.role} />
                      </td>

                      <td className="px-5 py-4">
                        <StatusBadge active={item.is_active} />
                      </td>

                      <td className="px-5 py-4">
                        <button
                          onClick={() => openModal(item)}
                          aria-label={`Edit ${item.nama}`}
                          className="rounded-lg p-2 text-gray-500
                                     hover:bg-red-50 hover:text-[#A0251B]"
                        >
                          <Pencil size={17} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Kartu: tampil jika area konten < 672px */}
            <div className="divide-y divide-gray-100 @2xl:hidden">
              {filteredUsers.map((item) => (
                <div key={item.id} className="p-4">
                  <div className="flex items-center gap-3">
                    <Avatar nama={item.nama} />

                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">
                        {item.nama}
                      </p>
                      <p className="break-all text-xs text-gray-500">
                        {item.email ?? '-'}
                      </p>
                    </div>

                    <button
                      onClick={() => openModal(item)}
                      aria-label={`Edit ${item.nama}`}
                      className="shrink-0 rounded-lg border border-gray-200 p-2.5"
                    >
                      <Pencil size={16} />
                    </button>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2 pl-12">
                    <RoleBadge role={item.role} />
                    <StatusBadge active={item.is_active} />
                  </div>
                </div>
              ))}
            </div>
          </>
        )}

        <div className="border-t border-gray-100 px-4 py-4 text-xs text-gray-500 @lg:px-5">
          Menampilkan {filteredUsers.length} dari {users.length} pengguna
        </div>
      </div>

      {modalOpen && (
        <UserModal
          selectedUser={selectedUser}
          onClose={() => setModalOpen(false)}
          onSuccess={() => {
            setModalOpen(false);
            loadUsers();
          }}
        />
      )}
    </>
  );
}

function Avatar({ nama }: { nama: string }) {
  return (
    <div
      className="flex h-9 w-9 shrink-0 items-center justify-center
                 rounded-full bg-red-50 text-sm font-semibold text-[#A0251B]"
    >
      {nama.charAt(0).toUpperCase()}
    </div>
  );
}

function RoleBadge({ role }: { role: UserProfile['role'] }) {
  return (
    <span
      className={`inline-flex whitespace-nowrap rounded-full px-3 py-1
                  text-xs font-medium
      ${
        role === 'owner'
          ? 'bg-red-50 text-[#A0251B]'
          : 'bg-gray-100 text-gray-600'
      }`}
    >
      {ROLE_LABELS[role]}
    </span>
  );
}

function StatusBadge({ active }: { active: boolean }) {
  return (
    <span
      className={`inline-flex whitespace-nowrap rounded-full px-3 py-1
                  text-xs font-medium
      ${
        active
          ? 'bg-green-50 text-green-700'
          : 'bg-gray-100 text-gray-500'
      }`}
    >
      {active ? 'Aktif' : 'Nonaktif'}
    </span>
  );
}