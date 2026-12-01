import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { getEnv } from '../config/env.js';
import * as reportsService from '../services/reports.service.js';
import { assertKasirHanyaHariIni, wibToday } from '../utils/wib.js';
import { ok } from '../utils/response.js';

const router = Router();

const dateField = Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/);

const dailyQuery = Joi.object({
  date: dateField.default(wibToday()),
  include_dummy: Joi.string().valid('true', 'false'),
});

const rangeQuery = Joi.object({
  from: dateField.default(wibToday()),
  to: dateField.default(wibToday()),
  include_dummy: Joi.string().valid('true', 'false'),
});

function resolveIncludeDummy(raw: unknown): boolean {
  return reportsService.parseIncludeDummy(raw, getEnv().INCLUDE_DUMMY_DATA);
}

router.use(requireAuth);

router.get('/daily', requireRole('owner'), validate({ query: dailyQuery }), async (req, res) => {
  const query = req.validated!.query as { date: string; include_dummy?: string };
  ok(res, await reportsService.dailyReport(query.date, resolveIncludeDummy(query.include_dummy)));
});

router.get('/hourly', requireRole('owner'), validate({ query: rangeQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; include_dummy?: string };
  if (query.from > query.to) {
    res.status(400).json({
      success: false,
      error: { code: 'VALIDATION_ERROR', message: 'from tidak boleh setelah to', details: [] },
    });
    return;
  }
  ok(res, await reportsService.hourlyReport(query.from, query.to, resolveIncludeDummy(query.include_dummy)));
});

router.get('/losses', requireRole('owner'), validate({ query: rangeQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; include_dummy?: string };
  ok(res, await reportsService.lossesReport(query.from, query.to, resolveIncludeDummy(query.include_dummy)));
});

router.get(
  '/cancellations',
  requireRole('kasir', 'owner'),
  validate({ query: rangeQuery }),
  async (req, res) => {
    const query = req.validated!.query as { from: string; to: string; include_dummy?: string };
    assertKasirHanyaHariIni(req.auth!.role, query.from);
    assertKasirHanyaHariIni(req.auth!.role, query.to);
    ok(res, await reportsService.cancellationsReport(query.from, query.to, resolveIncludeDummy(query.include_dummy)));
  },
);

export default router;
