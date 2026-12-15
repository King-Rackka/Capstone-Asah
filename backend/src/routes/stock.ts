import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { dateField } from '../utils/validation.js';
import * as stockService from '../services/stock.service.js';
import { wibToday } from '../utils/wib.js';
import { ok } from '../utils/response.js';

const router = Router();

const KATEGORI_LOKASI = ['freezer', 'etalase', 'gudang'];

const stockInSchema = Joi.object({
  // Idempotensi batch: retry dengan client_ref sama tidak menggandakan stok.
  client_ref: Joi.string().uuid().required(),
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        qty: Joi.number().integer().min(1).max(999).required(),
        alokasi_perkedel: Joi.number().integer().min(1).max(999),
        total_potong: Joi.number().integer().min(1).max(9999),
      }),
    )
    .min(1)
    .required(),
  note: Joi.string().max(500).allow('', null),
});

const frySchema = Joi.object({
  // Idempotensi batch: retry dengan client_ref sama tidak menggandakan mutasi.
  client_ref: Joi.string().uuid().required(),
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        qty: Joi.number().integer().min(1).max(999).required(),
      }),
    )
    .min(1)
    .required(),
  note: Joi.string().max(500).allow('', null),
});

export const perkedelProductionSchema = frySchema
  .keys({
    items: Joi.array().items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        qty: Joi.number().integer().min(1).max(999).required(),
      }),
    ).length(1).required(),
    used_cut: Joi.number().integer().min(0).max(999).required(),
    used_left: Joi.number().integer().min(0).max(999).required(),
  })
  .custom((value, helpers) => {
    const total = value.used_cut + value.used_left;
    if (total === 0) return helpers.error('perkedel.totalKosong');
    if (total > 999) return helpers.error('perkedel.totalMaksimal');
    return value;
  })
  .messages({
    'perkedel.totalKosong': 'total bahan minimal 1',
    'perkedel.totalMaksimal': 'total bahan maksimal 999',
  });

export const correctionsBatchSchema = Joi.object({
  client_ref: Joi.string().uuid().required(),
  reason: Joi.string().trim().min(5).max(500).required(),
  items: Joi.array().items(Joi.object({
    product_id: Joi.string().uuid().required(),
    location: Joi.string().valid(...KATEGORI_LOKASI).required(),
    expected_qty: Joi.number().integer().min(0).max(2147483647).required(),
    actual_qty: Joi.number().integer().min(0).max(9999).required(),
  })).min(1).max(200).required(),
});

const thresholdsSchema = Joi.object({
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        location: Joi.string().valid(...KATEGORI_LOKASI).required(),
        min_stock: Joi.number().integer().min(0).max(9999).allow(null).required(),
      }),
    )
    .min(1)
    .required(),
});

const correctionsSchema = Joi.object({
  product_id: Joi.string().uuid().required(),
  location: Joi.string().valid(...KATEGORI_LOKASI).required(),
  qty: Joi.number().integer().min(1).max(999).required(),
  direction: Joi.string().valid('tambah', 'kurang').required(),
  reason: Joi.string().min(5).max(500).required(),
  opname_session_id: Joi.string().uuid(),
});

export const movementsQuery = Joi.object({
  from: dateField.default(() => wibToday()),
  to: dateField.default(() => wibToday()),
  type: Joi.string().valid('masuk', 'goreng', 'jual', 'alokasi_perkedel', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi'),
});

router.use(requireAuth);

// "Semua" role boleh melihat stok (matriks §9.2).
router.get('/', validate({ query: Joi.object({ location: Joi.string().valid(...KATEGORI_LOKASI) }) }), async (req, res) => {
  const query = req.validated!.query as { location?: string };
  ok(res, await stockService.stockByLocation(query.location));
});

router.post('/in', requireRole('staf_dapur', 'owner'), validate({ body: stockInSchema }), async (req, res) => {
  const body = req.validated!.body as { client_ref: string; items: Parameters<typeof stockService.stockIn>[1]; note?: string | null };
  ok(res, await stockService.stockIn(req.auth!.id, body.items, body.note || null, body.client_ref), 201);
});

router.post('/fry', requireRole('staf_dapur', 'owner'), validate({ body: frySchema }), async (req, res) => {
  const body = req.validated!.body as { client_ref: string; items: { product_id: string; qty: number }[]; note?: string | null };
  ok(res, await stockService.fry(req.auth!.id, body.items, body.note || null, body.client_ref), 201);
});

router.post('/perkedel-production', requireRole('staf_dapur', 'owner'), validate({ body: perkedelProductionSchema }), async (req, res) => {
  const body = req.validated!.body as { client_ref: string; items: { product_id: string; qty: number }[]; note?: string | null; used_cut: number; used_left: number };
  ok(res, await stockService.perkedelProduction(req.auth!.id, body.items, body.note || null, body.client_ref, body.used_cut, body.used_left), 201);
});

router.put('/thresholds', requireRole('owner'), validate({ body: thresholdsSchema }), async (req, res) => {
  const body = req.validated!.body as { items: { product_id: string; location: string; min_stock: number | null }[] };
  ok(res, await stockService.setThresholds(body.items));
});

router.post('/corrections', requireRole('owner'), validate({ body: correctionsSchema }), async (req, res) => {
  const body = req.validated!.body as { product_id: string; location: string; qty: number; direction: 'tambah' | 'kurang'; reason: string; opname_session_id?: string };
  ok(res, await stockService.corrections(req.auth!.id, body), 201);
});

router.post('/corrections-batch', requireRole('owner'), validate({ body: correctionsBatchSchema }), async (req, res) => {
  const body = req.validated!.body as Parameters<typeof stockService.correctionBatch>[1];
  ok(res, await stockService.correctionBatch(req.auth!.id, body), 201);
});

router.get('/production-balance', requireRole('owner', 'staf_dapur'), async (_req, res) => {
  ok(res, await stockService.productionBalance());
});

router.get('/production-allocations', requireRole('owner', 'staf_dapur'), async (_req, res) => {
  ok(res, await stockService.productionAllocations());
});

router.get('/movements', requireRole('owner'), validate({ query: movementsQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; type?: string };
  ok(res, await stockService.movements(query.from, query.to, query.type));
});

export default router;
