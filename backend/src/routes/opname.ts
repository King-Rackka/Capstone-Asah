import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as opnameService from '../services/opname.service.js';
import { ok } from '../utils/response.js';

const router = Router();

router.use(requireAuth, requireRole('owner'));

const fillSchema = Joi.object({
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        location: Joi.string().valid('freezer', 'etalase', 'gudang').required(),
        physical_qty: Joi.number().integer().min(0).max(9999).required(),
      }),
    )
    .min(1)
    .required(),
});

const idSchema = Joi.object({
  id: Joi.string().uuid().required(),
});

router.post('/', async (req, res) => {
  ok(res, await opnameService.openOpname(req.auth!.id), 201);
});

router.get('/:id', validate({ params: idSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  ok(res, await opnameService.getOpname(params.id));
});

router.put('/:id', validate({ params: idSchema, body: fillSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { items: opnameService.OpnameFillItem[] };
  ok(res, await opnameService.fillOpname(params.id, body.items, req.auth!.id));
});

router.post('/:id/lock', validate({ params: idSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  ok(res, await opnameService.lockOpname(req.auth!.id, params.id));
});

export default router;
