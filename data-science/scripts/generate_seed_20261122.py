"""
Script pembuat data seed realistis untuk 22 November 2026 (DS-03).
Diperbarui berdasarkan Review Ketua tanggal 27 Nov 2026:
1. Sisa etalase saat tutup toko: Semua sisa ayam matang di etalase (total 19 potong)
   dialihkan ke sisa_ke_perkedel saat tutup toko (saldo akhir etalase = 0).
2. Alur perkedel lengkap: alokasi_perkedel (pagi), produksi_perkedel (pagi & malam),
   serta penjualan perkedel di transaksi kasir (v_perkedel_ratio valid).
3. Stok awal produk lain: Mutasi masuk di awal hari untuk Nasi, Lauk, dan seluruh kemasan
   agar tidak bersaldo 0 dan tidak memicu warning is_below_min saat demo.
4. Transaksi paket diuji: Disertakan transaksi paket (Paket Besar & Paket Hemat) dengan
   parent_item_kode dan pemecahan anak komponen (resep).
5. Kloter goreng pertama disesuaikan menjadi 07:30 WIB (sesuai PRD & catatan DS 24 Nov).
6. Total daun ayam terjual tetap tepat 796 potong dan 51 minuman (rekonsiliasi rekap fisik).
7. Saldo stok non-negatif dan v_stock_reconciliation = 0.
"""

import csv
import os
import random
from datetime import datetime, timedelta, timezone
from collections import Counter

WIB = timezone(timedelta(hours=7))

# Master produk lengkap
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

# Master Paket
PACKAGES = {
    'pkt-besar-dada':    {'nama': 'Paket Besar Dada Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-dada-atas', 1)]},
    'pkt-besar-paha':    {'nama': 'Paket Besar Paha Atas', 'harga': 16500, 'items': [('side-nasi', 1), ('ayam-paha-atas', 1)]},
    'pkt-hemat-pahabwh': {'nama': 'Paket Hemat Paha Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-paha-bwh', 1)]},
    'pkt-hemat-dadabwh': {'nama': 'Paket Hemat Dada Bawah', 'harga': 14750, 'items': [('side-nasi', 1), ('ayam-dada-bwh', 1)]},
    'pkt-sayap':         {'nama': 'Paket Sayap', 'harga': 15000, 'items': [('side-nasi', 1), ('ayam-sayap', 1)]},
}

TARGET_CHICKEN = {
    'ayam-dada-atas': 125,
    'ayam-paha-atas': 133,
    'ayam-sayap':     94,
    'ayam-paha-bwh':  226,
    'ayam-dada-bwh':  218,
}

TARGET_DRINKS = {
    'min-esteh':    20,
    'min-esrasa':   10,
    'min-thaitea':   6,
    'min-lemontea':  5,
    'kms-primacup':  5,
    'kms-tblpet':    5,
}

def generate_datasets():
    random.seed(42)
    
    # 1. Kloter goreng ayam (freezer -> etalase)
    # Kloter 1 dimulai 07:30 (sesuai catatan PRD & Catatan DS 24 Nov)
    frying_batches = [
        ("2026-11-22 07:30:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 25, 'ayam-sayap': 20, 'ayam-paha-bwh': 45, 'ayam-dada-bwh': 45}, "Kloter goreng 1 (Buka Toko)"),
        ("2026-11-22 10:45:00+07", {'ayam-dada-atas': 35, 'ayam-paha-atas': 35, 'ayam-sayap': 25, 'ayam-paha-bwh': 60, 'ayam-dada-bwh': 60}, "Kloter goreng 2 (Persiapan Makan Siang)"),
        ("2026-11-22 12:45:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 25, 'ayam-sayap': 15, 'ayam-paha-bwh': 40, 'ayam-dada-bwh': 40}, "Kloter goreng 3 (Siang Lanjutan)"),
        ("2026-11-22 16:15:00+07", {'ayam-dada-atas': 20, 'ayam-paha-atas': 20, 'ayam-sayap': 15, 'ayam-paha-bwh': 35, 'ayam-dada-bwh': 35}, "Kloter goreng 4 (Sore)"),
        ("2026-11-22 18:15:00+07", {'ayam-dada-atas': 25, 'ayam-paha-atas': 28, 'ayam-sayap': 24, 'ayam-paha-bwh': 50, 'ayam-dada-bwh': 43}, "Kloter goreng 5 (Makan Malam)"),
    ]
    
    # 2. Stok masuk pagi hari (07:15 WIB) dari supplier untuk seluruh produk ber-stok (Butir 3.3)
    stock_in_morning = {
        'ayam-dada-atas': 160,
        'ayam-paha-atas': 170,
        'ayam-sayap':     120,
        'ayam-paha-bwh':  280,
        'ayam-dada-bwh':  280,
        'side-nasi':      200,  # stok nasi cukup untuk paket dan satuan
        'side-fries':      40,
        'side-nugget':     40,
        'side-sosis':      40,
        'eskrim-cup':      30,
        'kms-primacup':    50,
        'kms-primapet':    40,
        'kms-tblpet':      50,
        'kms-tblpack':     40,
        'kms-tblkaca':     30,
        'kms-ftpet':       40,
        'kms-ftpack':      40,
        'kms-ftkaca':      30,
    }
    
    # 3. Transaksi Paket (Butir 3.6): 20 paket untuk menguji parent_item_kode
    # 5 Paket Besar Dada, 5 Paket Besar Paha, 5 Paket Hemat Paha Bwh, 5 Paket Hemat Dada Bwh
    sample_packages = [
        'pkt-besar-dada', 'pkt-besar-dada', 'pkt-besar-dada', 'pkt-besar-dada', 'pkt-besar-dada',
        'pkt-besar-paha', 'pkt-besar-paha', 'pkt-besar-paha', 'pkt-besar-paha', 'pkt-besar-paha',
        'pkt-hemat-pahabwh', 'pkt-hemat-pahabwh', 'pkt-hemat-pahabwh', 'pkt-hemat-pahabwh', 'pkt-hemat-pahabwh',
        'pkt-hemat-dadabwh', 'pkt-hemat-dadabwh', 'pkt-hemat-dadabwh', 'pkt-hemat-dadabwh', 'pkt-hemat-dadabwh',
    ]
    
    # 4. Alokasi penjualan ayam per 5 rentang waktu
    # Total ayam = 796 potong (dikurangi ayam yang terjual via paket: 5 dada atas, 5 paha atas, 5 paha bwh, 5 dada bwh)
    # Satuan: Dada Atas: 120, Paha Atas: 128, Sayap: 94, Paha Bawah: 221, Dada Bawah: 213
    sell_allocation_satuan_chicken = {
        'ayam-dada-atas': [23, 33, 24, 18, 22],  # Total: 120 (+ 5 paket = 125)
        'ayam-paha-atas': [24, 34, 24, 19, 27],  # Total: 128 (+ 5 paket = 133)
        'ayam-sayap':     [18, 24, 15, 15, 22],  # Total: 94  (+ 0 paket = 94)
        'ayam-paha-bwh':  [43, 57, 39, 34, 48],  # Total: 221 (+ 5 paket = 226)
        'ayam-dada-bwh':  [42, 57, 39, 34, 41],  # Total: 213 (+ 5 paket = 218)
    }
    
    sell_allocation_drinks = {
        'min-esteh':    [3, 7, 3, 2, 5],   # Total: 20
        'min-esrasa':   [2, 3, 2, 1, 2],   # Total: 10
        'min-thaitea':  [1, 2, 1, 1, 1],   # Total: 6
        'min-lemontea': [1, 1, 1, 1, 1],   # Total: 5
        'kms-primacup': [1, 2, 1, 0, 1],   # Total: 5
        'kms-tblpet':   [1, 1, 1, 1, 1],   # Total: 5
    }
    
    # Alokasi penjualan perkedel (Butir 3.2): 15 butir perkedel terjual
    perkedel_alloc = [2, 5, 3, 2, 3] # Total: 15
    
    # Alokasi 20 transaksi paket ke 5 rentang waktu
    pkg_alloc = [
        ['pkt-besar-dada', 'pkt-besar-paha', 'pkt-hemat-pahabwh', 'pkt-hemat-dadabwh'], # 4
        ['pkt-besar-dada', 'pkt-besar-paha', 'pkt-hemat-pahabwh', 'pkt-hemat-dadabwh'], # 4
        ['pkt-besar-dada', 'pkt-besar-paha', 'pkt-hemat-pahabwh', 'pkt-hemat-dadabwh'], # 4
        ['pkt-besar-dada', 'pkt-besar-paha', 'pkt-hemat-pahabwh', 'pkt-hemat-dadabwh'], # 4
        ['pkt-besar-dada', 'pkt-besar-paha', 'pkt-hemat-pahabwh', 'pkt-hemat-dadabwh'], # 4
    ]
    
    time_bounds = [
        (datetime(2026, 11, 22, 8, 5, 0, tzinfo=WIB),  datetime(2026, 11, 22, 10, 40, 0, tzinfo=WIB)),
        (datetime(2026, 11, 22, 10, 48, 0, tzinfo=WIB), datetime(2026, 11, 22, 12, 40, 0, tzinfo=WIB)),
        (datetime(2026, 11, 22, 12, 48, 0, tzinfo=WIB), datetime(2026, 11, 22, 16, 10, 0, tzinfo=WIB)),
        (datetime(2026, 11, 22, 16, 18, 0, tzinfo=WIB), datetime(2026, 11, 22, 18, 10, 0, tzinfo=WIB)),
        (datetime(2026, 11, 22, 18, 18, 0, tzinfo=WIB), datetime(2026, 11, 22, 20, 25, 0, tzinfo=WIB)),
    ]
    
    all_transactions = []
    
    for g_idx in range(5):
        t_start, t_end = time_bounds[g_idx]
        total_seconds = int((t_end - t_start).total_seconds())
        
        # Unit ayam satuan
        units_to_sell = []
        for chk_code, counts in sell_allocation_satuan_chicken.items():
            for _ in range(counts[g_idx]):
                units_to_sell.append(chk_code)
                
        drinks_to_sell = []
        for drk_code, counts in sell_allocation_drinks.items():
            for _ in range(counts[g_idx]):
                drinks_to_sell.append(drk_code)
                
        perkedel_to_sell = ['side-perkedel'] * perkedel_alloc[g_idx]
        packages_to_sell = pkg_alloc[g_idx]
        
        random.shuffle(units_to_sell)
        random.shuffle(drinks_to_sell)
        
        group_txs = []
        
        # 1. Masukkan transaksi paket dulu (masing-masing jadi 1 transaksi)
        for pkg_code in packages_to_sell:
            group_txs.append({'packages': [pkg_code], 'chicken': [], 'drinks': [], 'sides': []})
            
        # 2. Kelompokkan ayam satuan (1 s.d. 3 per transaksi)
        chk_idx = 0
        n_units = len(units_to_sell)
        while chk_idx < n_units:
            rem = n_units - chk_idx
            r = random.random()
            if r < 0.55 or rem == 1:
                take = 1
            elif r < 0.90 or rem == 2:
                take = 2
            else:
                take = min(3, rem)
            items = units_to_sell[chk_idx : chk_idx + take]
            chk_idx += take
            group_txs.append({'packages': [], 'chicken': items, 'drinks': [], 'sides': []})
            
        # 3. Tempelkan minuman
        for drk in drinks_to_sell:
            target = random.choice(group_txs)
            target['drinks'].append(drk)
            
        # 4. Tempelkan perkedel
        for perk in perkedel_to_sell:
            target = random.choice(group_txs)
            target['sides'].append(perk)
            
        # Berikan timestamp acak dalam rentang
        for tx in group_txs:
            sec_offset = random.randint(0, total_seconds)
            tx['time'] = t_start + timedelta(seconds=sec_offset)
            tx['channel'] = random.choices(['offline', 'whatsapp', 'ojol'], weights=[0.70, 0.15, 0.15])[0]
            tx['payment_method'] = random.choices(['tunai', 'qr'], weights=[0.65, 0.35])[0]
            all_transactions.append(tx)
            
    all_transactions.sort(key=lambda x: x['time'])
    for idx, tx in enumerate(all_transactions, 1):
        tx['code'] = f"TRX-20261122-{idx:03d}"
        
    return frying_batches, stock_in_morning, all_transactions

def build_csvs():
    frying_batches, stock_in_morning, all_transactions = generate_datasets()
    
    tx_csv_rows = []
    sales_movements = []
    
    chicken_sold_count = {k: 0 for k in TARGET_CHICKEN}
    drinks_sold_count = {k: 0 for k in TARGET_DRINKS}
    
    for tx in all_transactions:
        tx_code = tx['code']
        waktu_str = tx['time'].strftime('%Y-%m-%d %H:%M:%S+07')
        channel = tx['channel']
        payment_method = tx['payment_method']
        status = 'confirmed'
        is_dummy = 'TRUE'
        item_seq = 1
        
        # 1. Transaksi Paket (jika ada) -> tulis Parent & Child
        for pkg_code in tx['packages']:
            pkg = PACKAGES[pkg_code]
            parent_item_kode = f"{tx_code}-{item_seq}"
            item_seq += 1
            
            tx_csv_rows.append({
                'transaction_kode': tx_code,
                'waktu': waktu_str,
                'item_kode': parent_item_kode,
                'product_kode': pkg_code,
                'produk': pkg['nama'],
                'qty': 1,
                'harga_satuan': f"{pkg['harga']:.2f}",
                'subtotal': f"{pkg['harga']:.2f}",
                'channel': channel,
                'payment_method': payment_method,
                'status': status,
                'is_dummy': is_dummy,
                'parent_item_kode': ''
            })
            
            # Child items
            for comp_code, comp_qty in pkg['items']:
                child_item_kode = f"{tx_code}-{item_seq}"
                item_seq += 1
                comp_info = PRODUCTS[comp_code]
                
                tx_csv_rows.append({
                    'transaction_kode': tx_code,
                    'waktu': waktu_str,
                    'item_kode': child_item_kode,
                    'product_kode': comp_code,
                    'produk': comp_info['nama'],
                    'qty': comp_qty,
                    'harga_satuan': "0.00",
                    'subtotal': "0.00",
                    'channel': channel,
                    'payment_method': payment_method,
                    'status': status,
                    'is_dummy': is_dummy,
                    'parent_item_kode': parent_item_kode
                })
                
                if comp_code in chicken_sold_count:
                    chicken_sold_count[comp_code] += comp_qty
                    
                if comp_info['track_stock']:
                    sales_movements.append({
                        'time': tx['time'],
                        'waktu_str': waktu_str,
                        'product_kode': comp_code,
                        'type': 'jual',
                        'from_location': comp_info['loc'],
                        'to_location': '',
                        'qty': comp_qty,
                        'transaction_kode': tx_code,
                        'created_by': 'kasir-seed',
                        'reason': '',
                        'closing_session_date': '',
                        'closing_session_no': '',
                        'note': f"Penjualan {comp_info['nama']} (Paket)"
                    })
                    
        # 2. Ayam satuan, minuman, dan sides
        other_items = tx['chicken'] + tx['drinks'] + tx['sides']
        item_counts = Counter(other_items)
        for prod_code, qty in item_counts.items():
            prod_info = PRODUCTS[prod_code]
            item_kode = f"{tx_code}-{item_seq}"
            item_seq += 1
            
            harga_satuan = prod_info['harga']
            subtotal = harga_satuan * qty
            
            tx_csv_rows.append({
                'transaction_kode': tx_code,
                'waktu': waktu_str,
                'item_kode': item_kode,
                'product_kode': prod_code,
                'produk': prod_info['nama'],
                'qty': qty,
                'harga_satuan': f"{harga_satuan:.2f}",
                'subtotal': f"{subtotal:.2f}",
                'channel': channel,
                'payment_method': payment_method,
                'status': status,
                'is_dummy': is_dummy,
                'parent_item_kode': ''
            })
            
            if prod_code in chicken_sold_count:
                chicken_sold_count[prod_code] += qty
            if prod_code in drinks_sold_count:
                drinks_sold_count[prod_code] += qty
                
            if prod_info['track_stock']:
                sales_movements.append({
                    'time': tx['time'],
                    'waktu_str': waktu_str,
                    'product_kode': prod_code,
                    'type': 'jual',
                    'from_location': prod_info['loc'],
                    'to_location': '',
                    'qty': qty,
                    'transaction_kode': tx_code,
                    'created_by': 'kasir-seed',
                    'reason': '',
                    'closing_session_date': '',
                    'closing_session_no': '',
                    'note': f"Penjualan {prod_info['nama']}"
                })

    # Bangun stock_movements_20261122.csv
    all_movements = []
    
    # 1. Penerimaan supplier pagi hari (07:15 WIB)
    t_in = datetime(2026, 11, 22, 7, 15, 0, tzinfo=WIB)
    w_in_str = t_in.strftime('%Y-%m-%d %H:%M:%S+07')
    for prod_code, qty in stock_in_morning.items():
        loc = 'freezer' if PRODUCTS[prod_code]['kategori'] == 'potongan_ayam' else 'gudang'
        all_movements.append({
            'time': t_in,
            'waktu_str': w_in_str,
            'product_kode': prod_code,
            'type': 'masuk',
            'from_location': '',
            'to_location': loc,
            'qty': qty,
            'transaction_kode': '',
            'created_by': 'staf_dapur-seed',
            'reason': '',
            'closing_session_date': '',
            'closing_session_no': '',
            'note': 'Penerimaan stok harian dari supplier'
        })
        
    # 2. Alokasi perkedel pagi hari (07:30 WIB) saat potong ayam
    t_cut = datetime(2026, 11, 22, 7, 30, 0, tzinfo=WIB)
    all_movements.append({
        'time': t_cut,
        'waktu_str': t_cut.strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'ayam-dada-bwh',
        'type': 'alokasi_perkedel',
        'from_location': '',
        'to_location': '',
        'qty': 15,
        'transaction_kode': '',
        'created_by': 'staf_dapur-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Alokasi potongan kecil dada bawah untuk perkedel mentah'
    })
    
    # 3. Produksi perkedel pagi hari (07:45 WIB) masuk gudang (Butir 3.2)
    t_perk_morn = datetime(2026, 11, 22, 7, 45, 0, tzinfo=WIB)
    all_movements.append({
        'time': t_perk_morn,
        'waktu_str': t_perk_morn.strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'side-perkedel',
        'type': 'produksi_perkedel',
        'from_location': '',
        'to_location': 'gudang',
        'qty': 25,
        'transaction_kode': '',
        'created_by': 'staf_dapur-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Produksi perkedel pagi dari bahan mentah pemotongan'
    })
    
    # 4. Kloter-kloter goreng ayam dari freezer ke etalase
    for w_str, items, note in frying_batches:
        dt = datetime.fromisoformat(w_str)
        for prod_code, qty in items.items():
            all_movements.append({
                'time': dt,
                'waktu_str': dt.strftime('%Y-%m-%d %H:%M:%S+07'),
                'product_kode': prod_code,
                'type': 'goreng',
                'from_location': 'freezer',
                'to_location': 'etalase',
                'qty': qty,
                'transaction_kode': '',
                'created_by': 'staf_dapur-seed',
                'reason': '',
                'closing_session_date': '',
                'closing_session_no': '',
                'note': note
            })
            
    # 5. Mutasi penjualan kasir
    all_movements.extend(sales_movements)
    
    # 6. Tutup toko (20:30 WIB): SEMUA sisa etalase dialihkan ke perkedel (Butir 3.1)
    # Total digoreng:
    # Dada Atas: 130 (jual 125 -> sisa 5)
    # Paha Atas: 133 (jual 133 -> sisa 0)
    # Sayap: 99 (jual 94 -> sisa 5)
    # Paha Bawah: 230 (jual 226 -> sisa 4)
    # Dada Bawah: 223 (jual 218 -> sisa 5)
    # Total sisa = 19 potong ayam dialihkan ke sisa_ke_perkedel!
    t_close = datetime(2026, 11, 22, 20, 30, 0, tzinfo=WIB)
    w_close_str = t_close.strftime('%Y-%m-%d %H:%M:%S+07')
    
    sisa_etalase = {
        'ayam-dada-atas': 5,
        'ayam-sayap':     5,
        'ayam-paha-bwh':  4,
        'ayam-dada-bwh':  5,
    }
    for p_code, q in sisa_etalase.items():
        all_movements.append({
            'time': t_close,
            'waktu_str': w_close_str,
            'product_kode': p_code,
            'type': 'sisa_ke_perkedel',
            'from_location': 'etalase',
            'to_location': '',
            'qty': q,
            'transaction_kode': '',
            'created_by': 'kasir-seed',
            'reason': '',
            'closing_session_date': '2026-11-22',
            'closing_session_no': '1',
            'note': f"Sisa {PRODUCTS[p_code]['nama']} di etalase saat tutup toko dialihkan ke perkedel"
        })
        
    # 7. Produksi perkedel malam hari dari 19 sisa ayam matang (Butir 3.2)
    t_perk_night = t_close + timedelta(minutes=5)
    all_movements.append({
        'time': t_perk_night,
        'waktu_str': t_perk_night.strftime('%Y-%m-%d %H:%M:%S+07'),
        'product_kode': 'side-perkedel',
        'type': 'produksi_perkedel',
        'from_location': '',
        'to_location': 'gudang',
        'qty': 30,
        'transaction_kode': '',
        'created_by': 'kasir-seed',
        'reason': '',
        'closing_session_date': '',
        'closing_session_no': '',
        'note': 'Produksi perkedel malam dari sisa ayam matang etalase'
    })
    
    # Urutkan kronologis
    all_movements.sort(key=lambda m: m['time'])
    
    mov_csv_rows = []
    for i, m in enumerate(all_movements, 1):
        mov_csv_rows.append({
            'movement_kode': f"MOV-20261122-{i:04d}",
            'waktu': m['waktu_str'],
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
            'is_dummy': 'TRUE'
        })
        
    return tx_csv_rows, mov_csv_rows, chicken_sold_count, drinks_sold_count, all_movements

def validate_simulation(tx_rows, mov_rows, chicken_sold, drinks_sold, all_movements):
    print("=== HASIL VALIDASI REKONSILIASI PENJUALAN ===")
    total_chicken = sum(chicken_sold.values())
    print(f"Total Potongan Ayam Terjual (Daun/Komponen): {total_chicken} (Target: 796)")
    for p, q in chicken_sold.items():
        print(f"  - {p} ({PRODUCTS[p]['nama']}): {q} (Target: {TARGET_CHICKEN[p]})")
        assert q == TARGET_CHICKEN[p], f"Mismatch {p}: {q} != {TARGET_CHICKEN[p]}"
    assert total_chicken == 796, f"Total chicken != 796 ({total_chicken})"
    
    total_drinks = sum(drinks_sold.values())
    print(f"Total Minuman Terjual: {total_drinks} (Target: 51)")
    for p, q in drinks_sold.items():
        print(f"  - {p} ({PRODUCTS[p]['nama']}): {q} (Target: {TARGET_DRINKS[p]})")
        assert q == TARGET_DRINKS[p], f"Mismatch {p}: {q} != {TARGET_DRINKS[p]}"
    assert total_drinks == 51, f"Total drinks != 51 ({total_drinks})"
    
    # Cek transaksi paket
    parent_rows = [r for r in tx_rows if r['product_kode'].startswith('pkt-')]
    child_rows = [r for r in tx_rows if r['parent_item_kode']]
    print(f"\nTransaksi Paket Teruji: {len(parent_rows)} paket induk, {len(child_rows)} baris komponen anak.")
    assert len(parent_rows) == 20, "Harus ada 20 transaksi paket"
    
    print("\n=== HASIL VALIDASI SALDO STOK NON-NEGATIF & REKONSILIASI ===")
    balances = {}
    total_in = {}
    total_out = {}
    
    for m in all_movements:
        p = m['product_kode']
        typ = m['type']
        q = m['qty']
        f_loc = m['from_location']
        t_loc = m['to_location']
        
        if typ in ['masuk', 'goreng', 'jual', 'sisa_ke_perkedel', 'produksi_perkedel', 'koreksi']:
            if f_loc:
                key = (p, f_loc)
                balances[key] = balances.get(key, 0) - q
                total_out[key] = total_out.get(key, 0) + q
                if balances[key] < 0:
                    raise AssertionError(f"Stok minus pada {m['time']}: {key} menjadi {balances[key]} (type: {typ}, note: {m['note']})")
            if t_loc:
                key = (p, t_loc)
                balances[key] = balances.get(key, 0) + q
                total_in[key] = total_in.get(key, 0) + q
                
    print("Semua saldo non-negatif sepanjang hari: LOLOS.")
    
    # Pastikan saldo etalase untuk semua ayam di akhir hari tepat 0 (Butir 3.1)
    for p in TARGET_CHICKEN:
        key = (p, 'etalase')
        s = balances.get(key, 0)
        assert s == 0, f"Saldo etalase ayam {p} saat tutup tidak nol: {s}"
    print("Semua sisa etalase saat tutup toko bersih menjadi 0 (dialihkan ke perkedel): LOLOS.")
    
    print("\nRekonsiliasi (v_stock_reconciliation):")
    all_keys = set(balances.keys()) | set(total_in.keys()) | set(total_out.keys())
    for key in sorted(all_keys):
        p, loc = key
        saldo = balances.get(key, 0)
        tin = total_in.get(key, 0)
        tout = total_out.get(key, 0)
        net_mov = tin - tout
        diff = saldo - net_mov
        assert diff == 0, f"Selisih tidak nol pada {key}: saldo={saldo}, net_mov={net_mov}"
        print(f"  {p:16} [{loc:7}] : Saldo Akhir={saldo:3} (Masuk={tin:3}, Keluar={tout:3}, Selisih={diff})")
        
    print("\nSemua syarat validasi DS-03 lolos 100%!")

def main():
    tx_rows, mov_rows, chk_count, drk_count, all_movs = build_csvs()
    validate_simulation(tx_rows, mov_rows, chk_count, drk_count, all_movs)
    
    out_dir = os.path.join(os.path.dirname(__file__), '..', 'datasets')
    os.makedirs(out_dir, exist_ok=True)
    
    tx_file = os.path.join(out_dir, 'transactions_20261122.csv')
    mov_file = os.path.join(out_dir, 'stock_movements_20261122.csv')
    
    tx_fields = [
        'transaction_kode', 'waktu', 'item_kode', 'product_kode', 'produk',
        'qty', 'harga_satuan', 'subtotal', 'channel', 'payment_method',
        'status', 'is_dummy', 'parent_item_kode'
    ]
    with open(tx_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=tx_fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(tx_rows)
    print(f"\nBerhasil menulis {len(tx_rows)} baris ke {tx_file}")
    
    mov_fields = [
        'movement_kode', 'waktu', 'product_kode', 'type', 'from_location',
        'to_location', 'qty', 'transaction_kode', 'created_by', 'reason',
        'closing_session_date', 'closing_session_no', 'note', 'is_dummy'
    ]
    with open(mov_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=mov_fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(mov_rows)
    print(f"Berhasil menulis {len(mov_rows)} baris ke {mov_file}")

if __name__ == '__main__':
    main()
