import { timingSafeEqual } from 'node:crypto';
import type { NextFunction, Request, Response } from 'express';
import { AppError } from '../lib/errors.js';
import { getEnv } from '../config/env.js';

// Auth antar-service (system-design.md): AI service memanggil /internal/*
// dengan `Authorization: Bearer <INTERNAL_SERVICE_TOKEN>`. Perbandingan
// timing-safe agar panjang/isi token tidak bocor lewat waktu respons.
export function verifyInternalToken(req: Request, _res: Response, next: NextFunction): void {
  const env = getEnv();
  const header = req.headers.authorization;
  const provided = header && header.startsWith('Bearer ') ? header.slice('Bearer '.length).trim() : '';

  if (env.INTERNAL_SERVICE_TOKEN.length === 0) {
    next(new AppError('AI_UNAVAILABLE', 'Token internal belum dikonfigurasi di backend'));
    return;
  }

  const a = Buffer.from(provided, 'utf8');
  const b = Buffer.from(env.INTERNAL_SERVICE_TOKEN, 'utf8');
  if (a.length === b.length && timingSafeEqual(a, b)) {
    next();
    return;
  }
  next(new AppError('UNAUTHORIZED', 'Token internal tidak ada atau tidak valid'));
}
