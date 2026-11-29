import { createApp } from './app.js';
import { getEnv } from './config/env.js';

try {
  const env = getEnv();
  const app = createApp();
  const server = app.listen(env.PORT, () => {
    console.log(`[backend] berjalan di http://localhost:${env.PORT}/api/v1`);
  });

  for (const signal of ['SIGINT', 'SIGTERM'] as const) {
    process.on(signal, () => {
      server.close(() => process.exit(0));
    });
  }
} catch (err) {
  console.error('[backend] gagal start:', err instanceof Error ? err.message : err);
  process.exit(1);
}
