import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { aiFetch } from '../lib/aiClient.js';
import * as reviewsService from '../services/reviews.service.js';
import { assertKasirHanyaHariIni, wibToday } from '../utils/wib.js';
import { ok } from '../utils/response.js';

const router = Router();

const createSchema = Joi.object({
  isi: Joi.string().trim().min(1).max(1000).required(),
});

const listQuery = Joi.object({
  from: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/).default(wibToday()),
  to: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/).default(wibToday()),
  sentiment: Joi.string().valid('positif', 'negatif'),
});

router.use(requireAuth, requireRole('kasir', 'owner'));

// Alur C5: simpan dulu, label kemudian; bila AI gagal review tetap tersimpan.
router.post('/', validate({ body: createSchema }), async (req, res) => {
  const body = req.validated!.body as { isi: string };
  ok(res, await reviewsService.createReview(req.auth!.id, body.isi, aiFetch), 201);
});

router.get('/', validate({ query: listQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; sentiment?: string };
  assertKasirHanyaHariIni(req.auth!.role, query.from);
  assertKasirHanyaHariIni(req.auth!.role, query.to);
  ok(res, await reviewsService.listReviews(req.auth!.role, query.from, query.to, query.sentiment));
});

export default router;
