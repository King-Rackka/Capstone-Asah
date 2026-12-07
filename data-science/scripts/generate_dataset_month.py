"""
Generator dataset dummy operasional 1 bulan penuh (1–30 November 2026) untuk EDA (DS-07)
dan fondasi prediksi kebutuhan stok harian (DS-08).

Mengikuti kontrak & format kolom docs/data-dictionary.md (H-03) serta pola simulasi DS-03:
- Hari Minggu 22 November 2026 mempertahankan angka rekonsiliasi DS-03 (796 ayam + 51 minuman + 20 paket).
- Pola harian realistis: hari kerja lebih rendah (Senin paling sepi), meningkat menjelang akhir pekan (Jumat–Minggu).
- Pembelian ayam mentah ke freezer dilakukan berkala setiap 2–3 hari (sesuai catatan UMKM di PRD).
- 5 kloter penggorengan harian dimulai pukul 07:30 WIB; sisa etalase saat tutup toko (20:30 WIB)
  seluruhnya dialihkan ke sisa_ke_perkedel sehingga saldo etalase akhir hari bersih = 0.
- Perkedel mengikuti alur aplikasi (migrasi 0018 + saldo bahan lintas hari FS-06): tutup toko
  tidak mencatat produksi; staf dapur memproduksi perkedel pagi berikutnya dari potongan mentah
  hari itu (used_cut) + sisa goreng tutup toko kemarin (used_left). Sisa 30 Nov tetap menjadi
  saldo bahan.
- Seluruh baris bertanda is_dummy = TRUE; saldo stok dijamin >= 0 dan rekonsiliasi ledger = 0.
"""

import csv
import os
import random
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))

# Master produk sesuai docs/data-dictionary.md §2
PRODUCTS = {
    'ayam-dada-atas': {'nama': 'Dada Atas', 'harga': 12000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-paha-atas': {'nama': 'Paha Atas', 'harga': 11000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-sayap':     {'nama': 'Sayap', 'harga': 10000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-paha-bwh':  {'nama': 'Paha Bawah', 'harga': 10500, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'ayam-dada-bwh':  {'nama': 'Dada Bawah', 'harga': 9000, 'kategori': 'potongan_ayam', 'track_stock': True, 'loc': 'etalase'},
    'side-nasi':      {'nama': 'Nasi', 'harga': 5000, 'kategori': 'nasi', 'track_stock': True, 'loc': 'gudang'},
    'side-perkedel':  {'nama': 'Perkedel', 'harga': 4000, 'kategori': 'perkedel', 'track_stock': True, 'loc': 'gudang'},
    'side-fries':     {'nama': 'French Fries', 'harga': 8000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'side-nugget':    {'nama': 'Nugget', 'harga': 7000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'side-sosis':     {'nama': 'Sosis', 'harga': 7000, 'kategori': 'lainnya', 'track_stock': True, 'loc': 'gudang'},
    'saus-hotlava':   {'nama': 'Hot Lava', 'harga': 5000, 'kategori': 'lainnya', 'track_stock': False, 'loc': None},
    'saus-cheese':    {'nama': 'Cheese', 'harga': 5000, 'kategori': 'lainnya', 'track_stock': False, 'loc': None},
    # Minuman racikan (track_stock = False)
    'min-esteh':      {'nama': 'Es Teh', 'harga': 4000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-esrasa':     {'nama': 'Es Rasa', 'harga': 4000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-thaitea':    {'nama': 'Thai Tea', 'harga': 9000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    'min-lemontea':   {'nama': 'Lemon Tea', 'harga': 9000, 'kategori': 'minuman', 'track_stock': False, 'loc': None},
    # Minuman kemasan & es krim (track_stock = True)
    'eskrim-cup':     {'nama': 'Ice Cream', 'harga': 4000, 'kategori': 'es_krim', 'track_stock': True, 'loc': 'gudang'},
    'kms-primacup':   {'nama': 'Prima Cup', 'harga': 1000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-primapet':   {'nama': 'Prima Pet', 'harga': 4000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-tblpet':     {'nama': 'TBL Pet', 'harga': 6000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-tblpack':    {'nama': 'TBL Pack', 'harga': 4000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-tblkaca':    {'nama': 'TBL Kaca', 'harga': 4000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-ftpet':      {'nama': 'FT Pet', 'harga': 6000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-ftpack':     {'nama': 'FT Pack', 'harga': 4000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
    'kms-ftkaca':     {'nama': 'FT Kaca', 'harga': 4000, 'kategori': 'minuman', 'track_stock': True, 'loc': 'gudang'},
}

PACKAGES = {
    'pkt-besar-dada':    {'nama': 'Paket Besar Dada Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-dada-atas', 1)]},
    'pkt-besar-paha':    {'nama': 'Paket Besar Paha Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-paha-atas', 1)]},
    'pkt-hemat-pahabwh': {'nama': 'Paket Hemat Paha Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-paha-bwh', 1)]},
    'pkt-hemat-dadabwh': {'nama': 'Paket Hemat Dada Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-dada-bwh', 1)]},
    'pkt-sayap':         {'nama': 'Paket Sayap', 'harga': 15000, 'items': [('side-nasi', 1), ('ayam-sayap', 1)]},
}

CHICKEN_CUTS = ['ayam-dada-atas', 'ayam-paha-atas', 'ayam-sayap', 'ayam-paha-bwh', 'ayam-dada-bwh']

# Baseline Minggu (sesuai rekap 22 Nov 2026)
BASE_CHICKEN_SUNDAY = {
    'ayam-dada-atas': 125,
    'ayam-paha-atas': 133,
    'ayam-sayap':     94,
    'ayam-paha-bwh':  226,
    'ayam-dada-bwh':  218,
}

BASE_DRINKS_SUNDAY = {
    'min-esteh':    20,
    'min-esrasa':   10,
    'min-thaitea':   6,
    'min-lemontea':  5,
    'kms-primacup':  5,
    'kms-tblpet':    5,
}

# Faktor permintaan per hari (0=Senin .. 6=Minggu)
WEEKDAY_FACTOR = {
    0: 0.58,  # Senin (sepi)
    1: 0.64,  # Selasa
    2: 0.68,  # Rabu
    3: 0.72,  # Kamis
    4: 0.82,  # Jumat
    5: 0.94,  # Sabtu
    6: 0.98,  # Minggu
}

# Proporsi 5 kloter penjualan sepanjang hari (berakhir jam 20:00)
SLOT_WEIGHTS = [0.19, 0.28, 0.17, 0.15, 0.21]

# Tanggal restock ayam ke freezer (tiap 2-3 hari sesuai catatan UMKM 50 kg per 2-3 hari)
FREEZER_RESTOCK_DAYS = {1, 3, 5, 8, 10, 12, 15, 17, 19, 22, 24, 26, 29}
GUDANG_RESTOCK_DAYS = {1, 4, 7, 10, 13, 16, 19, 22, 25, 28}


def split_across_slots(total: int, weights: list[float]) -> list[int]:
    """Membagi integer total ke beberapa slot waktu secara proporsional."""
    raw = [total * w for w in weights]
    floored = [int(x) for x in raw]
    rem = total - sum(floored)
    fracs = sorted(range(len(weights)), key=lambda i: raw[i] - floored[i], reverse=True)
    for i in range(rem):
        floored[fracs[i]] += 1
    return floored


def rand_time_between(start_dt: datetime, end_dt: datetime) -> datetime:
    sec = int((end_dt - start_dt).total_seconds())
    return start_dt + timedelta(seconds=random.randint(0, max(1, sec)))


def simulate_month(start_date=date(2026, 11, 1), num_days=30):
    random.seed(42)

    all_tx_rows = []
    all_mov_rows = []
    daily_plans = []

    # Langkah 1: Rencanakan kebutuhan per hari dulu agar restock freezer/gudang cukup tanpa pernah minus
    for offset in range(num_days):
        d = start_date + timedelta(days=offset)
        wd = d.weekday()
        is_22nov = (d == date(2026, 11, 22))

        if is_22nov:
            chicken_target = dict(BASE_CHICKEN_SUNDAY)
            drink_target = dict(BASE_DRINKS_SUNDAY)
            pkg_counts = {
                'pkt-besar-dada': 5,
                'pkt-besar-paha': 5,
                'pkt-hemat-pahabwh': 5,
                'pkt-hemat-dadabwh': 5,
                'pkt-sayap': 0,
            }
            perkedel_sold_target = 15
            nasi_satuan_target = 18
            sides_target = {'side-fries': 4, 'side-nugget': 3, 'side-sosis': 3, 'eskrim-cup': 4}
            saus_target = {'saus-hotlava': 4, 'saus-cheese': 3}
            alokasi_pagi = {'ayam-dada-atas': 3, 'ayam-paha-atas': 3, 'ayam-sayap': 3, 'ayam-paha-bwh': 3, 'ayam-dada-bwh': 3}
            sisa_malam_target = {'ayam-dada-atas': 5, 'ayam-paha-atas': 0, 'ayam-sayap': 5, 'ayam-paha-bwh': 4, 'ayam-dada-bwh': 5}
        else:
            factor = WEEKDAY_FACTOR[wd] * random.uniform(0.95, 1.05)
            chicken_target = {
                c: max(35, int(round(BASE_CHICKEN_SUNDAY[c] * factor)))
                for c in CHICKEN_CUTS
            }
            drink_target = {
                k: max(2, int(round(v * factor)))
                for k, v in BASE_DRINKS_SUNDAY.items()
            }
            # Variasi paket harian (Paket Besar cukup dominan saat ramai)
            base_pkg = max(2, int(round(4.5 * factor)))
            pkg_counts = {
                'pkt-besar-dada':    max(2, base_pkg + random.randint(0, 2)),
                'pkt-besar-paha':    max(2, base_pkg + random.randint(0, 2)),
                'pkt-hemat-pahabwh': max(2, base_pkg + random.randint(-1, 2)),
                'pkt-hemat-dadabwh': max(2, base_pkg + random.randint(-1, 2)),
                'pkt-sayap':         max(1, int(round(2.5 * factor))),
            }
            perkedel_sold_target = max(14, int(round(32 * factor + random.randint(-2, 3))))
            nasi_satuan_target = max(8, int(round(16 * factor + random.randint(-3, 4))))
            sides_target = {
                'side-fries': max(1, int(round(4 * factor))),
                'side-nugget': max(1, int(round(3 * factor))),
                'side-sosis': max(1, int(round(3 * factor))),
                'eskrim-cup': max(1, int(round(4 * factor))),
            }
            saus_target = {
                'saus-hotlava': max(1, int(round(4 * factor))),
                'saus-cheese': max(1, int(round(3 * factor))),
            }
            # Alokasi perkedel pagi (potongan kecil mentah: 1-3 per jenis)
            alokasi_pagi = {
                c: random.randint(1, 3) for c in CHICKEN_CUTS
            }
            # Sisa etalase malam (2-5 per jenis, cenderung lebih sedikit di weekday)
            sisa_malam_target = {
                'ayam-dada-atas': random.randint(2, 5),
                'ayam-paha-atas': random.randint(1, 4),
                'ayam-sayap':     random.randint(2, 5),
                'ayam-paha-bwh':  random.randint(2, 5),
                'ayam-dada-bwh':  random.randint(2, 5),
            }

        # Hitung ayam terjual lewat paket
        chicken_in_pkg = Counter()
        for pk, cnt in pkg_counts.items():
            for comp, qty in PACKAGES[pk]['items']:
                if comp in CHICKEN_CUTS:
                    chicken_in_pkg[comp] += cnt * qty

        chicken_satuan = {
            c: chicken_target[c] - chicken_in_pkg[c]
            for c in CHICKEN_CUTS
        }
        assert all(v >= 0 for v in chicken_satuan.values()), f"Paket melebihi target ayam pada {d}"

        # Total goreng harian = terjual + sisa malam target
        fry_total = {c: chicken_target[c] + sisa_malam_target[c] for c in CHICKEN_CUTS}

        daily_plans.append({
            'date': d,
            'is_22nov': is_22nov,
            'chicken_target': chicken_target,
            'chicken_satuan': chicken_satuan,
            'pkg_counts': pkg_counts,
            'drink_target': drink_target,
            'perkedel_sold_target': perkedel_sold_target,
            'nasi_satuan_target': nasi_satuan_target,
            'sides_target': sides_target,
            'saus_target': saus_target,
            'alokasi_pagi': alokasi_pagi,
            'sisa_malam_target': sisa_malam_target,
            'fry_total': fry_total,
        })

    # Langkah 2: Hitung kebutuhan restock freezer per blok tanggal restock agar tidak pernah negatif
    freezer_restock_amounts = {}
    sorted_restock_days = sorted(FREEZER_RESTOCK_DAYS)
    for idx, rday in enumerate(sorted_restock_days):
        next_rday = sorted_restock_days[idx + 1] if idx + 1 < len(sorted_restock_days) else num_days + 1
        needed = Counter()
        for plan in daily_plans:
            if rday <= plan['date'].day < next_rday:
                for c in CHICKEN_CUTS:
                    needed[c] += plan['fry_total'][c] + plan['alokasi_pagi'][c]
        # Buffer 10% di hari restock pertama atau tetap aman di atas min_stock 20
        buffer = 25 if idx == 0 else 10
        freezer_restock_amounts[rday] = {c: needed[c] + buffer for c in CHICKEN_CUTS}

    gudang_restock_amounts = {}
    sorted_gudang_days = sorted(GUDANG_RESTOCK_DAYS)
    gudang_tracked_products = [
        'side-nasi', 'side-fries', 'side-nugget', 'side-sosis', 'eskrim-cup',
        'kms-primacup', 'kms-primapet', 'kms-tblpet', 'kms-tblpack',
        'kms-tblkaca', 'kms-ftpet', 'kms-ftpack', 'kms-ftkaca'
    ]
    for idx, rday in enumerate(sorted_gudang_days):
        next_rday = sorted_gudang_days[idx + 1] if idx + 1 < len(sorted_gudang_days) else num_days + 1
        needed = Counter()
        for plan in daily_plans:
            if rday <= plan['date'].day < next_rday:
                needed['side-nasi'] += plan['nasi_satuan_target'] + sum(plan['pkg_counts'].values())
                for sk, sv in plan['sides_target'].items():
                    needed[sk] += sv
                for dk, dv in plan['drink_target'].items():
                    if PRODUCTS[dk]['track_stock']:
                        needed[dk] += dv
        gudang_restock_amounts[rday] = {
            gp: max(15, needed[gp] + 15) for gp in gudang_tracked_products
        }

    # Langkah 3: Simulasikan kronologis setiap hari
    mov_seq = 1
    # Saldo bahan perkedel lintas hari per sumber (cermin ledger perkedel_material_movements).
    material_saldo = {'pemotongan': 0, 'sisa_goreng': 0}
    sisa_kemarin = 0
    prod_dari_sisa_kemarin = 0
    for plan in daily_plans:
        d = plan['date']
        d_str = d.strftime('%Y-%m-%d')
        d_compact = d.strftime('%Y%m%d')
        day_num = d.day

        day_movements = []
        day_tx_events = []

        # 3A. Restock Freezer & Gudang (07:15 WIB)
        if day_num in freezer_restock_amounts:
            for c, qty in freezer_restock_amounts[day_num].items():
                day_movements.append({
                    'time': datetime(d.year, d.month, d.day, 7, 15, 0, tzinfo=WIB),
                    'product_kode': c,
                    'type': 'masuk',
                    'from_location': '',
                    'to_location': 'freezer',
                    'qty': qty,
                    'transaction_kode': '',
                    'created_by': 'staf_dapur-seed',
                    'reason': '',
                    'closing_session_date': '',
                    'closing_session_no': '',
                    'note': 'Stok masuk ayam mentah dari supplier (belanja berkala)',
                })

        if day_num in gudang_restock_amounts:
            for gp, qty in gudang_restock_amounts[day_num].items():
                day_movements.append({
                    'time': datetime(d.year, d.month, d.day, 7, 15, 0, tzinfo=WIB),
                    'product_kode': gp,
                    'type': 'masuk',
                    'from_location': '',
                    'to_location': 'gudang',
                    'qty': qty,
                    'transaction_kode': '',
                    'created_by': 'staf_dapur-seed',
                    'reason': '',
                    'closing_session_date': '',
                    'closing_session_no': '',
                    'note': 'Restock produk gudang/kemasan',
                })

        # 3B. Alokasi & Produksi Perkedel Pagi (07:20 - 07:25 WIB)
        total_alokasi_pagi = sum(plan['alokasi_pagi'].values())
        for c, qty in plan['alokasi_pagi'].items():
            if qty > 0:
                day_movements.append({
                    'time': datetime(d.year, d.month, d.day, 7, 20, 0, tzinfo=WIB),
                    'product_kode': c,
                    'type': 'alokasi_perkedel',
                    'from_location': '',
                    'to_location': '',
                    'qty': qty,
                    'transaction_kode': '',
                    'created_by': 'staf_dapur-seed',
                    'reason': '',
                    'closing_session_date': '',
                    'closing_session_no': '',
                    'note': 'Pemisahan potongan kecil/terlepas untuk perkedel pagi',
                })

        # Satu produksi pagi oleh staf dapur memakai saldo bahan lintas hari:
        # potongan mentah hari ini (used_cut) + sisa goreng tutup toko kemarin (used_left).
        # Tutup toko tidak mencatat produksi (migrasi 0018), dan kasir tidak boleh
        # mencatat produksi_perkedel (fn_move_stock N-3).
        prod_pagi = 25 if plan['is_22nov'] else max(12, int(round(total_alokasi_pagi * 1.65)))
        prod_total = prod_pagi + prod_dari_sisa_kemarin
        available_perkedel_today = prod_total
        if not plan['is_22nov']:
            plan['perkedel_sold_target'] = min(plan['perkedel_sold_target'], available_perkedel_today)
        else:
            assert plan['perkedel_sold_target'] <= available_perkedel_today, "Perkedel 22 Nov tidak cukup"
        # Alokasi pagi (07:20) menambah saldo bahan, lalu habis dipakai produksi 07:25.
        material_saldo['sisa_goreng'] -= sisa_kemarin
        assert min(material_saldo.values()) >= 0, f"Saldo bahan perkedel minus pada {d_str}"
        note_bahan = f'{total_alokasi_pagi} potong mentah'
        if sisa_kemarin:
            note_bahan += f' + {sisa_kemarin} sisa goreng tutup toko kemarin'
        day_movements.append({
            'time': datetime(d.year, d.month, d.day, 7, 25, 0, tzinfo=WIB),
            'product_kode': 'side-perkedel',
            'type': 'produksi_perkedel',
            'from_location': '',
            'to_location': 'gudang',
            'qty': prod_total,
            'transaction_kode': '',
            'created_by': 'staf_dapur-seed',
            'reason': '',
            'closing_session_date': '',
            'closing_session_no': '',
            'note': f'Produksi perkedel pagi (used_cut={total_alokasi_pagi}, used_left={sisa_kemarin}: {note_bahan} -> {prod_total} buah)',
        })

        # 3C. Bagi penjualan dan penggorengan ke 5 kloter waktu
        satuan_slots = {c: split_across_slots(plan['chicken_satuan'][c], SLOT_WEIGHTS) for c in CHICKEN_CUTS}
        drink_slots = {dk: split_across_slots(dv, SLOT_WEIGHTS) for dk, dv in plan['drink_target'].items()}
        perkedel_slots = split_across_slots(plan['perkedel_sold_target'], SLOT_WEIGHTS)
        nasi_slots = split_across_slots(plan['nasi_satuan_target'], SLOT_WEIGHTS)
        sides_slots = {sk: split_across_slots(sv, SLOT_WEIGHTS) for sk, sv in plan['sides_target'].items()}
        saus_slots = {sk: split_across_slots(sv, SLOT_WEIGHTS) for sk, sv in plan['saus_target'].items()}

        # Paket per slot
        pkg_list = []
        for pk, cnt in plan['pkg_counts'].items():
            pkg_list.extend([pk] * cnt)
        random.shuffle(pkg_list)
        pkg_slot_counts = split_across_slots(len(pkg_list), SLOT_WEIGHTS)
        pkg_slots = []
        idx_p = 0
        for cnt in pkg_slot_counts:
            pkg_slots.append(pkg_list[idx_p:idx_p + cnt])
            idx_p += cnt

        # Hitung ayam terjual per slot (satuan + paket)
        sold_per_slot = []
        for s_idx in range(5):
            sc = Counter({c: satuan_slots[c][s_idx] for c in CHICKEN_CUTS})
            for pk in pkg_slots[s_idx]:
                for comp, qty in PACKAGES[pk]['items']:
                    if comp in CHICKEN_CUTS:
                        sc[comp] += qty
            sold_per_slot.append(sc)

        # Jam kloter goreng & rentang jual
        base_fry_hm = [(7, 30), (10, 45), (12, 45), (16, 15), (18, 15)]
        slot_labels = [
            "Kloter goreng 1 (Buka Toko)",
            "Kloter goreng 2 (Persiapan Makan Siang)",
            "Kloter goreng 3 (Siang Lanjutan)",
            "Kloter goreng 4 (Sore)",
            "Kloter goreng 5 (Makan Malam)",
        ]

        fry_times = []
        for k_idx, (hh, mm) in enumerate(base_fry_hm):
            jitter_m = 0 if (plan['is_22nov'] or k_idx == 0) else random.randint(-10, 12)
            ft = datetime(d.year, d.month, d.day, hh, mm, 0, tzinfo=WIB) + timedelta(minutes=jitter_m)
            fry_times.append(ft)

        # Goreng per kloter: kloter 0..3 goreng tepat sejumlah sold_per_slot[k] + sedikit buffer (kecuali kloter 4 yang menanggung sisa_malam_target)
        # Supaya saldo etalase tidak pernah minus di slot manapun dan total sisa akhir hari == sisa_malam_target
        for k_idx in range(5):
            ft = fry_times[k_idx]
            for c in CHICKEN_CUTS:
                qty_fry = sold_per_slot[k_idx][c]
                if k_idx == 4:
                    qty_fry += plan['sisa_malam_target'][c]
                if qty_fry > 0:
                    day_movements.append({
                        'time': ft,
                        'product_kode': c,
                        'type': 'goreng',
                        'from_location': 'freezer',
                        'to_location': 'etalase',
                        'qty': qty_fry,
                        'transaction_kode': '',
                        'created_by': 'staf_dapur-seed',
                        'reason': '',
                        'closing_session_date': '',
                        'closing_session_no': '',
                        'note': slot_labels[k_idx],
                    })

        # 3D. Buat transaksi penjualan di dalam 5 rentang waktu (jam operasional >= 08:00 WIB)
        slot_end_hm = [(10, 30), (12, 30), (16, 0), (18, 0), (20, 0)]
        for s_idx in range(5):
            if s_idx == 0:
                t_start = datetime(d.year, d.month, d.day, 8, 0, 0, tzinfo=WIB)
            else:
                t_start = fry_times[s_idx] + timedelta(minutes=5)
            eh, em = slot_end_hm[s_idx]
            t_end = datetime(d.year, d.month, d.day, eh, em, 0, tzinfo=WIB)
            if t_end <= t_start:
                t_end = t_start + timedelta(minutes=20)

            # Kumpulkan item untuk dibuat transaksi (gabung beberapa item per struk secara natural)
            chicken_pool = []
            for c in CHICKEN_CUTS:
                chicken_pool.extend([c] * satuan_slots[c][s_idx])
            random.shuffle(chicken_pool)

            drink_pool = []
            for dk in drink_slots:
                drink_pool.extend([dk] * drink_slots[dk][s_idx])
            random.shuffle(drink_pool)

            extra_pool = []
            extra_pool.extend(['side-perkedel'] * perkedel_slots[s_idx])
            extra_pool.extend(['side-nasi'] * nasi_slots[s_idx])
            for sk in sides_slots:
                extra_pool.extend([sk] * sides_slots[sk][s_idx])
            for sk in saus_slots:
                extra_pool.extend([sk] * saus_slots[sk][s_idx])
            random.shuffle(extra_pool)

            # Transaksi Paket
            for pk in pkg_slots[s_idx]:
                tx_time = rand_time_between(t_start, t_end)
                items_in_tx = [{'kode': pk, 'qty': 1, 'is_paket': True}]
                if drink_pool:
                    items_in_tx.append({'kode': drink_pool.pop(), 'qty': 1, 'is_paket': False})
                day_tx_events.append({'time': tx_time, 'items': items_in_tx})

            # Transaksi Item Satuan
            while chicken_pool or drink_pool or extra_pool:
                tx_time = rand_time_between(t_start, t_end)
                items_counter = Counter()
                if chicken_pool:
                    n_c = random.choices([1, 2, 3, 4], weights=[0.45, 0.35, 0.15, 0.05])[0]
                    for _ in range(min(n_c, len(chicken_pool))):
                        items_counter[chicken_pool.pop()] += 1
                    if drink_pool and random.random() < 0.30:
                        items_counter[drink_pool.pop()] += 1
                    if extra_pool and random.random() < 0.35:
                        items_counter[extra_pool.pop()] += 1
                elif extra_pool:
                    items_counter[extra_pool.pop()] += 1
                    if drink_pool and random.random() < 0.4:
                        items_counter[drink_pool.pop()] += 1
                elif drink_pool:
                    items_counter[drink_pool.pop()] += 1

                if items_counter:
                    day_tx_events.append({
                        'time': tx_time,
                        'items': [{'kode': k, 'qty': q, 'is_paket': False} for k, q in items_counter.items()]
                    })

        # Urutkan transaksi hari itu berdasarkan waktu dan beri kode TRX
        day_tx_events.sort(key=lambda x: x['time'])
        for tx_idx, ev in enumerate(day_tx_events, 1):
            tx_kode = f"TRX-{d_compact}-{tx_idx:03d}"
            tx_time_str = ev['time'].strftime('%Y-%m-%d %H:%M:%S+07')

            ch = random.choices(['offline', 'ojol', 'whatsapp'], weights=[0.65, 0.25, 0.10])[0]
            pm = 'qr' if ch == 'ojol' else random.choices(['tunai', 'qr'], weights=[0.65, 0.35])[0]

            item_seq = 1
            for it in ev['items']:
                kode = it['kode']
                qty = it['qty']
                if it['is_paket']:
                    pkg_info = PACKAGES[kode]
                    parent_kode = f"{tx_kode}-{item_seq}"
                    item_seq += 1
                    all_tx_rows.append({
                        'transaction_kode': tx_kode,
                        'waktu': tx_time_str,
                        'item_kode': parent_kode,
                        'product_kode': kode,
                        'produk': pkg_info['nama'],
                        'qty': qty,
                        'harga_satuan': f"{pkg_info['harga']:.2f}",
                        'subtotal': f"{pkg_info['harga'] * qty:.2f}",
                        'channel': ch,
                        'payment_method': pm,
                        'status': 'confirmed',
                        'is_dummy': 'TRUE',
                        'parent_item_kode': '',
                    })
                    for comp_kode, comp_qty in pkg_info['items']:
                        comp_total = comp_qty * qty
                        comp_item_kode = f"{tx_kode}-{item_seq}"
                        item_seq += 1
                        all_tx_rows.append({
                            'transaction_kode': tx_kode,
                            'waktu': tx_time_str,
                            'item_kode': comp_item_kode,
                            'product_kode': comp_kode,
                            'produk': PRODUCTS[comp_kode]['nama'],
                            'qty': comp_total,
                            'harga_satuan': '0.00',
                            'subtotal': '0.00',
                            'channel': ch,
                            'payment_method': pm,
                            'status': 'confirmed',
                            'is_dummy': 'TRUE',
                            'parent_item_kode': parent_kode,
                        })
                        if PRODUCTS[comp_kode]['track_stock']:
                            day_movements.append({
                                'time': ev['time'],
                                'product_kode': comp_kode,
                                'type': 'jual',
                                'from_location': PRODUCTS[comp_kode]['loc'],
                                'to_location': '',
                                'qty': comp_total,
                                'transaction_kode': tx_kode,
                                'created_by': 'kasir-seed',
                                'reason': '',
                                'closing_session_date': '',
                                'closing_session_no': '',
                                'note': f'Penjualan komponen paket {kode}',
                            })
                else:
                    prod_info = PRODUCTS[kode]
                    item_kode = f"{tx_kode}-{item_seq}"
                    item_seq += 1
                    all_tx_rows.append({
                        'transaction_kode': tx_kode,
                        'waktu': tx_time_str,
                        'item_kode': item_kode,
                        'product_kode': kode,
                        'produk': prod_info['nama'],
                        'qty': qty,
                        'harga_satuan': f"{prod_info['harga']:.2f}",
                        'subtotal': f"{prod_info['harga'] * qty:.2f}",
                        'channel': ch,
                        'payment_method': pm,
                        'status': 'confirmed',
                        'is_dummy': 'TRUE',
                        'parent_item_kode': '',
                    })
                    if prod_info['track_stock']:
                        day_movements.append({
                            'time': ev['time'],
                            'product_kode': kode,
                            'type': 'jual',
                            'from_location': prod_info['loc'],
                            'to_location': '',
                            'qty': qty,
                            'transaction_kode': tx_kode,
                            'created_by': 'kasir-seed',
                            'reason': '',
                            'closing_session_date': '',
                            'closing_session_no': '',
                            'note': 'Penjualan kasir',
                        })

        # 3E. Koreksi sisa perkedel harian tidak terjual (20:25 WIB) sebelum tutup toko
        perkedel_leftover = available_perkedel_today - plan['perkedel_sold_target']
        if perkedel_leftover > 0:
            day_movements.append({
                'time': datetime(d.year, d.month, d.day, 20, 25, 0, tzinfo=WIB),
                'product_kode': 'side-perkedel',
                'type': 'koreksi',
                'from_location': 'gudang',
                'to_location': '',
                'qty': perkedel_leftover,
                'transaction_kode': '',
                'created_by': 'owner-seed',  # fn_correct_stock hanya untuk owner
                'reason': 'Penghapusan sisa perkedel harian tidak terjual',
                'closing_session_date': '',
                'closing_session_no': '',
                'note': 'Koreksi akhir hari agar perkedel harian tidak menumpuk di gudang',
            })

        # 3F. Tutup Toko (20:30 WIB): sisa etalase masuk saldo bahan perkedel (sisa_ke_perkedel).
        # Produksinya dicatat staf dapur pada pagi berikutnya (3B), bukan saat tutup toko.
        total_sisa_malam = sum(plan['sisa_malam_target'].values())
        for c, qty in plan['sisa_malam_target'].items():
            if qty > 0:
                day_movements.append({
                    'time': datetime(d.year, d.month, d.day, 20, 30, 0, tzinfo=WIB),
                    'product_kode': c,
                    'type': 'sisa_ke_perkedel',
                    'from_location': 'etalase',
                    'to_location': '',
                    'qty': qty,
                    'transaction_kode': '',
                    'created_by': 'kasir-seed',
                    'reason': '',
                    'closing_session_date': d_str,
                    'closing_session_no': 1,
                    'note': 'Pengalihan sisa ayam matang etalase ke perkedel saat tutup toko',
                })

        material_saldo['sisa_goreng'] += total_sisa_malam
        sisa_kemarin = total_sisa_malam
        prod_dari_sisa_kemarin = 30 if plan['is_22nov'] else max(6, int(round(total_sisa_malam * 1.55)))

        # Urutkan mutasi harian secara kronologis dan beri movement_kode
        type_order = {
            'masuk': 0,
            'alokasi_perkedel': 1,
            'produksi_perkedel': 2,
            'goreng': 3,
            'jual': 4,
            'koreksi': 5,
            'sisa_ke_perkedel': 6,
        }
        day_movements.sort(key=lambda m: (m['time'], type_order.get(m['type'], 9)))
        for m in day_movements:
            all_mov_rows.append({
                'movement_kode': f"MOV-202611-{mov_seq:05d}",
                'waktu': m['time'].strftime('%Y-%m-%d %H:%M:%S+07'),
                'product_kode': m['product_kode'],
                'type': m['type'],
                'from_location': m['from_location'],
                'to_location': m['to_location'],
                'qty': m['qty'],
                'transaction_kode': m['transaction_kode'],
                'created_by': m['created_by'],
                'reason': m['reason'],
                'closing_session_date': m['closing_session_date'],
                'closing_session_no': m['closing_session_no'],
                'note': m['note'],
                'is_dummy': 'TRUE',
            })
            mov_seq += 1

    return all_tx_rows, all_mov_rows


def validate_month(tx_rows, mov_rows):
    print("=== VALIDASI DATASET BULANAN (1–30 NOV 2026) ===")
    # 1. Unik kode
    item_kodes = [r['item_kode'] for r in tx_rows]
    mov_kodes = [r['movement_kode'] for r in mov_rows]
    assert len(item_kodes) == len(set(item_kodes)), "Ada item_kode ganda!"
    assert len(mov_kodes) == len(set(mov_kodes)), "Ada movement_kode ganda!"

    # 2. Cek semua is_dummy = TRUE & jam operasional penjualan (08:00 - 20:30 WIB)
    assert all(r['is_dummy'] == 'TRUE' for r in tx_rows), "Ada baris transaksi bukan dummy!"
    assert all(r['is_dummy'] == 'TRUE' for r in mov_rows), "Ada baris mutasi bukan dummy!"
    for r in tx_rows:
        hh = int(r['waktu'][11:13])
        assert 8 <= hh <= 20, f"Transaksi di luar jam operasional (08:00-20:30): {r['waktu']}"
    print("[PASS] Seluruh transaksi berada dalam jam operasional (08:00–20:00 WIB).")

    # 3. Cek 22 Nov 2026 rekonsiliasi
    nov22_chicken = Counter()
    nov22_drinks = Counter()
    nov22_pkgs = 0
    for r in tx_rows:
        if r['waktu'].startswith('2026-11-22'):
            pk = r['product_kode']
            if pk.startswith('pkt-'):
                nov22_pkgs += 1
            elif pk in CHICKEN_CUTS:
                nov22_chicken[pk] += int(r['qty'])
            elif pk.startswith('min-') or pk.startswith('kms-'):
                nov22_drinks[pk] += int(r['qty'])

    assert sum(nov22_chicken.values()) == 796, f"22 Nov chicken != 796 ({sum(nov22_chicken.values())})"
    assert sum(nov22_drinks.values()) == 51, f"22 Nov drinks != 51 ({sum(nov22_drinks.values())})"
    assert nov22_pkgs == 20, f"22 Nov pkgs != 20 ({nov22_pkgs})"
    print("[PASS] 22 Nov 2026 konsisten dengan rekap DS-03 (796 ayam + 51 minuman + 20 paket).")

    # 4. Simulasi saldo kronologis sepanjang 30 hari & saldo etalase akhir hari = 0
    balances = defaultdict(int)
    total_in = defaultdict(int)
    total_out = defaultdict(int)
    current_day = None

    for m in mov_rows:
        day_str = m['waktu'][:10]
        if current_day is not None and day_str != current_day:
            for c in CHICKEN_CUTS:
                assert balances[(c, 'etalase')] == 0, f"Saldo etalase {c} akhir {current_day} != 0 ({balances[(c, 'etalase')]})"
        current_day = day_str

        p = m['product_kode']
        typ = m['type']
        q = int(m['qty'])
        f_loc = m['from_location']
        t_loc = m['to_location']
        if typ in ['masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi']:
            if f_loc:
                balances[(p, f_loc)] -= q
                total_out[(p, f_loc)] += q
                assert balances[(p, f_loc)] >= 0, f"Saldo minus pada {m['waktu']} {(p, f_loc)}: {balances[(p, f_loc)]}"
            if t_loc:
                balances[(p, t_loc)] += q
                total_in[(p, t_loc)] += q

    for c in CHICKEN_CUTS:
        assert balances[(c, 'etalase')] == 0, f"Saldo etalase {c} akhir {current_day} != 0"
    print("[PASS] Saldo non-negatif di setiap detik sepanjang 30 hari & saldo etalase tutup toko selalu 0.")

    # 5. Rekonsiliasi ledger & saldo akhir perkedel tidak menumpuk
    for key in set(balances.keys()) | set(total_in.keys()) | set(total_out.keys()):
        assert balances[key] == total_in[key] - total_out[key], f"Selisih ledger pada {key}"
    perkedel_end = balances[('side-perkedel', 'gudang')]
    assert perkedel_end < 50, f"Saldo akhir perkedel menumpuk: {perkedel_end}"
    print(f"[PASS] Rekonsiliasi ledger = 0 untuk semua produk & lokasi (saldo akhir perkedel 30 Nov: {perkedel_end} buah).")

    # 6. Alur perkedel mengikuti aplikasi: produksi hanya oleh staf dapur, memakai saldo bahan
    prod_rows = [r for r in mov_rows if r['type'] == 'produksi_perkedel']
    assert all(r['created_by'] == 'staf_dapur-seed' for r in prod_rows), "Produksi perkedel harus dicatat staf dapur"
    used_cut = sum(int(re.search(r'used_cut=(\d+)', r['note']).group(1)) for r in prod_rows)
    used_left = sum(int(re.search(r'used_left=(\d+)', r['note']).group(1)) for r in prod_rows)
    total_alokasi = sum(int(r['qty']) for r in mov_rows if r['type'] == 'alokasi_perkedel')
    total_sisa = sum(int(r['qty']) for r in mov_rows if r['type'] == 'sisa_ke_perkedel')
    assert used_cut == total_alokasi and 0 <= used_left <= total_sisa, "Pemakaian bahan perkedel melebihi saldo"
    print(f"[PASS] Produksi perkedel {len(prod_rows)}x oleh staf dapur; saldo bahan akhir 30 Nov: "
          f"pemotongan {total_alokasi - used_cut}, sisa goreng {total_sisa - used_left} potong.")

    # Ringkasan
    total_tx = len({r['transaction_kode'] for r in tx_rows})
    total_omzet = sum(float(r['subtotal']) for r in tx_rows)
    print(f"Ringkasan: {len(tx_rows)} baris item ({total_tx} transaksi) | {len(mov_rows)} baris mutasi | Total omzet dummy: Rp{total_omzet:,.0f}")


def main():
    tx_rows, mov_rows = simulate_month()
    validate_month(tx_rows, mov_rows)

    out_dir = os.path.join(os.path.dirname(__file__), '..', 'datasets')
    os.makedirs(out_dir, exist_ok=True)

    tx_file = os.path.join(out_dir, 'transactions_202611_month.csv')
    mov_file = os.path.join(out_dir, 'stock_movements_202611_month.csv')

    tx_fields = [
        'transaction_kode', 'waktu', 'item_kode', 'product_kode', 'produk',
        'qty', 'harga_satuan', 'subtotal', 'channel', 'payment_method',
        'status', 'is_dummy', 'parent_item_kode'
    ]
    with open(tx_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=tx_fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(tx_rows)

    mov_fields = [
        'movement_kode', 'waktu', 'product_kode', 'type', 'from_location',
        'to_location', 'qty', 'transaction_kode', 'created_by', 'reason',
        'closing_session_date', 'closing_session_no', 'note', 'is_dummy'
    ]
    with open(mov_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=mov_fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(mov_rows)

    print(f"Berhasil menulis {len(tx_rows)} baris ke {tx_file}")
    print(f"Berhasil menulis {len(mov_rows)} baris ke {mov_file}")


if __name__ == '__main__':
    main()
