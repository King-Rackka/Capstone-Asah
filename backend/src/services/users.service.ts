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

  if (patch.role !== undefined || patch.is_active === false) {
    const target = await getTarget(id);
    if ((target.role === 'owner' && (patch.is_active === false || (patch.role !== undefined && patch.role !== 'owner'))) || (id === actorId && patch.role !== undefined && patch.role !== target.role)) {
      throw new AppError('FORBIDDEN', 'Peran atau status akun Owner dilindungi');
    }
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

async function getTarget(id: string): Promise<ProfileRow> {
  const { data, error } = await supabaseAdmin().from('profiles').select('id,nama,role,is_active').eq('id', id).maybeSingle();
  if (error) throw error;
  if (!data) throw new AppError('NOT_FOUND', 'Pengguna tidak ditemukan');
  return data as ProfileRow;
}
async function assertEmployee(id: string, actorId: string) {
  const target = await getTarget(id);
  if (id === actorId || target.role === 'owner') throw new AppError('FORBIDDEN', 'Akun Owner atau akun sendiri tidak dapat diproses');
}
export async function resetPassword(id: string, password: string, actorId: string) {
  await assertEmployee(id, actorId);
  const { error } = await supabaseAdmin().auth.admin.updateUserById(id, { password });
  if (error) throw new AppError('VALIDATION_ERROR', error.message);
  return { updated: true };
}
export async function deleteUser(id: string, actorId: string) {
  await assertEmployee(id, actorId);
  const admin = supabaseAdmin();
  const references = [
    ['closing_sessions','opened_by'], ['closing_sessions','closed_by'],
    ['transactions','kasir_id'], ['transactions','cancelled_by'],
    ['opname_sessions','opened_by'], ['opname_sessions','locked_by'],
    ['stock_movements','created_by'], ['chat_logs','user_id'], ['reviews','created_by'],
  ] as const;
  for (const [table, column] of references) {
    const { count, error } = await admin.from(table).select('*', { count: 'exact', head: true }).eq(column, id);
    if (error) throw error;
    if (count === null) throw new AppError('INTERNAL_ERROR', 'Riwayat pengguna tidak dapat diperiksa');
    if (count > 0) throw new AppError('USER_HAS_HISTORY', 'Pengguna memiliki riwayat. Silakan nonaktifkan akun.');
  }
  await assertEmployee(id, actorId);
  const { error } = await admin.auth.admin.deleteUser(id);
  if (error) throw new AppError('INTERNAL_ERROR', 'Penghapusan gagal. Periksa relasi pengguna atau nonaktifkan akun.');
  return { deleted: true };
}