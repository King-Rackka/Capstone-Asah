import { Link } from 'react-router-dom'

export default function DashboardPage() {
  return (
    <div className="min-h-screen bg-gray-100 p-6">
      <h1 className="text-3xl font-bold">
        Dashboard Madani
      </h1>

      <p className="mt-2 text-gray-500">
        Routing berhasil dijalankan.
      </p>

      <Link
        to="/login"
        className="mt-5 inline-block text-red-600"
      >
        Kembali ke Login
      </Link>
    </div>
  )
}