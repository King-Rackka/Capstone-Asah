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
    `flex flex-1 shrink-0 items-center justify-center gap-2
     whitespace-nowrap rounded-lg px-4 py-2.5
     text-sm font-medium transition-all @md:flex-none
     ${
       tab === value
         ? 'bg-white text-[#A0251B] shadow-sm'
         : 'text-gray-500 hover:text-gray-800'
     }`;

  return (
    // @container: semua breakpoint "@..." di bawahnya mengikuti
    // lebar area konten (bukan lebar layar), jadi aman walau sidebar lebar.
    <section className="@container min-w-0">
      <h1
        className="text-[clamp(1.5rem,1.1rem+1.2vw,2rem)] font-bold
                   leading-tight tracking-tight text-gray-900"
      >
        Pengaturan
      </h1>

      <p className="mt-2 text-sm text-gray-500">
        Kelola informasi akun dan preferensi aplikasi.
      </p>

      <div
        role="tablist"
        aria-label="Bagian pengaturan"
        className="mt-6 flex w-full max-w-full gap-1 overflow-x-auto
                   rounded-xl bg-gray-200/60 p-1
                   @md:inline-flex @md:w-auto"
      >
        <button
          role="tab"
          aria-selected={tab === 'profile'}
          onClick={() => setTab('profile')}
          className={tabClass('profile')}
        >
          <UserRound size={17} className="shrink-0" />
          Profil saya
        </button>

        {isOwner && (
          <button
            role="tab"
            aria-selected={tab === 'users'}
            onClick={() => setTab('users')}
            className={tabClass('users')}
          >
            <UsersRound size={17} className="shrink-0" />
            Pengguna
          </button>
        )}
      </div>

      <div className="mt-6">
        {tab === 'users' && isOwner ? <UserManagement /> : <ProfileSettings />}
      </div>
    </section>
  );
}