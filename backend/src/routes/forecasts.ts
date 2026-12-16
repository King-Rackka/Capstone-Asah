import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { dateField } from '../utils/validation.js';
import * as forecastsService from '../services/forecasts.service.js';
import { ok } from '../utils/response.js';

const router = Router();

export const forecastQuery = Joi.object({
  date: dateField.default(() => forecastsService.defaultForecastDate()),
});

// Hasil prediksi ditulis job batch DS (keputusan D5); backend hanya membaca.
router.get('/', requireAuth, requireRole('owner'), validate({ query: forecastQuery }), async (req, res) => {
  const q = req.validated!.query as { date: string };
  ok(res, { tanggal: q.date, prediksi: await forecastsService.listForecasts(q.date) });
});

export default router;
