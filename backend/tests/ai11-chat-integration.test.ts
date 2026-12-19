
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

const state = vi.hoisted(() => ({
  env: {
    AI_SERVICE_URL: 'http://127.0.0.1:8000',
    AI_SERVICE_TOKEN: 'local-ai11-integration-test-token',
    AI_REQUEST_TIMEOUT_MS: 25000,
  },
  fetch: vi.fn(),
  from: vi.fn(),
  insert: vi.fn(),
  select: vi.fn(),
  single: vi.fn(),
}));

vi.mock('../src/config/env.js', () => ({
  getEnv: () => state.env,
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: state.from,
  }),
}));

import { aiFetch } from '../src/lib/aiClient.js';

import { ask } from '../src/services/chat.service.js';

const USER_ID = 'owner-ai11-test';

const CHAT_LOG_ID = 'chat-log-ai11-test';

const QUESTION = 'Paha atas di freezer sisa berapa?';

const DEFAULT_RESPONSE = {
  intent: 'cek_stok_potongan',
  confidence: 0.92,
  answer: 'Paha Atas di freezer tersisa 12 potong.',
  source: 'database',
  fallback: false,
};

function mockAiResponse(
  body: unknown,
  status = 200,
) {
  state.fetch.mockResolvedValueOnce(
    new Response(
      JSON.stringify(body),
      {
        status,
        headers: {
          'Content-Type': 'application/json',
        },
      },
    ),
  );
}

beforeEach(() => {
  vi.resetAllMocks();

  state.env.AI_SERVICE_URL =
    'http://127.0.0.1:8000';

  state.env.AI_SERVICE_TOKEN =
    'local-ai11-integration-test-token';

  state.env.AI_REQUEST_TIMEOUT_MS = 25000;

  state.from.mockReturnValue({
    insert: state.insert,
  });

  state.insert.mockReturnValue({
    select: state.select,
  });

  state.select.mockReturnValue({
    single: state.single,
  });

  state.single.mockResolvedValue({
    data: {
      id: CHAT_LOG_ID,
    },
    error: null,
  });

  vi.stubGlobal('fetch', state.fetch);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('AI-11 chatbot integration contract', () => {
  const routingCases = [
    {
      name: 'stock database response',
      question: QUESTION,
      response: DEFAULT_RESPONSE,
    },
    {
      name: 'revenue database response',
      question: 'Berapa omzet toko hari ini?',
      response: {
        intent: 'cek_omzet',
        confidence: 0.93,
        answer: 'Omzet hari ini Rp350.000.',
        source: 'database',
        fallback: false,
      },
    },
    {
      name: 'SOP RAG response',
      question: 'Bagaimana prosedur stock opname?',
      response: {
        intent: 'tanya_sop',
        confidence: 0.91,
        answer: 'Silakan ikuti prosedur SOP yang tersedia.',
        source: 'rag',
        fallback: false,
      },
    },
    {
      name: 'complaint response',
      question: 'Stok ayam tidak sesuai catatan.',
      response: {
        intent: 'keluhan',
        confidence: 0.88,
        answer: 'Keluhan Anda telah dicatat.',
        source: 'keluhan',
        fallback: false,
      },
    },
    {
      name: 'out-of-scope response',
      question: 'Bagaimana cara bermain gitar?',
      response: {
        intent: 'out_of_scope',
        confidence: null,
        answer: 'Maaf, saya hanya membantu operasional toko.',
        source: 'out_of_scope',
        fallback: false,
      },
    },
    {
      name: 'fallback response',
      question: 'Bagaimana SOP membersihkan dapur?',
      response: {
        intent: 'tanya_sop',
        confidence: 0.90,
        answer: 'Maaf, layanan jawaban SOP sedang tidak tersedia.',
        source: 'fallback',
        fallback: true,
      },
    },
  ];

  it.each(routingCases)(
    'handles $name and saves chat history',
    async ({ question, response }) => {
      mockAiResponse(response);

      const result = await ask(
        USER_ID,
        question,
        aiFetch,
      );

      expect(state.fetch).toHaveBeenCalledTimes(1);

      expect(state.fetch).toHaveBeenCalledWith(
        `${state.env.AI_SERVICE_URL}/chat`,
        expect.objectContaining({
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization:
              `Bearer ${state.env.AI_SERVICE_TOKEN}`,
          },
          body: JSON.stringify({
            text: question,
            user_role: 'owner',
          }),
          signal: expect.any(AbortSignal),
        }),
      );

      expect(state.from).toHaveBeenCalledWith(
        'chat_logs',
      );

      expect(state.insert).toHaveBeenCalledTimes(1);

      expect(state.insert).toHaveBeenCalledWith({
        user_id: USER_ID,
        question,
        intent: response.intent,
        confidence: response.confidence,
        answer: response.answer,
        source: response.source,
        latency_ms: expect.any(Number),
      });

      expect(state.select).toHaveBeenCalledWith(
        'id',
      );

      expect(state.single).toHaveBeenCalledTimes(1);

      expect(result).toEqual({
        ...response,
        // AI-13: AI service tanpa pilihan jawaban tetap diteruskan sebagai null.
        clarification: null,
        latency_ms: expect.any(Number),
        chat_log_id: CHAT_LOG_ID,
      });

      expect(result.latency_ms)
        .toBeGreaterThanOrEqual(0);

      const savedRow =
        state.insert.mock.calls[0][0];

      expect(savedRow.latency_ms)
        .toBe(result.latency_ms);
    },
  );

  it.each([
    {
      status: 422,
      code: 'VALIDATION_ERROR',
      backendStatus: 400,
    },
    {
      status: 500,
      code: 'AI_ERROR',
      backendStatus: 502,
    },
    {
      status: 503,
      code: 'AI_ERROR',
      backendStatus: 502,
    },
    {
      status: 401,
      code: 'AI_ERROR',
      backendStatus: 502,
    },
  ])(
    'maps AI HTTP $status to backend HTTP $backendStatus',
    async ({
      status,
      code,
      backendStatus,
    }) => {
      mockAiResponse(
        {
          detail: 'Simulated AI error',
        },
        status,
      );

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code,
        status: backendStatus,
      });

      expect(state.fetch)
        .toHaveBeenCalledTimes(1);

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it.each([
    {
      code: 'CHAT_UNAVAILABLE',
      message: 'Layanan chatbot belum tersedia.',
      expectedMessage: 'Layanan chatbot belum tersedia.',
    },
    {
      code: 'BACKEND_UNAVAILABLE',
      message: 'Data backend belum tersedia.',
      expectedMessage: 'Data backend belum tersedia. Silakan coba lagi.',
    },
  ])(
    'maps structured AI HTTP 503 ($code) to AI_UNAVAILABLE',
    async ({ code, message, expectedMessage }) => {
      mockAiResponse(
        {
          detail: {
            code,
            message,
          },
        },
        503,
      );

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code: 'AI_UNAVAILABLE',
        status: 503,
        message: expectedMessage,
      });

      expect(state.fetch)
        .toHaveBeenCalledTimes(1);

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it(
    'handles missing AI configuration',
    async () => {
      state.env.AI_SERVICE_URL = '';

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code: 'AI_UNAVAILABLE',
        status: 503,
      });

      expect(state.fetch)
        .not.toHaveBeenCalled();

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it(
    'handles AI connection failure',
    async () => {
      state.fetch.mockRejectedValueOnce(
        new TypeError('fetch failed'),
      );

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code: 'AI_UNAVAILABLE',
        status: 503,
      });

      expect(state.fetch)
        .toHaveBeenCalledTimes(1);

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it(
    'rejects invalid JSON from AI service',
    async () => {
      state.fetch.mockResolvedValueOnce(
        new Response(
          'invalid JSON response',
          {
            status: 200,
          },
        ),
      );

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code: 'AI_ERROR',
        status: 502,
      });

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it(
    'rejects unsupported AI response source',
    async () => {
      mockAiResponse({
        ...DEFAULT_RESPONSE,
        source: 'unknown_source',
      });

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toMatchObject({
        code: 'AI_ERROR',
        status: 502,
      });

      expect(state.insert)
        .not.toHaveBeenCalled();
    },
  );

  it(
    'limits stored chat answer to 4000 characters',
    async () => {
      const longAnswer = 'A'.repeat(4500);

      mockAiResponse({
        ...DEFAULT_RESPONSE,
        answer: longAnswer,
      });

      const result = await ask(
        USER_ID,
        QUESTION,
        aiFetch,
      );

      const savedRow =
        state.insert.mock.calls[0][0];

      expect(savedRow.answer.length)
        .toBe(4000);

      expect(savedRow.answer)
        .toBe(longAnswer.slice(0, 4000));

      expect(result.answer.length)
        .toBe(4500);

      expect(result.answer)
        .toBe(longAnswer);
    },
  );

  it(
    'propagates chat history storage failure',
    async () => {
      mockAiResponse(DEFAULT_RESPONSE);

      const databaseError = new Error(
        'Simulated chat log insert failure',
      );

      state.single.mockResolvedValueOnce({
        data: null,
        error: databaseError,
      });

      await expect(
        ask(
          USER_ID,
          QUESTION,
          aiFetch,
        ),
      ).rejects.toBe(databaseError);

      expect(state.fetch)
        .toHaveBeenCalledTimes(1);

      expect(state.insert)
        .toHaveBeenCalledTimes(1);
    },
  );
});
