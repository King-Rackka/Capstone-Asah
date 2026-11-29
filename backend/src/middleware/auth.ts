import type { NextFunction, Request, Response } from 'express';
import { AppError } from '../lib/errors.js';
import { supabaseAdmin, supabaseAuth } from '../lib/supabase.js';

export type AuthRole = 'staf_dapur' | 'kasir' | 'owner';

export interface AuthUser {
  id: string;
  nama: string;
  role: AuthRole;
}

declare global {
  namespace Express {
    interface Request {
      auth?: AuthUser;
    }
  }
}

// Token diverifikasi ke Supabase Auth (signature dicek server Auth, bukan
// decode lokal), lalu role selalu dibaca dari profiles supaya perubahan role
// dan penonaktifan akun langsung berlaku.
export async function requireAuth(req: Request, _res: Response, next: NextFunction): Promise<void> {
  try {
    const header = req.headers.authorization;
    if (!header || !header.startsWith('Bearer ')) {
      throw new AppError('UNAUTHORIZED', 'Token tidak ada');
    }
    const token = header.slice('Bearer '.length).trim();

    const { data: userData, error: userErr } = await supabaseAuth().auth.getUser(token);
    if (userErr || !userData.user) {
      throw new AppError('UNAUTHORIZED', 'Token tidak valid atau kedaluwarsa');
    }

    const { data: profile, error: profileErr } = await supabaseAdmin()
      .from('profiles')
      .select('id, nama, role, is_active')
      .eq('id', userData.user.id)
      .maybeSingle();
    if (profileErr) throw profileErr;
    if (!profile) {
      throw new AppError('UNAUTHORIZED', 'Profil tidak ditemukan');
    }

    const typed = profile as { id: string; nama: string; role: AuthRole; is_active: boolean };
    if (!typed.is_active) {
      throw new AppError('UNAUTHORIZED', 'Akun dinonaktifkan');
    }

    req.auth = { id: typed.id, nama: typed.nama, role: typed.role };
    next();
  } catch (err) {
    next(err);
  }
}
