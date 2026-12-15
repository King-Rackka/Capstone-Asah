import { Router } from 'express';
import Joi from 'joi';
import { verifyInternalToken } from '../middleware/internalToken.js';
import { validate } from '../middleware/validate.js';
import * as internalService from '../services/internal.service.js';
import { wibToday } from '../utils/wib.js';
import { ok } from '../utils/response.js';

const router = Router();

// Endpoint internal: hanya AI service dengan INTERNAL_SERVICE_TOKEN.
// Tidak pernah diakses frontend (keputusan D3).
router.use(verifyInternalToken);

router.get('/stock-summary', async (_req, res) => {
  ok(res, await internalService.stockSummary());
});

export const salesSummaryQuery = Joi.object({
  date: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/).default(() => wibToday()),
});

router.get(
  '/sales-summary',
  validate({ query: salesSummaryQuery }),
  async (req, res) => {
    const query = req.validated!.query as { date: string };
    ok(res, await internalService.salesSummary(query.date));
  },
);

export default router;
