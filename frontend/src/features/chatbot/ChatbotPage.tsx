import { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import api from '../../services/api';

type Entry = { id: string; question: string; answer: string; source: string; created_at: string };
type Answer = { answer: string; source: string; fallback: boolean; chat_log_id: string };
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(new Date());
function message(error: unknown) {
  if (axios.isAxiosError(error)) {
    if (!error.response) return 'Koneksi terputus atau waktu tunggu habis. Perbarui riwayat sebelum mengirim ulang; pertanyaan mungkin sudah tersimpan.';
    return error.response.data?.error?.message ?? 'Asisten belum dapat memproses permintaan. Coba lagi nanti.';
  }
  return 'Terjadi kesalahan saat memuat asisten.';
}

export default function ChatbotPage() {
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
  useEffect(() => {
    const controller = new AbortController();
    const version = ++historyVersion.current;
    api.get<{ data: { riwayat: Entry[] } }>('/chat-logs', { params: { from: date, to: date }, signal: controller.signal })
      .then(response => { if (version === historyVersion.current) setEntries([...response.data.data.riwayat].reverse()); })
      .catch(reason => { if (!controller.signal.aborted) setHistoryError(message(reason)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [date, refresh]);

  function reload(nextDate = date) {
    setLoading(true);
    setHistoryError('');
    setEntries([]);
    setDate(nextDate);
    setRefresh(value => value + 1);
  }

  async function send(event: React.FormEvent) {
    event.preventDefault();
    const question = text.trim();
    if (sending.current || loading || !question || question.length > 2000) return;
    sending.current = true;
    setBusy(true);
    setError('');
    try {
      const response = await api.post<{ data: Answer }>('/chat', { text: question }, { timeout: 35000 });
      const answer = response.data.data;
      setText('');
      if (date === today()) {
        setEntries(previous => [...previous, { id: answer.chat_log_id, question, answer: answer.answer, source: answer.fallback ? 'fallback' : answer.source, created_at: new Date().toISOString() }]);
      } else {
        reload(today());
      }
    } catch (reason) { setError(message(reason)); }
    finally { sending.current = false; setBusy(false); }
  }

  return <section className="mx-auto flex w-full max-w-3xl flex-col gap-4">
    <header><h1 className="text-2xl font-bold text-gray-900">Asisten Madani AI</h1><p className="mt-1 text-sm text-gray-600">Tanyakan stok, omzet, SOP, atau sampaikan keluhan operasional. Setiap pertanyaan diproses mandiri.</p></header>
    <div className="flex flex-wrap items-center gap-3">
      <label className="text-sm">Riwayat tanggal <input aria-label="Tanggal riwayat" type="date" value={date} max={today()} disabled={busy || loading} onChange={event => { if (event.target.value) reload(event.target.value); }} className="rounded-lg border p-2" /></label>
      <button type="button" disabled={busy || loading} onClick={() => reload()} className="rounded-lg border bg-white px-3 py-2 text-sm disabled:opacity-50">Perbarui riwayat</button>
      <span className="text-xs text-gray-500">WIB · Maksimal 200 catatan per tanggal</span>
    </div>
    {historyError && <p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-800">{historyError}</p>}
    <div aria-label="Percakapan" aria-busy={loading || busy} className="max-h-[55dvh] min-h-64 space-y-4 overflow-y-auto rounded-2xl border bg-gray-50 p-4">
      {loading ? <p role="status">Memuat riwayat…</p> : entries.length === 0 && !historyError ? <p className="text-sm text-gray-600">Belum ada riwayat pada tanggal ini. Contoh pertanyaan: “Berapa omzet hari ini?”</p> : null}
      {entries.map(entry => <article key={entry.id} className="space-y-2">
        <div className="ml-6 whitespace-pre-wrap break-words rounded-xl bg-brand p-3 text-sm text-white"><span className="block text-xs font-bold">Pertanyaan owner</span>{entry.question}</div>
        <div className="mr-6 whitespace-pre-wrap break-words rounded-xl border bg-white p-3 text-sm text-gray-800"><span className="mb-1 block text-xs font-bold text-brand">Asisten · {entry.source === 'fallback' ? 'Jawaban cadangan' : entry.source}</span>{entry.answer}<time className="mt-2 block text-xs text-gray-500">{new Date(entry.created_at).toLocaleTimeString('id-ID', { timeZone: 'Asia/Jakarta', hour: '2-digit', minute: '2-digit' })} WIB</time></div>
      </article>)}
      {busy && <p role="status" className="text-sm text-gray-600">Asisten sedang memproses pertanyaan…</p>}
    </div>
    <form onSubmit={event => void send(event)} className="space-y-2 rounded-2xl border bg-white p-4">
      <label htmlFor="chat-question" className="text-sm font-semibold">Pertanyaan untuk asisten</label>
      <textarea id="chat-question" value={text} onChange={event => setText(event.target.value)} maxLength={2000} disabled={busy} rows={3} className="w-full resize-y rounded-xl border p-3 text-sm focus:ring-2 focus:ring-brand" placeholder="Contoh: Paha atas di freezer sisa berapa?" />
      {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      <div className="flex items-center justify-between gap-2"><span className="text-xs text-gray-500">{text.length}/2.000 karakter</span><button type="submit" disabled={busy || loading || !text.trim()} className="min-h-11 rounded-xl bg-brand px-5 py-2 font-semibold text-white disabled:opacity-50">{busy ? 'Memproses…' : 'Kirim pertanyaan'}</button></div>
    </form>
  </section>;
}
