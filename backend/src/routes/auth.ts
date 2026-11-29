import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { validate } from '../middleware/validate.js';
import * as authService from '../services/auth.service.js';
import { ok } from '../utils/response.js';

const router = Router();

const loginSchema = Joi.object({
  email: Joi.string().email().required(),
  password: Joi.string().min(8).max(72).required(),
});

const refreshSchema = Joi.object({
  refresh_token: Joi.string().required(),
});

router.post('/login', validate({ body: loginSchema }), async (req, res) => {
  const body = req.validated!.body as { email: string; password: string };
  ok(res, await authService.login(body.email, body.password));
});

router.post('/refresh', validate({ body: refreshSchema }), async (req, res) => {
  const body = req.validated!.body as { refresh_token: string };
  ok(res, await authService.refresh(body.refresh_token));
});

router.get('/me', requireAuth, async (req, res) => {
  ok(res, await authService.me(req.auth!.id));
});

export default router;
