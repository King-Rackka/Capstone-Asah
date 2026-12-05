export type Location = 'freezer' | 'etalase' | 'gudang';
export interface Stock {
  product_id: string;
  nama: string;
  kategori: string;
  location: Location;
  qty: number;
  min_stock: number | null;
  is_below_min: boolean;
}
export interface Product {
  id: string;
  nama: string;
  kategori: string;
  unit: string;
  is_active: boolean;
  track_stock: boolean;
}
export interface Movement {
  id: string | number;
  product_id: string;
  products: {
    nama: string;
  } | {
    nama: string;
  }[] | null;
  type: string;
  from_location: Location | null;
  to_location: Location | null;
  qty: number;
  reason: string | null;
  note: string | null;
  created_by: string;
  petugas_nama?: string | null;
  created_at: string;
}
export type Action = 'in' | 'fry' | 'production' | 'correction' | 'threshold';
export const labels: Record<Location, string> = { freezer: 'Freezer', etalase: 'Etalase', gudang: 'Gudang' };
export const categories: Record<string, string> = {
  potongan_ayam: 'Ayam',
  nasi: 'Nasi',
  perkedel: 'Perkedel',
  minuman: 'Minuman',
  es_krim: 'Es Krim',
  lainnya: 'Lainnya'
};
export const status = (s: Stock) => s.qty === 0 ? 'Habis' : s.min_stock === null ? 'Belum diatur' : s.is_below_min ? 'Menipis' : 'Aman';
