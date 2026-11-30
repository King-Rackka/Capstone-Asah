import { useState } from 'react';
import { UserRound, UsersRound } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import ProfileSettings from './ProfileSettings';
import UserManagement from './UserManagement';

type SettingsTab = 'profile' | 'users';

export default function SettingsPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<SettingsTab>('profile');

  const isOwner = user?.role === 'owner';

  const tabClass = (value: SettingsTab) =>
    `flex items-center justify-center gap-2 rounded-lg
     px-4 py-2.5 text-sm font-medium transition-all
     ${
       tab === value
         ? 'bg-white text-[#A0251B] shadow-sm'
         : 'text-gray-500 hover:text-gray-800'
     }`;

  return (
    <section>
      <h1 className="text-2xl font-bold tracking-tight
                     text-gray-900 sm:text-3xl">
        Pengaturan
      </h1>

      <p className="mt-2 text-sm text-gray-500">
        Kelola informasi akun dan preferensi aplikasi.
      </p>

      <div className="mt-6 inline-flex w-full gap-1
                      rounded-xl bg-gray-200/60 p-1 sm:w-auto">
        <button
          onClick={() => setTab('profile')}
          className={`${tabClass('profile')} flex-1`}
        >
          <UserRound size={17} />
          Profil saya
        </button>

        {isOwner && (
          <button
            onClick={() => setTab('users')}
            className={`${tabClass('users')} flex-1`}
          >
            <UsersRound size={17} />
            Pengguna
          </button>
        )}
      </div>

      <div className="mt-6">
        {tab === 'users' && isOwner
          ? <UserManagement />
          : <ProfileSettings />}
      </div>
    </section>
  );
}