// Akun seed untuk impor DS-03 (lihat docs/database-schema.md 9.6).
// Jalankan: SEED_PASSWORD=... node backend/supabase/seed/seed_users.mjs
// Butuh SUPABASE_URL, SUPABASE_SERVICE_KEY, SEED_PASSWORD di environment.
// Butuh dependency: @supabase/supabase-js (ditambahkan saat FS-04 menyiapkan backend).

import { createClient } from '@supabase/supabase-js';

const url = process.env.SUPABASE_URL;
const serviceKey = process.env.SUPABASE_SERVICE_KEY;
const password = process.env.SEED_PASSWORD;

if (!url || !serviceKey || !password) {
  console.error('Butuh SUPABASE_URL, SUPABASE_SERVICE_KEY, dan SEED_PASSWORD di environment.');
  process.exit(1);
}

const supabase = createClient(url, serviceKey, { auth: { persistSession: false } });

const users = [
  { email: 'kasir-seed@madani.local', nama: 'Kasir Seed', role: 'kasir' },
  { email: 'staf_dapur-seed@madani.local', nama: 'Staf Dapur Seed', role: 'staf_dapur' },
  { email: 'owner-seed@madani.local', nama: 'Owner Seed', role: 'owner' },
];

async function findUserIdByEmail(email) {
  for (let page = 1; ; page += 1) {
    const { data, error } = await supabase.auth.admin.listUsers({ page, perPage: 200 });
    if (error) throw error;
    const found = data.users.find((u) => u.email === email);
    if (found) return found.id;
    if (data.users.length < 200) return null;
  }
}

for (const user of users) {
  let id;
  const { data, error } = await supabase.auth.admin.createUser({
    email: user.email,
    password,
    email_confirm: true,
    user_metadata: { nama: user.nama },
  });

  if (error) {
    id = await findUserIdByEmail(user.email);
    if (!id) {
      console.error(`Gagal membuat ${user.email}: ${error.message}`);
      process.exitCode = 1;
      continue;
    }
    console.log(`${user.email} sudah ada, memakai akun itu.`);
  } else {
    id = data.user.id;
  }

  const { error: profileError } = await supabase
    .from('profiles')
    .upsert({ id, nama: user.nama, role: user.role, is_active: true });

  if (profileError) {
    console.error(`Gagal menulis profiles untuk ${user.email}: ${profileError.message}`);
    process.exitCode = 1;
    continue;
  }

  console.log(`Siap: ${user.email} (${user.role})`);
}

console.log('Selesai. Ingat: nonaktifkan akun seed sebelum demo ke mitra; akun yang sudah punya riwayat tidak bisa dihapus.');
