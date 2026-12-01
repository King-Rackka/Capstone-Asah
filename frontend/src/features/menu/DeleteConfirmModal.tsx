import { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { LoaderCircle, Trash2 } from 'lucide-react';

interface DeleteConfirmModalProps {
  name: string;
  kind: 'menu' | 'paket';
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export default function DeleteConfirmModal({ name, kind, busy, onCancel, onConfirm }: DeleteConfirmModalProps) {
  const dialog = useRef<HTMLDivElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    cancel.current?.focus();
    return () => { previous?.focus(); };
  }, []);
  const title = kind === 'menu' ? 'Menu' : 'Paket';
  return createPortal(
    <div className="fixed inset-0 z-[110] flex items-center justify-center bg-black/50 p-4" onClick={() => { if (!busy) onCancel(); }}>
      <div ref={dialog} role="alertdialog" aria-modal="true" aria-labelledby="delete-title" aria-describedby="delete-description" tabIndex={-1}
        className="w-full max-w-sm max-h-[90dvh] overflow-y-auto rounded-2xl bg-white p-5 shadow-xl sm:p-6"
        onClick={(event) => event.stopPropagation()}
        onKeyDown={(event) => {
          if (event.key === 'Escape' && !busy) { event.preventDefault(); onCancel(); }
          if (event.key === 'Tab') {
            const buttons = dialog.current?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)');
            if (!buttons?.length) { event.preventDefault(); return; }
            const first = buttons[0]; const last = buttons[buttons.length - 1];
            if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
            else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
          }
        }}>
        <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-red-600"><Trash2 size={24} /></div>
        <h2 id="delete-title" className="text-lg font-bold text-gray-900">Hapus {title}?</h2>
        <div id="delete-description" className="mt-2 space-y-2 text-sm text-gray-600">
          <p>Apakah kamu yakin ingin menghapus <strong className="break-words">{name}</strong>?</p>
          <p>Data yang sudah dihapus tidak dapat dikembalikan. Produk dengan riwayat sebaiknya dinonaktifkan.</p>
          {kind === 'paket' && <p className="rounded-lg bg-gray-50 p-3 text-xs">Menu penyusun paket tidak akan ikut terhapus.</p>}
        </div>
        <div className="mt-6 grid grid-cols-2 gap-2">
          <button ref={cancel} type="button" disabled={busy} onClick={onCancel} className="rounded-lg border border-gray-200 px-3 py-2.5 text-sm font-medium text-gray-600 hover:bg-gray-50 disabled:opacity-50">Batal</button>
          <button type="button" disabled={busy} onClick={onConfirm} className="flex items-center justify-center gap-2 rounded-lg bg-red-600 px-3 py-2.5 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50">{busy && <LoaderCircle size={16} className="animate-spin" />}{busy ? 'Menghapus...' : 'Ya, Hapus'}</button>
        </div>
      </div>
    </div>, document.body,
  );
}
