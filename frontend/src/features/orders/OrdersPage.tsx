import { useEffect, useState, useRef } from 'react';
import { RefreshCw, ShoppingCart, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import TransactionHistory from './TransactionHistory';
import TransactionDetailModal from './TransactionDetailModal';
import VoidTransactionModal from './VoidTransactionModal';
import OrderStats from './OrderStats';
import OrderFilters, { type CatalogCategory, type CatalogSort } from './OrderFilters';
import ProductCatalog from './ProductCatalog';
import OrderCart from './OrderCart';
import StoreStatus from './StoreStatus';
import PaymentModal from './PaymentModal';
import PaymentSuccessModal from './PaymentSuccessModal';
import StoreModal from './StoreModal';
import { isAxiosError } from 'axios';
import { getOrderCatalog, getOrdersError, getStoreCurrent, getTransactions, getClosingItems, createTransaction, settlePayment, openStore, reopenStore, closeStore, voidTransaction, cancelOjolOrder, markLossSettled } from './services/orders.service';
import { buildTransactionRequest, newClientRef, calculateCartTotal, formatRupiah, getOrderStatus, ORDER_STATUS_LABELS, sortTransactions, validateCart, wibDate } from './orders.utils';
import type { ClosingItem, CloseStoreRequest, CreateTransactionRequest, Transaction, CartItem, OrderProduct, TransactionHistoryItem, StoreCurrent, OrderDisplayStatus, PaymentMethod, SalesChannel, CancelReason } from './types/orders.types';
export default function OrdersPage() {
  const { accessToken, user } = useAuth();
  const navigate = useNavigate();
  const [detail, setDetail] = useState<TransactionHistoryItem | null>(null);
  const [cancel, setCancel] = useState<{
    transaction: TransactionHistoryItem;
    ojol: boolean;
  } | null>(null);
  const [loss, setLoss] = useState<TransactionHistoryItem | null>(null);
  const [payment, setPayment] = useState(false);
  const [tx, setTx] = useState<Transaction | null>(null);
  const [success, setSuccess] = useState<Transaction | null>(null);
  const [storeMode, setStoreMode] = useState<'open' | 'reopen' | 'close' | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');
  const [notice, setNotice] = useState('');
  const [retry, setRetry] = useState<CreateTransactionRequest | null>(null);
  const lock = useRef(false);
  const [catalog, setCatalog] = useState<OrderProduct[]>([]);
  const [closingItems, setClosingItems] = useState<ClosingItem[]>([]);
  const [rows, setRows] = useState<TransactionHistoryItem[]>([]);
  const [store, setStore] = useState<StoreCurrent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [note, setNote] = useState('');
  const [channel, setChannel] = useState<SalesChannel>('offline');
  const [method, setMethod] = useState<PaymentMethod>('tunai');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<CatalogCategory>('all');
  const [sort, setSort] = useState<CatalogSort>('asc');
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(6);
  const [filter, setFilter] = useState<OrderDisplayStatus | 'all'>('all');
  const [historyPage, setHistoryPage] = useState(1);
  const [historySize, setHistorySize] = useState(5);
  const [historySearch, setHistorySearch] = useState('');
  const [tab, setTab] = useState<'catalog' | 'cart' | 'history'>('catalog');
  useEffect(() => {
    if (!accessToken) return;
    const controller = new AbortController();
    const signal = controller.signal;
    Promise.all([
      getOrderCatalog(accessToken, signal),
      getStoreCurrent(signal).then(async (s) => ({
        s,
        t: await getTransactions(s.sesi_tertunda && s.sesi ? s.sesi.business_date : wibDate(), signal),
      })),
      getClosingItems(signal),
    ]).then(([c, { s, t }, closing]) => {
      if (!signal.aborted) {
        setCatalog(c);
        setClosingItems(closing);
        setStore(s);
        setRows(t);
        setError('');
      }
    }).catch(e => {
      if (!signal.aborted) setError(getOrdersError(e));
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [accessToken, revision]);
  const filtered = catalog.filter(p => (category === 'all' || p.kategori === category)
    && p.nama.toLocaleLowerCase('id').includes(search.trim().toLocaleLowerCase('id'))).sort((a, b) => sort === 'priceAsc'
      ? a.harga - b.harga
      : sort === 'priceDesc'
        ? b.harga - a.harga
        : sort === 'desc' ? b.nama.localeCompare(a.nama, 'id') : a.nama.localeCompare(b.nama, 'id'));
  const names = new Map(catalog.map(p => [p.id, p.nama]));
  const history = sortTransactions(rows).filter(t => (filter === 'all' || getOrderStatus(t) === filter)
    && (`${t.id} ${t.created_at} ${t.transaction_items.map(i => names.get(i.product_id) ?? i.product_id).join(' ')}`).toLowerCase().includes(historySearch.trim().toLowerCase()));
  const hp = Math.min(historyPage, Math.max(1, Math.ceil(history.length / historySize)));
  let total: number | null = null;
  try {
    total = calculateCartTotal(cart, catalog);
  }
  catch { /* missing product: prevent checkout */ }
  const disabled = loading || !!error || busy || !!retry || store?.sesi?.status !== 'open' || !!store?.sesi_tertunda;
  function changeQty(id: string, delta: number) {
    if (retry || busy)
      return; setCart(old => {
        const item = old.find(i => i.product_id === id);
        const next = item
          ? old.map(i => i.product_id === id ? { ...i, qty: i.qty + delta } : i).filter(i => i.qty > 0)
          : delta > 0 ? [...old, { product_id: id, qty: delta }] : old;
        return delta > 0 && (disabled || validateCart(next, catalog).length) ? old : next;
      });
  }
  function chooseFilter(v: OrderDisplayStatus | 'all') {
    setFilter(v);
    setHistoryPage(1);
    setTab('history');
  }
  function reload() {
    setLoading(true);
    setRevision(v => v + 1);
  }
  async function run(action: () => Promise<void>) {
    if (lock.current)
      return; lock.current = true; setBusy(true); setActionError(''); try {
        await action();
      }
    catch (e) {
      setActionError(getOrdersError(e));
    }
    finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function begin() {
    setTx(null);
    setActionError('');
    setPayment(true);
  }
  function create() {
    void run(async () => {
      const payload = retry ?? buildTransactionRequest(cart, catalog, channel, method, newClientRef(), note); setRetry(payload); let result; try {
        result = await createTransaction(payload);
      }
      catch (e) {
        if (isAxiosError(e) && e.response && [400, 401, 403, 404, 422].includes(e.response.status))
          setRetry(null);
        throw e;
      } setRetry(null); setCart([]); setNote(''); setChannel('offline'); setMethod('tunai'); reload(); if (result.deduplicated)
        setNotice('Pesanan sudah pernah tercatat sebelumnya — tidak ada transaksi baru yang dibuat.'); const t = result.transaction; if (getOrderStatus(t) === 'confirmed') {
        setPayment(false);
        setSuccess(t);
      }
      else if (getOrderStatus(t) === 'pending' || getOrderStatus(t) === 'failed') {
        setTx(t);
      }
      else {
        setPayment(false);
        setNotice('Transaksi sudah tercatat dengan status ' + ORDER_STATUS_LABELS[getOrderStatus(t)]);
      }
    });
  }
  function settle(result: 'paid' | 'failed', cash = false) {
    if (!tx)
      return; void run(async () => {
        const t = await settlePayment(tx.id, { result, switch_to_cash: cash }); setPayment(false); setTx(null); reload(); if (getOrderStatus(t) === 'confirmed')
          setSuccess(t);
        else
          setNotice('Pembayaran ditandai gagal. Ganti ke tunai atau batalkan melalui riwayat.');
      });
  }
  function storeAction(payload: CloseStoreRequest) {
    void run(async () => {
      if (storeMode === 'close') {
        if (rows.some(t => t.status === 'draft'))
          throw new Error('Selesaikan semua transaksi draft sebelum menutup toko.');
        const result = await closeStore(payload);
        setNotice(result.warnings?.length
          ? 'Toko ditutup dengan catatan: ' + JSON.stringify(result.warnings)
          : 'Toko berhasil ditutup.');
      }
      else if (storeMode === 'reopen') {
        await reopenStore(payload.note ?? '');
        setNotice('Toko dibuka ulang.');
      }
      else {
        await openStore(payload.note ?? undefined);
        setNotice('Toko berhasil dibuka.');
      } setStoreMode(null); reload();
    });
  }
  return <section className="@container/orders min-w-0 space-y-4 text-gray-900"><header className="flex flex-wrap items-center justify-between gap-3">
    <div>
      <h1 className="text-2xl font-bold">Pesanan</h1>
      <p className="mt-1 text-sm text-gray-500">Catat penjualan harian dan pantau status tiap pesanan.</p>
    </div>
    <button
      type="button"
      disabled={loading}
      onClick={() => {
        setLoading(true);
        setError('');
        setRevision(v => v + 1);
      }}
      className="flex items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm disabled:opacity-50"
    ><RefreshCw size={16} /> Muat ulang</button>
  </header><StoreStatus
      data={store}
      disabled={loading || busy || !!error || !!retry}
      onAction={() => {
        setActionError('');
        setStoreMode(store?.sesi?.status === 'open' ? 'close' : store?.sesi ? 'reopen' : 'open');
      }}
    />{notice
      && <div
        role="status"
        className="flex items-center justify-between gap-3 rounded-lg bg-green-50 p-3 text-sm text-green-800"
      >
        <span>
          {notice}
        </span>
        <button
          type="button"
          aria-label="Tutup notifikasi"
          onClick={() => setNotice('')}
          className="shrink-0 rounded-md p-1 hover:bg-green-100"
        >
          <X size={18} />
        </button>
      </div>}{retry && !payment
        && <button
          className="rounded-lg bg-amber-100 p-3 text-sm"
          onClick={begin}
        >Hasil transaksi belum pasti. Ulangi request yang sama.</button>}{loading && <p
          role="status"
          className="text-sm text-gray-500"
        >Memuat data pesanan...</p>}{error
          && <p
            role="alert"
            className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
          >
            {error}
          </p>}<OrderStats
      rows={rows}
      onFilter={chooseFilter}
      active={filter}
      unavailable={loading || !!error}
    /><div className="grid grid-cols-3 gap-2 @min-[950px]/orders:hidden">
      {([{ id: 'catalog', label: 'Buat pesanan' }, { id: 'cart', label: `Keranjang (${cart.reduce((n, i) => n + i.qty, 0)})` }, { id: 'history', label: 'Daftar pesanan' }] as const).map(t => <button
        type="button"
        key={t.id}
        onClick={() => setTab(t.id)}
        className={`rounded-lg px-2 py-3 text-xs font-semibold ${tab === t.id ? 'bg-brand text-white' : 'border border-gray-200 bg-white'}`}
      >
        {t.label}
      </button>)}
    </div><div className="grid items-start gap-4 @min-[950px]/orders:grid-cols-[minmax(0,2fr)_minmax(290px,1fr)]">
      <div
        className={`${tab === 'catalog' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 rounded-xl border border-gray-200 bg-white p-4`}
      >
        <div className="@container space-y-4">
          <header>
            <p className="text-xs font-bold uppercase text-brand">Buat pesanan</p>
            <h2 className="font-bold">Pilih menu lalu tambahkan ke keranjang</h2>
          </header>
          {!loading && !error && disabled
            && <p className="rounded-lg bg-amber-50 p-2 text-xs text-amber-800">
              {store?.sesi_tertunda
                ? 'Selesaikan sesi sebelumnya terlebih dahulu.'
                : 'Toko belum buka. Penambahan menu dinonaktifkan.'}
            </p>}
          <OrderFilters
            search={search}
            category={category}
            sort={sort}
            onSearch={v => {
              setSearch(v);
              setPage(1);
            }}
            onCategory={v => {
              setCategory(v);
              setPage(1);
            }}
            onSort={v => {
              setSort(v);
              setPage(1);
            }}
          />
          <ProductCatalog
            loading={loading && catalog.length === 0}
            failed={!!error && catalog.length === 0}
            products={filtered}
            catalog={catalog}
            cart={cart}
            page={page}
            size={size}
            onPage={setPage}
            onSize={v => {
              setSize(v);
              setPage(1);
            }}
            onAdd={id => changeQty(id, 1)}
            disabled={disabled}
          />
          <button
            type="button"
            onClick={() => setTab('cart')}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-brand p-3 text-sm font-semibold text-white @min-[950px]/orders:hidden"
          ><ShoppingCart size={16} /> Keranjang · {total === null ? '—' : formatRupiah(total)}</button>
        </div>
      </div>
      <div className={`${tab === 'cart' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0`}>
        <OrderCart
          cart={cart}
          catalog={catalog}
          total={total}
          note={note}
          channel={channel}
          method={method}
          onNote={v => {
            if (!retry)
              setNote(v);
          }}
          onChannel={v => {
            if (!retry)
              setChannel(v);
          }}
          onMethod={v => {
            if (!retry)
              setMethod(v);
          }}
          onQty={changeQty}
          disabled={disabled}
          onCheckout={begin}
        />
      </div>
    </div><section
      className={`${tab === 'history' ? 'block' : 'hidden'} @min-[950px]/orders:block min-w-0 space-y-3 rounded-xl border border-gray-200 bg-white p-4`}
    >
      <TransactionHistory
        rows={rows}
        history={history}
        names={names}
        filter={filter}
        search={historySearch}
        page={hp}
        size={historySize}
        disabled={busy || loading || !!error || !!retry}
        owner={user?.role === 'owner'}
        activeBusinessDate={store?.sesi?.business_date ?? wibDate()}
        onFilter={chooseFilter}
        onSearch={v => {
          setHistorySearch(v);
          setHistoryPage(1);
        }}
        onPage={setHistoryPage}
        onSize={v => {
          setHistorySize(v);
          setHistoryPage(1);
        }}
        onDetail={setDetail}
        onPay={t => {
          setTx(t);
          setActionError('');
          setPayment(true);
        }}
        onVoid={(transaction, ojol) => {
          setActionError('');
          setCancel({ transaction, ojol });
        }}
        onLoss={t => {
          setActionError('');
          setLoss(t);
        }}
      />
    </section>{detail
      && <TransactionDetailModal
        transaction={detail}
        names={names}
        onClose={() => setDetail(null)}
      />} {cancel
        && <VoidTransactionModal
          transaction={cancel.transaction}
          ojol={cancel.ojol}
          busy={busy}
          error={actionError}
          activeBusinessDate={store?.sesi?.business_date ?? wibDate()}
          onClose={() => setCancel(null)}
          onSubmit={(code: CancelReason, reason, platform) => {
            void run(async () => {
              if (cancel.ojol)
                await cancelOjolOrder(cancel.transaction.id, { reason, platform: platform || null });
              else
                await voidTransaction(cancel.transaction.id, { reason_code: code, reason }); setCancel(null); setNotice('Transaksi berhasil dibatalkan.'); reload();
            });
          }}
        />}{loss
          && <div
            role="dialog"
            aria-modal="true"
            aria-label="Lunasi kerugian"
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          >
            <section className="w-full max-w-sm space-y-4 rounded-xl bg-white p-5">
              <h2 className="font-bold">Lunasi kerugian</h2>
              <p className="text-sm">Konfirmasi kerugian {formatRupiah(Number(loss.loss_amount))} sudah diterima dari kasir.</p>
              {actionError
                && <p
                  role="alert"
                  className="text-sm text-red-700"
                >
                  {actionError}
                </p>}
              <div className="flex justify-end gap-2">
                <button
                  disabled={busy}
                  onClick={() => setLoss(null)}
                  className="rounded-lg border px-3 py-2 text-sm"
                >Kembali</button>
                <button
                  disabled={busy}
                  onClick={() => {
                    void run(async () => {
                      await markLossSettled(loss.id);
                      setLoss(null);
                      setNotice('Kerugian ditandai lunas.');
                      reload();
                    });
                  }}
                  className="rounded-lg bg-brand px-3 py-2 text-sm text-white disabled:opacity-50"
                >Konfirmasi</button>
              </div>
            </section>
          </div>}{payment
            && <PaymentModal
              key={tx?.id ?? 'new'}
              method={tx?.payment_method ?? retry?.payment_method ?? method}
              total={tx ? Number(tx.total) : retry?.total_confirm ?? total ?? 0}
              transaction={tx}
              busy={busy}
              error={actionError}
              onClose={() => {
                setPayment(false);
                setTx(null);
              }}
              onCreate={create}
              onSettle={settle}
            />}{success
              && <PaymentSuccessModal
                transaction={success}
                onClose={() => {
                  setSuccess(null);
                  setTab('catalog');
                }}
              />}{storeMode
                && <StoreModal
                  overdueDate={store?.sesi_tertunda ? store.sesi?.business_date : undefined}
                  mode={storeMode}
                  owner={user?.role === 'owner'}
                  onGoToInventory={() => {
                    if (user?.role !== 'owner') return;
                    setStoreMode(null);
                    navigate('/owner/inventory');
                  }}
                  closingItems={closingItems}
                  rows={rows}
                  date={store?.sesi?.business_date ?? store?.business_date ?? wibDate()}
                  busy={busy}
                  error={actionError}
                  onClose={() => setStoreMode(null)}
                  onSubmit={storeAction}
                />}</section>;
}
