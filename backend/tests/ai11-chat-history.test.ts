
import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest';

const state = vi.hoisted(() => ({
  from: vi.fn(),
  select: vi.fn(),
  gte: vi.fn(),
  lte: vi.fn(),
  order: vi.fn(),
  limit: vi.fn(),
  eq: vi.fn(),
}));

vi.mock('../src/lib/supabase.js', () => ({
  supabaseAdmin: () => ({
    from: state.from,
  }),
}));

import { listChatLogs } from '../src/services/chat.service.js';

const FROM_DATE = '2026-12-10';

const TO_DATE = '2026-12-10';

const CHAT_LOG = {
  id: 'chat-log-ai11-test',
  user_id: 'owner-ai11-test',
  question: 'Paha atas di freezer sisa berapa?',
  intent: 'cek_stok_potongan',
  confidence: 0.92,
  answer: 'Paha Atas di freezer tersisa 12 potong.',
  source: 'database',
  latency_ms: 120,
  created_at: '2026-12-10T07:00:00.000Z',
};

function configureQuery(
  data: unknown,
  error: unknown = null,
) {
  const query = Object.assign(
    Promise.resolve({
      data,
      error,
    }),
    {
      select: state.select,
      gte: state.gte,
      lte: state.lte,
      order: state.order,
      limit: state.limit,
      eq: state.eq,
    },
  );

  state.from.mockReturnValue(query);

  state.select.mockReturnValue(query);

  state.gte.mockReturnValue(query);

  state.lte.mockReturnValue(query);

  state.order.mockReturnValue(query);

  state.limit.mockReturnValue(query);

  state.eq.mockReturnValue(query);
}

beforeEach(() => {
  vi.resetAllMocks();

  configureQuery([CHAT_LOG]);
});

describe('AI-11 chat history retrieval', () => {
  it(
    'retrieves history using WIB date boundaries',
    async () => {
      const result = await listChatLogs(
        FROM_DATE,
        TO_DATE,
      );

      expect(state.from)
        .toHaveBeenCalledWith('chat_logs');

      expect(state.select)
        .toHaveBeenCalledWith(
          'id, user_id, question, intent, confidence, answer, source, latency_ms, created_at',
        );

      expect(state.gte)
        .toHaveBeenCalledWith(
          'created_at',
          '2026-12-09T17:00:00.000Z',
        );

      expect(state.lte)
        .toHaveBeenCalledWith(
          'created_at',
          '2026-12-10T16:59:59.999Z',
        );

      expect(state.order)
        .toHaveBeenCalledWith(
          'created_at',
          {
            ascending: false,
          },
        );

      expect(state.limit)
        .toHaveBeenCalledWith(200);

      expect(state.eq)
        .not.toHaveBeenCalled();

      expect(result).toEqual({
        dari: FROM_DATE,
        sampai: TO_DATE,
        riwayat: [CHAT_LOG],
      });
    },
  );

  it(
    'applies source filter',
    async () => {
      await listChatLogs(
        FROM_DATE,
        TO_DATE,
        'database',
      );

      expect(state.eq)
        .toHaveBeenCalledTimes(1);

      expect(state.eq)
        .toHaveBeenCalledWith(
          'source',
          'database',
        );
    },
  );

  it(
    'applies intent filter',
    async () => {
      await listChatLogs(
        FROM_DATE,
        TO_DATE,
        undefined,
        'cek_stok_potongan',
      );

      expect(state.eq)
        .toHaveBeenCalledTimes(1);

      expect(state.eq)
        .toHaveBeenCalledWith(
          'intent',
          'cek_stok_potongan',
        );
    },
  );

  it(
    'applies source and intent filters together',
    async () => {
      const complaint = {
        ...CHAT_LOG,
        intent: 'keluhan',
        source: 'keluhan',
        question: 'Stok ayam tidak sesuai catatan.',
        answer: 'Keluhan Anda telah dicatat.',
      };

      configureQuery([complaint]);

      const result = await listChatLogs(
        FROM_DATE,
        TO_DATE,
        'keluhan',
        'keluhan',
      );

      expect(state.eq)
        .toHaveBeenCalledTimes(2);

      expect(state.eq)
        .toHaveBeenNthCalledWith(
          1,
          'source',
          'keluhan',
        );

      expect(state.eq)
        .toHaveBeenNthCalledWith(
          2,
          'intent',
          'keluhan',
        );

      expect(result.riwayat)
        .toEqual([complaint]);
    },
  );

  it(
    'returns empty history when data is unavailable',
    async () => {
      configureQuery(null);

      const result = await listChatLogs(
        FROM_DATE,
        TO_DATE,
      );

      expect(result).toEqual({
        dari: FROM_DATE,
        sampai: TO_DATE,
        riwayat: [],
      });
    },
  );

  it(
    'propagates database retrieval failure',
    async () => {
      const databaseError = new Error(
        'Simulated chat history retrieval failure',
      );

      configureQuery(
        null,
        databaseError,
      );

      await expect(
        listChatLogs(
          FROM_DATE,
          TO_DATE,
        ),
      ).rejects.toBe(databaseError);
    },
  );
});
