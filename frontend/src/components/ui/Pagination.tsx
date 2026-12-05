import InventorySelect from './Select';

import { ChevronLeft, ChevronRight } from 'lucide-react';
export default function Pagination({page,total,size,onPage,onSize,sizeOptions=[5,10,20]}:{page:number;total:number;size:number;onPage:(n:number)=>void;onSize?:(n:number)=>void;sizeOptions?:number[]}){
 const pages=Math.max(1,Math.ceil(total/size)); const current=Math.min(page,pages);
 return <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 px-3 py-3 text-xs text-gray-500"><span>Menampilkan {total?(current-1)*size+1:0}–{Math.min(current*size,total)} dari {total}</span><div className="flex flex-wrap items-center gap-2">{onSize&&<div className="w-[150px] shrink-0"><InventorySelect label="Jumlah per halaman" value={String(size)} onChange={v=>onSize(Number(v))} options={sizeOptions.map(n=>({value:String(n),label:`${n} / halaman`}))}/></div>}<button type="button" aria-label="Sebelumnya" disabled={current===1} onClick={()=>onPage(current-1)} className="rounded-lg border border-gray-200 p-2 disabled:opacity-40"><ChevronLeft size={17}/></button><span className="whitespace-nowrap tabular-nums">{current} / {pages}</span><button type="button" aria-label="Berikutnya" disabled={current===pages} onClick={()=>onPage(current+1)} className="rounded-lg border border-gray-200 p-2 disabled:opacity-40"><ChevronRight size={17}/></button></div></footer>
}
