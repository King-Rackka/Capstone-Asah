import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as usersService from '../services/users.service.js';
import { ok } from '../utils/response.js';

const router = Router();

router.use(requireAuth, requireRole('owner'));

const createSchema = Joi.object({
  email: Joi.string().email().required(),
  password: Joi.string().min(8).max(72).required(),
  nama: Joi.string().min(1).max(80).required(),
  role: Joi.string().valid('staf_dapur', 'kasir', 'owner').required(),
});

const patchSchema = Joi.object({
  nama: Joi.string().min(1).max(80),
  role: Joi.string().valid('staf_dapur', 'kasir', 'owner'),
  is_active: Joi.boolean(),
}).min(1);

const idSchema = Joi.object({
  id: Joi.string().uuid().required(),
});

router.get('/', async (_req, res) => {
  ok(res, await usersService.listUsers());
});

router.post('/', validate({ body: createSchema }), async (req, res) => {
  const body = req.validated!.body as {
    email: string;
    password: string;
    nama: string;
    role: 'staf_dapur' | 'kasir' | 'owner';
  };
  ok(res, await usersService.createUser(body), 201);
});

router.patch('/:id', validate({ params: idSchema, body: patchSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as {
    nama?: string;
    role?: 'staf_dapur' | 'kasir' | 'owner';
    is_active?: boolean;
  };
  ok(res, await usersService.updateUser(params.id, body, req.auth!.id));
});

router.patch('/:id/password', validate({ params: idSchema, body: Joi.object({ password: Joi.string().min(8).max(72).required() }) }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  const { password } = req.validated!.body as { password: string };
  ok(res, await usersService.resetPassword(id, password, req.auth!.id));
});
router.delete('/:id', validate({ params: idSchema }), async (req, res) => {
  const { id } = req.validated!.params as { id: string };
  ok(res, await usersService.deleteUser(id, req.auth!.id));
});
export default router;