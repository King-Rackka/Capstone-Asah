import { Router } from 'express';
import { supabaseAdmin } from '../lib/supabase.js';
import { ok } from '../utils/response.js';

const router = Router();

router.get('/', async (_req, res) => {
  let db: 'up' | 'down' = 'down';
  try {
    const { error } = await supabaseAdmin()
      .from('profiles')
      .select('id', { count: 'exact', head: true });
    if (!error) db = 'up';
  } catch {
    db = 'down';
  }
  ok(res, { status: 'ok', db });
});

export default router;
