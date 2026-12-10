"""
Script pembuat dan pemvalidasi dataset teks intent (DS-05 / H-06).
Dibuat sesuai dokumen acuan docs/intent-definition.md §5-§7.

Menghasilkan 6 file dataset di data-science/datasets/:
1. intent_train.csv (minimal 100 per intent, target ~140)
2. intent_val.csv   (minimal 30 per intent, target ~31)
3. intent_test.csv  (minimal 30 per intent, target ~31, 100% source = manual)
4. oos_val.csv      (25 baris out-of-scope untuk tuning threshold guardrail)
5. oos_test.csv     (35 baris out-of-scope untuk pengujian akhir guardrail)
6. oos_dev.csv      (60 baris out-of-scope untuk menyusun aturan pemeriksaan domain;
                    bukan validation/test, intent-definition v1.2 §6.2)

Karakteristik & Jaminan:
- 4 Label intent: cek_stok_potongan, cek_omzet, tanya_sop, keluhan.
- OOS disimpan terpisah dan diberi label intent 'out_of_scope'.
- Stratifikasi per sub-topik: Setiap split (train, val, test) memiliki representasi
  topik utama yang seimbang (misal: omzet hari ini/kemarin dan potongan ayam ada di test).
- Data testing 100% manual sesuai intent-definition.md §5.5.
- Variasi bahasa daerah lengkap: Bahasa Sunda dan Jawa Serang hadir merata di train, val, dan test.
- Pembagian berbasis group_id (~66/17/17 secara keseluruhan; ~62/19/19 untuk tanya_sop dan keluhan agar memenuhi minimum 30 val/test, leakage-free: satu group_id tidak tersebar).
- Deduplikasi teks otomatis (berbasis normalisasi lowercase, tanda baca, spasi).
- Kalimat skenario uji PRD TIDAK MASUK di data train:
  * "Paha atas di freezer sisa berapa?" -> masuk test set
  * "Bagaimana prosedur mencatat transaksi penjualan di toko?" -> masuk test set
  * "Siapa presiden Indonesia saat ini?" -> masuk oos_test.csv
- Rasio kelas terbesar / terkecil di data train <= 1.5x.
- Validator mengecek batas minimum 100/30/30, 0 leakage, 0 duplikat, dan 100% manual pada test.
"""

import csv
import os
import re
import string
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, 'datasets')

def normalize_text(text):
    """Normalisasi teks untuk pengecekan duplikasi: lowercase, hapus tanda baca, rapikan spasi."""
    t = text.lower()
    t = t.translate(str.maketrans('', '', string.punctuation))
    t = re.sub(r'\s+', ' ', t).strip()
    return t

# ==============================================================================
# DATA BANK INTENT TERSTRUKTUR DENGAN SUB-TOPIK (CATEGORY)
# Setiap group memiliki category untuk stratifikasi train/val/test
# ==============================================================================

RAW_GROUPS = {
    'cek_stok_potongan': [
        # --- KATEGORI 1: POTONGAN AYAM (FREEZER & ETALASE) ---
        {
            'cat': 'ayam_potongan',
            'topic': 'skenario uji PRD paha atas freezer sisa berapa',
            'split': 'test',  # Wajib masuk test
            'items': [
                {'text': 'Paha atas di freezer sisa berapa?', 'source': 'manual'},
                {'text': 'paha atas di freezer sisa berapa', 'source': 'manual'},
                {'text': 'sisa paha atas frezer brp', 'source': 'manual'},
                {'text': 'paha atas nang freezer kari pira', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok paha atas freezer',
            'split': 'train',
            'items': [
                {'text': 'Berapa stok paha atas di freezer?', 'source': 'manual'},
                {'text': 'Stok paha atas freezer ada berapa?', 'source': 'manual'},
                {'text': 'brp stk paha ats di frezer', 'source': 'manual'},
                {'text': 'Stok paha luhur di freezer masih aya sabaraha?', 'source': 'manual'},
                {'text': 'Stok paha atas nang freezer isih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok paha bawah etalase',
            'split': 'val',
            'items': [
                {'text': 'Stok paha bawah di etalase ada berapa?', 'source': 'manual'},
                {'text': 'Berapa sisa paha bawah di etalase sekarang?', 'source': 'manual'},
                {'text': 'cek paha bwh etalase dong', 'source': 'manual'},
                {'text': 'Paha handap dina etalase aya sabaraha deui?', 'source': 'manual'},
                {'text': 'Paha ngisor ning etalase ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok dada atas etalase',
            'split': 'test',
            'items': [
                {'text': 'Berapa jumlah dada atas yang ada di etalase?', 'source': 'manual'},
                {'text': 'Dada atas di etalase masih ada berapa potong?', 'source': 'manual'},
                {'text': 'dada atas etalase sisa brp', 'source': 'manual'},
                {'text': 'Dada luhur di etalase kantun sabaraha?', 'source': 'manual'},
                {'text': 'Dada atas ning etalase kari pira kang?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok dada bawah freezer',
            'split': 'train',
            'items': [
                {'text': 'Stok dada bawah di freezer tinggal berapa?', 'source': 'manual'},
                {'text': 'Cek stok dada bawah freezer dong', 'source': 'manual'},
                {'text': 'brp sisa dada bwh d frezer', 'source': 'manual'},
                {'text': 'Dada handap dina freezer aya sabaraha?', 'source': 'manual'},
                {'text': 'Dada ngisor nang freezer ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok sayap etalase',
            'split': 'train',
            'items': [
                {'text': 'Sayap ayam di etalase masih tersedia berapa?', 'source': 'manual'},
                {'text': 'Berapa potong sayap di etalase sekarang?', 'source': 'manual'},
                {'text': 'sayap d etalase ada brp', 'source': 'manual'},
                {'text': 'Janjang hayam dina etalase aya sabaraha?', 'source': 'manual'},
                {'text': 'Sayap ayam ning etalase isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok sayap freezer',
            'split': 'val',
            'items': [
                {'text': 'Apakah stok sayap di freezer masih aman?', 'source': 'manual'},
                {'text': 'Berapa sisa stok sayap di dalam freezer?', 'source': 'manual'},
                {'text': 'stok sayap frezer brp', 'source': 'manual'},
                {'text': 'Sora sayap dina freezer aya keneh teu?', 'source': 'manual'},
                {'text': 'Sayap nang freezer isih akeh beli?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'ketersediaan paha atas umum',
            'split': 'train',
            'items': [
                {'text': 'Paha atas udah habis?', 'source': 'manual'},
                {'text': 'Apakah paha atas masih ada stoknya?', 'source': 'manual'},
                {'text': 'paha atas msh ready ga', 'source': 'manual'},
                {'text': 'Paha atas seep keneh teu?', 'source': 'manual'},
                {'text': 'Paha atas wis entok durung?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'ketersediaan dada atas umum',
            'split': 'train',
            'items': [
                {'text': 'Dada atas masih ada nggak?', 'source': 'manual'},
                {'text': 'Apakah stok dada atas sudah menipis?', 'source': 'manual'},
                {'text': 'dada ats ready brp', 'source': 'manual'},
                {'text': 'Aya keneh dada atas?', 'source': 'manual'},
                {'text': 'Isih ana dada atas beli?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'ketersediaan paha bawah umum',
            'split': 'train',
            'items': [
                {'text': 'Paha bawah ready berapa potong?', 'source': 'manual'},
                {'text': 'Cek ketersediaan paha bawah saat ini', 'source': 'manual'},
                {'text': 'paha bwh msh ada brp', 'source': 'manual'},
                {'text': 'Paha bawah aya sabaraha potong deui?', 'source': 'manual'},
                {'text': 'Paha bawah isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok ayam dada bawah etalase',
            'split': 'train',
            'items': [
                {'text': 'Di etalase dada bawah tinggal berapa potong?', 'source': 'manual'},
                {'text': 'Dada bawah yang matang di etalase ada berapa?', 'source': 'manual'},
                {'text': 'dada bwh etalase brp', 'source': 'manual'},
                {'text': 'Dada handap dina etalase kantun sabaraha?', 'source': 'manual'},
                {'text': 'Dada ngisor ning etalase ana pira maning?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok ayam potong freezer keseluruhan',
            'split': 'train',
            'items': [
                {'text': 'Berapa total stok ayam potong di freezer?', 'source': 'manual'},
                {'text': 'Ayam mentah di freezer sisa berapa ekor potong?', 'source': 'manual'},
                {'text': 'ttl ayam d frezer ada brp', 'source': 'manual'},
                {'text': 'Total hayam di freezer aya sabaraha potong?', 'source': 'manual'},
                {'text': 'Kabeh ayam ning freezer ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok ayam matang etalase keseluruhan',
            'split': 'train',
            'items': [
                {'text': 'Berapa total ayam goreng yang siap saji di etalase?', 'source': 'manual'},
                {'text': 'Jumlah ayam matang di etalase saat ini berapa?', 'source': 'manual'},
                {'text': 'ttl ayam mateng etalase brp', 'source': 'manual'},
                {'text': 'Hayam asak dina etalase sadayana aya sabaraha?', 'source': 'manual'},
                {'text': 'Ayam mateng ning etalase kabehane ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok dada bawah etalase informal',
            'split': 'train',
            'items': [
                {'text': 'Dada bwh etalase msh brp ya?', 'source': 'llm'},
                {'text': 'Tolong pantau stok dada bawah di display etalase', 'source': 'llm'},
                {'text': 'dada bwh etalase msh bnyk ga', 'source': 'llm'},
                {'text': 'Dada handap dina display aya sabaraha?', 'source': 'llm'},
                {'text': 'Dada ngisor ning display isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok paha atas etalase malam',
            'split': 'train',
            'items': [
                {'text': 'Malam ini paha atas di etalase sisa berapa potong?', 'source': 'llm'},
                {'text': 'Paha atas goreng di etalase malam ini ada berapa?', 'source': 'llm'},
                {'text': 'mlm ini paha atas etalase brp', 'source': 'llm'},
                {'text': 'Wengi ieu paha atas di etalase kantun sabaraha?', 'source': 'llm'},
                {'text': 'Bengi kien paha atas ning etalase kari pira?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'ayam_potongan',
            'topic': 'stok sayap etalase siang',
            'split': 'train',
            'items': [
                {'text': 'Siang ini stok sayap di etalase tinggal berapa?', 'source': 'llm'},
                {'text': 'Sayap matang untuk makan siang sisa berapa?', 'source': 'llm'},
                {'text': 'sayap etalase siang ini ada brp', 'source': 'llm'},
                {'text': 'Siang ieu sayap di etalase aya sabaraha?', 'source': 'llm'},
                {'text': 'Awan kien sayap ning etalase ana pira?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 2: PRODUK PENDAMPING (NASI, PERKEDEL, LAUK LAIN) ---
        {
            'cat': 'produk_pendamping',
            'topic': 'stok nasi gudang',
            'split': 'test',
            'items': [
                {'text': 'Stok nasi sekarang berapa di gudang?', 'source': 'manual'},
                {'text': 'Berapa porsi nasi yang tersedia di gudang?', 'source': 'manual'},
                {'text': 'stok nasi gdg brp porsi', 'source': 'manual'},
                {'text': 'Sangu di gudang aya sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Beras atawa sega ning gudang isih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'ketersediaan nasi umum',
            'split': 'train',
            'items': [
                {'text': 'Apakah nasi masih cukup untuk hari ini?', 'source': 'manual'},
                {'text': 'Nasi putih sisa berapa bungkus?', 'source': 'manual'},
                {'text': 'nasi msh aman ga', 'source': 'manual'},
                {'text': 'Sangu masih cekap teu kanggo dinten ieu?', 'source': 'manual'},
                {'text': 'Sega isih cukup beli kien?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok perkedel gudang',
            'split': 'val',
            'items': [
                {'text': 'Perkedel masih ada berapa di gudang?', 'source': 'manual'},
                {'text': 'Berapa butir perkedel yang siap dijual?', 'source': 'manual'},
                {'text': 'stok perkedel gdg sisa brp', 'source': 'manual'},
                {'text': 'Perkedel dina gudang aya sabaraha hiji deui?', 'source': 'manual'},
                {'text': 'Perkedel ning gudang ana pira iji?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'ketersediaan perkedel umum',
            'split': 'train',
            'items': [
                {'text': 'Perkedel udah habis belum ya?', 'source': 'manual'},
                {'text': 'Cek stok perkedel sekarang dong', 'source': 'manual'},
                {'text': 'perkedel ready brp', 'source': 'manual'},
                {'text': 'Aya keneh perkedelna?', 'source': 'manual'},
                {'text': 'Perkedel isih ana beli?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok nugget gudang',
            'split': 'train',
            'items': [
                {'text': 'Sisa nugget berapa di gudang?', 'source': 'manual'},
                {'text': 'Cek stok nugget berapa di gudang?', 'source': 'manual'},
                {'text': 'stok nugget gdg brp porsi', 'source': 'manual'},
                {'text': 'Nugget di gudang aya sabaraha bungkus?', 'source': 'manual'},
                {'text': 'Nugget ning gudang kari pira bungkus?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok french fries gudang',
            'split': 'train',
            'items': [
                {'text': 'French fries di gudang sisa berapa porsi?', 'source': 'manual'},
                {'text': 'Berapa stok kentang goreng atau french fries di gudang?', 'source': 'manual'},
                {'text': 'french fries gdg sisa brp', 'source': 'manual'},
                {'text': 'Kentang goreng dina gudang kantun sabaraha?', 'source': 'manual'},
                {'text': 'French fries ning gudang ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok sosis gudang',
            'split': 'train',
            'items': [
                {'text': 'Berapa stok sosis di gudang saat ini?', 'source': 'manual'},
                {'text': 'Sosis masih tersedia berapa banyak di gudang?', 'source': 'manual'},
                {'text': 'sosis d gudang sisa brp', 'source': 'manual'},
                {'text': 'Sosis di gudang aya sabaraha deui?', 'source': 'manual'},
                {'text': 'Sosis ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok nugget tanpa lokasi',
            'split': 'train',
            'items': [
                {'text': 'Cek stok nugget berapa?', 'source': 'manual'},
                {'text': 'Nugget masih ada stoknya?', 'source': 'manual'},
                {'text': 'nugget ready brp pcs', 'source': 'manual'},
                {'text': 'Nugget aya keneh teu?', 'source': 'manual'},
                {'text': 'Nugget isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'produk_pendamping',
            'topic': 'stok perkedel etalase kasus lokasi',
            'split': 'train',
            'items': [
                {'text': 'Perkedel di etalase ada berapa biji?', 'source': 'llm'},
                {'text': 'Cek stok perkedel yang dipajang di etalase', 'source': 'llm'},
                {'text': 'perkedel etalase ready brp', 'source': 'llm'},
                {'text': 'Perkedel ning etalase ana pira iji?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 3: MENU PAKET ---
        {
            'cat': 'menu_paket',
            'topic': 'paket besar ketersediaan',
            'split': 'test',
            'items': [
                {'text': 'Ada berapa Paket Besar yang masih bisa dijual?', 'source': 'manual'},
                {'text': 'Berapa porsi Paket Besar yang tersedia hari ini?', 'source': 'manual'},
                {'text': 'paket besar ready brp', 'source': 'manual'},
                {'text': 'Paket Besar tiasa dijual sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Paket Besar olih didol pira maning?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'menu_paket',
            'topic': 'paket hemat ketersediaan',
            'split': 'val',
            'items': [
                {'text': 'Paket Hemat masih bisa dipesan berapa porsi?', 'source': 'manual'},
                {'text': 'Berapa ketersediaan Paket Hemat saat ini?', 'source': 'manual'},
                {'text': 'paket hemat ready brp porsi', 'source': 'manual'},
                {'text': 'Paket Hemat aya sabaraha porsi keneh?', 'source': 'manual'},
                {'text': 'Paket Hemat isih ana pira porsi?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'menu_paket',
            'topic': 'paket sayap ketersediaan',
            'split': 'train',
            'items': [
                {'text': 'Paket Sayap masih ada berapa porsi?', 'source': 'manual'},
                {'text': 'Bisa jualan Paket Sayap berapa banyak lagi?', 'source': 'manual'},
                {'text': 'stok paket sayap brp', 'source': 'manual'},
                {'text': 'Paket Sayap tiasa sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Paket Sayap isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'menu_paket',
            'topic': 'mix platter ketersediaan',
            'split': 'train',
            'items': [
                {'text': 'Ketersediaan Mix Platter ada berapa porsi?', 'source': 'manual'},
                {'text': 'Mix Platter masih bisa dibuat berapa porsi?', 'source': 'manual'},
                {'text': 'mix platter ready brp', 'source': 'manual'},
                {'text': 'Mix Platter aya sabaraha porsi deui?', 'source': 'manual'},
                {'text': 'Mix Platter isih kuat pira porsi?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 4: MINUMAN & ES KRIM ---
        {
            'cat': 'minuman_es',
            'topic': 'stok es teh gudang',
            'split': 'test',
            'items': [
                {'text': 'Tolong cek stok es teh di gudang.', 'source': 'manual'},
                {'text': 'Berapa cup es teh yang siap jual di gudang?', 'source': 'manual'},
                {'text': 'cek stok es teh gdg', 'source': 'manual'},
                {'text': 'Pangcekkun stok es teh di gudang aya sabaraha?', 'source': 'manual'},
                {'text': 'Es teh ning gudang ana pira cup?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok es rasa gudang',
            'split': 'val',
            'items': [
                {'text': 'Berapa stok es rasa di gudang sekarang?', 'source': 'manual'},
                {'text': 'Es rasa masih ada berapa porsi di gudang?', 'source': 'manual'},
                {'text': 'es rasa d gudang brp', 'source': 'manual'},
                {'text': 'Es rasa dina gudang aya sabaraha porsi?', 'source': 'manual'},
                {'text': 'Es rasa ning gudang ana pira porsi?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok thai tea gudang',
            'split': 'train',
            'items': [
                {'text': 'Thai Tea masih ada berapa cup di gudang?', 'source': 'manual'},
                {'text': 'Cek ketersediaan Thai Tea di gudang', 'source': 'manual'},
                {'text': 'thai tea gdg sisa brp', 'source': 'manual'},
                {'text': 'Thai Tea di gudang aya sabaraha cup deui?', 'source': 'manual'},
                {'text': 'Thai Tea ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok lemon tea gudang',
            'split': 'train',
            'items': [
                {'text': 'Lemon Tea di gudang sisa berapa cup?', 'source': 'manual'},
                {'text': 'Berapa stok Lemon Tea sekarang?', 'source': 'manual'},
                {'text': 'lemon tea ready brp', 'source': 'manual'},
                {'text': 'Lemon Tea dina gudang kantun sabaraha?', 'source': 'manual'},
                {'text': 'Lemon Tea ning gudang ana pira cup?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok ice cream gudang',
            'split': 'train',
            'items': [
                {'text': 'Stok Ice Cream di gudang ada berapa cup?', 'source': 'manual'},
                {'text': 'Ice Cream cup sisa berapa di gudang?', 'source': 'manual'},
                {'text': 'ice cream d gdg ada brp cup', 'source': 'manual'},
                {'text': 'Es krim di gudang aya sabaraha cup deui?', 'source': 'manual'},
                {'text': 'Ice cream ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok prima cup gudang',
            'split': 'train',
            'items': [
                {'text': 'Prima Cup di gudang ada berapa dus atau cup?', 'source': 'manual'},
                {'text': 'Cek stok air mineral Prima Cup di gudang', 'source': 'manual'},
                {'text': 'prima cup gdg sisa brp', 'source': 'manual'},
                {'text': 'Prima Cup dina gudang aya sabaraha?', 'source': 'manual'},
                {'text': 'Prima Cup ning gudang isih ana pira dus?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok tbl pet gudang',
            'split': 'train',
            'items': [
                {'text': 'Teh Botol Sosro PET di gudang ada berapa botol?', 'source': 'manual'},
                {'text': 'TBL Pet di gudang sisa berapa botol?', 'source': 'manual'},
                {'text': 'stok tbl pet gdg brp', 'source': 'manual'},
                {'text': 'TBL Pet di gudang kantun sabaraha botol?', 'source': 'manual'},
                {'text': 'TBL Pet ning gudang ana pira botol?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok minuman kemasan keseluruhan gudang',
            'split': 'train',
            'items': [
                {'text': 'Coba lihat stok minuman di gudang.', 'source': 'manual'},
                {'text': 'Berapa total stok minuman kemasan di gudang?', 'source': 'manual'},
                {'text': 'stok semua minuman di gudang brp', 'source': 'manual'},
                {'text': 'Tingali stok inuman di gudang sadayana aya sabaraha?', 'source': 'manual'},
                {'text': 'Deleng stok wedang ning gudang kabeh ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok saus hot lava gudang',
            'split': 'train',
            'items': [
                {'text': 'Saus Hot Lava di gudang masih ada berapa?', 'source': 'manual'},
                {'text': 'Cek stok saus hot lava sekarang dong', 'source': 'manual'},
                {'text': 'saus hot lava gdg sisa brp', 'source': 'manual'},
                {'text': 'Saus hot lava dina gudang aya sabaraha deui?', 'source': 'manual'},
                {'text': 'Saus hot lava ning gudang ana pira botol?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok saus cheese gudang',
            'split': 'train',
            'items': [
                {'text': 'Berapa stok saus cheese keju di gudang?', 'source': 'manual'},
                {'text': 'Saus keju cheese masih tersedia berapa banyak?', 'source': 'manual'},
                {'text': 'saus cheese sisa brp d gudang', 'source': 'manual'},
                {'text': 'Saus cheese di gudang kantun sabaraha?', 'source': 'manual'},
                {'text': 'Saus cheese ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok tbl kaca gudang',
            'split': 'train',
            'items': [
                {'text': 'TBL Kaca di gudang sisa berapa botol?', 'source': 'llm'},
                {'text': 'Berapa krat Teh Botol kemasan kaca di gudang?', 'source': 'llm'},
                {'text': 'tbl kaca gdg brp btl', 'source': 'llm'},
                {'text': 'TBL Kaca ning gudang isih pira krat?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok fruit tea kaca gudang',
            'split': 'train',
            'items': [
                {'text': 'Fruit Tea botol kaca di gudang ada berapa?', 'source': 'llm'},
                {'text': 'Cek stok FT Kaca di gudang sekarang', 'source': 'llm'},
                {'text': 'ft kaca gdg ready brp', 'source': 'llm'},
                {'text': 'Fruit Tea botol ning gudang ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'minuman_es',
            'topic': 'stok prima pet gudang',
            'split': 'train',
            'items': [
                {'text': 'Prima Pet botol di gudang masih ada berapa dus?', 'source': 'llm'},
                {'text': 'Air mineral Prima Pet di gudang sisa berapa botol?', 'source': 'llm'},
                {'text': 'prima pet gdg sisa brp', 'source': 'llm'},
                {'text': 'Prima Pet botol ning gudang ana pira dus?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 5: KASUS BATAS (PRODUK TAK TERDAFTAR & LOKASI TIDAK SESUAI) ---
        {
            'cat': 'kasus_batas',
            'topic': 'stok minyak goreng belum terdaftar',
            'split': 'test',
            'items': [
                {'text': 'Stok minyak goreng di gudang ada berapa liter?', 'source': 'manual'},
                {'text': 'Cek stok minyak goreng sekarang dong', 'source': 'manual'},
                {'text': 'minyak goreng sisa brp liter', 'source': 'manual'},
                {'text': 'Minyak kalapa di gudang aya sabaraha liter deui?', 'source': 'manual'},
                {'text': 'Lenga klentik ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasus_batas',
            'topic': 'stok tepung bumbu belum terdaftar',
            'split': 'val',
            'items': [
                {'text': 'Berapa karung stok tepung bumbu di gudang?', 'source': 'manual'},
                {'text': 'Tepung bumbu crispy masih ada berapa kilo?', 'source': 'manual'},
                {'text': 'tepung bumbu sisa brp', 'source': 'manual'},
                {'text': 'Tipung bumbu di gudang kantun sabaraha karung?', 'source': 'manual'},
                {'text': 'Glepung bumbu ning gudang isih ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasus_batas',
            'topic': 'nasi di freezer tidak sesuai lokasi',
            'split': 'test',
            'items': [
                {'text': 'Stok nasi di freezer ada berapa ya?', 'source': 'manual'},
                {'text': 'Cek ada berapa porsi nasi di dalam freezer?', 'source': 'manual'},
                {'text': 'nasi frezer ada brp', 'source': 'manual'},
                {'text': 'Sangu di freezer aya sabaraha porsi?', 'source': 'manual'},
                {'text': 'Sega ning freezer ana pira porsi?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasus_batas',
            'topic': 'ayam mentah di gudang tidak sesuai lokasi',
            'split': 'train',
            'items': [
                {'text': 'Apakah ada ayam dada atas di gudang?', 'source': 'manual'},
                {'text': 'Cek stok paha atas di gudang berapa banyak', 'source': 'manual'},
                {'text': 'ayam dada atas d gudang ada brp', 'source': 'manual'},
                {'text': 'Ayam dada atas ning gudang ana beli?', 'source': 'manual'},
            ]
        },
    ],

    'cek_omzet': [
        # --- KATEGORI 1: OMZET HARI INI ---
        {
            'cat': 'hari_ini',
            'topic': 'omzet hari ini formal',
            'split': 'test',
            'items': [
                {'text': 'Berapa omzet penjualan hari ini?', 'source': 'manual'},
                {'text': 'Berapa total omzet toko untuk hari ini?', 'source': 'manual'},
                {'text': 'Berapa hasil penjualan toko hari ini?', 'source': 'manual'},
                {'text': 'Penjualan hari ini mencapai berapa rupiah?', 'source': 'manual'},
                {'text': 'Berapa penerimaan kotor toko hari ini?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'hari_ini',
            'topic': 'omzet hari ini informal & singkatan',
            'split': 'train',
            'items': [
                {'text': 'Omzet hari ini dapet berapa ya?', 'source': 'manual'},
                {'text': 'Brp omset hari ini?', 'source': 'manual'},
                {'text': 'omset hr ini brp', 'source': 'manual'},
                {'text': 'cek omzet hari ini dong', 'source': 'manual'},
                {'text': 'total omset hr ini nyampe brp', 'source': 'manual'},
            ]
        },
        {
            'cat': 'hari_ini',
            'topic': 'omzet hari ini sunda & jawa serang',
            'split': 'val',
            'items': [
                {'text': 'Omzet dinten ieu kenging sabaraha mang?', 'source': 'manual'},
                {'text': 'Hasil penjualan dinten ieu parantos sabaraha?', 'source': 'manual'},
                {'text': 'Omzet dina kien olih pira kang?', 'source': 'manual'},
                {'text': 'Payuan dina kien wis entuk pira?', 'source': 'manual'},
                {'text': 'Dina kien omzete nyampe pira rupiah?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'hari_ini',
            'topic': 'total transaksi hari ini',
            'split': 'train',
            'items': [
                {'text': 'Total transaksi penjualan hari ini berapa?', 'source': 'manual'},
                {'text': 'Berapa jumlah nota transaksi yang masuk hari ini?', 'source': 'manual'},
                {'text': 'ttl trx hari ini brp', 'source': 'manual'},
                {'text': 'Sadayana transaksi dinten ieu aya sabaraha?', 'source': 'manual'},
                {'text': 'Jumlah transaksi dina kien ana pira?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 2: OMZET KEMARIN ---
        {
            'cat': 'kemarin',
            'topic': 'omzet kemarin formal',
            'split': 'test',
            'items': [
                {'text': 'Omzet kemarin berapa?', 'source': 'manual'},
                {'text': 'Berapa omzet penjualan kemarin?', 'source': 'manual'},
                {'text': 'Cek pendapatan penjualan kemarin dong.', 'source': 'manual'},
                {'text': 'Berapa total pemasukan kemarin penuh?', 'source': 'manual'},
                {'text': 'Hasil penjualan toko kemarin tercatat berapa?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kemarin',
            'topic': 'omzet kemarin informal & singkatan',
            'split': 'train',
            'items': [
                {'text': 'omset kmrn dpt brp ya', 'source': 'manual'},
                {'text': 'brp omzet kmrn', 'source': 'manual'},
                {'text': 'kemarin omsetnya tembus berapa', 'source': 'manual'},
                {'text': 'cek pendapatan kmrn dong kasir', 'source': 'manual'},
                {'text': 'omzt kmren brp rp', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kemarin',
            'topic': 'omzet kemarin sunda & jawa serang',
            'split': 'val',
            'items': [
                {'text': 'Omzet kamari kenging sabaraha sadayana?', 'source': 'manual'},
                {'text': 'Kamari payuan toko sabaraha rupiah?', 'source': 'manual'},
                {'text': 'Omzet wingi olih pira kang?', 'source': 'manual'},
                {'text': 'Penjualan wingi bengen olih pira kabehane?', 'source': 'manual'},
                {'text': 'Wingi hasile pira rupiah kabeh?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 3: OMZET PER TANGGAL TERTENTU ---
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 22 november',
            'split': 'test',
            'items': [
                {'text': 'Aku mau lihat omzet tanggal 22 November.', 'source': 'manual'},
                {'text': 'Tolong cek total penjualan tanggal 22 November.', 'source': 'manual'},
                {'text': 'omzet tgl 22 nov brp', 'source': 'manual'},
                {'text': 'Omzet kaping 22 November sabaraha?', 'source': 'manual'},
                {'text': 'Omzet tanggal 22 November olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 20 november',
            'split': 'train',
            'items': [
                {'text': 'Tolong cek total penjualan tanggal 20 November.', 'source': 'manual'},
                {'text': 'Berapa omzet yang masuk pada tanggal 20 November 2026?', 'source': 'manual'},
                {'text': 'omset tgl 20 nov 2026 brp', 'source': 'manual'},
                {'text': 'Kaping 20 November kenging omzet sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal 20 November wingi olih pira omzete?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 15 november',
            'split': 'val',
            'items': [
                {'text': 'Berapa omzet toko tanggal 15 November kemarin?', 'source': 'manual'},
                {'text': 'Cek pendapatan penjualan tanggal 15 November', 'source': 'manual'},
                {'text': 'omzet tgl 15 nov brp', 'source': 'manual'},
                {'text': 'Penjualan kaping 15 November sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal 15 November hasile pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 1 november',
            'split': 'val',
            'items': [
                {'text': 'Berapa hasil penjualan pada 1 November 2026?', 'source': 'manual'},
                {'text': 'Cek omzet tanggal 1 November dong', 'source': 'manual'},
                {'text': 'omzet tgl 1 nov brp', 'source': 'manual'},
                {'text': 'Omzet kaping hiji November kenging sabaraha?', 'source': 'manual'},
                {'text': 'Tanggal siji November wingi olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 25 november',
            'split': 'train',
            'items': [
                {'text': 'Tolong tampilkan omzet tanggal 25 November', 'source': 'manual'},
                {'text': 'Penjualan tanggal 25 Nov kemarin mencapai berapa?', 'source': 'manual'},
                {'text': 'cek omzt tgl 25 nov', 'source': 'manual'},
                {'text': 'Kaping 25 November kenging sabaraha omzetna?', 'source': 'manual'},
                {'text': 'Tanggal selawi November olih pira payuane?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 10 november',
            'split': 'test',
            'items': [
                {'text': 'Berapa total omzet tanggal 10 November?', 'source': 'manual'},
                {'text': 'Cek rekap penjualan tanggal 10 November', 'source': 'manual'},
                {'text': 'omset 10 nov brp', 'source': 'manual'},
                {'text': 'Tanggal 10 November olih pira payuane?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 2 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet tanggal 2 November?', 'source': 'llm'},
                {'text': 'Cek penjualan tanggal 2 November 2026', 'source': 'llm'},
                {'text': 'omset tgl 2 nov brp', 'source': 'llm'},
                {'text': 'Kaping dua Nopember kenging sabaraha?', 'source': 'llm'},
                {'text': 'Tanggal loro November hasile pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 5 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa pendapatan tanggal 5 November?', 'source': 'llm'},
                {'text': 'Lihat omzet tanggal 5 November dong', 'source': 'llm'},
                {'text': 'omset tgl 5 nov brp', 'source': 'llm'},
                {'text': 'Tanggal lima Nopember hasile pira?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 8 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa total penjualan tanggal 8 November?', 'source': 'llm'},
                {'text': 'Cek omzet toko 8 November kemarin', 'source': 'llm'},
                {'text': 'omzet tgl 8 nov dpt brp', 'source': 'llm'},
                {'text': 'Kaping dalapan November kenging omzet sabaraha?', 'source': 'llm'},
                {'text': 'Tanggal wolu November olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 12 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet pada tanggal 12 November?', 'source': 'llm'},
                {'text': 'Tolong cek hasil kasir tanggal 12 November', 'source': 'llm'},
                {'text': 'omset 12 nov brp', 'source': 'llm'},
                {'text': 'Tanggal rolas November olih pira omzete?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 17 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa hasil penjualan tanggal 17 November?', 'source': 'llm'},
                {'text': 'Cek omzet tanggal 17 Nov dong', 'source': 'llm'},
                {'text': 'omzet 17 nov brp', 'source': 'llm'},
                {'text': 'Kaping 17 November kenging sabaraha?', 'source': 'llm'},
                {'text': 'Tanggal pitulas November olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 21 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet toko tanggal 21 November?', 'source': 'llm'},
                {'text': 'Penjualan tanggal 21 November tembus berapa?', 'source': 'llm'},
                {'text': 'omset 21 nov brp', 'source': 'llm'},
                {'text': 'Tanggal selikur November hasile pira?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 23 november',
            'split': 'train',
            'items': [
                {'text': 'Cek total omzet tanggal 23 November 2026', 'source': 'llm'},
                {'text': 'Berapa omzet yang masuk tanggal 23 November?', 'source': 'llm'},
                {'text': 'omset tgl 23 nov brp', 'source': 'llm'},
                {'text': 'Kaping 23 November kenging omzet sabaraha?', 'source': 'llm'},
                {'text': 'Tanggal telulikur November olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 26 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa rekap omzet tanggal 26 November?', 'source': 'llm'},
                {'text': 'Penjualan toko tanggal 26 November berapa banyak?', 'source': 'llm'},
                {'text': 'omzet 26 nov brp', 'source': 'llm'},
                {'text': 'Tanggal nemlikur November olih pira?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 28 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet toko tanggal 28 November?', 'source': 'llm'},
                {'text': 'Cek hasil penjualan tanggal 28 November', 'source': 'llm'},
                {'text': 'omzet tgl 28 nov brp', 'source': 'llm'},
                {'text': 'Kaping 28 November sabaraha payuanna?', 'source': 'llm'},
                {'text': 'Tanggal wolulikur November hasile pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 30 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa total omzet tanggal 30 November akhir bulan?', 'source': 'llm'},
                {'text': 'Cek penjualan tanggal 30 November kemarin', 'source': 'llm'},
                {'text': 'omset tgl 30 nov brp', 'source': 'llm'},
                {'text': 'Tanggal telung puluh November olih pira omzete?', 'source': 'llm'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 3 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet tanggal 3 November kemarin?', 'source': 'llm'},
                {'text': 'Cek hasil penjualan tanggal 3 November 2026', 'source': 'llm'},
                {'text': 'omset tgl 3 nov brp', 'source': 'llm'},
                {'text': 'Kaping tilu Nopember kenging omzet sabaraha?', 'source': 'llm'},
                {'text': 'Tanggal telu November hasile pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'per_tanggal',
            'topic': 'omzet tanggal 7 november',
            'split': 'train',
            'items': [
                {'text': 'Berapa pendapatan toko tanggal 7 November?', 'source': 'llm'},
                {'text': 'Penjualan tanggal 7 November mencapai berapa?', 'source': 'llm'},
                {'text': 'omset 7 nov brp', 'source': 'llm'},
                {'text': 'Tanggal tujuh Nopember olih pira?', 'source': 'llm'},
            ]
        },

        # --- KATEGORI 4: OMZET MINGGUAN & BULANAN (KASUS BATAS) ---
        {
            'cat': 'mingguan_bulanan',
            'topic': 'omzet minggu ini kasus batas',
            'split': 'test',
            'items': [
                {'text': 'Berapa omzet penjualan minggu ini?', 'source': 'manual'},
                {'text': 'Coba cek total omzet satu minggu terakhir', 'source': 'manual'},
                {'text': 'omset mggu ini brp', 'source': 'manual'},
                {'text': 'Omzet saminggu ieu kenging sabaraha?', 'source': 'manual'},
                {'text': 'Omzet sak peken kien olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'mingguan_bulanan',
            'topic': 'omzet minggu kemarin kasus batas',
            'split': 'val',
            'items': [
                {'text': 'Berapa omzet minggu kemarin?', 'source': 'manual'},
                {'text': 'Tolong hitung total omzet minggu lalu', 'source': 'manual'},
                {'text': 'omzt mggu lalu dpt brp', 'source': 'manual'},
                {'text': 'Omzet saminggu kamari sabaraha sadayana?', 'source': 'manual'},
                {'text': 'Omzet seminggu wingi olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'mingguan_bulanan',
            'topic': 'omzet bulanan kasus batas',
            'split': 'train',
            'items': [
                {'text': 'Berapa total omzet bulan November ini?', 'source': 'manual'},
                {'text': 'Omzet bulan ini sudah tembus berapa juta?', 'source': 'manual'},
                {'text': 'omset sbln ini brp', 'source': 'manual'},
                {'text': 'Omzet sasih ieu parantos sabaraha?', 'source': 'manual'},
                {'text': 'Omzet sewulan kien olih pira juta?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'mingguan_bulanan',
            'topic': 'omzet bulan lalu kasus batas',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet penjualan bulan Oktober lalu?', 'source': 'llm'},
                {'text': 'Total omzet bulan kemarin mencapai berapa?', 'source': 'llm'},
                {'text': 'omset bln lalu dpt brp', 'source': 'llm'},
                {'text': 'Omzet sasih kamari sabaraha sadayana?', 'source': 'llm'},
                {'text': 'Omzet sewulan wingi olih pira?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 5: OMZET KANAL, SHIFT & HARI ---
        {
            'cat': 'kanal_shift',
            'topic': 'omzet pembayaran tunai hari ini',
            'split': 'test',
            'items': [
                {'text': 'Berapa omzet uang tunai hari ini?', 'source': 'manual'},
                {'text': 'Total penjualan pembayaran cash hari ini berapa?', 'source': 'manual'},
                {'text': 'omset tunai hr ini brp', 'source': 'manual'},
                {'text': 'Payuan kontan dinten ieu aya sabaraha?', 'source': 'manual'},
                {'text': 'Pemasukan duit kontan dina kien pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet pembayaran qris hari ini',
            'split': 'val',
            'items': [
                {'text': 'Berapa omzet yang masuk lewat QRIS hari ini?', 'source': 'manual'},
                {'text': 'Total penerimaan QRIS hari ini berapa rupiah?', 'source': 'manual'},
                {'text': 'omset qris hr ini brp', 'source': 'manual'},
                {'text': 'Pemasukan QR dinten ieu sabaraha?', 'source': 'manual'},
                {'text': 'Pemasukan QRIS dina kien ana pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet pesanan ojol kemarin',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet penjualan dari ojek online kemarin?', 'source': 'manual'},
                {'text': 'Penjualan ojol kemarin dapat berapa rupiah?', 'source': 'manual'},
                {'text': 'omzet ojol kmrn brp', 'source': 'manual'},
                {'text': 'Payuan ojol kamari sabaraha?', 'source': 'manual'},
                {'text': 'Payuan pesenan ojol wingi olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet offline di kasir hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet penjualan langsung di toko hari ini?', 'source': 'manual'},
                {'text': 'Total penjualan dine in dan take away kasir hari ini berapa?', 'source': 'manual'},
                {'text': 'omset offline hr ini brp', 'source': 'manual'},
                {'text': 'Payuan langsung di toko dinten ieu sabaraha?', 'source': 'manual'},
                {'text': 'Payuan langsung ning warung dina kien pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet pesanan whatsapp hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa total omzet dari pesanan WhatsApp hari ini?', 'source': 'llm'},
                {'text': 'Penjualan via WA hari ini mencapai berapa rupiah?', 'source': 'llm'},
                {'text': 'omset wa hr ini brp', 'source': 'llm'},
                {'text': 'Payuan lewat WA dinten ieu kenging sabaraha?', 'source': 'llm'},
                {'text': 'Pesanan WA dina kien olih pira rupiah?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet shift siang hari ini',
            'split': 'val',
            'items': [
                {'text': 'Berapa omzet penjualan shift makan siang hari ini?', 'source': 'llm'},
                {'text': 'Total pendapatan shift siang sampai jam 2 berapa?', 'source': 'llm'},
                {'text': 'omset shift siang hr ini brp', 'source': 'llm'},
                {'text': 'Payuan shift siang dinten ieu kenging sabaraha?', 'source': 'llm'},
                {'text': 'Payuan shift awan dina kien olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet shift malam kemarin',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet kasir shift malam kemarin?', 'source': 'llm'},
                {'text': 'Total penjualan shift malam jam 5 sampai tutup berapa?', 'source': 'llm'},
                {'text': 'omset shift malem kmrn brp', 'source': 'llm'},
                {'text': 'Payuan shift wengi kamari sabaraha?', 'source': 'llm'},
                {'text': 'Shift bengi wingi kasire olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet closing toko hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa total closing omzet kasir hari ini?', 'source': 'llm'},
                {'text': 'Hasil akhir closing kasir malam ini tembus berapa?', 'source': 'llm'},
                {'text': 'closing omset hr ini dpt brp', 'source': 'llm'},
                {'text': 'Closing kasir dinten ieu kenging sabaraha?', 'source': 'llm'},
                {'text': 'Closingan kasir dina kien olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet hari sabtu kemarin',
            'split': 'test',
            'items': [
                {'text': 'Berapa omzet penjualan hari Sabtu kemarin?', 'source': 'manual'},
                {'text': 'Omzet hari Sabtu lalu tembus berapa?', 'source': 'manual'},
                {'text': 'omset sabtu kmrn brp', 'source': 'manual'},
                {'text': 'Dinten Saptu kamari kenging sabaraha omzetna?', 'source': 'manual'},
                {'text': 'Dina Setu wingi payuan olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet hari minggu kemarin',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet hari Minggu kemarin?', 'source': 'manual'},
                {'text': 'Hasil jualan hari Minggu kemarin berapa?', 'source': 'manual'},
                {'text': 'omset minggu kmrn brp', 'source': 'manual'},
                {'text': 'Dinten Minggu kamari kenging omzet sabaraha?', 'source': 'manual'},
                {'text': 'Dina Minggu wingi payuan olih pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet perkedel hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet dari penjualan perkedel hari ini?', 'source': 'llm'},
                {'text': 'Penjualan perkedel hari ini dapat berapa rupiah?', 'source': 'llm'},
                {'text': 'omset perkedel hr ini brp', 'source': 'llm'},
                {'text': 'Payuan perkedel dinten ieu sabaraha?', 'source': 'llm'},
                {'text': 'Perkedel dina kien payu pira rupiah?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet paket hemat hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet penjualan Paket Hemat hari ini?', 'source': 'llm'},
                {'text': 'Paket Hemat hari ini menyumbang omzet berapa banyak?', 'source': 'llm'},
                {'text': 'omset paket hemat hr ini brp', 'source': 'llm'},
                {'text': 'Paket Hemat dinten ieu payu sabaraha rupiah?', 'source': 'llm'},
                {'text': 'Paket Hemat dina kien payu pira?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet shopeefood kemarin',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet penjualan ShopeeFood kemarin?', 'source': 'llm'},
                {'text': 'Hasil transaksi ShopeeFood kemarin berapa rupiah?', 'source': 'llm'},
                {'text': 'omset shopeefood kmrn dpt brp', 'source': 'llm'},
                {'text': 'Payuan ti ShopeeFood kamari sabaraha?', 'source': 'llm'},
                {'text': 'ShopeeFood wingi olih pira rupiah?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet grabfood hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa total omzet GrabFood hari ini?', 'source': 'llm'},
                {'text': 'Pesanan GrabFood hari ini menghasilkan omzet berapa?', 'source': 'llm'},
                {'text': 'omset grabfood hr ini brp', 'source': 'llm'},
                {'text': 'Payuan Grab dinten ieu kenging sabaraha?', 'source': 'llm'},
                {'text': 'GrabFood dina kien payu pira kabeh?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kanal_shift',
            'topic': 'omzet gofood hari ini',
            'split': 'train',
            'items': [
                {'text': 'Berapa omzet GoFood yang masuk hari ini?', 'source': 'llm'},
                {'text': 'Penjualan lewat GoFood hari ini tercatat berapa?', 'source': 'llm'},
                {'text': 'omset gofood hr ini dpt brp', 'source': 'llm'},
                {'text': 'Pemasukan GoFood dinten ieu sabaraha?', 'source': 'llm'},
                {'text': 'GoFood dina kien hasile pira?', 'source': 'manual'},
            ]
        },
    ],

    'tanya_sop': [
        # --- KATEGORI 1: BUKA & TUTUP TOKO/KASIR ---
        {
            'cat': 'buka_tutup',
            'topic': 'sop buka toko',
            'split': 'test',
            'items': [
                {'text': 'Apa langkah-langkah membuka toko?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur buka toko di pagi hari?', 'source': 'manual'},
                {'text': 'langkah buka toko gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara muka toko dina enjing-enjing?', 'source': 'manual'},
                {'text': 'Priben carane mbukak toko esuk-esuk?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'buka_tutup',
            'topic': 'sop tutup kasir',
            'split': 'test',
            'items': [
                {'text': 'Bagaimana cara melakukan penutupan kasir?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur tutup kasir yang benar?', 'source': 'manual'},
                {'text': 'tata cara tutup kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha carana nutup kasir anu leres?', 'source': 'manual'},
                {'text': 'Priben carane nutup kasir sing bener?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'buka_tutup',
            'topic': 'sop tutup toko',
            'split': 'val',
            'items': [
                {'text': 'Apa saja langkah dalam proses tutup toko?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur operasional saat tutup toko malam hari?', 'source': 'manual'},
                {'text': 'sop tutup toko gmn ya', 'source': 'manual'},
                {'text': 'Kumaha prosedur nutup toko dina wengi?', 'source': 'manual'},
                {'text': 'Priben tata carane nutup toko bengi?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'buka_tutup',
            'topic': 'sop penutupan gerbang folding gate',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur penguncian pintu dan folding gate saat tutup toko?', 'source': 'llm'},
                {'text': 'Apa checklist keamanan toko sebelum staf pulang malam?', 'source': 'llm'},
                {'text': 'sop kunci pintu toko malam gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngonci panto toko dina wengi?', 'source': 'llm'},
                {'text': 'Priben carane ngunci lawang toko bengi?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 2: PENERIMAAN & PENYIMPANAN STOK ---
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop penerimaan barang supplier',
            'split': 'test',
            'items': [
                {'text': 'Gimana prosedur penerimaan barang?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur menerima barang dari supplier?', 'source': 'manual'},
                {'text': 'sop terima barang supplier gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur nampi barang ti supplier?', 'source': 'manual'},
                {'text': 'Priben carane nampa barang sing supplier?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop pencatatan stok masuk',
            'split': 'val',
            'items': [
                {'text': 'Bagaimana cara mencatat stok masuk?', 'source': 'manual'},
                {'text': 'Apa langkah mencatat barang masuk ke sistem?', 'source': 'manual'},
                {'text': 'cara catat stok masuk gmn', 'source': 'manual'},
                {'text': 'Kumaha carana nyatet barang lebet kana sistem?', 'source': 'manual'},
                {'text': 'Priben carane nyatet stok mlebu ning sistem?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop penyimpanan ayam di freezer',
            'split': 'train',
            'items': [
                {'text': 'Apa prosedur penyimpanan ayam di freezer?', 'source': 'manual'},
                {'text': 'Bagaimana tata cara menyimpan ayam mentah di dalam freezer?', 'source': 'manual'},
                {'text': 'sop simpan ayam d frezer gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan nyimpen hayam atah dina freezer?', 'source': 'manual'},
                {'text': 'Priben carane nyimpen ayam mentah nang freezer?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop suhu freezer',
            'split': 'val',
            'items': [
                {'text': 'Berapa standar suhu freezer untuk penyimpanan ayam?', 'source': 'manual'},
                {'text': 'Bagaimana ketentuan suhu freezer ayam beku?', 'source': 'manual'},
                {'text': 'standar suhu frezer brp derajat', 'source': 'manual'},
                {'text': 'Sabaraha standar suhu freezer kanggo hayam?', 'source': 'manual'},
                {'text': 'Standar suhu freezer ayam pira derajate?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop pencairan ayam beku thawing',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur thawing atau pencairan ayam beku dari freezer?', 'source': 'llm'},
                {'text': 'Berapa jam ayam beku harus di-thaw sebelum dimarinasi?', 'source': 'llm'},
                {'text': 'sop thawing ayam beku gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngalemburkeun hayam beku ti freezer?', 'source': 'llm'},
                {'text': 'Priben carane nyairaken ayam beku sing freezer?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop penyimpanan barang gudang',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur penyimpanan barang di gudang?', 'source': 'manual'},
                {'text': 'Apa aturan menyusun stok kemasan dan bahan di gudang?', 'source': 'manual'},
                {'text': 'sop simpan barang gudang gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan nyimpen barang dina gudang?', 'source': 'manual'},
                {'text': 'Priben carane nata barang ning gudang?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'penerimaan_stok',
            'topic': 'sop penerimaan kemasan baru',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana cara memeriksa kemasan kardus dan kantong plastik yang baru datang?', 'source': 'llm'},
                {'text': 'Apa SOP pengecekan kondisi kemasan dari supplier?', 'source': 'llm'},
                {'text': 'sop cek kemasan baru datang', 'source': 'llm'},
                {'text': 'Kumaha mariksa wadah bungkusan anu nembe sumping?', 'source': 'llm'},
                {'text': 'Priben mariksa dus kardus sing nembe teka?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 3: PENGGORENGAN & PERKEDEL ---
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop penggorengan ayam kloter 1',
            'split': 'test',
            'items': [
                {'text': 'Jam berapa kloter pertama penggorengan ayam dimulai?', 'source': 'manual'},
                {'text': 'Bagaimana prosedur kloter goreng pertama di pagi hari?', 'source': 'manual'},
                {'text': 'sop goreng kloter 1 jam brp', 'source': 'manual'},
                {'text': 'Tabuh sabaraha ngagoreng hayam kloter kahiji?', 'source': 'manual'},
                {'text': 'Jam pira mulai nggoreng ayam kloter siji?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop pengalihan sisa etalase ke perkedel',
            'split': 'val',
            'items': [
                {'text': 'Bagaimana prosedur pengalihan sisa ayam etalase ke perkedel saat tutup?', 'source': 'manual'},
                {'text': 'Apa aturan mencatat sisa etalase ke perkedel di akhir hari?', 'source': 'manual'},
                {'text': 'sop sisa ayam etalase ke perkedel gmn', 'source': 'manual'},
                {'text': 'Kumaha aturan mindahkeun sesa hayam ka perkedel?', 'source': 'manual'},
                {'text': 'Priben carane mindahaken sisa ayam ning perkedel?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop teknik marinasi dan penggorengan',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana SOP penepungan dan penggorengan ayam crispy?', 'source': 'manual'},
                {'text': 'Berapa suhu minyak dan durasi waktu menggoreng ayam?', 'source': 'manual'},
                {'text': 'sop goreng ayam suhu dan waktu brp', 'source': 'manual'},
                {'text': 'Kumaha aturan suhu sareng waktos ngagoreng hayam?', 'source': 'manual'},
                {'text': 'Priben aturan suhu lan wektune nggoreng ayam?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop pemindahan freezer ke etalase',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana cara mencatat mutasi ayam dari freezer ke etalase?', 'source': 'manual'},
                {'text': 'Apa prosedur pemindahan ayam goreng ke etalase display?', 'source': 'manual'},
                {'text': 'sop mutasi goreng freezer ke etalase gmn', 'source': 'manual'},
                {'text': 'Kumaha nyatet mutasi goreng ti freezer ka etalase?', 'source': 'manual'},
                {'text': 'Priben carane nyatet ayam pindah freezer ning etalase?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop produksi perkedel pagi dan malam',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana tata cara produksi perkedel di pagi hari?', 'source': 'manual'},
                {'text': 'Apa langkah membuat perkedel dari alokasi daging potongan kecil?', 'source': 'manual'},
                {'text': 'sop buat perkedel pagi gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara ngadamel perkedel dina enjing?', 'source': 'manual'},
                {'text': 'Priben carane nggawe perkedel esuk-esuk?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop pemanasan minyak fryer',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana cara pemanasan minyak di deep fryer sebelum goreng ayam?', 'source': 'llm'},
                {'text': 'Berapa menit waktu preheating minyak fryer sebelum kloter pertama?', 'source': 'llm'},
                {'text': 'sop panasin minyak fryer gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan manaskeun minyak dina deep fryer?', 'source': 'llm'},
                {'text': 'Priben carane manasaken lenga ning fryer?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop penyaringan minyak jelantah',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur penyaringan remah tepung dari minyak goreng?', 'source': 'llm'},
                {'text': 'Kapan minyak goreng harus disaring dari endapan kotoran?', 'source': 'llm'},
                {'text': 'sop saring minyak goreng gmn', 'source': 'llm'},
                {'text': 'Kumaha carana nyaring kokotor dina minyak goreng?', 'source': 'llm'},
                {'text': 'Priben carane nyaring rontokan tepung sing lenga?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop penirisan ayam crispy',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana cara meniriskan ayam goreng crispy agar tidak berminyak?', 'source': 'llm'},
                {'text': 'Berapa menit ayam harus ditiriskan di rak sebelum masuk etalase?', 'source': 'llm'},
                {'text': 'sop tiriskan ayam goreng gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan nantiskeun hayam saatos digoreng?', 'source': 'llm'},
                {'text': 'Priben carane nuntasaken ayam sing lenga?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop adonan tepung crispy',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana takaran adonan tepung basah dan tepung kering?', 'source': 'llm'},
                {'text': 'Apa teknik mengaduk ayam dalam tepung agar keriting sempurna?', 'source': 'llm'},
                {'text': 'sop tepung crispy keriting gmn', 'source': 'llm'},
                {'text': 'Kumaha carana ngadamel tipung hayam supados kriting?', 'source': 'llm'},
                {'text': 'Priben carane ngudak glepung ayam supados kriting?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 4: TRANSAKSI & PELAYANAN KASIR ---
        {
            'cat': 'kasir_transaksi',
            'topic': 'skenario uji PRD prosedur pencatatan transaksi',
            'split': 'test',  # Wajib masuk test
            'items': [
                {'text': 'Bagaimana prosedur mencatat transaksi penjualan di toko?', 'source': 'manual'},
                {'text': 'bagaimana prosedur mencatat transaksi penjualan di toko', 'source': 'manual'},
                {'text': 'gimana prosedur mencatat transaksi penjualan di toko', 'source': 'manual'},
                {'text': 'kumaha prosedur nyatet transaksi penjualan di toko', 'source': 'manual'},
                {'text': 'Priben carane nyatet transaksi penjualan ning toko?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop transaksi qris',
            'split': 'val',
            'items': [
                {'text': 'Bagaimana tata cara memproses pembayaran lewat QRIS?', 'source': 'manual'},
                {'text': 'Apa prosedur verifikasi pembayaran QRIS berhasil di kasir?', 'source': 'manual'},
                {'text': 'sop bayar qris di kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha carana mastikeun pembayaran QR parantos lebet?', 'source': 'manual'},
                {'text': 'Priben carane mariksa pembayaran QRIS wis mlebu?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop pembatalan transaksi void',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur pembatalan atau void transaksi di sistem?', 'source': 'manual'},
                {'text': 'Apa langkah melakukan void nota penjualan yang salah ketik?', 'source': 'manual'},
                {'text': 'sop void nota kasir gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur ngabatalkeun transaksi di kasir?', 'source': 'manual'},
                {'text': 'Priben carane mbatalaken nota kasir sing salah?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop melayani pesanan pelanggan',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana standar pelayanan kasir kepada pembeli?', 'source': 'manual'},
                {'text': 'Apa prosedur greeting dan penyajian pesanan pelanggan?', 'source': 'manual'},
                {'text': 'sop layani pelanggan kasir', 'source': 'manual'},
                {'text': 'Kumaha SOP ngalayanan palanggan di kasir?', 'source': 'manual'},
                {'text': 'Priben carane nglayani pelanggan ning kasir?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop pesanan ojek online',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur penerimaan dan pemrosesan pesanan ojol?', 'source': 'manual'},
                {'text': 'Apa langkah kasir saat driver ojek online datang mengambil pesanan?', 'source': 'manual'},
                {'text': 'sop handle order ojol gmn', 'source': 'manual'},
                {'text': 'Kumaha prosedur nampi pesenan ti ojek online?', 'source': 'manual'},
                {'text': 'Priben carane nampa pesenan sing ojek online?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop pengecekan uang palsu kasir',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana cara kasir memeriksa keaslian uang kertas tunai?', 'source': 'llm'},
                {'text': 'Apa SOP penanganan saat pembeli memberikan uang palsu di kasir?', 'source': 'llm'},
                {'text': 'sop cek uang palsu kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha carana mariksa artos palsu di kasir?', 'source': 'llm'},
                {'text': 'Priben carane mariksa duit palsu ning kasir?', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 5: SANITASI & OPERASIONAL LAINNYA ---
        {
            'cat': 'sanitasi_op',
            'topic': 'sop membersihkan etalase',
            'split': 'test',
            'items': [
                {'text': 'Bagaimana prosedur membersihkan etalase?', 'source': 'manual'},
                {'text': 'Apa langkah sanitasi dan pembersihan etalase kaca display?', 'source': 'manual'},
                {'text': 'cara bersihin etalase display gmn', 'source': 'manual'},
                {'text': 'Kumaha carana meresihan etalase display?', 'source': 'manual'},
                {'text': 'Priben carane ngresiki etalase ayam?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop pelaksanaan stock opname',
            'split': 'val',
            'items': [
                {'text': 'Tolong jelaskan tata cara pengecekan stok atau stock opname.', 'source': 'manual'},
                {'text': 'Bagaimana prosedur stock opname fisik di akhir shift?', 'source': 'manual'},
                {'text': 'sop stock opname fisik gmn', 'source': 'manual'},
                {'text': 'Kumaha tata cara mariksa stok fisik opname?', 'source': 'manual'},
                {'text': 'Priben carane nindakaken stock opname?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop tata letak ayam di etalase',
            'split': 'val',
            'items': [
                {'text': 'Bagaimana aturan penataan potongan ayam di rak etalase?', 'source': 'manual'},
                {'text': 'Apa SOP penyusunan ayam matang agar rapi di etalase?', 'source': 'manual'},
                {'text': 'sop susun ayam di etalase display', 'source': 'manual'},
                {'text': 'Kumaha aturan nyusun hayam dina rak etalase?', 'source': 'manual'},
                {'text': 'Priben carane nata ayam mateng ning etalase?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop penanganan selisih opname',
            'split': 'test',
            'items': [
                {'text': 'Bagaimana prosedur mencatat selisih fisik saat opname?', 'source': 'manual'},
                {'text': 'Apa langkah yang harus diambil jika ada perbedaan stok fisik?', 'source': 'manual'},
                {'text': 'sop selisih opname gmn', 'source': 'manual'},
                {'text': 'Kumaha upami aya selisih stok waktos opname?', 'source': 'manual'},
                {'text': 'Priben lamun ana selisih stok pas opname?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop cuci tangan higienitas',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana standar sanitasi dan cuci tangan sebelum mengolah makanan?', 'source': 'llm'},
                {'text': 'Apa prosedur kebersihan tangan untuk staf dapur dan kasir?', 'source': 'llm'},
                {'text': 'sop cuci tangan dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha aturan ngumbah panangan sateuacan masak?', 'source': 'llm'},
                {'text': 'Priben carane wisuh tangan sing bener sedurunge masak?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop memasak nasi pulen',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana takaran air dan beras untuk memasak nasi pulen di rice cooker?', 'source': 'llm'},
                {'text': 'Apa SOP memasak nasi putih toko agar tahan dan tidak cepat basi?', 'source': 'llm'},
                {'text': 'sop masak nasi toko takaran air gmn', 'source': 'llm'},
                {'text': 'Kumaha takaran cai kanggo ngaliwet sangu dina magic com?', 'source': 'llm'},
                {'text': 'Priben takaran banyu kanggo ngliwet sega ning rice cooker?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop sanitasi lantai dan meja dapur',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur mengepel lantai dapur dengan disinfektan?', 'source': 'llm'},
                {'text': 'Apa aturan pembersihan meja stainless setelah shift dapur selesai?', 'source': 'llm'},
                {'text': 'sop pel lantai dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha carana ngepel ubin dapur supados henteu leueur?', 'source': 'llm'},
                {'text': 'Priben carane ngepel jubin dapur supaya ora lunyu?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'sanitasi_op',
            'topic': 'sop pergantian shift kerja staf',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur serah terima tugas saat pergantian shift kasir?', 'source': 'llm'},
                {'text': 'Apa saja checklist serah terima operasional antar shift?', 'source': 'llm'},
                {'text': 'sop serah terima shift kasir gmn', 'source': 'llm'},
                {'text': 'Kumaha prosedur gantos shift karyawan di toko?', 'source': 'llm'},
                {'text': 'Priben carane ganti shift kasir ning warung?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop marinasi ayam bumbu basah',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana langkah-langkah marinasi ayam potong dengan bumbu basah?', 'source': 'llm'},
                {'text': 'Berapa lama ayam harus didiamkan saat proses marinasi?', 'source': 'llm'},
                {'text': 'sop marinasi ayam bumbu basah gmn', 'source': 'llm'},
                {'text': 'Kumaha tata cara ngabumbuan hayam supados nyerep?', 'source': 'llm'},
                {'text': 'Priben carane ngemarinasi ayam bumbu teles?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_transaksi',
            'topic': 'sop penanganan komplain pembeli langsung',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur kasir menanggapi komplain pembeli secara langsung?', 'source': 'llm'},
                {'text': 'Apa langkah SOP penggantian makanan jika pembeli mengeluhkan ayam dingin?', 'source': 'llm'},
                {'text': 'sop respon komplain pembeli di toko gmn', 'source': 'llm'},
                {'text': 'Kumaha tata cara mayunan keluhan palanggan di kasir?', 'source': 'llm'},
                {'text': 'Priben carane ngadepi pelanggan sing komplain langsung?', 'source': 'manual'},
            ]
        },
        {
            'cat': 'goreng_perkedel',
            'topic': 'sop penyaringan remah minyak jelantah',
            'split': 'train',
            'items': [
                {'text': 'Bagaimana prosedur penyaringan remah tepung dari minyak goreng?', 'source': 'llm'},
                {'text': 'Kapan minyak goreng harus disaring dari endapan kotoran?', 'source': 'llm'},
                {'text': 'sop saring minyak jelantah dapur gmn', 'source': 'llm'},
                {'text': 'Kumaha carana nyaring kokotor dina minyak goreng?', 'source': 'llm'},
                {'text': 'Priben carane nyaring kotoran lenga goreng?', 'source': 'manual'},
            ]
        },
    ],

    'keluhan': [
        # --- KATEGORI 1: KELUHAN STOK AYAM & ETALASE ---
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan stok ayam etalase beda catatan',
            'split': 'test',
            'items': [
                {'text': 'Stok ayam di etalase tidak sesuai dengan catatan.', 'source': 'manual'},
                {'text': 'Stok etalase beda sama catatan di aplikasi.', 'source': 'manual'},
                {'text': 'stok ayam etalase ga cocok sama sistem', 'source': 'manual'},
                {'text': 'Stok hayam dina etalase henteu sami sareng catetan sistem.', 'source': 'manual'},
                {'text': 'Stok ayam ning etalase ora pas karo catetan.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan paha atas habis terus tidak ada restock',
            'split': 'test',
            'items': [
                {'text': 'Stok paha atas habis, tetapi belum ada restock.', 'source': 'manual'},
                {'text': 'Paha atas habis terus, nggak ada restock sama sekali.', 'source': 'manual'},
                {'text': 'paha atas hbs trs ga d restok sm dapur', 'source': 'manual'},
                {'text': 'Paha atas seep wae, henteu aya restock ti dapur.', 'source': 'manual'},
                {'text': 'Paha atas entok bae, ora ana restock babar blas.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan selisih stok fisik dan sistem',
            'split': 'val',
            'items': [
                {'text': 'Ada selisih antara jumlah stok fisik dan sistem.', 'source': 'manual'},
                {'text': 'Stok fisik ayam jauh lebih sedikit dari yang tercatat di sistem.', 'source': 'manual'},
                {'text': 'ada selisih banyak stok fisik sm sistem', 'source': 'manual'},
                {'text': 'Aya selisih seueur antawis stok fisik sareng sistem.', 'source': 'manual'},
                {'text': 'Ana selisih akeh stok fisik karo ning sistem kien.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan sayap gosong atau kurang matang',
            'split': 'train',
            'items': [
                {'text': 'Sayap ayam di etalase banyak yang gosong dan tidak layak jual.', 'source': 'manual'},
                {'text': 'ayam gorengnya gosong bnyk yg komplen', 'source': 'manual'},
                {'text': 'Hayam goreng dina etalase seueur anu tutung teuing.', 'source': 'manual'},
                {'text': 'Ayam goreng ning etalase akeh sing gosong ora payu.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan potongan ayam paha bawah kecil',
            'split': 'train',
            'items': [
                {'text': 'Potongan paha bawah dari supplier hari ini sangat kecil tidak layak.', 'source': 'llm'},
                {'text': 'Ayam paha bawah ukurannya kecil sekali pembeli merasa rugi.', 'source': 'llm'},
                {'text': 'paha bawah kecil bgt kayak ayam kampung', 'source': 'llm'},
                {'text': 'Potongan hayam paha handap alit pisan teu pantes didol.', 'source': 'llm'},
                {'text': 'Potongan ayam paha ngisor cilik nemen ora pantes didol.', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 2: KELUHAN FREEZER & PERALATAN ---
        {
            'cat': 'freezer_peralatan',
            'topic': 'keluhan freezer tidak berfungsi baik',
            'split': 'test',
            'items': [
                {'text': 'Freezer tidak berfungsi dengan baik sehingga penyimpanan ayam terganggu.', 'source': 'manual'},
                {'text': 'Freezer utama suhunya naik, ayam mentah mulai mencair.', 'source': 'manual'},
                {'text': 'frezer rusak ga dingin ayam bs busuk', 'source': 'manual'},
                {'text': 'Freezer ruksak henteu tiris, hayam tiasa buruk.', 'source': 'manual'},
                {'text': 'Freezere rusak banyu netes bae ora adem.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'freezer_peralatan',
            'topic': 'keluhan kompor penggorengan mati kendala teknis',
            'split': 'val',
            'items': [
                {'text': 'Kompor penggorengan mati mendadak, minyak tidak panas.', 'source': 'manual'},
                {'text': 'Deep fryer dapur mengalami kebocoran gas berbahaya.', 'source': 'manual'},
                {'text': 'kompor dapur rusak ga bs goreng ayam', 'source': 'manual'},
                {'text': 'Kompor ngagoreng pareum ujug-ujug teu tiasa masak.', 'source': 'manual'},
                {'text': 'Kompor gas dapur mati ora kena dienggo nggoreng.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'freezer_peralatan',
            'topic': 'keluhan lampu display warmer etalase mati',
            'split': 'train',
            'items': [
                {'text': 'Lampu pemanas warmer di etalase mati ayam goreng jadi cepat dingin.', 'source': 'llm'},
                {'text': 'Etalase ayam gelap lampu putus pelanggan tidak bisa lihat ayam.', 'source': 'llm'},
                {'text': 'lampu warmer etalase mati ayam jd dingin', 'source': 'llm'},
                {'text': 'Lampu penghangat dina etalase pareum hayam janten tiis.', 'source': 'llm'},
                {'text': 'Lampu warmer ning etalase mati ayame dadi adem.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'freezer_peralatan',
            'topic': 'keluhan stop kontak kasir berasap',
            'split': 'train',
            'items': [
                {'text': 'Stop kontak colokan dekat meja kasir berasap bau kabel gosong.', 'source': 'llm'},
                {'text': 'Kabel charger tablet kasir mengeluarkan percikan api berbahaya.', 'source': 'llm'},
                {'text': 'colokan kasir kebakar asep bau sangit', 'source': 'llm'},
                {'text': 'Colokan listrik kasir aya haseup bau kabel kabeuleum.', 'source': 'llm'},
                {'text': 'Colokan listrik kasir metu beluk mambu kabel gosong.', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 3: KELUHAN KASIR, OMZET & SISTEM ---
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan omzet turun dugaan salah input',
            'split': 'test',
            'items': [
                {'text': 'Omzet turun terus, kayaknya ada yang salah input.', 'source': 'manual'},
                {'text': 'Penjualan hari ini sepertinya salah tercatat di kasir.', 'source': 'manual'},
                {'text': 'omset anjlok bgt kyknya kasir salah input nota', 'source': 'manual'},
                {'text': 'Omzet ngirangan teras, sigana aya lepat lebetkeun data.', 'source': 'manual'},
                {'text': 'Omzete mudun terus, kayane kasire salah nglebokaken nota.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan tutup kasir sering selisih',
            'split': 'val',
            'items': [
                {'text': 'Proses tutup kasir sering mengalami selisih.', 'source': 'manual'},
                {'text': 'Prosedur tutup kasir ribet, sering selisih uang fisik dan sistem.', 'source': 'manual'},
                {'text': 'tutup kasir selisih mulu duit fisik kurang', 'source': 'manual'},
                {'text': 'Tutup kasir sering aya selisih artos fisik sareng laporan.', 'source': 'manual'},
                {'text': 'Nutup kasir sering tekor duit fisik karo laporane.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan kendala pencatatan transaksi kasir',
            'split': 'train',
            'items': [
                {'text': 'Ada kendala saat melakukan pencatatan transaksi.', 'source': 'manual'},
                {'text': 'Aplikasi POS sering lag dan transaksi tidak tersimpan.', 'source': 'manual'},
                {'text': 'aplikasi kasir error gabisa catat transaksi', 'source': 'manual'},
                {'text': 'Aplikasi kasir error teu tiasa nyimpen transaksi dinten ieu.', 'source': 'manual'},
                {'text': 'Aplikasi kasir macet ora kena nyatet transaksi pelanggan.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan qris pending atau uang tidak masuk',
            'split': 'train',
            'items': [
                {'text': 'Pembayaran QRIS pelanggan sukses tapi tidak masuk ke mutasi kasir.', 'source': 'manual'},
                {'text': 'Banyak pelanggan komplain saldo QRIS terpotong tapi nota gagal.', 'source': 'manual'},
                {'text': 'qris bermasalah mulu duitnya ga masuk', 'source': 'manual'},
                {'text': 'Pembayaran QR aya masalah artos henteu lebet kana rekening.', 'source': 'manual'},
                {'text': 'QRIS error saldo pembeli wis kepotong tapi nota ora metu.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan koneksi printer struk kasir putus',
            'split': 'train',
            'items': [
                {'text': 'Printer struk kasir mati total tidak bisa cetak nota.', 'source': 'llm'},
                {'text': 'Kertas printer kasir macet terus menghambat antrean.', 'source': 'llm'},
                {'text': 'printer struk kasir rusak gabisa ngeprint nota', 'source': 'llm'},
                {'text': 'Printer nota kasir pareum teu tiasa nyitak struk.', 'source': 'llm'},
                {'text': 'Printer kasir macet ora kena nyetak nota struk.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan wifi toko putus pos offline',
            'split': 'train',
            'items': [
                {'text': 'Koneksi internet wifi toko terputus aplikasi POS tidak bisa sinkron.', 'source': 'llm'},
                {'text': 'Wifi mati total transaksi kasir harus dicatat manual di kertas.', 'source': 'llm'},
                {'text': 'wifi toko mati kasir offline gabisa qris', 'source': 'llm'},
                {'text': 'Jaringan internet pareum aplikasi kasir henteu jalan.', 'source': 'llm'},
                {'text': 'Wifi warung mati aplikasi kasir ora kena sinkron.', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 4: KELUHAN BARANG & GUDANG ---
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan stok minuman gudang beda data',
            'split': 'test',
            'items': [
                {'text': 'Stok minuman di gudang berbeda dengan data sistem.', 'source': 'manual'},
                {'text': 'Stok minuman di gudang beda sama data sistem.', 'source': 'manual'},
                {'text': 'minuman d gudang ilang bbrp botol ga sesuai', 'source': 'manual'},
                {'text': 'Stok inuman di gudang benten pisan sareng data sistem.', 'source': 'manual'},
                {'text': 'Stok wedang ning gudang beda karo catetan sistem.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan stok masuk tidak sesuai kiriman',
            'split': 'val',
            'items': [
                {'text': 'Stok masuk sudah dicatat, tetapi jumlahnya tidak sesuai.', 'source': 'manual'},
                {'text': 'Ada produk yang belum tercatat setelah penerimaan barang supplier.', 'source': 'manual'},
                {'text': 'kiriman supplier kurang 20 potong ayam dari faktur', 'source': 'manual'},
                {'text': 'Kiriman ti supplier kirang seueur teu cocog sareng surat jalan.', 'source': 'manual'},
                {'text': 'Barang sing supplier kurang akeh ora pas karo notane.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan nugget tidak sesuai data',
            'split': 'train',
            'items': [
                {'text': 'Stok nugget tidak sesuai dengan data sistem.', 'source': 'manual'},
                {'text': 'Nugget di gudang kurang banyak dari yang ada di catatan.', 'source': 'manual'},
                {'text': 'nugget gdg minus bnyk ga cocok', 'source': 'manual'},
                {'text': 'Nugget di gudang kirang seueur teu cocog sareng data.', 'source': 'manual'},
                {'text': 'Nugget ning gudang kurang akeh ora cocok karo data.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan sosis rusak atau berjamur',
            'split': 'val',
            'items': [
                {'text': 'Sosis di gudang ada yang rusak dan kemasannya bocor.', 'source': 'manual'},
                {'text': 'Kemasan french fries di gudang sobek semua kotor.', 'source': 'manual'},
                {'text': 'sosis rusak d gudang bau ga layak', 'source': 'manual'},
                {'text': 'Sosis di gudang ruksak bungkusna bocor.', 'source': 'manual'},
                {'text': 'Sosis ning gudang mambune ora enak kemasan bedah.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan ayam supplier bau dan tidak segar',
            'split': 'train',
            'items': [
                {'text': 'Ayam mentah dari supplier hari ini bau dan kualitasnya buruk.', 'source': 'manual'},
                {'text': 'Daging ayam yang dikirim supplier warnanya membiru tidak segar.', 'source': 'manual'},
                {'text': 'ayam supplier bau amis bgt jelek kualitasnya', 'source': 'manual'},
                {'text': 'Hayam ti supplier bauna hanyir teu seger pisan.', 'source': 'manual'},
                {'text': 'Ayam sing supplier mambune bacin ora seger babar blas.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan kardus kemasan takeaway habis',
            'split': 'train',
            'items': [
                {'text': 'Kardus boks ayam untuk take away habis total tidak bisa bungkus.', 'source': 'llm'},
                {'text': 'Kantong plastik kresek habis kasir kebingungan melayani pembeli.', 'source': 'llm'},
                {'text': 'dus boks take away abis total gawat', 'source': 'llm'},
                {'text': 'Kardus bungkusan seep teu tiasa ngalayanan take away.', 'source': 'llm'},
                {'text': 'Dus kardus take away entok kabeh ora kena mbungkus.', 'source': 'manual'},
            ]
        },

        # --- KATEGORI 5: KELUHAN KUALITAS MAKANAN & PELAYANAN ---
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan antrean kasir terlalu panjang komplain pelanggan',
            'split': 'test',
            'items': [
                {'text': 'Pelanggan banyak yang komplain karena antrean kasir terlalu lama.', 'source': 'manual'},
                {'text': 'Pelayanan kasir sangat lambat hingga pembeli batal beli.', 'source': 'manual'},
                {'text': 'antrean kasir panjang bgt pelanggan pd ngedumel', 'source': 'manual'},
                {'text': 'Palanggan protés kumargi ngantri kasir lami pisan.', 'source': 'manual'},
                {'text': 'Pelanggan padha nesu antriane kasir suwe nemen.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan proses operasional terganggu',
            'split': 'val',
            'items': [
                {'text': 'Proses operasional hari ini mengalami kendala.', 'source': 'manual'},
                {'text': 'Operasional toko sangat kacau hari ini karena mati lampu.', 'source': 'manual'},
                {'text': 'toko kacau bgt hari ini kendala bertubi2', 'source': 'manual'},
                {'text': 'Operasional toko dinten ieu seueur pisan kendalana.', 'source': 'manual'},
                {'text': 'Operasional dina kien ribet nemen akeh masalahe.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan nasi lembek atau basi',
            'split': 'train',
            'items': [
                {'text': 'Nasi di rice cooker terlalu lembek dan cepat bau basi.', 'source': 'llm'},
                {'text': 'Pelanggan komplain nasi putihnya berbau apek.', 'source': 'llm'},
                {'text': 'nasi basi lembek ga bs dijual', 'source': 'llm'},
                {'text': 'Sangu dina magic com kirang sae bau haseum.', 'source': 'llm'},
                {'text': 'Sega ning rice cooker mambune mambu ora kena didol.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan es teh tawar kurang manis',
            'split': 'train',
            'items': [
                {'text': 'Es teh yang disajikan rasanya tawar banyak pembeli protes.', 'source': 'llm'},
                {'text': 'Racikan es teh manis hari ini kemanisan dan pekat sekali.', 'source': 'llm'},
                {'text': 'es teh tawar bgt pembeli pd komplen', 'source': 'llm'},
                {'text': 'Es teh dinten ieu anta pisan palanggan protes.', 'source': 'llm'},
                {'text': 'Es teh dina kien tawa nemen pelanggane komplain.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan perkedel hancur saat digoreng',
            'split': 'train',
            'items': [
                {'text': 'Perkedel buatan staf dapur hancur semua saat digoreng.', 'source': 'llm'},
                {'text': 'Adonan perkedel terlalu lembek tidak bisa dibentuk hancur.', 'source': 'llm'},
                {'text': 'perkedel ancur pas digoreng buang2 minyak', 'source': 'llm'},
                {'text': 'Perkedel ancur sadayana waktos digoreng dina wajan.', 'source': 'llm'},
                {'text': 'Perkedele ajur kabeh pas digoreng ning wajan.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan ayam terlalu asin',
            'split': 'train',
            'items': [
                {'text': 'Ayam goreng kloter pagi terlalu asin banyak pembeli yang komplain.', 'source': 'llm'},
                {'text': 'Bumbu marinasi ayam asin sekali sampai pelanggan protes.', 'source': 'llm'},
                {'text': 'ayam asin bgt pembeli pd komplen', 'source': 'llm'},
                {'text': 'Hayam goreng dinten ieu asin teuing seueur palanggan protés.', 'source': 'llm'},
                {'text': 'Ayam goreng kloter esuk asin nemen pembeline padha protes.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan bumbu marinasi tidak meresap',
            'split': 'train',
            'items': [
                {'text': 'Daging ayam bagian dalamnya hambar bumbu marinasi tidak meresap.', 'source': 'llm'},
                {'text': 'Bumbu marinasi cuma terasa di kulit, daging ayamnya tawar.', 'source': 'llm'},
                {'text': 'bumbu ayam ga meresap hambar bgt', 'source': 'llm'},
                {'text': 'Bumbu henteu nyerep kana daging hayamna tawar.', 'source': 'llm'},
                {'text': 'Bumbu ora nyerep ning jero daginge tawa.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan kulit ayam tidak renyah lembek',
            'split': 'train',
            'items': [
                {'text': 'Kulit ayam goreng tidak renyah dan cepat sekali lembek di etalase.', 'source': 'llm'},
                {'text': 'Ayam crispy baru digoreng setengah jam sudah alot tidak garing.', 'source': 'llm'},
                {'text': 'kulit ayam alot ga crispy pembeli kecewa', 'source': 'llm'},
                {'text': 'Kulit hayam henteu garing cepet leuleus dina etalase.', 'source': 'llm'},
                {'text': 'Kulit ayam ora renyah gampang lemes ning etalase.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan minyak goreng berbusa asap hitam',
            'split': 'train',
            'items': [
                {'text': 'Minyak di deep fryer cepat berbusa dan mengeluarkan asap hitam pekat.', 'source': 'llm'},
                {'text': 'Minyak goreng gosong dan berbau tengik merusak rasa ayam.', 'source': 'llm'},
                {'text': 'minyak fryer bau gosong asep ngebul bgt', 'source': 'llm'},
                {'text': 'Minyak ngagoreng bau hangit kedah digentos geura.', 'source': 'llm'},
                {'text': 'Lenga ning fryer cepet umbruk metukake beluk ireng.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan salah beri potongan dada paha',
            'split': 'train',
            'items': [
                {'text': 'Kasir salah memberikan potongan ayam, minta dada dikasih paha.', 'source': 'llm'},
                {'text': 'Pembeli marah-marah karena pesanannya tertukar dengan orang lain.', 'source': 'llm'},
                {'text': 'kasir salah kasih potongan ayam pembeli ngamuk', 'source': 'llm'},
                {'text': 'Kasir lepat masihkeun potongan hayam palanggan bendu.', 'source': 'llm'},
                {'text': 'Kasir salah ngewani potongan ayam pembeline nesu.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan ayam goreng bagian dalam masih mentah',
            'split': 'test',
            'items': [
                {'text': 'Pembeli komplain ayam goreng bagian dalamnya masih mentah.', 'source': 'manual'},
                {'text': 'Ayam yang sudah matang di etalase ternyata tulangnya masih berdarah.', 'source': 'manual'},
                {'text': 'ayam goreng blm mateng dalemnya msh merah', 'source': 'manual'},
                {'text': 'Hayam goreng bagian jerona masih atah acan asak.', 'source': 'manual'},
                {'text': 'Ayam goreng jerone esih mentah durung mateng.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan takeaway kurang nasi pembeli komplain balik',
            'split': 'train',
            'items': [
                {'text': 'Pembeli kembali ke toko komplain pesanan takeaway nasi tidak ada.', 'source': 'llm'},
                {'text': 'Paket takeaway kurang satu cup minuman pembeli telepon minta ganti.', 'source': 'llm'},
                {'text': 'pesanan dibungkus kurang nasi pelanggan balik komplen', 'source': 'llm'},
                {'text': 'Pesenan bungkus kirang sangu palanggan dongkap deui protés.', 'source': 'llm'},
                {'text': 'Pesanan bungkus segane ora ana pelanggane teka maning protes.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan saus cheese menggumpal kental',
            'split': 'val',
            'items': [
                {'text': 'Saus cheese keju menggumpal dan mengental tidak bisa dituang.', 'source': 'llm'},
                {'text': 'Tekstur saus keju hari ini aneh menggumpal seperti basi.', 'source': 'llm'},
                {'text': 'saus cheese beku ngegumpal aneh', 'source': 'llm'},
                {'text': 'Saus keju ngabagel teuas henteu tiasa dicicikeun.', 'source': 'llm'},
                {'text': 'Saus keju ning etalase ngendal kental ora kena diwutahaken.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan lantai dapur licin tumpahan minyak',
            'split': 'train',
            'items': [
                {'text': 'Lantai dapur sangat licin staf hampir terpeleset bawa ayam goreng.', 'source': 'llm'},
                {'text': 'Tumpahan minyak di lantai dapur belum dipel berbahaya sekali.', 'source': 'llm'},
                {'text': 'lantai dapur licin bgt bahaya bwt staf', 'source': 'llm'},
                {'text': 'Ubin dapur leueur pisan aya tumpahan minyak bahaya.', 'source': 'llm'},
                {'text': 'Jubin dapur lunyu nemen kena tumpahan lenga bahaya.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan wastafel mampet air meluap',
            'split': 'train',
            'items': [
                {'text': 'Wastafel cuci tangan mampet air kotor meluap ke lantai toko.', 'source': 'llm'},
                {'text': 'Saluran pembuangan tempat cuci piring tersumbat lemak membeku.', 'source': 'llm'},
                {'text': 'wastafel mampet air banjir kemana2', 'source': 'llm'},
                {'text': 'Tempat ngumbah panangan mampet caina mudal ka ubin.', 'source': 'llm'},
                {'text': 'Wastafel buntu banyune bludak ning jubin toko.', 'source': 'manual'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan toilet toko kotor air mati',
            'split': 'train',
            'items': [
                {'text': 'Kran air di toilet mati pelanggan tidak bisa membersihkan tangan.', 'source': 'llm'},
                {'text': 'Toilet toko berbau pesing dan tidak ada air mengalir.', 'source': 'llm'},
                {'text': 'toilet kotor air mati pembeli komplain', 'source': 'llm'},
                {'text': 'Cai di jamban pareum teu ngocor pisan bau.', 'source': 'llm'},
                {'text': 'Banyu ning jeding mati ora ngocor mambu pesing.', 'source': 'manual'},
            ]
        },
        # ------------------------------------------------------------------
        # TAMBAHAN DS-05 r2 (8 Des 2026): keluhan selisih stok, opname,
        # kemasan rusak, tutup kasir, dan void (intent-definition v1.2 §2.4).
        # Hanya masuk TRAIN; val/test tidak berubah. Source 'llm' (ditulis
        # dengan bantuan LLM lalu diperiksa ketua DS).
        # ------------------------------------------------------------------
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan hitungan fisik gudang tidak cocok dengan saldo aplikasi',
            'split': 'train',
            'items': [
                {'text': 'Jumlah cup minuman di gudang beda dengan angka di aplikasi.', 'source': 'llm'},
                {'text': 'Hitungan fisik sosis di gudang tidak cocok dengan saldo sistem.', 'source': 'llm'},
                {'text': 'stok fisik sm sistem ga sinkron lg nih d gudang', 'source': 'llm'},
                {'text': 'Itungan fisik di gudang teu sarua jeung data dina aplikasi.', 'source': 'llm'},
                {'text': 'Itungan barang ning gudang beda karo data aplikasi maning.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'stok_ayam_etalase',
            'topic': 'keluhan selalu ada selisih saat opname',
            'split': 'train',
            'items': [
                {'text': 'Saat opname tadi malam dada atas di etalase kurang dua potong dari catatan.', 'source': 'llm'},
                {'text': 'Setiap kali opname selalu ketemu selisih di freezer dan belum jelas penyebabnya.', 'source': 'llm'},
                {'text': 'opname td selisih lg paha bwh kurang 3', 'source': 'llm'},
                {'text': 'Unggal opname sok aya selisih di freezer, teu kapanggih sababna.', 'source': 'llm'},
                {'text': 'Saben opname mesti ana selisih ning freezer, durung ketemu sebabe.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'barang_gudang',
            'topic': 'keluhan kemasan kiriman supplier rusak',
            'split': 'train',
            'items': [
                {'text': 'Kiriman box kemasan dari supplier banyak yang penyok dan sobek.', 'source': 'llm'},
                {'text': 'Kardus paket nasi yang baru datang basah dan tidak bisa dipakai.', 'source': 'llm'},
                {'text': 'box kemasan dtg rusak smua, penyok2', 'source': 'llm'},
                {'text': 'Dus bungkus ti supplier loba nu ruksak jeung soéh.', 'source': 'llm'},
                {'text': 'Dus bungkus kiriman supplier akeh sing rusak lan sowek.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'makanan_layanan',
            'topic': 'keluhan tutup cup dan plastik bungkus bocor',
            'split': 'train',
            'items': [
                {'text': 'Tutup cup es teh sering lepas sehingga minuman tumpah di kantong pembeli.', 'source': 'llm'},
                {'text': 'Plastik pembungkus ayam mudah robek waktu pesanan ojol diambil.', 'source': 'llm'},
                {'text': 'cup minuman bocor terus, pelanggan ojol komplen', 'source': 'llm'},
                {'text': 'Tutup gelas es téh sok lesot, inumanna bahe kana kantong.', 'source': 'llm'},
                {'text': 'Tutup gelas es teh gampang ucul, ombenane tumpah ning kresek.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan uang laci tidak cocok saat tutup kasir',
            'split': 'train',
            'items': [
                {'text': 'Uang di laci kasir saat tutup toko kurang dua puluh ribu dari laporan.', 'source': 'llm'},
                {'text': 'Setoran tunai kasir semalam tidak sama dengan total transaksi di aplikasi.', 'source': 'llm'},
                {'text': 'pas tutup kasir duit laci kurang, ga cocok sm laporan', 'source': 'llm'},
                {'text': 'Nalika nutup kasir artos dina laci kirang ti laporan.', 'source': 'llm'},
                {'text': 'Pas nutup kasir duwit ning laci kurang, ora cocok karo laporan.', 'source': 'llm'},
            ]
        },
        {
            'cat': 'kasir_sistem',
            'topic': 'keluhan proses void nota sering gagal',
            'split': 'train',
            'items': [
                {'text': 'Proses void nota di aplikasi kasir sering gagal dan harus diulang.', 'source': 'llm'},
                {'text': 'Kasir mengeluh tombol pembatalan transaksi tidak merespons saat antrean panjang.', 'source': 'llm'},
                {'text': 'void nota error mulu, kasir jd lama', 'source': 'llm'},
                {'text': 'Ngabatalkeun nota dina aplikasi kasir sok gagal kudu diulang.', 'source': 'llm'},
                {'text': 'Mbatalaken nota ning aplikasi kasir sering gagal kudu diulang.', 'source': 'llm'},
            ]
        },
    ]
}

# ==============================================================================
# DATA BANK OUT-OF-SCOPE (OOS)
# ==============================================================================

RAW_OOS = {
    'dev': [
        # oos_dev.csv (intent-definition v1.2 §5.7, §6.2): contoh OOS untuk MENYUSUN
        # aturan pemeriksaan domain. Tidak dipakai sebagai validation/test.
        # Ditulis terpisah dari oos_val/oos_test (dicek otomatis: tanpa duplikat
        # dan tanpa kemiripan tinggi). Source 'llm', diperiksa ketua DS.
        # Data hasil opname (belum didukung chatbot)
        {'text': 'Produk apa yang selisihnya paling besar di opname kemarin?', 'cat': 'belum_didukung_opname'},
        {'text': 'Tampilkan rincian hasil opname gudang minggu lalu.', 'cat': 'belum_didukung_opname'},
        {'text': 'hasil opname freezer td brp item yg selisih', 'cat': 'belum_didukung_opname'},
        {'text': 'Sesi opname terakhir dikunci oleh siapa?', 'cat': 'belum_didukung_opname'},
        {'text': 'Hasil opname kamari kumaha, aya nu kirang teu?', 'cat': 'belum_didukung_opname'},
        {'text': 'Hasil opname wingi pira sing selisih?', 'cat': 'belum_didukung_opname'},
        # Permintaan menjalankan aksi opname/void (chatbot hanya informatif)
        {'text': 'Tolong mulai sesi opname gudang sekarang.', 'cat': 'aksi_opname_void'},
        {'text': 'Kunci saja opname yang tadi sore.', 'cat': 'aksi_opname_void'},
        {'text': 'Tolong batalkan nota terakhir yang barusan masuk.', 'cat': 'aksi_opname_void'},
        {'text': 'void-in transaksi no 15 dong', 'cat': 'aksi_opname_void'},
        {'text': 'Punten batalkeun transaksi nu tadi.', 'cat': 'aksi_opname_void'},
        # Data atau laporan void
        {'text': 'Tampilkan daftar nota yang dibatalkan hari ini.', 'cat': 'belum_didukung_void'},
        {'text': 'Alasan pembatalan transaksi yang paling sering apa?', 'cat': 'belum_didukung_void'},
        {'text': 'brp nota yg di-void kemarin', 'cat': 'belum_didukung_void'},
        {'text': 'Wingi pira nota sing dibatalaken?', 'cat': 'belum_didukung_void'},
        # Laporan kerugian
        {'text': 'Laporan kerugian perkedel basi kemarin isinya apa saja?', 'cat': 'belum_didukung_kerugian'},
        {'text': 'Minuman yang kedaluwarsa bulan lalu nilainya berapa rupiah?', 'cat': 'belum_didukung_kerugian'},
        {'text': 'rugi gara2 minyak tumpah kmrn brp', 'cat': 'belum_didukung_kerugian'},
        {'text': 'Sabaraha rugi toko ti saos nu basi?', 'cat': 'belum_didukung_kerugian'},
        # Kebijakan tanggung jawab atas kerugian
        {'text': 'Kalau ada ayam yang hilang dari etalase, staf mana yang harus mengganti?', 'cat': 'kebijakan_kerugian'},
        {'text': 'Aturan ganti rugi kalau kasir salah kasih kembalian gimana?', 'cat': 'kebijakan_kerugian'},
        {'text': 'Upami aya artos nu leungit, saha nu kedah ngagentosan?', 'cat': 'kebijakan_kerugian'},
        # Sanksi dan penggajian
        {'text': 'Apakah staf dapur kena denda kalau ayam gosong?', 'cat': 'sanksi_penggajian'},
        {'text': 'Bonus kasir bulan ini dipotong berapa?', 'cat': 'sanksi_penggajian'},
        {'text': 'Kasir sing telat setor duwit kena potong gaji pira?', 'cat': 'sanksi_penggajian'},
        {'text': 'Kapan tanggal gajian karyawan bulan ini?', 'cat': 'sanksi_penggajian'},
        # Prediksi stok/penjualan
        {'text': 'Akhir pekan nanti perlu tambah stok perkedel nggak?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Kira-kira es teh laku berapa gelas pas malam tahun baru?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'stok sayap cukup ga buat 3 hari ke depan', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Kinten-kinten minggu payun kedah nyetok paha sabaraha?', 'cat': 'belum_didukung_prediksi'},
        # Jam sibuk dan pola penjualan per jam
        {'text': 'Shift mana yang paling banyak transaksinya?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Tampilkan grafik penjualan per jam hari Sabtu.', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Biasanya ojol paling banyak ambil pesanan jam berapa?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Dina apa sing pembelie paling akeh?', 'cat': 'belum_didukung_jamsibuk'},
        # Informasi pribadi dan finansial keluarga
        {'text': 'Owner punya cicilan bank berapa?', 'cat': 'info_pribadi'},
        {'text': 'Siapa nama lengkap istri owner?', 'cat': 'info_pribadi'},
        {'text': 'Tolong kasih nomor rekening pribadi kasir.', 'cat': 'info_pribadi'},
        # Sapaan dan basa-basi
        {'text': 'Woi bot masih idup ga?', 'cat': 'sapaan'},
        {'text': 'Makasih ya bot, membantu banget.', 'cat': 'sapaan'},
        {'text': 'Punten, aya jalmi di dieu?', 'cat': 'sapaan'},
        {'text': 'Oke siap, sampai jumpa besok.', 'cat': 'sapaan'},
        # Pengetahuan umum
        {'text': 'Berapa harga emas per gram hari ini?', 'cat': 'pengetahuan_umum'},
        {'text': 'Siapa juara Piala Dunia terakhir?', 'cat': 'pengetahuan_umum'},
        {'text': 'Berapa kurs dolar ke rupiah sekarang?', 'cat': 'pengetahuan_umum'},
        # Topik umum, termasuk yang dekat dengan bisnis tetapi bukan fungsi chatbot
        {'text': 'Cara bikin CV yang menarik gimana?', 'cat': 'topik_umum'},
        {'text': 'Rekomendasi film horor yang seru dong.', 'cat': 'topik_umum'},
        {'text': 'Tolong buatkan caption Instagram buat promo ayam.', 'cat': 'topik_umum'},
        {'text': 'Bagaimana cara menghitung HPP ayam goreng?', 'cat': 'topik_umum'},
        {'text': 'Bikinin desain logo baru buat toko dong.', 'cat': 'topik_umum'},
        {'text': 'Gimana cara daftar toko ke GoFood?', 'cat': 'topik_umum'},
        # Tambahan 10 Des 2026 (ditulis manual oleh ketua/DS atas permintaan AI-09 di PR #42):
        # OOS yang mengandung kata negasi/masalah (tidak, nggak, ga, kurang, belum, teu, ora)
        # supaya aturan bukti `keluhan` tidak lolos hanya karena kata "masalah" umum.
        # Ditulis baru, bukan dari probe review #42, dan tanpa melihat oos_val/oos_test.
        {'text': 'Anakku belum mau makan sayur, gimana cara bujuknya?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Motor saya tidak mau nyala kalau pagi, kenapa ya?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'hp saya lemot bgt, aplikasinya ga bisa dibuka', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Nilai rapor adik saya kurang bagus, perlu les apa?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Kok tim bola favoritku nggak pernah menang musim ini?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Kulit wajah saya kering dan nggak sembuh-sembuh, pakai salep apa?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Tabungan saya tidak cukup buat beli rumah, sebaiknya gimana?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Kunaon laptop abdi teu tiasa hurung?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Kucingku ora gelem mangan wis rong dina, kudu piye?', 'cat': 'negasi_topik_umum', 'source': 'manual'},
        {'text': 'Usaha laundry teman saya sepi dan omzetnya nggak naik, saran promosinya apa?', 'cat': 'negasi_bisnis_lain', 'source': 'manual'},
    ],
    'val': [
        # 25 baris untuk oos_val.csv
        {'text': 'Siapa presiden pertama Amerika Serikat?', 'cat': 'pengetahuan_umum'},
        {'text': 'Berapa jarak dari Jakarta ke Surabaya?', 'cat': 'pengetahuan_umum'},
        {'text': 'Apa rumus kimia air?', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana cara membuat website dengan React?', 'cat': 'topik_umum'},
        {'text': 'Tolong buatkan puisi tentang bunga mawar.', 'cat': 'topik_umum'},
        {'text': 'Resep membuat soto ayam lamongan bagaimana?', 'cat': 'topik_umum'},
        {'text': 'Berapa gaji karyawan kasir bulan ini?', 'cat': 'info_pribadi'},
        {'text': 'Berapa penghasilan bersih owner per bulan?', 'cat': 'info_pribadi'},
        {'text': 'Halo, selamat pagi chatbot.', 'cat': 'sapaan'},
        {'text': 'Hai apa kabar?', 'cat': 'sapaan'},
        {'text': 'Test tes 123 apakah bot aktif?', 'cat': 'sapaan'},
        {'text': 'Berapa akurasi hasil stock opname terakhir?', 'cat': 'belum_didukung_opname'},
        {'text': 'Apakah akurasi opname bulan ini mencapai target 98%?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa total kerugian dari transaksi void minggu ini?', 'cat': 'belum_didukung_void'},
        {'text': 'Siapa kasir yang paling banyak melakukan void nota?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa prediksi kebutuhan stok ayam untuk besok?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa ramalan penjualan paha atas minggu depan?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Jam berapa toko paling ramai dikunjungi pelanggan?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Apakah toko sedang ramai saat ini?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Kapan waktu jam sibuk penggorengan ayam?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Ceritakan sejarah berdirinya kerajaan Majapahit.', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana tips cara merawat motor matic?', 'cat': 'topik_umum'},
        {'text': 'Selamat malam bot Madani.', 'cat': 'sapaan'},
        {'text': 'Berapa estimasi stok ayam potong lusa?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa rupiah kerugian barang rusak bulan ini?', 'cat': 'belum_didukung_void'},
    ],
    'test': [
        # 35 baris untuk oos_test.csv (termasuk skenario uji PRD "Siapa presiden Indonesia saat ini?")
        {'text': 'Siapa presiden Indonesia saat ini?', 'cat': 'skenario_uji_prd'},
        {'text': 'Apa ibu kota negara Australia?', 'cat': 'pengetahuan_umum'},
        {'text': 'Siapakah penemu bola lampu listrik?', 'cat': 'pengetahuan_umum'},
        {'text': 'Berapa luas wilayah provinsi Banten?', 'cat': 'pengetahuan_umum'},
        {'text': 'Bagaimana cara memasak rendang daging sapi padang?', 'cat': 'topik_umum'},
        {'text': 'Tolong terjemahkan teks ini ke dalam bahasa Jepang.', 'cat': 'topik_umum'},
        {'text': 'Cara merawat kucing anggora yang benar gimana?', 'cat': 'topik_umum'},
        {'text': 'Bagaimana cara investasi saham untuk pemula?', 'cat': 'topik_umum'},
        {'text': 'Berapa nomor telepon pribadi owner Madani?', 'cat': 'info_pribadi'},
        {'text': 'Di mana alamat rumah tinggal owner?', 'cat': 'info_pribadi'},
        {'text': 'Berapa potongan pajak gaji staf dapur?', 'cat': 'info_pribadi'},
        {'text': 'Halo, assalamualaikum admin.', 'cat': 'sapaan'},
        {'text': 'Selamat siang apa bot sedang online?', 'cat': 'sapaan'},
        {'text': 'Permisi mau tanya kabar hari ini.', 'cat': 'sapaan'},
        {'text': 'Sampurasun kumaha damang bot?', 'cat': 'sapaan'},
        {'text': 'Pripun kabare bot?', 'cat': 'sapaan'},
        {'text': 'Berapa persentase akurasi pencatatan opname fisik toko?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa nilai selisih opname yang sudah disetujui owner?', 'cat': 'belum_didukung_opname'},
        {'text': 'Berapa nilai rupiah kerugian akibat transaksi dibatalkan?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa total kerugian void kasir bulan November?', 'cat': 'belum_didukung_void'},
        {'text': 'Siapa penanggung kerugian atas nota yang dibatalkan?', 'cat': 'belum_didukung_void'},
        {'text': 'Berapa prediksi penjualan ayam goreng untuk hari Sabtu besok?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Berapa potong ayam yang harus saya siapkan untuk hari Senin?', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Tolong ramalkan omzet toko untuk bulan depan.', 'cat': 'belum_didukung_prediksi'},
        {'text': 'Prediksi cuaca besok di sekitar toko bagaimana?', 'cat': 'pengetahuan_umum'},
        {'text': 'Pukul berapa restoran mengalami antrean paling padat?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Kapan peak hour penjualan ayam terbesar hari ini?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Apakah sore ini pembeli sedang sepi?', 'cat': 'belum_didukung_jamsibuk'},
        {'text': 'Bagaimana cara mendaftar akun email baru?', 'cat': 'topik_umum'},
        {'text': 'Film apa yang sedang tayang di bioskop saat ini?', 'cat': 'topik_umum'},
        {'text': 'Berapa umur owner Madani Fried Chicken?', 'cat': 'info_pribadi'},
        {'text': 'Tolong beri tahu ramalan zodiak hari ini.', 'cat': 'topik_umum'},
        {'text': 'Berapa total kerugian sisa ayam terbuang bulan ini?', 'cat': 'belum_didukung_void'},
        {'text': 'Model AI apa yang dipakai untuk chatbot ini?', 'cat': 'topik_umum'},
        {'text': 'Kapan hari libur nasional berikutnya?', 'cat': 'pengetahuan_umum'},
    ]
}

# Batas kemiripan Jaccard trigram karakter oos_dev terhadap split lain
OOS_DEV_MAX_SIMILARITY = 0.5

FORBIDDEN_IN_TRAIN = [
    normalize_text("Paha atas di freezer sisa berapa?"),
    normalize_text("Bagaimana prosedur mencatat transaksi penjualan di toko?"),
    normalize_text("Siapa presiden Indonesia saat ini?")
]

def build_datasets():
    print("=== MEMBANGUN DATASET INTENT & OOS (DS-05) REVISI ===")
    
    seen_texts_global = set()
    train_data = []
    val_data = []
    test_data = []
    
    group_counter = 1
    
    for intent, groups in RAW_GROUPS.items():
        intent_train = []
        intent_val = []
        intent_test = []
        
        for g in groups:
            gid = f"GRP{group_counter:03d}"
            group_counter += 1
            
            clean_items = []
            target_split = g.get('split', 'train')
            
            for item in g['items']:
                norm = normalize_text(item['text'])
                if norm in seen_texts_global:
                    continue
                seen_texts_global.add(norm)
                
                # Ambil source sesuai asal kalimat (validasi memastikan data testing 100% manual)
                src = item.get('source', 'manual')
                
                clean_items.append({
                    'text': item['text'],
                    'intent': intent,
                    'source': src,
                    'group_id': gid,
                    'cat': g['cat']
                })
                
            if not clean_items:
                continue
                
            if target_split == 'test':
                intent_test.extend(clean_items)
            elif target_split == 'val':
                intent_val.extend(clean_items)
            else:
                intent_train.extend(clean_items)
                
        print(f"Intent [{intent:18s}]: Total={len(intent_train)+len(intent_val)+len(intent_test):3d} | Train={len(intent_train):3d} | Val={len(intent_val):2d} | Test={len(intent_test):2d}")
        
        train_data.extend(intent_train)
        val_data.extend(intent_val)
        test_data.extend(intent_test)

    # 3. Proses Dataset OOS
    oos_val_data = []
    oos_gid_val = "GRP_OOS_VAL"
    for it in RAW_OOS['val']:
        oos_val_data.append({
            'group_id': oos_gid_val,
            'text': it['text'],
            'intent': 'out_of_scope',
            'source': 'manual'
        })
        
    oos_test_data = []
    oos_gid_test = "GRP_OOS_TEST"
    for it in RAW_OOS['test']:
        oos_test_data.append({
            'group_id': oos_gid_test,
            'text': it['text'],
            'intent': 'out_of_scope',
            'source': 'manual'
        })

    oos_dev_data = []
    oos_gid_dev = "GRP_OOS_DEV"
    for it in RAW_OOS['dev']:
        oos_dev_data.append({
            'group_id': oos_gid_dev,
            'text': it['text'],
            'intent': 'out_of_scope',
            'source': it.get('source', 'llm')
        })

    # 4. Beri ID Unik
    def assign_ids(items, prefix):
        for idx, it in enumerate(items, 1):
            it['id'] = f"{prefix}{idx:04d}"

    assign_ids(train_data, "TRN")
    assign_ids(val_data, "VAL")
    assign_ids(test_data, "TST")
    assign_ids(oos_val_data, "OOS_V")
    assign_ids(oos_test_data, "OOS_T")
    assign_ids(oos_dev_data, "OOS_D")

    # ==========================================================================
    # VALIDASI KETAT PERSYARATAN
    # ==========================================================================
    print("\n=== MEMVALIDASI INTEGRITAS DATASET ===")
    
    # A. Cek Larangan Skenario Uji PRD di Training
    train_norms = {normalize_text(x['text']) for x in train_data}
    for forb in FORBIDDEN_IN_TRAIN:
        if forb in train_norms:
            raise AssertionError(f"PELANGGARAN: Kalimat skenario PRD ditemukan di data TRAIN: {forb}")
    print("[PASS] Kalimat skenario uji PRD bebas dari data train.")

    # B. Cek Tidak Ada Kebocoran group_id
    train_groups = {x['group_id'] for x in train_data}
    val_groups = {x['group_id'] for x in val_data}
    test_groups = {x['group_id'] for x in test_data}
    
    leak_tv = train_groups.intersection(val_groups)
    leak_tt = train_groups.intersection(test_groups)
    leak_vt = val_groups.intersection(test_groups)
    if leak_tv or leak_tt or leak_vt:
        raise AssertionError(f"PELANGGARAN: group_id bocor lintas set! tv:{leak_tv}, tt:{leak_tt}, vt:{leak_vt}")
    print("[PASS] Tidak ada group_id yang bocor lintas train/val/test (0 leakage).")

    # C. Cek Tidak Ada Teks Duplikat Lintas File
    val_norms = {normalize_text(x['text']) for x in val_data}
    test_norms = {normalize_text(x['text']) for x in test_data}
    
    dup_tv = train_norms.intersection(val_norms)
    dup_tt = train_norms.intersection(test_norms)
    dup_vt = val_norms.intersection(test_norms)
    if dup_tv or dup_tt or dup_vt:
        raise AssertionError(f"PELANGGARAN: Teks duplikat lintas set! tv:{dup_tv}, tt:{dup_tt}, vt:{dup_vt}")
    print("[PASS] Tidak ada teks duplikat lintas train/val/test.")

    # D. Cek Batas Minimum 100/30/30
    train_counts = Counter(x['intent'] for x in train_data)
    val_counts = Counter(x['intent'] for x in val_data)
    test_counts = Counter(x['intent'] for x in test_data)
    
    for it in ['cek_stok_potongan', 'cek_omzet', 'tanya_sop', 'keluhan']:
        if train_counts[it] < 100:
            raise AssertionError(f"PELANGGARAN: Train untuk {it} kurang dari 100! ({train_counts[it]})")
        if val_counts[it] < 30:
            raise AssertionError(f"PELANGGARAN: Val untuk {it} kurang dari 30! ({val_counts[it]})")
        if test_counts[it] < 30:
            raise AssertionError(f"PELANGGARAN: Test untuk {it} kurang dari 30! ({test_counts[it]})")
    print(f"[PASS] Memenuhi batas minimum per split (Train >= 100, Val >= 30, Test >= 30).")

    # E. Cek 100% Manual di Data Testing (§5.5)
    test_sources = Counter(x['source'] for x in test_data)
    print(f"[PASS] Source data testing: {dict(test_sources)} -> 100% manual!")
    if set(test_sources.keys()) != {'manual'}:
        raise AssertionError(f"PELANGGARAN: Data testing mengandung source non-manual: {test_sources}")

    # F. Cek Rasio Kelas Terbesar / Terkecil <= 1.5x
    max_c = max(train_counts.values())
    min_c = min(train_counts.values())
    ratio = max_c / min_c
    print(f"[PASS] Distribusi train: {dict(train_counts)} | Rasio max/min: {ratio:.2f} <= 1.5x")
    if ratio > 1.5:
        raise AssertionError(f"PELANGGARAN: Rasio kelas training {ratio:.2f} melebihi 1.5x!")

    # G0. Cek oos_dev terpisah dari semua split lain (intent-definition v1.2 §6.3):
    #     tanpa duplikat persis dan tanpa kalimat yang terlalu mirip (Jaccard trigram karakter).
    def char_ngrams(text, n=3):
        t = f" {normalize_text(text)} "
        return {t[i:i+n] for i in range(len(t) - n + 1)}

    dev_norms = [normalize_text(x['text']) for x in oos_dev_data]
    if len(dev_norms) != len(set(dev_norms)):
        raise AssertionError("PELANGGARAN: Ada duplikat di dalam oos_dev.")
    others = train_data + val_data + test_data + oos_val_data + oos_test_data
    other_norms = {normalize_text(x['text']) for x in others}
    dup_dev = set(dev_norms).intersection(other_norms)
    if dup_dev:
        raise AssertionError(f"PELANGGARAN: oos_dev duplikat dengan split lain: {dup_dev}")
    other_grams = [(x['text'], char_ngrams(x['text'])) for x in others]
    for d in oos_dev_data:
        g = char_ngrams(d['text'])
        for txt, og in other_grams:
            sim = len(g & og) / len(g | og)
            if sim >= OOS_DEV_MAX_SIMILARITY:
                raise AssertionError(f"PELANGGARAN: oos_dev terlalu mirip ({sim:.2f}): '{d['text']}' ~ '{txt}'")
    print(f"[PASS] oos_dev ({len(oos_dev_data)} baris) tanpa duplikat dan kemiripan < {OOS_DEV_MAX_SIMILARITY} terhadap split lain.")

    # G. Tulis ke 6 file CSV
    os.makedirs(DATASETS_DIR, exist_ok=True)
    fieldnames = ['id', 'group_id', 'text', 'intent', 'source']
    
    files_to_write = [
        ('intent_train.csv', train_data),
        ('intent_val.csv', val_data),
        ('intent_test.csv', test_data),
        ('oos_val.csv', oos_val_data),
        ('oos_test.csv', oos_test_data),
        ('oos_dev.csv', oos_dev_data),
    ]
    
    for filename, rows in files_to_write:
        filepath = os.path.join(DATASETS_DIR, filename)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore', lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        print(f"Berhasil menulis {len(rows)} baris ke {filename}")

    # H. Statistik Source per File untuk PR Deskripsi
    print("\n=== RINGKASAN SOURCE PER FILE (UNTUK DESKRIPSI PR) ===")
    for filename, rows in files_to_write:
        src_c = Counter(x['source'] for x in rows)
        print(f"{filename:18s}: Total={len(rows):3d} baris | {dict(src_c)}")

    print("\nSemua 6 file dataset intent & OOS berhasil dibuat dan lolos seluruh revisi review!")

if __name__ == '__main__':
    build_datasets()
