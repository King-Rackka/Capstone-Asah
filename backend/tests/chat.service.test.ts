import { describe, expect, it } from 'vitest';
import { mapAiFailure } from '../src/services/chat.service.js';
import { AppError } from '../src/lib/errors.js';

describe('mapAiFailure (pemetaan status AI service)', () => {
  it('422 Pydantic menjadi VALIDATION_ERROR 400', () => {
    const err = mapAiFailure(422);
    expect(err).toBeInstanceOf(AppError);
    expect(err.code).toBe('VALIDATION_ERROR');
    expect(err.status).toBe(400);
  });

  it('5xx AI service menjadi AI_ERROR 502', () => {
    expect(mapAiFailure(500).code).toBe('AI_ERROR');
    expect(mapAiFailure(500).status).toBe(502);
  });

  it('status lain menjadi AI_ERROR', () => {
    expect(mapAiFailure(404).code).toBe('AI_ERROR');
  });
});
