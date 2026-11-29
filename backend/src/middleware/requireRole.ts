import type { NextFunction, Request, Response } from 'express';
import { AppError } from '../lib/errors.js';
import type { AuthRole } from './auth.js';

export function requireRole(...roles: AuthRole[]) {
  return (req: Request, _res: Response, next: NextFunction): void => {
    if (!req.auth) {
      next(new AppError('UNAUTHORIZED', 'Token tidak ada'));
      return;
    }
    if (!roles.includes(req.auth.role)) {
      next(new AppError('FORBIDDEN', 'Role tidak berhak mengakses endpoint ini'));
      return;
    }
    next();
  };
}
