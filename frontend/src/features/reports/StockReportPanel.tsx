import { useEffect, useState } from 'react';
import { getInventory, getMovements } from '../inventory/services/inventory.service';
import { labels, status } from '../inventory/types/inventory.types';
import type { Stock, Movement, Product } from '../inventory/types/inventory.types';

const box = 'rounded-2xl border border-gray-200 bg-white p-4 sm:p-6 space-y-4 min-w-0';
const control = 'min-h-11 rounded-xl border border-gray-200 px-3 bg-white max-w-full';
const kinds: Record<string, string> = { masuk: 'Stok masuk', goreng: 'Penggorengan', jual: 'Penjualan', koreksi: 'Koreksi', alokasi_perkedel: 'Alokasi perkedel', sisa_ke_perkedel: 'Sisa untuk perkedel', produksi_perkedel: 'Produksi perkedel' };
const movementName = (row: Movement) => (Array.isArray(row.products) ? row.products[0]?.nama : row.products?.nama) ?? 'Produk tidak tersedia';

function Pages({ page, count, change }: { page: number; count: number; change: (n: number) => void }) {
  const last = Math.max(1, Math.ceil(count / 5));
  return <div className="flex items-center justify-between gap-2 text-sm"><span>{count} baris · {page}/{last}</span><div className="flex gap-2"><button className={control} disabled={page <= 1} onClick={() => change(page - 1)}>Sebelumnya</button><button className={control} disabled={page >= last} onClick={() => change(page + 1)}>Berikutnya</button></div></div>;
}

export function StockReportPanel({ from, to, refreshKey }: { from: string; to: string; refreshKey: number }) {
  const [inventory, setInventory] = useState<{ stock: Stock[]; products: Product[] } | null>(null);
  const [movements, setMovements] = useState<Movement[] | null>(null);
  const [stockError, setStockError] = useState(false);
  const [movementError, setMovementError] = useState(false);
  const [query, setQuery] = useState('');
  const [location, setLocation] = useState('');
  const [kind, setKind] = useState('');
  const [stockPage, setStockPage] = useState(1);
  const [movementPage, setMovementPage] = useState(1);
  useEffect(() => {
    const controller = new AbortController();
    getInventory(controller.signal).then(value => { if (!controller.signal.aborted) { setInventory(value); setStockError(false); } }).catch(() => { if (!controller.signal.aborted) setStockError(true); });
    getMovements(from, to, kind, controller.signal).then(value => { if (!controller.signal.aborted) { setMovements(value); setMovementError(false); } }).catch(() => { if (!controller.signal.aborted) setMovementError(true); });
    return () => controller.abort();
  }, [from, to, refreshKey, kind]);
  const products = new Map(inventory?.products.map(p => [p.id, p]));
  const rows = (inventory?.stock ?? []).filter(row => products.has(row.product_id) && (!location || row.location === location) && row.nama.toLocaleLowerCase('id').includes(query.toLocaleLowerCase('id')));
  const history = (movements ?? []).filter(row => (!location || row.from_location === location || row.to_location === location) && movementName(row).toLocaleLowerCase('id').includes(query.toLocaleLowerCase('id')));
  return <div className="space-y-6 pb-24">
    <div className={box}><h2 className="text-xl font-semibold">Laporan stok</h2><p className="text-sm text-gray-600">Saldo menunjukkan kondisi saat dimuat. Periode {from} sampai {to} hanya berlaku untuk riwayat mutasi.</p><div className="flex flex-wrap gap-3"><input className={`${control} min-w-0 flex-1`} aria-label="Cari produk stok" placeholder="Cari produk…" value={query} onChange={e => { setQuery(e.target.value); setStockPage(1); setMovementPage(1); }} /><select aria-label="Lokasi stok" className={control} value={location} onChange={e => { setLocation(e.target.value); setStockPage(1); setMovementPage(1); }}><option value="">Semua lokasi</option>{Object.entries(labels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></div></div>
    <section className={box}><h3 className="text-lg font-semibold">Saldo saat ini</h3>{stockError ? <p role="alert">Saldo gagal dimuat. Tekan Perbarui laporan untuk mencoba lagi.</p> : !inventory ? <p role="status">Memuat saldo…</p> : <><p className="text-sm text-gray-600">{rows.filter(r => r.qty === 0).length} lokasi produk habis · {rows.filter(r => r.qty > 0 && r.is_below_min).length} menipis, sesuai filter.</p>{!rows.length && <p>Tidak ada stok yang sesuai filter.</p>}{rows.slice((stockPage - 1) * 5, stockPage * 5).map(row => <article key={`${row.product_id}-${row.location}`} className="rounded-xl border border-gray-200 p-4 space-y-2"><div className="flex flex-wrap justify-between gap-2"><strong className="break-words min-w-0">{row.nama}</strong><span>{status(row)}</span></div><p>{labels[row.location]} · {row.qty} {products.get(row.product_id)?.unit}</p><p className="text-sm text-gray-600">Batas minimum: {row.min_stock ?? 'Belum diatur'}</p></article>)}<Pages page={stockPage} count={rows.length} change={setStockPage} /></>}</section>
    <section className={box}><h3 className="text-lg font-semibold">Riwayat mutasi</h3><p className="text-sm text-gray-600">Maksimal 200 catatan terbaru per periode dan jenis mutasi. Pencarian dan lokasi menyaring catatan yang dimuat, bukan seluruh riwayat. Data dapat mencakup catatan simulasi; daftar ini bukan rekap total mutasi operasional.</p><select className={control} aria-label="Jenis mutasi" value={kind} onChange={e => { setKind(e.target.value); setMovements(null); setMovementError(false); setMovementPage(1); }}><option value="">Semua jenis</option>{Object.entries(kinds).map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select>{movementError ? <p role="alert">Riwayat gagal dimuat. Tekan Perbarui laporan untuk mencoba lagi.</p> : !movements ? <p role="status">Memuat riwayat…</p> : <>{movements.length === 200 && <p className="rounded-xl bg-amber-50 p-3">Batas 200 catatan tercapai. Sebagian riwayat mungkin tidak ditampilkan.</p>}{!history.length && <p>Tidak ada mutasi yang sesuai filter.</p>}{history.slice((movementPage - 1) * 5, movementPage * 5).map(row => <article key={row.id} className="rounded-xl border border-gray-200 p-4 space-y-2"><strong className="break-words">{movementName(row)}</strong><p>{kinds[row.type] ?? row.type} · {row.qty} unit produk</p><p className="text-sm">{row.from_location ? labels[row.from_location] : 'Dari luar'} → {row.to_location ? labels[row.to_location] : 'Keluar'}</p><p className="text-sm text-gray-600">{new Date(row.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })} WIB</p>{row.reason && <p className="break-words text-sm">Alasan: {row.reason}</p>}</article>)}<Pages page={movementPage} count={history.length} change={setMovementPage} /></>}</section>
  </div>;
}


