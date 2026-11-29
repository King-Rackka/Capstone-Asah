import { Link } from 'react-router-dom'

export default function LoginPage() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gray-100">
      <h1 className="text-3xl font-bold text-red-600">
        Madani POS
      </h1>

      <p className="mt-2 text-gray-500">
        Halaman Login
      </p>

      <Link
        to="/dashboard"
        className="mt-5 rounded-lg bg-red-600 px-6 py-3 text-white"
      >
        Test Dashboard
      </Link>
    </div>
  )
}