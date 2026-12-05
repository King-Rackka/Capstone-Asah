import cookieParser from 'cookie-parser';
import cors from 'cors';
import express from 'express';
import helmet from 'helmet';
import { pinoHttp } from 'pino-http';
import { getEnv } from './config/env.js';
import { errorHandler } from './middleware/errorHandler.js';
import apiRouter from './routes/index.js';

export function createApp() {
  const env = getEnv();
  const app = express();

  // Deploy berada di belakang satu reverse proxy (Render/Vercel); tanpa ini
  // req.ip untuk rate limit selalu IP proxy.
  app.set('trust proxy', 1);
  app.disable('x-powered-by');
  app.use(helmet());
  app.use(
    cors({
      origin: env.CORS_ORIGIN.split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      // Refresh token berpindah lewat cookie HttpOnly antara origin frontend
      // dan API; kredensial wajib dan origin tetap allowlist ketat.
      credentials: true,
    }),
  );
  app.use(cookieParser());
  app.use(express.json({ limit: '1mb' }));
  app.use(
    pinoHttp({
      level: env.LOG_LEVEL,
      redact: { paths: ['req.headers.authorization', 'req.headers.cookie'] },
    }),
  );
  app.use('/api/v1', apiRouter);

  app.use((_req, res) => {
    res.status(404).json({
      success: false,
      error: { code: 'NOT_FOUND', message: 'Endpoint tidak ditemukan', details: [] },
    });
  });
  app.use(errorHandler);

  return app;
}
