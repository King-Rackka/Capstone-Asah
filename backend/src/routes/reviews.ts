import { Router } from 'express';
import Joi from 'joi';
import { rateLimit } from 'express-rate-limit';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { dateField } from '../utils/validation.js';
import { aiFetch } from '../lib/aiClient.js';
import * as reviewsService from '../services/reviews.service.js';
import { assertKasirHanyaHariIni, wibToday } from '../utils/wib.js';
import { ok } from '../utils/response.js';

const router = Router();

// S-E: review memicu panggilan analisis AI — dibatasi per IP.
const reviewsLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 30,
  standardHeaders: true,
  legacyHeaders: false,
  handler: (_req, res) => {
    res.status(429).json({
      success: false,
      error: {
        code: 'RATE_LIMITED',
        message: 'Terlalu banyak ulasan dikirim. Coba lagi beberapa menit lagi.',
        details: [],
      },
    });
  },
});

const createSchema = Joi.object({
  isi: Joi.string().trim().min(1).max(1000).required(),
});

export const listQuery = Joi.object({
  from: dateField.default(() => wibToday()),
  to: dateField.default(() => wibToday()),
  sentiment: Joi.string().valid('positif', 'negatif'),
});

router.use(requireAuth, requireRole('kasir', 'owner'));

// Alur C5: simpan dulu, label kemudian; bila AI gagal review tetap tersimpan.
router.post('/', reviewsLimiter, validate({ body: createSchema }), async (req, res) => {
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
