import { Router } from 'express';
import Joi from 'joi';
import { rateLimit } from 'express-rate-limit';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { dateField } from '../utils/validation.js';
import { aiFetch } from '../lib/aiClient.js';
import * as chatService from '../services/chat.service.js';
import { ok } from '../utils/response.js';

const router = Router();

// S-E: panggilan chat menghabiskan kuota AI provider — dibatasi per IP.
const chatLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 30,
  standardHeaders: true,
  legacyHeaders: false,
  handler: (_req, res) => {
    res.status(429).json({
      success: false,
      error: {
        code: 'RATE_LIMITED',
        message: 'Terlalu banyak pertanyaan. Coba lagi beberapa menit lagi.',
        details: [],
      },
    });
  },
});

const chatSchema = Joi.object({
  // 1-2000 karakter setelah trim (kontrak POST /chat).
  text: Joi.string().trim().min(1).max(2000).required(),
});

const logsQuery = Joi.object({
  from: dateField.default(chatServiceToday()),
  to: dateField.default(chatServiceToday()),
  source: Joi.string().valid('database', 'rag', 'fallback', 'out_of_scope', 'keluhan'),
  intent: Joi.string().valid('cek_stok_potongan', 'cek_omzet', 'tanya_sop', 'keluhan', 'out_of_scope'),
});

function chatServiceToday(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date());
}

// Router di-mount TANPA prefix di index.ts agar path sesuai kontrak:
// POST /api/v1/chat dan GET /api/v1/chat-logs.
// Middleware inline per route (bukan router.use) agar tidak menyaring
// request dari router lain yang melewati mount point ini.

// Kontrak: hanya owner yang memakai chatbot; MVP /chat hanya role owner.
router.post('/chat', requireAuth, requireRole('owner'), chatLimiter, validate({ body: chatSchema }), async (req, res) => {
  const body = req.validated!.body as { text: string };
  ok(res, await chatService.ask(req.auth!.id, body.text, aiFetch));
});

router.get('/chat-logs', requireAuth, requireRole('owner'), validate({ query: logsQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; source?: string; intent?: string };
  ok(res, await chatService.listChatLogs(query.from, query.to, query.source, query.intent));
});

export default router;
