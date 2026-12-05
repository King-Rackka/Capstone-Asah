import { createHash, timingSafeEqual } from 'node:crypto';
import type { NextFunction, Request, Response } from 'express';
import { AppError } from '../lib/errors.js';
import { getEnv } from '../config/env.js';

// Auth antar-service (system-design.md): AI service memanggil /internal/*
// dengan `Authorization: Bearer <INTERNAL_SERVICE_TOKEN>`.
// F-06: kedua token di-hash SHA-256 dulu lalu dibandingkan timing-safe —
// panjang token tidak lagi bocor lewat waktu respons.
function hashToken(token: string): Buffer {
  return createHash('sha256').update(token, 'utf8').digest();
}

export function verifyInternalToken(req: Request, _res: Response, next: NextFunction): void {
  const env = getEnv();
  const header = req.headers.authorization;
  const provided = header && header.startsWith('Bearer ') ? header.slice('Bearer '.length).trim() : '';

  if (env.INTERNAL_SERVICE_TOKEN.length === 0) {
    next(new AppError('AI_UNAVAILABLE', 'Token internal belum dikonfigurasi di backend'));
    return;
  }

  const a = hashToken(provided);
  const b = hashToken(env.INTERNAL_SERVICE_TOKEN);
  if (a.length === b.length && timingSafeEqual(a, b)) {
    next();
    return;
  }
  next(new AppError('UNAUTHORIZED', 'Token internal tidak ada atau tidak valid'));
}
