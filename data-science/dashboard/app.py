"""
Dasbor Analitik Operasional Madani Fried Chicken (DS-09).

Menampilkan:
- Indikator bisnis utama (KPI omzet, transaksi, potongan terjual, rasio sisa perkedel).
- Filter interaktif (periode tanggal, jenis potongan ayam, kanal transaksi, toggle dummy).
- Visualisasi EDA Q1 (jam sibuk goreng vs jual), Q2 (tren harian, potongan, Paket Besar),
  Q3 (rasio sisa ayam ke perkedel), dan proyeksi kebutuhan stok harian (DS-08).
- Unggah file CSV dengan validasi skema ketat + opsi koneksi database DS_DATABASE_URL.
"""

import os
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data_loader import (
    CHICKEN_CUTS,
    CUT_NAMES,
    DataValidationError,
    filter_movements,
    filter_transactions,
    load_and_validate_forecasts,
    load_and_validate_movements,
    load_and_validate_transactions,
    load_default_datasets,
    load_views_from_database,
)

st.set_page_config(
    page_title="Madani Fried Chicken — Dasbor DS",
    page_icon="🍗",
    layout="wide",
)

sns.set_theme(style="whitegrid", palette="Set2")

st.title("🍗 Dasbor Analitik & Prediksi Stok — Madani Fried Chicken")
st.caption("DS-09 · Pemantauan jam sibuk penggorengan, tren potongan & paket, rasio perkedel, serta prediksi stok harian (DS-08).")

# ==============================================================================
# SIDEBAR: SUMBER DATA
# ==============================================================================
st.sidebar.header("1. Sumber Data")
data_mode = st.sidebar.radio(
    "Pilih sumber data:",
    ["Dataset Demo 1 Bulan (DS-07/DS-08)", "Unggah File CSV", "Koneksi Database (DS_DATABASE_URL)"],
)

tx_df = None
mov_df = None
fc_df = None
db_views = None

if data_mode == "Dataset Demo 1 Bulan (DS-07/DS-08)":
    try:
        tx_df, mov_df, fc_df = load_default_datasets()
    except DataValidationError as exc:
        st.error(f"Gagal memuat dataset demo: {exc}")
        st.stop()

elif data_mode == "Unggah File CSV":
    st.sidebar.info("Unggah file transaksi (`transactions_*.csv`) dan mutasi stok (`stock_movements_*.csv`). File kosong atau kolom salah akan ditolak.")
    up_tx = st.sidebar.file_uploader("File Transaksi (CSV)", type=["csv"], key="up_tx")
    up_mov = st.sidebar.file_uploader("File Mutasi Stok (CSV)", type=["csv"], key="up_mov")
    up_fc = st.sidebar.file_uploader("File Prediksi Stok (CSV, opsional)", type=["csv"], key="up_fc")

    if up_tx is None or up_mov is None:
        st.warning("Silakan unggah kedua file CSV wajib (**Transaksi** dan **Mutasi Stok**) di sidebar untuk menampilkan dasbor.")
        st.stop()

    try:
        tx_df = load_and_validate_transactions(up_tx)
        mov_df = load_and_validate_movements(up_mov)
        if up_fc is not None:
            fc_df = load_and_validate_forecasts(up_fc)
        else:
            _, _, fc_df = load_default_datasets()
        st.sidebar.success("Validasi CSV lolos! Data siap dianalisis.")
    except DataValidationError as exc:
        st.error(f"❌ Validasi file gagal: {exc}")
        st.stop()

else:
    default_db_url = os.environ.get("DS_DATABASE_URL", "")
    db_url_input = st.sidebar.text_input("DS_DATABASE_URL", value=default_db_url, type="password")
    if st.sidebar.button("Muat dari Database"):
        try:
            db_views = load_views_from_database(db_url_input)
            st.sidebar.success("Berhasil memuat view v_* dan stock_forecasts dari database.")
        except DataValidationError as exc:
            st.error(f"❌ {exc}")
            st.stop()
    else:
        st.info("Masukkan `DS_DATABASE_URL` di sidebar lalu klik **Muat dari Database** (atau gunakan mode Dataset Demo / Unggah CSV).")
        st.stop()

# ==============================================================================
# MODE DATABASE (VIEW v_*)
# ==============================================================================
if db_views is not None:
    st.subheader("Ringkasan View Analitik Database (`v_*`)")
    v_daily = db_views["v_daily_sales"]
    v_hf = db_views["v_hourly_frying"]
    v_hs = db_views["v_hourly_sales"]
    v_perk = db_views["v_perkedel_ratio"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Hari Tercatat", f"{len(v_daily)}")
    c2.metric("Total Omzet", f"Rp{v_daily['total_omzet'].sum():,.0f}" if not v_daily.empty else "Rp0")
    c3.metric("Total Transaksi", f"{int(v_daily['jumlah_transaksi'].sum()):,}" if not v_daily.empty else "0")

    t_db1, t_db2, t_db3 = st.tabs(["Jam Sibuk (v_hourly_*)", "Perkedel (v_perkedel_ratio)", "Prediksi (CSV DS-08)"])
    with t_db1:
        st.caption("Catatan: `v_hourly_sales` dan `v_hourly_frying` memakai `product_id` (UUID) sesuai hak akses `ds_reader`.")
        st.dataframe(v_hs, use_container_width=True)
        st.dataframe(v_hf, use_container_width=True)
    with t_db2:
        st.dataframe(v_perk, use_container_width=True)
    with t_db3:
        _, _, fc_local = load_default_datasets()
        st.caption("Prediksi kebutuhan stok (`DS-08`) dimuat dari CSV lokal karena `ds_reader` hanya memiliki akses `SELECT` ke view `v_*`.")
        st.dataframe(fc_local, use_container_width=True)
    st.stop()

# ==============================================================================
# SIDEBAR: FILTER INTERAKTIF (MODE CSV)
# ==============================================================================
st.sidebar.header("2. Filter Analisis")
min_date = tx_df["tanggal"].min()
max_date = tx_df["tanggal"].max()

date_range = st.sidebar.date_input(
    "Periode Tanggal:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range[0] if isinstance(date_range, tuple) else date_range

cut_options = {CUT_NAMES[c]: c for c in CHICKEN_CUTS}
selected_cut_names = st.sidebar.multiselect(
    "Jenis Potongan Ayam:",
    options=list(cut_options.keys()),
    default=list(cut_options.keys()),
)
selected_cuts = [cut_options[n] for n in selected_cut_names]

all_channels = sorted(tx_df["channel"].dropna().unique().tolist())
selected_channels = st.sidebar.multiselect(
    "Kanal Transaksi:",
    options=all_channels,
    default=all_channels,
)

include_dummy = st.sidebar.checkbox("Tampilkan data dummy (is_dummy = TRUE)", value=True)

tx_f = filter_transactions(tx_df, start_date, end_date, selected_cuts, selected_channels, include_dummy)
mov_f = filter_movements(mov_df, start_date, end_date, selected_cuts, include_dummy)

if tx_f.empty:
    st.warning("Tidak ada data transaksi yang sesuai dengan kombinasi filter saat ini.")
    st.stop()

# ==============================================================================
# KPI CARDS
# ==============================================================================
n_days = max(1, (end_date - start_date).days + 1)
total_omzet = float(tx_f["subtotal"].sum())
total_trx = int(tx_f["transaction_kode"].nunique())
leaf_chicken = tx_f[tx_f["product_kode"].isin(CHICKEN_CUTS)].copy()
leaf_chicken["potongan"] = leaf_chicken["product_kode"].map(CUT_NAMES)
total_chicken_sold = int(leaf_chicken["qty"].sum())

fry_f = mov_f[(mov_f["type"] == "goreng") & (mov_f["product_kode"].isin(CHICKEN_CUTS))]
sisa_f = mov_f[(mov_f["type"] == "sisa_ke_perkedel") & (mov_f["product_kode"].isin(CHICKEN_CUTS))]
tot_fry = int(fry_f["qty"].sum())
tot_sisa = int(sisa_f["qty"].sum())
rasio_sisa_pct = (tot_sisa / tot_fry * 100.0) if tot_fry > 0 else 0.0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Omzet", f"Rp{total_omzet:,.0f}")
k2.metric("Rata-rata Omzet/Hari", f"Rp{total_omzet / n_days:,.0f}")
k3.metric("Total Transaksi", f"{total_trx:,}")
k4.metric("Potongan Ayam Terjual", f"{total_chicken_sold:,}")
k5.metric("Rasio Sisa Etalase", f"{rasio_sisa_pct:.2f}%")

# ==============================================================================
# TABS VISUALISASI
# ==============================================================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🔥 Q1: Jam Sibuk Goreng & Jual",
    "📈 Q2: Tren Potongan & Paket",
    "🥔 Q3: Rasio Sisa Perkedel",
    "🤖 Prediksi Stok (DS-08)",
    "✅ Validasi & Data",
])

with tab1:
    st.subheader("Perbandingan Mutasi Goreng vs Penjualan Ayam per Jam (WIB)")
    hours = list(range(7, 21))
    h_fry = fry_f.groupby("jam")["qty"].sum() / n_days
    h_sell = leaf_chicken.groupby("jam")["qty"].sum() / n_days

    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = np.arange(len(hours))
    w = 0.38
    ax.bar(x - w / 2, [h_fry.get(h, 0.0) for h in hours], width=w, label="Goreng (Freezer -> Etalase)", color="#e67e22")
    ax.bar(x + w / 2, [h_sell.get(h, 0.0) for h in hours], width=w, label="Terjual (Transaksi Terfilter)", color="#2980b9")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{h:02d}:00" for h in hours])
    ax.set_ylabel("Rata-rata Potong / Hari")
    ax.set_title("Jam Sibuk Penggorengan vs Penjualan Ayam")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)

    st.caption("Catatan: Filter kanal memengaruhi KPI, penjualan per jam, dan grafik berbasis transaksi; mutasi stok (`goreng` dan `perkedel`) bersifat lintas kanal.")
    st.info(
        "**Rekomendasi Baseline Jadwal Goreng (DS-07):** "
        "Kloter 1 **07:30 WIB** (~19%), Kloter 2 **10:30–10:45 WIB** (~28%, puncak makan siang), "
        "Kloter 3 **12:45 WIB** (~17%), Kloter 4 **16:15 WIB** (~15%), dan Kloter 5 **18:15 WIB** (~21%, kurangi porsinya di Senin–Kamis)."
    )

with tab2:
    col_a, col_b = st.columns(2)
    with col_a:
        daily_c = leaf_chicken.groupby("tanggal")["qty"].sum()
        fig2, ax2 = plt.subplots(figsize=(6.5, 4))
        ax2.plot(pd.to_datetime(daily_c.index), daily_c.values, marker="o", color="#2c3e50")
        ax2.set_title("Tren Penjualan Potongan Ayam Harian")
        ax2.set_ylabel("Potong Terjual")
        ax2.tick_params(axis="x", rotation=35)
        st.pyplot(fig2)
        plt.close(fig2)

    with col_b:
        cut_tot = leaf_chicken.groupby("potongan")["qty"].sum().sort_values(ascending=True)
        fig3, ax3 = plt.subplots(figsize=(6.5, 4))
        ax3.barh(cut_tot.index, cut_tot.values, color="#27ae60")
        ax3.set_title("Total Penjualan per Jenis Potongan")
        ax3.set_xlabel("Potong Terjual")
        st.pyplot(fig3)
        plt.close(fig3)

    pkg_tx = tx_f[tx_f["product_kode"].str.startswith("pkt-")]
    if not pkg_tx.empty:
        st.markdown("**Penjualan Menu Paket pada Periode Terpilih:**")
        pkg_summary = pkg_tx.groupby("produk", as_index=False)["qty"].sum().sort_values("qty", ascending=False)
        st.dataframe(pkg_summary, use_container_width=True)

with tab3:
    alokasi_f = mov_f[mov_f["type"] == "alokasi_perkedel"].groupby("tanggal")["qty"].sum()
    sisa_day_f = sisa_f.groupby("tanggal")["qty"].sum()
    prod_f = mov_f[mov_f["type"] == "produksi_perkedel"].groupby("tanggal")["qty"].sum()
    perk_jual_f = tx_f[tx_f["product_kode"] == "side-perkedel"].groupby("tanggal")["qty"].sum()

    perk_tbl = pd.DataFrame({
        "Alokasi Pagi (Potong)": alokasi_f,
        "Sisa Etalase (Potong)": sisa_day_f,
        "Produksi Perkedel (Buah)": prod_f,
        "Perkedel Terjual (Buah)": perk_jual_f,
    }).fillna(0).astype(int)

    if not perk_tbl.empty:
        fig4, ax4 = plt.subplots(figsize=(11, 4))
        idx_dt = pd.to_datetime(perk_tbl.index)
        ax4.bar(idx_dt, perk_tbl["Alokasi Pagi (Potong)"], label="Alokasi Pagi", color="#f39c12")
        ax4.bar(idx_dt, perk_tbl["Sisa Etalase (Potong)"], bottom=perk_tbl["Alokasi Pagi (Potong)"], label="Sisa Etalase", color="#c0392b")
        ax4.plot(idx_dt, perk_tbl["Produksi Perkedel (Buah)"], marker="o", color="#27ae60", label="Produksi Perkedel")
        ax4.set_title("Alokasi Ayam, Sisa Etalase, & Produksi Perkedel Harian")
        ax4.tick_params(axis="x", rotation=35)
        ax4.legend()
        st.pyplot(fig4)
        plt.close(fig4)
        st.dataframe(perk_tbl, use_container_width=True)
    else:
        st.info("Tidak ada mutasi perkedel pada periode/filter ini.")

with tab4:
    st.subheader("Proyeksi Kebutuhan Stok Harian (Model Ridge `ridge-v1`, DS-08)")
    if fc_df is not None and not fc_df.empty:
        fc_plot = fc_df.copy()
        if selected_cuts:
            fc_plot = fc_plot[fc_plot["product_kode"].isin(selected_cuts)]
        fc_plot["potongan"] = fc_plot["product_kode"].map(CUT_NAMES).fillna(fc_plot["product_kode"])
        piv = fc_plot.pivot_table(index="forecast_date", columns="potongan", values="predicted_qty", aggfunc="sum").fillna(0)
        st.bar_chart(piv)
        st.dataframe(fc_plot[["forecast_date", "potongan", "predicted_qty", "model_version"]], use_container_width=True)
    else:
        st.info("Belum ada data prediksi stok untuk ditampilkan.")

with tab5:
    st.subheader("Status Validasi Kualitas Data")
    st.success(
        f"Lolos validasi skema: {len(tx_f):,} baris item transaksi & {len(mov_f):,} baris mutasi stok "
        f"(0 missing value pada kolom wajib, seluruh qty > 0, subtotal = qty × harga_satuan)."
    )
    st.markdown("**Pratinjau 20 Baris Transaksi Teratas:**")
    st.dataframe(tx_f.head(20), use_container_width=True)
