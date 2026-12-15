"""
Pipeline & evaluasi model prediksi kebutuhan stok potongan ayam harian (DS-08).

- Sumber data: data-science/datasets/transactions_202611_month.csv (1–30 Nov 2026, is_dummy=TRUE)
- Pembagian data berbasis waktu (mencegah kebocoran masa depan):
  * Train: 8–23 November 2026 (16 hari x 5 potongan = 80 observasi; 1–7 Nov dipakai membentuk lag_7)
  * Test : 24–30 November 2026 (7 hari penuh Senin–Minggu x 5 potongan = 35 observasi)
- Membandingkan Baseline (Lag-7), Ridge (kalender saja vs fitur lengkap),
  Random Forest Regressor, dan Gradient Boosting Regressor.
- Menyimpan prediksi 31 hari ke depan (1–31 Des 2026, mencakup periode demo) ke
  data-science/datasets/stock_forecasts_202612_w1.csv sesuai skema stock_forecasts.
"""

import os
from datetime import timedelta
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, 'datasets')
CHICKEN_CUTS = ['ayam-dada-atas', 'ayam-paha-atas', 'ayam-sayap', 'ayam-paha-bwh', 'ayam-dada-bwh']


def build_daily_dataset(tx_path: str) -> pd.DataFrame:
    """Agregasi penjualan harian per potongan ayam (baris daun) + feature engineering anti-leakage."""
    tx = pd.read_csv(tx_path)
    tx['tanggal'] = pd.to_datetime(tx['waktu']).dt.tz_localize(None).dt.normalize()

    leaf = tx[tx['product_kode'].isin(CHICKEN_CUTS)].copy()
    daily = (
        leaf.groupby(['tanggal', 'product_kode'], as_index=False)['qty']
        .sum()
        .rename(columns={'qty': 'actual_qty'})
    )

    # Lengkapi grid tanggal x potongan agar tidak ada hari bolong
    all_dates = pd.date_range(daily['tanggal'].min(), daily['tanggal'].max(), freq='D')
    grid = pd.MultiIndex.from_product([all_dates, CHICKEN_CUTS], names=['tanggal', 'product_kode']).to_frame(index=False)
    df = grid.merge(daily, on=['tanggal', 'product_kode'], how='left').fillna({'actual_qty': 0})
    df = df.sort_values(['product_kode', 'tanggal']).reset_index(drop=True)

    # Fitur kalender
    df['day_of_week'] = df['tanggal'].dt.day_of_week
    df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
    df['is_friday'] = (df['day_of_week'] == 4).astype(int)

    # Fitur historis (hanya memakai nilai masa lalu via shift(1))
    grp = df.groupby('product_kode')['actual_qty']
    df['lag_1'] = grp.shift(1)
    df['lag_7'] = grp.shift(7)
    df['rolling_mean_3'] = grp.transform(lambda s: s.shift(1).rolling(3).mean())
    df['rolling_mean_7'] = grp.transform(lambda s: s.shift(1).rolling(7).mean())

    # One-hot encoding potongan ayam
    df = pd.get_dummies(df, columns=['product_kode'], prefix='cut', dtype=int)
    # Simpan kembali product_kode asli untuk pelacakan
    cut_cols = [c for c in df.columns if c.startswith('cut_')]
    df['product_kode'] = df[cut_cols].idxmax(axis=1).str.replace('cut_', '', n=1)
    return df


def mape(y_true, y_pred) -> float:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask = y_true > 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def evaluate_models(df: pd.DataFrame):
    """Evaluasi berbasis waktu: Train 8–23 Nov 2026, Test 24–30 Nov 2026."""
    model_df = df.dropna(subset=['lag_7', 'rolling_mean_7']).copy()

    cutoff = pd.Timestamp('2026-11-24')
    train_df = model_df[model_df['tanggal'] < cutoff].copy()
    test_df = model_df[model_df['tanggal'] >= cutoff].copy()

    cut_cols = sorted([c for c in model_df.columns if c.startswith('cut_')])
    calendar_feats = ['day_of_week', 'is_weekend', 'is_friday'] + cut_cols
    full_feats = calendar_feats + ['lag_1', 'lag_7', 'rolling_mean_3', 'rolling_mean_7']

    y_train = train_df['actual_qty'].values
    y_test = test_df['actual_qty'].values

    results = []
    preds_map = {}

    # 1. Baseline: Seasonal Naive (Lag-7)
    pred_base = test_df['lag_7'].values
    preds_map['Baseline (Lag-7)'] = pred_base
    results.append({
        'model': 'Baseline (Lag-7)',
        'fitur': 'lag_7 saja',
        'mae': mean_absolute_error(y_test, pred_base),
        'rmse': root_mean_squared_error(y_test, pred_base),
        'mape_pct': mape(y_test, pred_base),
    })

    # 2. Ridge Regression (Kalender saja - untuk mengukur dampak feature engineering)
    m_ridge_cal = Ridge(alpha=1.0)
    m_ridge_cal.fit(train_df[calendar_feats], y_train)
    pred_rc = np.clip(m_ridge_cal.predict(test_df[calendar_feats]), 0, None)
    preds_map['Ridge (Kalender saja)'] = pred_rc
    results.append({
        'model': 'Ridge (Kalender saja)',
        'fitur': 'kalender + one-hot potongan',
        'mae': mean_absolute_error(y_test, pred_rc),
        'rmse': root_mean_squared_error(y_test, pred_rc),
        'mape_pct': mape(y_test, pred_rc),
    })

    # 3. Ridge Regression (Fitur Lengkap)
    m_ridge_full = Ridge(alpha=1.0)
    m_ridge_full.fit(train_df[full_feats], y_train)
    pred_rf_lin = np.clip(m_ridge_full.predict(test_df[full_feats]), 0, None)
    preds_map['Ridge (Fitur Lengkap)'] = pred_rf_lin
    results.append({
        'model': 'Ridge (Fitur Lengkap)',
        'fitur': 'kalender + lag_1/7 + rolling_3/7',
        'mae': mean_absolute_error(y_test, pred_rf_lin),
        'rmse': root_mean_squared_error(y_test, pred_rf_lin),
        'mape_pct': mape(y_test, pred_rf_lin),
    })

    # 4. Random Forest Regressor
    m_rf = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42)
    m_rf.fit(train_df[full_feats], y_train)
    pred_rf = np.clip(m_rf.predict(test_df[full_feats]), 0, None)
    preds_map['Random Forest'] = pred_rf
    results.append({
        'model': 'Random Forest',
        'fitur': 'kalender + lag_1/7 + rolling_3/7',
        'mae': mean_absolute_error(y_test, pred_rf),
        'rmse': root_mean_squared_error(y_test, pred_rf),
        'mape_pct': mape(y_test, pred_rf),
    })

    # 5. Gradient Boosting Regressor
    m_gb = GradientBoostingRegressor(n_estimators=150, max_depth=3, learning_rate=0.05, random_state=42)
    m_gb.fit(train_df[full_feats], y_train)
    pred_gb = np.clip(m_gb.predict(test_df[full_feats]), 0, None)
    preds_map['Gradient Boosting'] = pred_gb
    results.append({
        'model': 'Gradient Boosting',
        'fitur': 'kalender + lag_1/7 + rolling_3/7',
        'mae': mean_absolute_error(y_test, pred_gb),
        'rmse': root_mean_squared_error(y_test, pred_gb),
        'mape_pct': mape(y_test, pred_gb),
    })

    res_df = pd.DataFrame(results).sort_values('mae').reset_index(drop=True)
    return res_df, train_df, test_df, preds_map, full_feats


def evaluate_recursive_test(df: pd.DataFrame, train_df: pd.DataFrame, test_df: pd.DataFrame, full_feats: list[str]) -> dict:
    """Evaluasi berantai (recursive 7-day forecast) pada minggu test 24–30 Nov 2026."""
    model = Ridge(alpha=1.0)
    model.fit(train_df[full_feats], train_df['actual_qty'].values)

    cutoff = pd.Timestamp('2026-11-24')
    history = {
        cut: df[(df['product_kode'] == cut) & (df['tanggal'] < cutoff)].sort_values('tanggal')['actual_qty'].tolist()
        for cut in CHICKEN_CUTS
    }
    cut_cols = sorted([c for c in full_feats if c.startswith('cut_')])
    test_dates = sorted(test_df['tanggal'].unique())

    y_true_all, y_pred_all = [], []
    for f_date in test_dates:
        dow = f_date.day_of_week
        is_wknd = int(dow in (5, 6))
        is_fri = int(dow == 4)
        for cut in CHICKEN_CUTS:
            hist = history[cut]
            row = {
                'day_of_week': dow,
                'is_weekend': is_wknd,
                'is_friday': is_fri,
                'lag_1': hist[-1],
                'lag_7': hist[-7],
                'rolling_mean_3': float(np.mean(hist[-3:])),
                'rolling_mean_7': float(np.mean(hist[-7:])),
            }
            for cc in cut_cols:
                row[cc] = 1 if cc == f'cut_{cut}' else 0
            pred_q = max(0.0, float(model.predict(pd.DataFrame([row])[full_feats])[0]))
            actual_q = float(test_df[(test_df['tanggal'] == f_date) & (test_df['product_kode'] == cut)]['actual_qty'].iloc[0])
            history[cut].append(pred_q)
            y_true_all.append(actual_q)
            y_pred_all.append(pred_q)

    return {
        'mae': mean_absolute_error(y_true_all, y_pred_all),
        'rmse': root_mean_squared_error(y_true_all, y_pred_all),
        'mape_pct': mape(y_true_all, y_pred_all),
    }


def forecast_next_7_days(df: pd.DataFrame, full_feats: list[str], model_name: str, horizon_days: int = 31):
    """Latih ulang model terpilih pada seluruh data Nov (8–30 Nov) & prediksi rekursif horizon_days hari (default 1–31 Des 2026)."""
    model_df = df.dropna(subset=['lag_7', 'rolling_mean_7']).copy()
    if model_name == 'Ridge (Fitur Lengkap)':
        model = Ridge(alpha=1.0)
        version = 'ridge-v1'
    elif model_name == 'Random Forest':
        model = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42)
        version = 'rf-v1'
    else:
        model = GradientBoostingRegressor(n_estimators=150, max_depth=3, learning_rate=0.05, random_state=42)
        version = 'gbr-v1'

    model.fit(model_df[full_feats], model_df['actual_qty'].values)

    # Riwayat qty per potongan untuk prediksi rekursif 1–31 Des 2026
    history = {
        cut: df[df['product_kode'] == cut].sort_values('tanggal')['actual_qty'].tolist()
        for cut in CHICKEN_CUTS
    }
    cut_cols = sorted([c for c in full_feats if c.startswith('cut_')])
    last_date = df['tanggal'].max()

    forecast_rows = []
    for step in range(1, horizon_days + 1):
        f_date = last_date + timedelta(days=step)
        dow = f_date.day_of_week
        is_wknd = int(dow in (5, 6))
        is_fri = int(dow == 4)

        for cut in CHICKEN_CUTS:
            hist = history[cut]
            row = {
                'day_of_week': dow,
                'is_weekend': is_wknd,
                'is_friday': is_fri,
                'lag_1': hist[-1],
                'lag_7': hist[-7],
                'rolling_mean_3': float(np.mean(hist[-3:])),
                'rolling_mean_7': float(np.mean(hist[-7:])),
            }
            for cc in cut_cols:
                row[cc] = 1 if cc == f'cut_{cut}' else 0

            X_pred = pd.DataFrame([row])[full_feats]
            qty_pred = max(0.0, float(model.predict(X_pred)[0]))
            qty_rounded = round(qty_pred)
            history[cut].append(qty_rounded)

            forecast_rows.append({
                'forecast_date': f_date.strftime('%Y-%m-%d'),
                'product_kode': cut,
                'predicted_qty': f"{qty_rounded:.2f}",
                'model_version': version,
            })

    return pd.DataFrame(forecast_rows)


def main():
    tx_path = os.path.join(DATASETS_DIR, 'transactions_202611_month.csv')
    df = build_daily_dataset(tx_path)
    res_df, train_df, test_df, preds_map, full_feats = evaluate_models(df)

    print("=== EVALUASI MODEL PREDIKSI STOK HARIAN (DS-08) ===")
    print(f"Train: {train_df['tanggal'].min().date()} s.d. {train_df['tanggal'].max().date()} ({len(train_df)} baris)")
    print(f"Test : {test_df['tanggal'].min().date()} s.d. {test_df['tanggal'].max().date()} ({len(test_df)} baris)")
    print("\nPerbandingan Metrik di Test Set:")
    print(res_df.to_string(index=False))

    ml_models = res_df[res_df['model'] != 'Baseline (Lag-7)']
    best_ml_model = ml_models.iloc[0]['model']
    rec_metrics = evaluate_recursive_test(df, train_df, test_df, full_feats)
    print(f"\nEvaluasi berantai 7 hari (Ridge Fitur Lengkap): MAE={rec_metrics['mae']:.2f}, RMSE={rec_metrics['rmse']:.2f}, MAPE={rec_metrics['mape_pct']:.2f}%")
    print(f"Model ML terpilih (MAE terendah di antara model terlatih): {best_ml_model}")

    fc_df = forecast_next_7_days(df, full_feats, best_ml_model, horizon_days=31)
    assert fc_df.isna().sum().sum() == 0, "Ada missing value pada output prediksi!"
    assert (fc_df['predicted_qty'].astype(float) >= 0).all(), "Ada predicted_qty negatif!"

    out_path = os.path.join(DATASETS_DIR, 'stock_forecasts_202612_w1.csv')
    fc_df.to_csv(out_path, index=False, lineterminator='\n')
    print(f"Berhasil menulis {len(fc_df)} baris prediksi 1–31 Des 2026 ke {out_path}")


if __name__ == '__main__':
    main()
