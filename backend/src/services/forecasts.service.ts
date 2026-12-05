import { supabaseAdmin } from '../lib/supabase.js';
import { wibToday } from '../utils/wib.js';

export async function listForecasts(date: string) {
  const { data, error } = await supabaseAdmin()
    .from('stock_forecasts')
    .select('forecast_date, product_id, predicted_qty, model_version, products(nama)')
    .eq('forecast_date', date);
  if (error) throw error;

  return (data ?? []).map((row) => {
    const r = row as unknown as {
      forecast_date: string;
      product_id: string;
      predicted_qty: string;
      model_version: string;
      products: { nama: string } | null;
    };
    return {
      forecast_date: r.forecast_date,
      product_id: r.product_id,
      nama: r.products?.nama ?? null,
      predicted_qty: Number(r.predicted_qty),
      model_version: r.model_version,
    };
  });
}

export function defaultForecastDate(): string {
  return wibToday();
}
