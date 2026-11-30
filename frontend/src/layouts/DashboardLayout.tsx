
import { useState } from 'react';
import { Outlet } from 'react-router-dom';

import Sidebar from '../components/common/Sidebar';
import Navbar from '../components/common/Navbar';

export default function DashboardLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-[#F8F9FB]">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div
        className="flex min-h-0 min-w-0 flex-1 flex-col
                   md:ml-[76px] xl:ml-[248px]"
      >
        <Navbar
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main
          className="min-h-0 min-w-0 flex-1
                     overflow-y-auto overflow-x-hidden"
        >
          <div
            className="mx-auto w-full max-w-[1600px]
                       p-4 md:p-5 xl:p-6 2xl:p-8"
          >
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}