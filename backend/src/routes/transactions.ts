import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { dateField } from '../utils/validation.js';
import * as transactionsService from '../services/transactions.service.js';
import { ok } from '../utils/response.js';

const router = Router();

const createSchema = Joi.object({
  client_ref: Joi.string().uuid().required(),
  total_confirm: Joi.number().precision(2).min(0).required(),
  channel: Joi.string().valid('offline', 'whatsapp', 'ojol').required(),
  payment_method: Joi.string().valid('tunai', 'qr').required(),
  items: Joi.array()
    .items(
      Joi.object({
        product_id: Joi.string().uuid().required(),
        qty: Joi.number().integer().min(1).max(99).required(),
      }),
    )
    .min(1)
    .max(50)
    .required(),
  note: Joi.string().max(500).allow('', null),
});

const voidSchema = Joi.object({
  reason_code: Joi.string()
    .valid('salah_input', 'pelanggan_batal', 'ojol_batal', 'stok_habis', 'lainnya')
    .required(),
  reason: Joi.string().min(5).max(500).required(),
});

const paymentSchema = Joi.object({
  result: Joi.string().valid('paid', 'failed').required(),
  switch_to_cash: Joi.boolean().default(false),
});

const cancelOjolSchema = Joi.object({
  reason: Joi.string().min(5).max(500).required(),
  platform: Joi.string().max(50).allow('', null),
});

const listQuerySchema = Joi.object({
  date: dateField.required(),
});

const idSchema = Joi.object({
  id: Joi.string().uuid().required(),
});

router.use(requireAuth, requireRole('kasir', 'owner'));

router.post('/', validate({ body: createSchema }), async (req, res) => {
  const body = req.validated!.body as transactionsService.CreateTransactionInput;
  const result = await transactionsService.createTransaction(req.auth!.id, body);
  ok(res, result, result.deduplicated ? 200 : 201);
});

router.get('/', validate({ query: listQuerySchema }), async (req, res) => {
  const query = req.validated!.query as { date: string };
  ok(res, await transactionsService.listByDate(req.auth!.role, query.date));
});

router.post('/:id/void', validate({ params: idSchema, body: voidSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { reason_code: string; reason: string };
  ok(res, await transactionsService.voidTransaction(req.auth!.id, params.id, body.reason_code, body.reason));
});

router.patch('/:id/payment', validate({ params: idSchema, body: paymentSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { result: 'paid' | 'failed'; switch_to_cash: boolean };
  ok(res, await transactionsService.settlePayment(req.auth!.id, params.id, body.result, body.switch_to_cash));
});

router.patch('/:id/loss-settled', requireRole('owner'), validate({ params: idSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  ok(res, await transactionsService.markLossSettled(params.id));
});

router.post('/:id/cancel-ojol', validate({ params: idSchema, body: cancelOjolSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { reason: string; platform: string | null };
  ok(res, await transactionsService.cancelOjolOrder(req.auth!.id, params.id, body.reason, body.platform || null));
});

export default router;
