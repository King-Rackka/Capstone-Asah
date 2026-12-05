import { useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';

type Option = { value: string; label: string };
type Position = { left: number; top: number; width: number; maxHeight: number };

export default function InventorySelect({ value, onChange, options, label, disabled = false }: {
  value: string; onChange: (v: string) => void; options: Option[]; label: string; disabled?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [position, setPosition] = useState<Position | null>(null);
  const [host, setHost] = useState<HTMLElement | null>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const id = useId();
  const visible = open && !disabled;

  function toggle() {
    if (open) { setOpen(false); return; }
    setPosition(null);
    setOpen(true);
  }

  // Host portal dibaca di effect, bukan saat render — akses ref saat render dilarang.
  useEffect(() => {
    if (visible) setHost(trigger.current?.closest('dialog') ?? document.body);
  }, [visible]);

  useEffect(() => {
    if (!visible) return;
    const place = () => {
      const anchor = trigger.current;
      if (!anchor) return;
      const rect = anchor.getBoundingClientRect();
      const viewport = window.visualViewport;
      const leftEdge = (viewport?.offsetLeft ?? 0) + 8;
      const rightEdge = (viewport?.offsetLeft ?? 0) + (viewport?.width ?? window.innerWidth) - 8;
      const topEdge = (viewport?.offsetTop ?? 0) + 8;
      const bottomEdge = (viewport?.offsetTop ?? 0) + (viewport?.height ?? window.innerHeight) - 8;
      if (rect.bottom < topEdge || rect.top > bottomEdge) { setOpen(false); return; }
      const width = Math.min(Math.max(rect.width, 160), rightEdge - leftEdge);
      const desired = Math.min(240, options.length * 40 + 10);
      const below = Math.max(0, bottomEdge - rect.bottom - 6);
      const above = Math.max(0, rect.top - topEdge - 6);
      const upward = below < desired && above > below;
      const maxHeight = Math.min(desired, upward ? above : below);
      setPosition({ left: Math.max(leftEdge, Math.min(rect.left, rightEdge - width)), top: upward ? rect.top - 6 - maxHeight : rect.bottom + 6, width, maxHeight });
    };
    const outside = (e: PointerEvent) => {
      const target = e.target as Node;
      if (!trigger.current?.contains(target) && !menu.current?.contains(target)) setOpen(false);
    };
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setOpen(false); trigger.current?.focus(); }
    };
    place();
    document.addEventListener('pointerdown', outside);
    document.addEventListener('keydown', escape, true);
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    window.visualViewport?.addEventListener('resize', place);
    window.visualViewport?.addEventListener('scroll', place);
    return () => {
      document.removeEventListener('pointerdown', outside);
      document.removeEventListener('keydown', escape, true);
      window.removeEventListener('resize', place);
      window.removeEventListener('scroll', place, true);
      window.visualViewport?.removeEventListener('resize', place);
      window.visualViewport?.removeEventListener('scroll', place);
    };
  }, [visible, options.length]);

  return <div className="relative w-full min-w-0">
    <button ref={trigger} type="button" disabled={disabled} aria-label={label} aria-expanded={visible} aria-controls={visible ? id : undefined} onClick={toggle} className="flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-gray-200 bg-white px-3 text-left text-sm text-gray-600 focus-visible:outline-2 focus-visible:outline-brand disabled:opacity-50">
      <span className="truncate">{options.find(o => o.value === value)?.label ?? 'Pilih...'}</span><ChevronDown size={16} className={`shrink-0 transition-transform ${visible ? 'rotate-180' : ''}`} />
    </button>
    {visible && host && position && createPortal(<div ref={menu} id={id} role="group" aria-label={label} style={{ ...position, position: 'fixed', zIndex: 1000 }} className="box-border overflow-y-auto overscroll-contain rounded-lg border border-gray-200 bg-white p-1 shadow-lg [scrollbar-width:thin]">
      {options.map(o => <button key={o.value} type="button" aria-pressed={value === o.value} onClick={() => { onChange(o.value); setOpen(false); trigger.current?.focus(); }} className={`flex h-10 w-full items-center justify-between gap-2 rounded-md px-3 text-left text-sm ${value === o.value ? 'bg-brand-soft font-medium text-brand' : 'text-gray-700 hover:bg-gray-50'}`}><span className="truncate" title={o.label}>{o.label}</span>{value === o.value && <Check size={16} className="shrink-0" />}</button>)}
    </div>, host)}
  </div>;
}
