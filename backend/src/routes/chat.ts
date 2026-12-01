import { Router } from 'express';
import Joi from 'joi';
import { requireAuth } from '../middleware/auth.js';
import { requireRole } from '../middleware/requireRole.js';
import { validate } from '../middleware/validate.js';
import { aiFetch } from '../lib/aiClient.js';
import * as chatService from '../services/chat.service.js';
import { ok } from '../utils/response.js';

const router = Router();

const chatSchema = Joi.object({
  // 1-2000 karakter setelah trim (kontrak POST /chat).
  text: Joi.string().trim().min(1).max(2000).required(),
});

const logsQuery = Joi.object({
  from: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/).default(chatServiceToday()),
  to: Joi.string().pattern(/^\d{4}-\d{2}-\d{2}$/).default(chatServiceToday()),
  source: Joi.string().valid('database', 'rag', 'fallback', 'out_of_scope', 'keluhan'),
  intent: Joi.string().valid('cek_stok_potongan', 'cek_omzet', 'tanya_sop', 'keluhan', 'out_of_scope'),
});

function chatServiceToday(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date());
}

// Kontrak: hanya owner yang memakai chatbot; MVP /chat hanya role owner.
router.post('/chat', requireRole('owner'), validate({ body: chatSchema }), async (req, res) => {
  const body = req.validated!.body as { text: string };
  ok(res, await chatService.ask(req.auth!.id, body.text, aiFetch));
});

router.get('/chat-logs', requireRole('owner'), validate({ query: logsQuery }), async (req, res) => {
  const query = req.validated!.query as { from: string; to: string; source?: string; intent?: string };
  ok(res, await chatService.listChatLogs(query.from, query.to, query.source, query.intent));
});

export default router;
