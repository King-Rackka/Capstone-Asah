export type MenuSort = 'name_asc' | 'name_desc' | 'price_asc' | 'price_desc';

export const sortOptions: { value: MenuSort; label: string }[] = [
  { value: 'name_asc', label: 'Nama A–Z' },
  { value: 'name_desc', label: 'Nama Z–A' },
  { value: 'price_asc', label: 'Harga terendah' },
  { value: 'price_desc', label: 'Harga tertinggi' },
];

const collator = new Intl.Collator('id-ID', { numeric: true, sensitivity: 'base' });
export function sortMenu<T extends { nama: string; harga: number }>(items: T[], sort: MenuSort): T[] {
  return [...items].sort((a, b) => {
    const name = collator.compare(a.nama, b.nama);
    switch (sort) {
      case 'name_desc': return -name;
      case 'price_asc': return a.harga - b.harga || name;
      case 'price_desc': return b.harga - a.harga || name;
      default: return name;
    }
  });
}
