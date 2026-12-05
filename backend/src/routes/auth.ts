import { Router } from 'express';
import Joi from 'joi';
import type { Response } from 'express';
import { rateLimit } from 'express-rate-limit';
import { requireAuth } from '../middleware/auth.js';
import { validate } from '../middleware/validate.js';
import * as authService from '../services/auth.service.js';
import { getEnv } from '../config/env.js';
import { ok } from '../utils/response.js';

const router = Router();

// S-03: brute force password staf dibatasi per IP; lembut untuk kasir normal.
const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: true,
  legacyHeaders: false,
  handler: (_req, res) => {
    res.status(429).json({
      success: false,
      error: {
        code: 'RATE_LIMITED',
        message: 'Terlalu banyak percobaan login. Coba lagi beberapa menit lagi.',
        details: [],
      },
    });
  },
});

const loginSchema = Joi.object({
  // tlds: false agar akun seed @madani.local dan TLD Indonesia nyata
  // (.co.id, .ac.id, .sch.id, .or.id) tetap diterima; format email tetap dicek.
  email: Joi.string().email({ tlds: false }).required(),
  password: Joi.string().min(8).max(72).required(),
});

const refreshSchema = Joi.object({
  refresh_token: Joi.string().allow('', null).optional(),
});

// Refresh token berpindah lewat cookie HttpOnly — tidak tersimpan skrip.
function setRefreshCookie(res: Response, token: string): void {
  const env = getEnv();
  res.cookie('madani_rt', token, {
    httpOnly: true,
    sameSite: 'lax',
    secure: env.NODE_ENV === 'production',
    path: '/api/v1/auth',
    maxAge: 7 * 24 * 60 * 60 * 1000,
  });
}

router.post('/login', authLimiter, validate({ body: loginSchema }), async (req, res) => {
  const body = req.validated!.body as { email: string; password: string };
  const result = await authService.login(body.email, body.password);
  setRefreshCookie(res, result.refresh_token);
  // Body tanpa refresh_token: token jangka panjang hanya berpindah via cookie.
  ok(res, {
    access_token: result.access_token,
    expires_in: result.expires_in,
    token_type: result.token_type,
    user: result.user,
  });
});

router.post('/refresh', authLimiter, validate({ body: refreshSchema }), async (req, res) => {
  const body = req.validated!.body as { refresh_token?: string };
  // Frontend baru mengandalkan cookie HttpOnly; body masih diterima agar
  // klien lama tetap berfungsi sampai semuanya ter-update.
  const token = body.refresh_token || req.cookies?.['madani_rt'];
  if (!token) {
    res.status(401).json({
      success: false,
      error: {
        code: 'UNAUTHORIZED',
        message: 'Refresh token tidak ditemukan',
        details: [],
      },
    });
    return;
  }
  const result = await authService.refresh(token);
  setRefreshCookie(res, result.refresh_token);
  ok(res, {
    access_token: result.access_token,
    expires_in: result.expires_in,
    token_type: result.token_type,
  });
});

router.get('/me', requireAuth, async (req, res) => {
  ok(res, await authService.me(req.auth!.id));
});

const passwordSchema = Joi.object({
  current_password: Joi.string().min(8).max(72).required(),
  new_password: Joi.string().min(8).max(72).invalid(Joi.ref('current_password')).required(),
});
router.patch('/password', requireAuth, authLimiter, validate({ body: passwordSchema }), async (req, res) => {
  const body = req.validated!.body as { current_password: string; new_password: string };
  ok(res, await authService.changePassword(req.auth!.id, body.current_password, body.new_password));
});
export default router;
