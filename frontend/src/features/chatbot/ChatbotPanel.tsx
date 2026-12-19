import { useEffect, useRef, useState, type FormEvent } from 'react';
import axios from 'axios';
import {
  Bot,
  CalendarDays,
  LoaderCircle,
  RefreshCw,
  Send,
  X,
} from 'lucide-react';
import api from '../../services/api';
import ChatAnswer from './ChatAnswer';

type Option = { label: string; text: string };
type Entry = {
  id: string;
  question: string;
  answer: string | null;
  confidence: number | null;
  source: string;
  created_at: string;
  // Hanya ada pada jawaban yang baru diterima; riwayat dari server tidak menyimpannya.
  options?: Option[];
};
type Answer = {
  answer: string;
  confidence: number | null;
  source: string;
  fallback: boolean;
  chat_log_id: string;
  clarification?: { options: Option[] } | null;
};

const suggestions = ['Berapa omzet hari ini?', 'Cek stok semua produk', 'Sisa stok ayam di freezer'];

const today = () => new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Asia/Jakarta',
}).format(new Date());

function errorMessage(error: unknown) {
  if (!axios.isAxiosError(error)) return 'Terjadi kesalahan saat memuat asisten.';
  if (!error.response) {
    return 'Koneksi ke server terputus atau waktu tunggu habis. Perbarui riwayat sebelum mengirim ulang.';
  }
  const code = error.response.data?.error?.code;
  if (code === 'AI_UNAVAILABLE' || error.response.status === 503) {
    return 'Layanan Asisten AI sedang tidak dapat dihubungi. Coba lagi beberapa saat.';
  }
  if (code === 'AI_ERROR' || error.response.status === 502) {
    return 'Layanan Asisten AI gagal memproses pertanyaan. Coba lagi nanti.';
  }
  if (error.response.status === 500) {
    return 'Server mengalami kesalahan saat memproses pertanyaan. Periksa riwayat sebelum mencoba lagi.';
  }
  return error.response.data?.error?.message ?? 'Asisten belum dapat memproses permintaan. Coba lagi nanti.';
}

function timeLabel(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('id-ID', {
    timeZone: 'Asia/Jakarta',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

function sourceLabel(source: string, fallback: boolean) {
  if (fallback || source === 'fallback') return 'Jawaban cadangan';
  if (source === 'database') return 'Data toko';
  if (source === 'rag') return 'SOP';
  if (source === 'out_of_scope') return 'Di luar topik';
  if (source === 'keluhan') return 'Keluhan';
  return source;
}

// Jawaban yang tidak berasal dari data toko tampil lebih redup supaya Owner tahu bedanya.
const isMuted = (source: string) => source === 'fallback' || source === 'out_of_scope';

export default function ChatbotPanel({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState('');
  const [entries, setEntries] = useState<Entry[]>([]);
  const [date, setDate] = useState(today);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [historyError, setHistoryError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const sending = useRef(false);
  const historyVersion = useRef(0);
  const conversationRef = useRef<HTMLDivElement>(null);
  const lastRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    const version = ++historyVersion.current;

    api.get<{ data: { riwayat: Entry[] } }>('/chat-logs', {
      params: { from: date, to: date },
      signal: controller.signal,
    })
      .then((response) => {
        if (version === historyVersion.current) {
          setEntries([...response.data.data.riwayat].reverse());
        }
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setHistoryError(errorMessage(reason));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [date, refresh]);

  // Jawaban baru dibuka dari awalnya (bukan dilempar ke ujung), kecuali saat menunggu / error.
  useEffect(() => {
    const box = conversationRef.current;
    if (!box) return;
    if (busy || error || historyError) {
      box.scrollTop = box.scrollHeight;
      return;
    }
    if (lastRef.current) box.scrollTo({ top: Math.max(lastRef.current.offsetTop - 12, 0), behavior: 'smooth' });
  }, [entries, loading, busy, error, historyError]);

  function reload(nextDate = date) {
    setEntries([]);
    setDate(nextDate);
    setLoading(true);
    setHistoryError('');
    setRefresh((value) => value + 1);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(text, true);
  }

  async function send(value: string, fromInput = false) {
    const question = value.trim();
    if (sending.current || loading || !question || question.length > 2000) return;

    sending.current = true;
    setBusy(true);
    setError('');
    try {
      const response = await api.post<{ data: Answer }>(
        '/chat',
        { text: question },
        { timeout: 35_000 },
      );
      const answer = response.data.data;
      // Memilih tombol tidak menghapus teks yang sedang diketik owner.
      if (fromInput) setText('');

      if (date === today()) {
        setEntries((previous) => [...previous, {
          id: answer.chat_log_id,
          question,
          answer: answer.answer,
          confidence: answer.confidence,
          source: answer.fallback ? 'fallback' : answer.source,
          created_at: new Date().toISOString(),
          options: answer.clarification?.options,
        }]);
      } else {
        reload(today());
      }
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }

  const disabled = busy || loading;

  return (
    <>
      <button
        type="button"
        aria-label="Tutup asisten"
        className="fixed inset-x-0 bottom-0 top-16 z-40 cursor-default bg-gray-950/20 backdrop-blur-[1px]"
        onClick={onClose}
      />
      <aside
        id="madani-assistant-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="madani-assistant-title"
        className="fixed inset-x-2 bottom-2 top-[68px] z-50 flex min-h-0 flex-col overflow-hidden rounded-3xl border border-gray-200 bg-white shadow-2xl shadow-gray-900/20 sm:inset-x-auto sm:right-4 sm:top-[76px] sm:bottom-auto sm:h-[min(720px,calc(100dvh-92px))] sm:w-[min(440px,calc(100vw-2rem))]"
      >
        <header className="flex shrink-0 items-center justify-between gap-3 border-b border-gray-100 px-4 py-3.5 sm:px-5">
          <div className="flex min-w-0 items-center gap-3">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[#F9DB48] text-[#7B271C]">
              <Bot size={21} strokeWidth={2} />
            </span>
            <div className="min-w-0">
              <h2 id="madani-assistant-title" className="truncate text-sm font-bold text-gray-900">Asisten Madani AI</h2>
              <p className="mt-0.5 truncate text-xs text-gray-500">Asisten operasional bisnis</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Tutup Asisten Madani AI"
            className="grid h-9 w-9 shrink-0 place-items-center rounded-xl text-gray-500 transition hover:bg-gray-100 hover:text-gray-900 focus-visible:outline-2 focus-visible:outline-[#A0251B]"
          >
            <X size={19} />
          </button>
        </header>

        {/* Pemilih tanggal memfilter riwayat chat pada panel ini. */}
        <div className="flex shrink-0 items-center justify-between gap-2 border-b border-gray-100 px-4 py-2.5 sm:px-5">
          <div className="flex min-w-0 items-center gap-2 text-xs font-medium text-gray-600">
            <span className="relative min-w-0">
              <CalendarDays size={14} className="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                aria-label="Tanggal riwayat chat"
                type="date"
                value={date}
                max={today()}
                disabled={disabled}
                onChange={(event) => { if (event.target.value) reload(event.target.value); }}
                className="min-w-0 rounded-lg border border-gray-200 bg-white py-1.5 pl-7 pr-1.5 text-xs text-gray-700 outline-none focus:border-[#A0251B] focus:ring-2 focus:ring-[#A0251B]/10 disabled:opacity-60"
              />
            </span>
            {date !== today() && (
              <button
                type="button"
                disabled={disabled}
                onClick={() => reload(today())}
                className="shrink-0 rounded-lg px-2 py-1.5 text-xs font-semibold text-[#A0251B] hover:bg-[#A0251B]/5 disabled:opacity-50"
              >
                Hari ini
              </button>
            )}
          </div>
          <button
            type="button"
            disabled={disabled}
            onClick={() => reload()}
            aria-label="Perbarui riwayat"
            title="Perbarui riwayat"
            className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-gray-500 transition hover:bg-gray-100 hover:text-[#A0251B] disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>

        <div
          ref={conversationRef}
          aria-label="Percakapan dan riwayat asisten"
          aria-busy={loading || busy}
          className="relative min-h-0 flex-1 space-y-5 overflow-y-auto overscroll-contain bg-[#FCFCFB] px-4 py-4 [scrollbar-width:thin] sm:px-5"
        >
          <div className="max-w-[96%] rounded-2xl rounded-tl-md border border-gray-100 bg-white p-4 shadow-sm">
            <p className="text-xs font-semibold text-[#A0251B]">Hai, Owner!</p>
            <p className="mt-1.5 text-sm leading-6 text-gray-700">
              Saya Asisten Madani AI. Tanyakan stok, penjualan, atau prosedur operasional Madani.
            </p>
          </div>

          {loading && (
            <p role="status" className="flex items-center gap-2 py-2 text-xs text-gray-500">
              <LoaderCircle size={14} className="animate-spin" /> Memuat riwayat chat…
            </p>
          )}

          {!loading && entries.length === 0 && !historyError && (
            <div className="space-y-2.5">
              <p className="text-xs text-gray-500">Belum ada riwayat pada tanggal ini. Coba tanyakan:</p>
              <div className="flex flex-wrap gap-2">
                {suggestions.map((item) => (
                  <button
                    key={item}
                    type="button"
                    disabled={busy}
                    onClick={() => void send(item)}
                    className="min-h-10 rounded-full border border-[#A0251B]/30 bg-white px-3.5 text-left text-sm font-medium text-[#A0251B] transition hover:bg-[#A0251B]/5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#A0251B] disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {item}
                  </button>
                ))}
              </div>
            </div>
          )}

          {historyError && (
            <div role="alert" className="rounded-xl border border-red-100 bg-red-50 p-3 text-xs leading-relaxed text-red-800">
              <p>{historyError}</p>
              <button
                type="button"
                onClick={() => reload()}
                disabled={disabled}
                className="mt-2 font-semibold underline underline-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
              >
                Coba muat ulang
              </button>
            </div>
          )}

          {entries.map((entry, index) => {
            const muted = isMuted(entry.source);
            const isLast = index === entries.length - 1;
            return (
              <article key={entry.id} ref={isLast ? lastRef : undefined} className="space-y-2.5">
                <div className="ml-auto w-fit max-w-[88%] break-words rounded-2xl rounded-tr-md bg-[#A0251B] px-3.5 py-2.5 text-sm leading-6 text-white shadow-sm">
                  <p className="whitespace-pre-wrap">{entry.question}</p>
                  <time className="mt-1 block text-right text-[11px] text-white/70">{timeLabel(entry.created_at)} WIB</time>
                </div>

                <div className={`max-w-[96%] rounded-2xl rounded-tl-md border border-gray-100 px-4 py-3.5 shadow-sm ${muted ? 'bg-gray-50' : 'bg-white'}`}>
                  <div className="mb-2.5 flex items-center justify-between gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${muted ? 'bg-gray-200/70 text-gray-600' : 'bg-[#A0251B]/10 text-[#8F2119]'}`}>
                      {sourceLabel(entry.source, false)}
                    </span>
                    <time className="text-[11px] text-gray-400">{timeLabel(entry.created_at)} WIB</time>
                  </div>
                  <ChatAnswer text={entry.answer || 'Jawaban tidak tersedia.'} source={entry.source} question={entry.question} onNavigate={onClose} />
                  {entry.source === 'fallback' && (
                    <p className="mt-2.5 text-xs leading-5 text-gray-500">Jawaban umum, belum tentu berdasarkan data toko.</p>
                  )}
                </div>

                {isLast && entry.options && entry.options.length > 0 ? (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-gray-500">Pilih salah satu untuk melanjutkan</p>
                    <div role="group" aria-label="Pilihan jawaban" className="flex flex-wrap gap-2">
                      {entry.options.map((option, optionIndex) => (
                        <button
                          key={`${optionIndex}-${option.text}`}
                          type="button"
                          disabled={disabled}
                          onClick={() => void send(option.text)}
                          className="min-h-10 rounded-full border border-[#A0251B]/30 bg-white px-3.5 py-2 text-left text-sm font-medium text-[#A0251B] transition hover:bg-[#A0251B]/5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#A0251B] disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          {option.label}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}
              </article>
            );
          })}

          {busy && (
            <div role="status" className="max-w-[96%] rounded-2xl rounded-tl-md border border-gray-100 bg-white px-4 py-3 text-xs text-gray-500 shadow-sm">
              <span className="inline-flex items-center gap-2"><LoaderCircle size={14} className="animate-spin text-[#A0251B]" /> Asisten sedang menyusun jawaban…</span>
            </div>
          )}

          {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 p-3 text-xs leading-relaxed text-red-800">{error}</p>}
        </div>

        <div className="shrink-0 border-t border-gray-100 bg-white px-3 py-3 sm:px-4">
          <form onSubmit={submit} className="flex items-end gap-2">
            <label className="sr-only" htmlFor="madani-chat-question">Tulis pertanyaan</label>
            <textarea
              id="madani-chat-question"
              value={text}
              onChange={(event) => setText(event.target.value)}
              maxLength={2000}
              disabled={disabled}
              rows={1}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
              className="max-h-24 min-h-11 min-w-0 flex-1 resize-y rounded-xl border border-gray-200 bg-gray-50 px-3.5 py-3 text-sm leading-5 text-gray-800 outline-none transition placeholder:text-gray-400 focus:border-[#A0251B] focus:bg-white focus:ring-2 focus:ring-[#A0251B]/10 disabled:opacity-60"
              placeholder="Tulis pertanyaan…"
            />
            <button
              type="submit"
              disabled={disabled || !text.trim()}
              aria-label="Kirim pertanyaan"
              title={busy ? 'Sedang diproses' : 'Kirim pertanyaan'}
              className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-[#A0251B] text-white shadow-sm transition hover:bg-[#841E17] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#A0251B] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {busy ? <LoaderCircle size={18} className="animate-spin" /> : <Send size={17} />}
            </button>
          </form>
          <p className="mt-2 flex items-center justify-between gap-2 px-1 text-[11px] leading-4 text-gray-400">
            <span>Riwayat tersimpan dan hanya dapat diakses Owner.</span>
            {text.length >= 1500 && <span className="shrink-0 tabular-nums">{text.length}/2.000</span>}
          </p>
        </div>
      </aside>
    </>
  );
}
