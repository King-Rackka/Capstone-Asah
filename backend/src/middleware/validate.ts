import type { NextFunction, Request, Response } from 'express';
import Joi from 'joi';
import { AppError } from '../lib/errors.js';

interface ValidationSchemas {
  body?: Joi.ObjectSchema;
  query?: Joi.ObjectSchema;
  params?: Joi.ObjectSchema;
}

declare global {
  namespace Express {
    interface Request {
      validated?: {
        body?: unknown;
        query?: Record<string, unknown>;
        params?: Record<string, unknown>;
      };
    }
  }
}

export function validate(schemas: ValidationSchemas) {
  return (req: Request, _res: Response, next: NextFunction): void => {
    const validated: NonNullable<Request['validated']> = {};

    const sections: Array<['body' | 'query' | 'params', unknown]> = [
      ['body', req.body],
      ['query', req.query],
      ['params', req.params],
    ];

    for (const [section, value] of sections) {
      const schema = schemas[section];
      if (!schema) continue;

      const { value: parsed, error } = schema.validate(value ?? {}, {
        abortEarly: false,
        stripUnknown: true,
        convert: true,
      });
      if (error) {
        next(
          new AppError(
            'VALIDATION_ERROR',
            'Input tidak valid',
            error.details.map((d) => ({ field: d.path.join('.'), message: d.message })),
          ),
        );
        return;
      }
      validated[section] = parsed;
    }

    req.validated = validated;
    next();
  };
}
