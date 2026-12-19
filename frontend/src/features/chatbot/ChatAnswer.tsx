import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Package } from 'lucide-react';

const INVENTORY_PATH = '/owner/inventory';
// Tombol ke Persediaan hanya muncul kalau jawaban/pertanyaannya soal stok.
const STOCK_HINT = /\b(stok|persediaan|tersisa|sisa|habis|menipis)\b/i;
const fmt = (value: number) => new Intl.NumberFormat('id-ID', { maximumFractionDigits: 1 }).format(value);
const cap = (value: string) => value.charAt(0).toUpperCase() + value.slice(1);

/* ---------- Inline: **tebal**, *miring*, `kode` ---------- */
const TOKEN = /(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*)/g;
function inline(text: string): ReactNode[] {
  return text.split(TOKEN).filter(Boolean).map((part, index) => {
    if (part.length > 4 && part.startsWith('**') && part.endsWith('**')) {
      return <strong key={index} className="font-semibold text-gray-900">{part.slice(2, -2)}</strong>;
    }
    if (part.length > 2 && part.startsWith('`') && part.endsWith('`')) {
      return <code key={index} className="rounded bg-gray-100 px-1 py-0.5 text-[0.85em]">{part.slice(1, -1)}</code>;
    }
    if (part.length > 2 && part.startsWith('*') && part.endsWith('*')) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }
    return <span key={index}>{part}</span>;
  });
}

/* ---------- Normalisasi teks mentah dari AI ---------- */
function normalize(text: string) {
  let value = text.replace(/\r\n/g, '\n').trim();
  // Pecah nomor inline hanya untuk jawaban satu baris dengan urutan langkah 1, 2, 3, ...
  // Ini mencegah angka kuantitas seperti "maksimal 10. Jangan ditumpuk" menjadi langkah baru.
  const marks = [...value.matchAll(/(?:^|\s)(\d{1,2})[.)]\s+(?=\S)/g)];
  const isSingleLine = !value.includes('\n');
  const isSequentialList = marks.length >= 3 && marks.every((mark, index) => Number(mark[1]) === index + 1);
  if (isSingleLine && isSequentialList) {
    value = value.replace(/\s+(\d{1,2}[.)]\s+)(?=\S)/g, '\n$1');
  }
  return value;
}

// Paragraf panjang dipecah per 1–2 kalimat supaya ada jeda baca.
function chunkSentences(text: string): string[] {
  if (text.length <= 220) return [text];
  const sentences = text.replace(/([.!?])\s+/g, '$1\u0000').split('\u0000').map((item) => item.trim()).filter(Boolean);
  if (sentences.length < 3) return [text];
  const chunks: string[] = [];
  let current = '';
  for (const sentence of sentences) {
    if (current && current.length + sentence.length > 200) {
      chunks.push(current);
      current = sentence;
    } else {
      current = current ? `${current} ${sentence}` : sentence;
    }
  }
  if (current) chunks.push(current);
  return chunks;
}

/* ---------- Blok teks ---------- */
type Block =
  | { type: 'heading' | 'paragraph'; text: string }
  | { type: 'ordered'; start: number; items: string[] }
  | { type: 'unordered'; items: string[] };

function toBlocks(text: string): Block[] {
  const result: Block[] = [];
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    if (!line) continue;

    const heading = /^#{1,6}\s+(.+)$/.exec(line);
    if (heading) { result.push({ type: 'heading', text: heading[1] }); continue; }

    const ordered = /^(\d{1,3})[.)]\s+(.+)$/.exec(line);
    if (ordered) {
      const previous = result.at(-1);
      if (previous?.type === 'ordered') previous.items.push(ordered[2]);
      else result.push({ type: 'ordered', start: Number(ordered[1]), items: [ordered[2]] });
      continue;
    }

    const bullet = /^[-*•]\s+(.+)$/.exec(line);
    if (bullet) {
      const previous = result.at(-1);
      if (previous?.type === 'unordered') previous.items.push(bullet[1]);
      else result.push({ type: 'unordered', items: [bullet[1]] });
      continue;
    }

    for (const chunk of chunkSentences(line)) result.push({ type: 'paragraph', text: chunk });
  }
  return result;
}

function Blocks({ text }: { text: string }) {
  return <>{toBlocks(text).map((block, index) => {
    if (block.type === 'heading') return <p key={index} className="pt-1 font-semibold text-gray-900">{inline(block.text)}</p>;
    if (block.type === 'ordered') {
      return <ol key={index} className="space-y-2">
        {block.items.map((item, i) => <li key={i} className="flex gap-2.5">
          <span className="mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full bg-[#A0251B]/10 text-[11px] font-semibold tabular-nums text-[#A0251B]">{block.start + i}</span>
          <span className="min-w-0 flex-1">{inline(item)}</span>
        </li>)}
      </ol>;
    }
    if (block.type === 'unordered') {
      return <ul key={index} className="space-y-1.5">
        {block.items.map((item, i) => <li key={i} className="flex gap-2.5">
          <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#A0251B]/60" aria-hidden="true" />
          <span className="min-w-0 flex-1">{inline(item)}</span>
        </li>)}
      </ul>;
    }
    return <p key={index}>{inline(block.text)}</p>;
  })}</>;
}

/* ---------- Daftar stok: "X di freezer tersisa 11 potong." → kartu per produk ---------- */
type StockRow = { name: string; places: { place: string; qty: number; unit: string }[] };
const STOCK_SENTENCE = /([A-Za-z0-9][^.:\n]*?) di ([A-Za-z]+(?: [A-Za-z]+)?) tersisa (\d+(?:[.,]\d+)?) ([A-Za-z]+)\.?/g;

function parseStock(text: string) {
  const matches = [...text.matchAll(STOCK_SENTENCE)];
  if (matches.length < 3) return null;
  const first = matches[0];
  const last = matches[matches.length - 1];
  const start = first.index ?? 0;
  const end = (last.index ?? 0) + last[0].length;

  // Pastikan kalimat stok berurutan; kalau ada teks lain di tengah, tampilkan biasa saja.
  let middle = text.slice(start, end);
  for (const match of matches) middle = middle.replace(match[0], '');
  if (middle.replace(/[\s,;.]/g, '')) return null;

  const rows = new Map<string, StockRow>();
  for (const match of matches) {
    const name = match[1].trim();
    const row = rows.get(name) ?? { name, places: [] };
    row.places.push({ place: match[2].trim(), qty: Number(match[3].replace(',', '.')), unit: match[4] });
    rows.set(name, row);
  }
  return { lead: text.slice(0, start).trim(), tail: text.slice(end).trim(), rows: [...rows.values()] };
}

function StockList({ rows }: { rows: StockRow[] }) {
  return (
    <ul className="divide-y divide-gray-100 overflow-hidden rounded-xl border border-gray-200 bg-white">
      {rows.map((row) => {
        const units = [...new Set(row.places.map((place) => place.unit))];
        const total = row.places.reduce((sum, place) => sum + place.qty, 0);
        const hasBothLocations = ['freezer', 'etalase'].every((location) =>
          row.places.some((place) => place.place.toLowerCase() === location),
        );
        return (
          <li key={row.name} className="px-3.5 py-3">
            <div className="flex items-center justify-between gap-3">
              <span className="min-w-0 truncate font-semibold text-gray-900">{row.name}</span>
              {hasBothLocations && total === 0
                ? <span className="shrink-0 rounded-full bg-red-50 px-2 py-0.5 text-xs font-medium text-red-700">Habis</span>
                : hasBothLocations && units.length === 1 && <span className="shrink-0 text-xs tabular-nums text-gray-500">Total {fmt(total)} {units[0]}</span>}
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {row.places.map((place, index) => (
                <span
                  key={`${place.place}-${index}`}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs ${place.qty === 0 ? 'bg-gray-50 text-gray-400' : 'bg-[#A0251B]/10 text-[#8F2119]'}`}
                >
                  {cap(place.place)}<b className="tabular-nums">{fmt(place.qty)}</b>
                </span>
              ))}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/* ---------- Komponen utama ---------- */
export default function ChatAnswer({ text, source, question = '', showLink = true, onNavigate }: {
  text: string;
  source?: string;
  question?: string;
  /** Matikan di halaman Riwayat supaya tombolnya tidak berulang di tiap entri. */
  showLink?: boolean;
  /** Dipanggil setelah tautan dibuka agar panel chatbot menutup di halaman tujuan. */
  onNavigate?: () => void;
}) {
  const normalized = normalize(text);
  const stock = parseStock(normalized);
  const linkToInventory = showLink && source === 'database' && (STOCK_HINT.test(normalized) || STOCK_HINT.test(question));

  return (
    <div className="space-y-3 break-words text-sm leading-6 text-gray-800">
      {stock
        ? <>
          {stock.lead && <Blocks text={stock.lead} />}
          <StockList rows={stock.rows} />
          {stock.tail && <Blocks text={stock.tail} />}
        </>
        : <Blocks text={normalized} />}
      {linkToInventory && (
        <Link
          to={INVENTORY_PATH}
          onClick={onNavigate}
          className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-[#A0251B]/25 bg-[#A0251B]/5 px-3.5 py-2 text-xs font-semibold text-[#8F2119] transition hover:bg-[#A0251B]/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#A0251B]"
        >
          <Package size={15} aria-hidden="true" />
          Lihat di Persediaan
          <ArrowRight size={14} aria-hidden="true" />
        </Link>
      )}
    </div>
  );
}
