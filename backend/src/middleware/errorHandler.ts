import type { ErrorRequestHandler } from 'express';
import { toAppError } from '../lib/pgError.js';

export const errorHandler: ErrorRequestHandler = (err, req, res, _next) => {
  const appErr = toAppError(err);
  req.log?.error(
    { code: appErr.code, message: appErr.message, path: req.path, method: req.method },
    'request gagal',
  );
  res.status(appErr.status).json({
    success: false,
    error: {
      code: appErr.code,
      message: appErr.message,
      details: appErr.details,
    },
  });
};
