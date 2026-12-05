import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as productsService from '../services/products.service.js';
import { ok } from '../utils/response.js';

const router = Router();

const resepSchema = Joi.object({
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        qty: Joi.number().integer().min(1).max(99).required(),
      }),
    )
    .min(1)
    .required(),
});

const idSchema = Joi.object({
  id: Joi.string().uuid().required(),
});

// Kontrak: PUT /paket/:id/items — ganti seluruh resep paket (owner).
router.put('/:id/items', requireAuth, requireRole('owner'), validate({ params: idSchema, body: resepSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { items: { product_id: string; qty: number }[] };
  ok(res, await productsService.replaceResep(params.id, body.items));
});

export default router;
