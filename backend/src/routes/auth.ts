import { Router } from 'express';
import Joi from 'joi';
import { rateLimit } from 'express-rate-limit';
import { requireAuth } from '../middleware/auth.js';
import { validate } from '../middleware/validate.js';
import * as authService from '../services/auth.service.js';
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
  refresh_token: Joi.string().required(),
});

router.post('/login', authLimiter, validate({ body: loginSchema }), async (req, res) => {
  const body = req.validated!.body as { email: string; password: string };
  ok(res, await authService.login(body.email, body.password));
});

router.post('/refresh', authLimiter, validate({ body: refreshSchema }), async (req, res) => {
  const body = req.validated!.body as { refresh_token: string };
  ok(res, await authService.refresh(body.refresh_token));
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