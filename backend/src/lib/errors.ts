export type ErrorCode =
  | 'VALIDATION_ERROR'
  | 'UNAUTHORIZED'
  | 'FORBIDDEN'
  | 'NOT_FOUND'
  | 'STOCK_INSUFFICIENT'
  | 'TOTAL_MISMATCH'
  | 'OPNAME_LOCKED'
  | 'STORE_CLOSED'
  | 'STORE_NOT_OPEN'
  | 'STORE_ALREADY_OPEN'
  | 'STORE_ALREADY_CLOSED'
  | 'STORE_OPEN'
  | 'OPNAME_ALREADY_OPEN'
  | 'TRANSACTION_CANCELLED'
  | 'USER_HAS_HISTORY'
  | 'PRODUCT_HAS_HISTORY'
  | 'PRODUCT_HAS_STOCK'
  | 'AI_ERROR'
  | 'AI_UNAVAILABLE'
  | 'RATE_LIMITED'
  | 'INTERNAL_ERROR';

const STATUS_BY_CODE: Record<ErrorCode, number> = {
  VALIDATION_ERROR: 400,
  UNAUTHORIZED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  STOCK_INSUFFICIENT: 409,
  TOTAL_MISMATCH: 409,
  OPNAME_LOCKED: 409,
  STORE_CLOSED: 409,
  STORE_NOT_OPEN: 409,
  STORE_ALREADY_OPEN: 409,
  STORE_ALREADY_CLOSED: 409,
  STORE_OPEN: 409,
  OPNAME_ALREADY_OPEN: 409,
  TRANSACTION_CANCELLED: 409,
  USER_HAS_HISTORY: 409,
  PRODUCT_HAS_HISTORY: 409,
  PRODUCT_HAS_STOCK: 409,
  AI_ERROR: 502,
  AI_UNAVAILABLE: 503,
  RATE_LIMITED: 429,
  INTERNAL_ERROR: 500,
};

export const KNOWN_CODES: ReadonlySet<string> = new Set(Object.keys(STATUS_BY_CODE));

export function statusForCode(code: string): number {
  return (STATUS_BY_CODE as Record<string, number>)[code] ?? 500;
}

export class AppError extends Error {
  readonly code: ErrorCode;
  readonly details: unknown[];

  constructor(code: ErrorCode, message: string, details: unknown[] = []) {
    super(message);
    this.name = 'AppError';
    this.code = code;
    this.details = details;
  }

  get status(): number {
    return STATUS_BY_CODE[this.code];
  }
}