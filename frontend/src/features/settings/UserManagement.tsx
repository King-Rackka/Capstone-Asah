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

  const loadUsers = useCallback(async () => {
    if (!accessToken || user?.role !== 'owner') return;

    setLoading(true);
    setError('');

    try {
      setUsers(await getUsers(accessToken));
    } catch {
      setError('Gagal mengambil daftar pengguna.');
    } finally {
      setLoading(false);
    }
  }, [accessToken, user?.role]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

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
      <div className="overflow-hidden rounded-2xl
                      border border-gray-200 bg-white">
        <div className="flex flex-col justify-between gap-4
                        border-b border-gray-100 p-5 sm:flex-row
                        sm:items-center sm:p-6">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-red-50 p-3 text-[#A0251B]">
              <UsersRound size={21} />
            </div>

            <div>
              <h2 className="font-semibold">Pengguna</h2>
              <p className="text-xs text-gray-500">
                {users.length} pengguna terdaftar
              </p>
            </div>
          </div>

          <button
            onClick={() => openModal(null)}
            className="flex items-center justify-center gap-2
                       rounded-xl bg-[#A0251B] px-4 py-3
                       text-sm font-semibold text-white
                       hover:bg-[#862017]"
          >
            <Plus size={18} />
            Tambah pengguna
          </button>
        </div>

        <div className="flex items-center gap-3 p-5">
          <div className="relative w-full max-w-sm">
            <Search
              size={18}
              className="absolute left-3 top-3.5 text-gray-400"
            />

            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Cari nama atau email..."
              className="w-full rounded-xl border border-gray-200
                         py-3 pl-10 pr-4 text-sm outline-none
                         focus:border-[#A0251B]"
            />
          </div>

          <button
            onClick={() => void loadUsers()}
            disabled={loading}
            aria-label="Muat ulang pengguna"
            className="rounded-xl border border-gray-200 p-3
                       text-gray-500 hover:bg-gray-50"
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
            {/* Desktop table */}
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-xs text-gray-500">
                  <tr>
                    {['Nama', 'Email', 'Peran', 'Status', 'Aksi'].map(
                      (label) => (
                        <th key={label} className="px-5 py-4 font-medium">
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
                          <span className="font-medium">
                            {item.nama}
                          </span>
                        </div>
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        {item.email ?? '—'}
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

            {/* Mobile cards */}
            <div className="divide-y divide-gray-100 md:hidden">
              {filteredUsers.map((item) => (
                <div key={item.id} className="p-4">
                  <div className="flex items-center gap-3">
                    <Avatar nama={item.nama} />

                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">
                        {item.nama}
                      </p>
                      <p className="break-all text-xs text-gray-500">
                        {item.email ?? '—'}
                      </p>
                    </div>

                    <button
                      onClick={() => openModal(item)}
                      aria-label={`Edit ${item.nama}`}
                      className="rounded-lg border border-gray-200 p-2.5"
                    >
                      <Pencil size={16} />
                    </button>
                  </div>

                  <div className="mt-3 flex gap-2 pl-12">
                    <RoleBadge role={item.role} />
                    <StatusBadge active={item.is_active} />
                  </div>
                </div>
              ))}
            </div>
          </>
        )}

        <div className="border-t border-gray-100 px-5 py-4
                        text-xs text-gray-500">
          Menampilkan {filteredUsers.length} dari {users.length} pengguna
        </div>
      </div>

      {modalOpen && (
        <UserModal
          selectedUser={selectedUser}
          onClose={() => setModalOpen(false)}
          onSuccess={() => {
            setModalOpen(false);
            void loadUsers();
          }}
        />
      )}
    </>
  );
}

function Avatar({ nama }: { nama: string }) {
  return (
    <div className="flex h-9 w-9 shrink-0 items-center
                    justify-center rounded-full bg-red-50
                    text-sm font-semibold text-[#A0251B]">
      {nama.charAt(0).toUpperCase()}
    </div>
  );
}

function RoleBadge({ role }: { role: UserProfile['role'] }) {
  return (
    <span className={`inline-flex whitespace-nowrap rounded-full
                     px-3 py-1 text-xs font-medium
      ${role === 'owner'
        ? 'bg-red-50 text-[#A0251B]'
        : 'bg-gray-100 text-gray-600'}`}>
      {ROLE_LABELS[role]}
    </span>
  );
}

function StatusBadge({ active }: { active: boolean }) {
  return (
    <span className={`inline-flex rounded-full px-3 py-1
                     text-xs font-medium
      ${active
        ? 'bg-green-50 text-green-700'
        : 'bg-gray-100 text-gray-500'}`}>
      {active ? 'Aktif' : 'Nonaktif'}
    </span>
  );
}