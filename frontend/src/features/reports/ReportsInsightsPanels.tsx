import { useEffect, useMemo, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { AlertCircle, Bot, CalendarDays, Clock3, MessageSquareText, Package, Star } from 'lucide-react';
import api from '../../services/api';

type ApiResponse<T> = { success: true; data: T };
type Forecast = {
  forecast_date: string;
  product_id: string;
  nama: string | null;
  predicted_qty: number;
  model_version: string;
};
type Review = {
  id: string;
  isi: string;
  sentiment: 'positif' | 'negatif' | null;
  confidence: number | null;
  created_at: string;
  is_dummy?: boolean;
};
type ChatLog = {
  id: string;
  question: string;
  intent: string | null;
  confidence: number | null;
  answer: string | null;
  source: 'database' | 'rag' | 'fallback' | 'out_of_scope' | 'keluhan';
  latency_ms: number | null;
  created_at: string;
};

const card = 'min-w-0 rounded-2xl border border-gray-200/90 bg-white p-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)] sm:p-6';
const focusRing = 'focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand';
const number = (value: number, digits = 0) => new Intl.NumberFormat('id-ID', { maximumFractionDigits: digits }).format(value);
const wibToday = () => {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find((item) => item.type === type)?.value ?? '';
  return `${part('year')}-${part('month')}-${part('day')}`;
};
const dateLabel = (value: string) => new Date(`${value}T00:00:00+07:00`).toLocaleDateString('id-ID', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Jakarta' });
const dateTimeLabel = (value: string) => new Date(value).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Jakarta' });
const messages = {
  connection: 'Tidak dapat terhubung ke backend. Periksa koneksi lalu coba lagi.',
  failed: 'Data gagal dimuat. Coba perbarui kembali.',
};

function requestError(error: unknown) {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = (error as { response?: { data?: { error?: { message?: string } } } }).response;
    return response?.data?.error?.message ?? messages.failed;
  }
  return messages.connection;
}

function PanelHeader({ title, description, icon, action }: { title: string; description: string; icon: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <div className="flex items-center gap-2 text-brand">{icon}<h2 className="text-base font-semibold leading-snug text-gray-900">{title}</h2></div>
        <p className="mt-1 text-xs leading-relaxed text-gray-500">{description}</p>
      </div>
      {action}
    </div>
  );
}

function Empty({ title, detail }: { title: string; detail: string }) {
  return <div className="grid min-h-36 place-items-center rounded-xl bg-gray-50 px-5 py-8 text-center"><div><p className="text-sm font-medium text-gray-700">{title}</p><p className="mx-auto mt-1.5 max-w-lg text-xs leading-5 text-gray-500">{detail}</p></div></div>;
}

function PanelError({ text, onRetry }: { text: string; onRetry: () => void }) {
  return <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-800"><span className="flex min-w-0 items-center gap-2"><AlertCircle size={17} className="shrink-0" />{text}</span><button type="button" onClick={onRetry} className={`min-h-10 rounded-lg border border-red-200 bg-white px-3 font-medium hover:bg-red-100 ${focusRing}`}>Coba lagi</button></div>;
}

function LoadingRows() {
  return <div className="space-y-3" aria-label="Memuat data" aria-live="polite">{[0, 1, 2].map((key) => <div key={key} className="h-16 animate-pulse rounded-xl bg-gray-100" />)}</div>;
}

export function ForecastPanel({ refreshKey }: { refreshKey: number }) {
  const [forecastDate, setForecastDate] = useState(wibToday);
  const [selectedModel, setSelectedModel] = useState('');
  const [rows, setRows] = useState<Forecast[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the selected date or explicit refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ tanggal: string; prediksi: Forecast[] }>>('/forecasts', { params: { date: forecastDate } })
      .then((response) => {
        if (id === requestId.current) setRows(response.data.data.prediksi ?? []);
      })
      .catch((reason: unknown) => {
        if (id === requestId.current) setError(requestError(reason));
      })
      .finally(() => {
        if (id === requestId.current) setLoading(false);
      });
    return () => { requestId.current += 1; };
  }, [forecastDate, refreshKey, retryKey]);

  const modelVersions = useMemo(() => [...new Set(rows.map((row) => row.model_version))], [rows]);
  const activeModel = modelVersions.includes(selectedModel) ? selectedModel : modelVersions[0];
  const visibleRows = useMemo(() => rows.filter((row) => row.model_version === activeModel), [rows, activeModel]);
  const total = useMemo(() => visibleRows.reduce((sum, row) => sum + Number(row.predicted_qty), 0), [visibleRows]);
  // DS-08 ridge-v1 dilatih dari data simulasi; model baru harus ditinjau sebelum label ini berubah.
  const isDemoModel = activeModel === 'ridge-v1';

  return (
    <div className="space-y-5">
      <section className={card}>
        <PanelHeader
          title="Prediksi kebutuhan stok"
          description="Perkiraan jumlah terjual per produk untuk tanggal yang dipilih. Ini bukan saldo stok aktual."
          icon={<Package size={18} />}
          action={<label className="flex min-h-10 items-center gap-2 rounded-xl border border-gray-200 bg-white px-3 text-xs text-gray-600"><CalendarDays size={15} /><span className="sr-only">Tanggal prediksi</span><input aria-label="Tanggal prediksi" type="date" value={forecastDate} onChange={(event) => setForecastDate(event.target.value)} className={`min-w-0 bg-transparent text-sm text-gray-800 ${focusRing}`} /></label>}
        />
        {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
          <>
            <div className={`mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl px-3.5 py-3 text-xs leading-relaxed ${isDemoModel ? 'border border-amber-200 bg-amber-50 text-amber-900' : 'border border-blue-100 bg-blue-50 text-blue-900'}`}>
              <p className="min-w-0 flex-1">{isDemoModel ? <> <span className="mr-2 rounded-full bg-amber-100 px-2.5 py-1 font-semibold">Data simulasi</span>Output DS-08 {activeModel} dilatih dari data simulasi November 2026; gunakan sebagai referensi, lalu cek saldo aktual di Persediaan.</> : <>Model {activeModel} menghasilkan perkiraan, bukan saldo aktual. Verifikasi saldo di Persediaan.</>}</p>
              {modelVersions.length > 1 && <label className="flex min-h-10 items-center gap-2 rounded-lg border border-white/80 bg-white/80 px-2.5 text-xs"><span>Model</span><select aria-label="Pilih versi model prediksi" value={activeModel} onChange={(event) => setSelectedModel(event.target.value)} className={`max-w-36 bg-transparent text-sm ${focusRing}`}>{modelVersions.map((version) => <option key={version} value={version}>{version}</option>)}</select></label>}
            </div>
            <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
              <div className="rounded-xl bg-gray-50 p-3.5"><p className="text-xs text-gray-500">Tanggal prediksi</p><p className="mt-1 text-sm font-semibold text-gray-900">{dateLabel(forecastDate)}</p></div>
              <div className="rounded-xl bg-gray-50 p-3.5"><p className="text-xs text-gray-500">Produk diprediksi</p><p className="mt-1 text-sm font-semibold text-gray-900">{number(visibleRows.length)} produk</p></div>
              <div className="col-span-2 rounded-xl bg-gray-50 p-3.5 sm:col-span-1"><p className="text-xs text-gray-500">Jumlah prediksi · {activeModel}</p><p className="mt-1 text-sm font-semibold text-gray-900">{number(total, 1)} potong</p></div>
            </div>
            <div className="overflow-hidden rounded-xl border border-gray-200">
              <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-3 bg-gray-50 px-4 py-3 text-xs font-medium text-gray-500"><span>Produk</span><span className="text-right">Perkiraan terjual</span></div>
              <ul className="divide-y divide-gray-100">
                {visibleRows.map((row) => <li key={row.product_id} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-4 py-3.5"><span className="min-w-0 truncate text-sm font-medium text-gray-800">{row.nama ?? row.product_id}</span><span className="text-right text-sm font-semibold tabular-nums text-brand">{number(Number(row.predicted_qty), 1)} potong</span></li>)}
              </ul>
            </div>
          </>
        ) : <Empty title="Belum ada prediksi untuk tanggal ini" detail="Output DS-08 perlu dimuat ke tabel stock_forecasts agar dapat dibaca halaman ini. Pilih tanggal lain atau konfirmasi pemuatan data kepada tim DS." />}
      </section>

      <section className={card}>
        <PanelHeader title="Rekomendasi jadwal goreng" description="Ringkasan EDA DS-07. Jadwal ini bersumber dari simulasi, bukan instruksi operasional otomatis." icon={<Clock3 size={18} />} />
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          {/* Jadwal ini menyalin rekomendasi EDA DS-07 di data-science/README.md §Q1. */}
          {[
            ['07.30', 'Kloter pembukaan'],
            ['10.30–10.45', 'Kloter terbesar (sekitar 28%)'],
            ['12.45', 'Persiapan jam makan siang'],
            ['16.15', 'Persiapan sore'],
            ['18.15', 'Persiapan jam makan malam'],
          ].map(([time, note], index) => <article key={time} className="rounded-xl border border-gray-100 bg-gray-50 p-3.5"><span className="text-[11px] font-medium text-gray-400">Kloter {index + 1}</span><p className="mt-1 text-sm font-semibold tabular-nums text-gray-900">{time} WIB</p><p className="mt-1 text-xs leading-relaxed text-gray-500">{note}</p></article>)}
        </div>
        <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-xs leading-relaxed text-amber-900">EDA simulasi menunjukkan puncak penjualan sekitar 11.00–12.30 dan 18.15–20.00 WIB. Porsi kloter terakhir disarankan lebih kecil pada Senin–Kamis. Kalibrasikan kembali dengan transaksi nyata sebelum dipakai sebagai jadwal tetap.</p>
      </section>
    </div>
  );
}

export function ReviewsPanel({ from, to, refreshKey }: { from: string; to: string; refreshKey: number }) {
  const [rows, setRows] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the reporting period or explicit refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ dari: string; sampai: string; ulasan: Review[] }>>('/reviews', { params: { from, to } })
      .then((response) => { if (id === requestId.current) setRows(response.data.data.ulasan ?? []); })
      .catch((reason: unknown) => { if (id === requestId.current) setError(requestError(reason)); })
      .finally(() => { if (id === requestId.current) setLoading(false); });
    return () => { requestId.current += 1; };
  }, [from, to, refreshKey, retryKey]);

  const summary = useMemo(() => rows.reduce((result, row) => {
    if (row.sentiment === 'positif') result.positive += 1;
    else if (row.sentiment === 'negatif') result.negative += 1;
    else result.pending += 1;
    return result;
  }, { positive: 0, negative: 0, pending: 0 }), [rows]);
  const hasDummy = rows.some((row) => row.is_dummy);

  return (
    <section className={card}>
      <PanelHeader title="Ulasan pelanggan" description={`Ulasan yang tercatat pada ${dateLabel(from)}–${dateLabel(to)}. Sentimen dihitung oleh layanan AI.`} icon={<Star size={18} />} action={hasDummy ? <span className="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-800">Data contoh</span> : undefined} />
      {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
        <>
          <div className="mb-5 grid grid-cols-3 gap-2.5 sm:gap-3">
            <div className="rounded-xl bg-green-50 p-3"><p className="text-[11px] leading-tight text-green-700">Positif</p><p className="mt-1.5 text-xl font-bold tabular-nums text-green-800">{number(summary.positive)}</p></div>
            <div className="rounded-xl bg-red-50 p-3"><p className="text-[11px] leading-tight text-red-700">Negatif</p><p className="mt-1.5 text-xl font-bold tabular-nums text-red-800">{number(summary.negative)}</p></div>
            <div className="rounded-xl bg-gray-50 p-3"><p className="text-[11px] leading-tight text-gray-600">Menunggu analisis</p><p className="mt-1.5 text-xl font-bold tabular-nums text-gray-800">{number(summary.pending)}</p></div>
          </div>
          {summary.pending > 0 && <p className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-3 text-xs leading-relaxed text-amber-900">Sebagian ulasan tersimpan, tetapi belum memiliki label karena analisis sentimen belum berhasil. Ulasan tetap tersimpan; hasil sentimennya belum dapat disimpulkan.</p>}
          <ul className="space-y-3">
            {rows.slice(0, 20).map((row) => <li key={row.id} className="rounded-xl border border-gray-100 p-3.5 sm:p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${row.sentiment === 'positif' ? 'bg-green-100 text-green-800' : row.sentiment === 'negatif' ? 'bg-red-100 text-red-800' : 'bg-gray-100 text-gray-700'}`}>{row.sentiment ? `Sentimen ${row.sentiment}` : 'Belum dianalisis'}</span>
                <time className="text-xs text-gray-500" dateTime={row.created_at}>{dateTimeLabel(row.created_at)}</time>
              </div>
              <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-gray-800">{row.isi}</p>
              <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-gray-500">
                {typeof row.confidence === 'number' && <span>Keyakinan model {number(row.confidence * 100, 1)}%</span>}
                {row.is_dummy && <span className="rounded-full bg-amber-100 px-2 py-0.5 font-medium text-amber-800">Data contoh</span>}
              </div>
            </li>)}
          </ul>
          {rows.length > 20 && <p className="mt-4 text-center text-xs text-gray-500">Menampilkan 20 dari {number(rows.length)} ulasan terbaru (maksimal 200 dari API).</p>}
        </>
      ) : <Empty title="Belum ada ulasan pada periode ini" detail="Tab ini menampilkan ulasan yang sudah dikirim ke backend. Dataset pelatihan sentimen bukan ulasan pelanggan operasional." />}
    </section>
  );
}

const sourceNames: Record<ChatLog['source'], string> = {
  database: 'Data toko',
  rag: 'SOP',
  fallback: 'Jawaban cadangan',
  out_of_scope: 'Di luar topik',
  keluhan: 'Keluhan',
};
const intentNames: Record<string, string> = {
  cek_stok_potongan: 'Cek stok',
  cek_omzet: 'Cek omzet',
  tanya_sop: 'Tanya SOP',
  keluhan: 'Keluhan',
  out_of_scope: 'Di luar topik',
};

export function AssistantHistoryPanel({ from, to, refreshKey }: { from: string; to: string; refreshKey: number }) {
  const [source, setSource] = useState('');
  const [rows, setRows] = useState<ChatLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [retryKey, setRetryKey] = useState(0);
  const requestId = useRef(0);

  useEffect(() => {
    const id = ++requestId.current;
    // Request starts when the reporting period, filter, or refresh changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError('');
    void api.get<ApiResponse<{ dari: string; sampai: string; riwayat: ChatLog[] }>>('/chat-logs', { params: { from, to, ...(source ? { source } : {}) } })
      .then((response) => { if (id === requestId.current) setRows(response.data.data.riwayat ?? []); })
      .catch((reason: unknown) => { if (id === requestId.current) setError(requestError(reason)); })
      .finally(() => { if (id === requestId.current) setLoading(false); });
    return () => { requestId.current += 1; };
  }, [from, to, source, refreshKey, retryKey]);

  return (
    <section className={card}>
      <PanelHeader title="Riwayat Asisten" description={`Pertanyaan dan jawaban chatbot pada ${dateLabel(from)}–${dateLabel(to)}. Riwayat ini hanya dapat dilihat Owner.`} icon={<MessageSquareText size={18} />} action={<label className="flex min-h-10 items-center gap-2 rounded-xl border border-gray-200 bg-white px-3 text-xs text-gray-600"><span>Sumber jawaban</span><select aria-label="Filter sumber jawaban" value={source} onChange={(event) => setSource(event.target.value)} className={`max-w-36 bg-transparent text-sm text-gray-800 ${focusRing}`}><option value="">Semua sumber</option><option value="database">Data toko</option><option value="rag">SOP</option><option value="fallback">Jawaban cadangan</option><option value="out_of_scope">Di luar topik</option><option value="keluhan">Keluhan</option></select></label>} />
      {error ? <PanelError text={error} onRetry={() => setRetryKey((key) => key + 1)} /> : loading ? <LoadingRows /> : rows.length ? (
        <ol className="space-y-3">
          {rows.slice(0, 20).map((row) => <li key={row.id} className="rounded-xl border border-gray-100 p-3.5 sm:p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2"><span className="rounded-full bg-brand-soft px-2.5 py-1 text-xs font-semibold text-brand">{sourceNames[row.source] ?? row.source}</span>{row.intent && <span className="rounded-full bg-gray-100 px-2.5 py-1 text-xs text-gray-600">{intentNames[row.intent] ?? row.intent}</span>}</div>
              <time className="text-xs text-gray-500" dateTime={row.created_at}>{dateTimeLabel(row.created_at)}</time>
            </div>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div className="min-w-0 rounded-lg bg-gray-50 p-3"><p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500">Pertanyaan</p><p className="mt-1.5 whitespace-pre-wrap break-words text-sm leading-relaxed text-gray-800">{row.question}</p></div>
              <div className="min-w-0 rounded-lg bg-gray-50 p-3"><p className="text-[11px] font-semibold uppercase tracking-wide text-gray-500">Jawaban</p><p className="mt-1.5 whitespace-pre-wrap break-words text-sm leading-relaxed text-gray-800">{row.answer ?? 'Jawaban tidak tersedia.'}</p></div>
            </div>
            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
              {typeof row.confidence === 'number' && <span>Keyakinan {number(row.confidence * 100, 1)}%</span>}
              {typeof row.latency_ms === 'number' && <span>Waktu respons {number(row.latency_ms)} ms</span>}
            </div>
          </li>)}
        </ol>
      ) : <Empty title="Belum ada riwayat pada periode ini" detail="Pertanyaan dan jawaban baru muncul setelah chatbot berhasil memproses permintaan dan backend menyimpannya." />}
      {!loading && !error && rows.length > 20 && <p className="mt-4 text-center text-xs text-gray-500">Menampilkan 20 dari {number(rows.length)} riwayat terbaru (maksimal 200 dari API).</p>}
      {!loading && !error && rows.length > 0 && <p className="mt-4 flex items-center gap-1.5 border-t border-gray-100 pt-3 text-xs text-gray-500"><Bot size={14} />Jangan jadikan jawaban chatbot pengganti verifikasi saldo di halaman Persediaan.</p>}
    </section>
  );
}
