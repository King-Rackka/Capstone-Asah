import { Router } from 'express';
import { requireAuth } from '../middleware/auth.js';
import { supabaseAdmin } from '../lib/supabase.js';
import { ok } from '../utils/response.js';

const router = Router();

router.get('/', requireAuth, async (_req, res) => {
  const { data, error } = await supabaseAdmin()
    .from('v_paket_availability')
    .select('paket_product_id, paket_nama, available, komponen_penghambat');
  if (error) throw error;
  ok(res, data ?? []);
});

export default router;
