/**
 * Entry point Vercel Functions untuk backend Express.
 *
 * Project memakai rootDirectory `backend/` dan rewrite di `vercel.json`:
 * setiap request /api/* diteruskan ke fungsi ini dengan path asli dibawa
 * lewat query `original=/api/...`, sedangkan query pemanggil tetap ikut.
 * Vercel Functions di repo ini tidak mendukung catch-all multi-segmen
 * (`[...path]` hanya cocok satu segmen), jadi pola rewrite ini yang dipakai.
 *
 * Catatan perilaku Vercel Node runtime:
 * - Body JSON sudah di-parse oleh runtime; set `_body` agar `express.json()`
 *   tidak membaca ulang stream yang sudah habis.
 * - URL dinormalisasi ke prefix `/api/v1` bila runtime/pemanggil tidak
 *   membawanya, supaya router Express tetap sama dengan `app.ts`.
 */
import type { IncomingMessage, ServerResponse } from 'node:http';

import { createApp } from '../src/app.js';
import { resolveRequestUrl } from './url.js';

const app = createApp();

type VercelRequest = IncomingMessage & { body?: unknown; _body?: boolean };

export default function handler(req: VercelRequest, res: ServerResponse): void {
  if (req.body !== undefined) req._body = true;

  req.url = resolveRequestUrl(req.url ?? '/');

  (app as unknown as (request: IncomingMessage, response: ServerResponse) => void)(req, res);
}
