import { beforeEach, describe, expect, it, vi } from 'vitest';

const insert = vi.fn();
vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({ from: () => ({ insert }) }),
}));

import { ask, mapAiFailure, parseClarification } from '../src/services/chat.service.js';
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

describe('clarification (AI-13: chatbot bertanya balik)', () => {
  const option = { label: 'Minuman', text: 'Berapa stok minuman?' };
  const reply = {
    intent: 'cek_stok_potongan', confidence: 0.9, answer: 'Mau cek stok yang mana?',
    source: 'database', fallback: false,
  };

  beforeEach(() => {
    insert.mockReset().mockReturnValue({
      select: () => ({ single: async () => ({ data: { id: 'log-1' }, error: null }) }),
    });
  });

  it('meneruskan pilihan ke frontend tanpa menyimpannya di chat_logs', async () => {
    const result = await ask('user-1', 'cek stok dong', async () => ({
      status: 200, json: { ...reply, clarification: { options: [option] } },
    }));
    expect(result.clarification).toEqual({ options: [option] });
    expect(result.answer).toBe('Mau cek stok yang mana?');
    expect(insert).toHaveBeenCalledTimes(1);
    expect(insert.mock.calls[0]![0]).not.toHaveProperty('clarification');
  });

  it('bernilai null pada jawaban biasa', async () => {
    const result = await ask('user-1', 'stok paha atas', async () => ({ status: 200, json: reply }));
    expect(result.clarification).toBeNull();
  });

  it.each([null, 'teks', {}, { options: 'x' }, { options: [] }, { options: [null, { label: 'A' }, { label: ' ', text: 'x' }] }])(
    'mengabaikan bentuk yang tidak sah: %j',
    (value) => expect(parseClarification(value)).toBeNull(),
  );

  it('membuang pilihan yang label atau teksnya melebihi batas AI service', () => {
    const atLimit = { label: 'a'.repeat(120), text: 'b'.repeat(2000) };
    const result = parseClarification({
      options: [{ ...option, label: 'a'.repeat(121) }, { ...option, text: 'b'.repeat(2001) }, atLimit],
    });
    expect(result).toEqual({ options: [atLimit] });
  });

  it('membatasi jumlah pilihan dan membuang field asing', () => {
    const result = parseClarification({ options: Array(8).fill({ ...option, url: 'https://contoh.test' }) });
    expect(result?.options).toHaveLength(5);
    expect(result?.options[0]).toEqual(option);
  });
});
