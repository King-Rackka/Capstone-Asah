import type { ErrorRequestHandler } from 'express';
import { toAppError } from '../lib/pgError.js';

export const errorHandler: ErrorRequestHandler = (err, req, res, _next) => {
  const appErr = toAppError(err);
  // S-B: pesan mentah (stack/infrastruktur) tidak boleh sampai klien untuk 500 —
  // detail tetap tercatat di log server.
  const safeMessage = appErr.status >= 500 ? 'Kesalahan internal server' : appErr.message;
  req.log?.error(
    { code: appErr.code, message: appErr.message, path: req.path, method: req.method },
    'request gagal',
  );
  res.status(appErr.status).json({
    success: false,
    error: {
      code: appErr.code,
      message: safeMessage,
      details: appErr.details,
    },
  });
};
