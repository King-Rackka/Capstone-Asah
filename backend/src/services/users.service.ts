import { AppError } from '../lib/errors.js';
import { supabaseAdmin } from '../lib/supabase.js';
import type { AuthRole } from '../middleware/auth.js';

export interface ProfileRow {
  id: string;
  nama: string;
  role: AuthRole;
  is_active: boolean;
  email?: string | null;
}

export async function listUsers(): Promise<ProfileRow[]> {
  const admin = supabaseAdmin();

  const { data: profiles, error } = await admin
    .from('profiles')
    .select('id, nama, role, is_active, created_at')
    .order('created_at');
  if (error) throw error;

  const emailById = new Map<string, string | null>();
  for (let page = 1; ; page += 1) {
    const { data, error: listErr } = await admin.auth.admin.listUsers({ page, perPage: 200 });
    if (listErr) throw listErr;
    for (const user of data.users) emailById.set(user.id, user.email ?? null);
    if (data.users.length < 200) break;
  }

  return (profiles ?? []).map((p) => {
    const row = p as Omit<ProfileRow, 'email'>;
    return { ...row, role: row.role as AuthRole, email: emailById.get(row.id) ?? null };
  });
}

export async function createUser(input: {
  email: string;
  password: string;
  nama: string;
  role: AuthRole;
}): Promise<ProfileRow> {
  const admin = supabaseAdmin();

  const { data, error } = await admin.auth.admin.createUser({
    email: input.email,
    password: input.password,
    email_confirm: true,
    user_metadata: { nama: input.nama },
  });
  if (error || !data?.user) {
    throw new AppError('VALIDATION_ERROR', error?.message ?? 'Gagal membuat akun');
  }

  const { data: profile, error: profileErr } = await admin
    .from('profiles')
    .insert({ id: data.user.id, nama: input.nama, role: input.role })
    .select('id, nama, role, is_active, created_at')
    .single();
  if (profileErr) {
    // Kompensasi: jangan tinggalkan akun auth tanpa profil.
    await admin.auth.admin.deleteUser(data.user.id).catch(() => undefined);
    throw profileErr;
  }

  const row = profile as Omit<ProfileRow, 'email'>;
  return { ...row, role: row.role as AuthRole, email: input.email };
}

export async function updateUser(
  id: string,
  patch: { nama?: string; role?: AuthRole; is_active?: boolean },
  actorId: string,
): Promise<ProfileRow> {
  if (Object.keys(patch).length === 0) {
    throw new AppError('VALIDATION_ERROR', 'Tidak ada perubahan yang dikirim');
  }
  if (patch.is_active === false && id === actorId) {
    throw new AppError('VALIDATION_ERROR', 'Tidak bisa menonaktifkan akun sendiri');
  }

  const { data, error } = await supabaseAdmin()
    .from('profiles')
    .update(patch)
    .eq('id', id)
    .select('id, nama, role, is_active')
    .maybeSingle();
  if (error) throw error;
  if (!data) throw new AppError('NOT_FOUND', 'User tidak ditemukan');

  const row = data as Omit<ProfileRow, 'email'>;
  return { ...row, role: row.role as AuthRole };
}
