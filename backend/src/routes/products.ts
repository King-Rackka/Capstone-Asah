import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import * as productsService from '../services/products.service.js';
import { ok } from '../utils/response.js';

const router = Router();

// Semua endpoint produk butuh auth; tulis hanya owner.
router.use(requireAuth);

const KATEGORI = ['potongan_ayam', 'paket', 'nasi', 'perkedel', 'minuman', 'es_krim', 'lainnya'];
const UNIT = ['potong', 'porsi', 'buah', 'gelas', 'botol', 'paket'];

const createSchema = Joi.object({
  nama: Joi.string().min(1).max(80).required(),
  kategori: Joi.string().valid(...KATEGORI).required(),
  unit: Joi.string().valid(...UNIT).required(),
  harga: Joi.number().min(0).precision(2).required(),
  track_stock: Joi.boolean().default(true),
});

const updateSchema = Joi.object({
  nama: Joi.string().min(1).max(80),
  kategori: Joi.string().valid(...KATEGORI),
  unit: Joi.string().valid(...UNIT),
  harga: Joi.number().min(0).precision(2),
  is_active: Joi.boolean(),
  track_stock: Joi.boolean(),
}).min(1);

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

const listQuerySchema = Joi.object({
  include_inactive: Joi.string().valid('true', 'false'),
});

interface CreateProductBody {
  nama: string;
  kategori: string;
  unit: string;
  harga: number;
  track_stock: boolean;
}

router.get('/', validate({ query: listQuerySchema }), async (req, res) => {
  const query = req.validated!.query as { include_inactive?: string };
  const includeInactive = req.auth!.role === 'owner' && query.include_inactive === 'true';
  ok(res, await productsService.listProducts(includeInactive));
});

router.post('/', requireAuth, requireRole('owner'), validate({ body: createSchema }), async (req, res) => {
  const body = req.validated!.body as CreateProductBody;
  ok(res, await productsService.createProduct(body), 201);
});

router.put('/:id', requireAuth, requireRole('owner'), validate({ params: idSchema, body: updateSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  const body = req.validated!.body as { nama?: string; kategori?: string; unit?: string; harga?: number; is_active?: boolean; track_stock?: boolean };
  ok(res, await productsService.updateProduct(params.id, body));
});

router.delete('/:id', requireAuth, requireRole('owner'), validate({ params: idSchema }), async (req, res) => {
  const params = req.validated!.params as { id: string };
  ok(res, await productsService.deleteProduct(params.id));
});

export default router;
