import { Router } from 'express';
import { requireAuth } from '../middleware/auth.js';
import { getNotifications } from '../services/notifications.service.js';
import { ok } from '../utils/response.js';

const router = Router();

router.use(requireAuth);

router.get('/', async (req, res) => {
  ok(res, await getNotifications(req.auth!.role));
});

export default router;
