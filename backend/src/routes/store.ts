import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as storeService from '../services/store.service.js';
import { ok } from '../utils/response.js';

const router = Router();

router.use(requireAuth, requireRole('kasir', 'owner'));

const openSchema = Joi.object({
  note: Joi.string().min(1).max(500).allow('', null),
});

const reopenSchema = Joi.object({
  note: Joi.string().min(5).max(500).required(),
});

const itemSchema = (qtyField: string) =>
  Joi.object({
    product_id: Joi.string().uuid().required(),
    [qtyField]: Joi.number().integer().min(1).max(999).required(),
  });

const closeSchema = Joi.object({
  sisa_etalase: Joi.array().items(itemSchema('qty_sisa')).max(50).default([]),
  hasil_perkedel: Joi.array().items(itemSchema('qty_hasil')).max(50).default([]),
  note: Joi.string().max(500).allow('', null),
});

router.post('/open', validate({ body: openSchema }), async (req, res) => {
  const body = req.validated!.body as { note?: string | null };
  ok(res, await storeService.openStore(req.auth!.id, body.note || null), 201);
});

router.post('/close', validate({ body: closeSchema }), async (req, res) => {
  const body = req.validated!.body as {
    sisa_etalase: { product_id: string; qty_sisa: number }[];
    hasil_perkedel: { product_id: string; qty_hasil: number }[];
    note?: string | null;
  };
  ok(res, await storeService.closeStore(req.auth!.id, body.sisa_etalase, body.hasil_perkedel, body.note || null));
});

router.post('/reopen', validate({ body: reopenSchema }), async (req, res) => {
  const body = req.validated!.body as { note: string };
  ok(res, await storeService.openStore(req.auth!.id, body.note), 201);
});

router.get('/current', async (_req, res) => {
  ok(res, await storeService.currentSession());
});

router.get('/closing-items', async (_req, res) => {
  ok(res, { items: await storeService.closingItems() });
});

export default router;
