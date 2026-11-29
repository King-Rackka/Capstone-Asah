import { createApp } from './app.js';
import { getEnv } from './config/env.js';

try {
  const env = getEnv();
  if (env.INCLUDE_DUMMY_DATA) {
    console.warn(
      '[backend] INCLUDE_DUMMY_DATA=true — pastikan ini project demo; ' +
        'data seed akan terhitung di laporan dan jawaban chatbot',
    );
  }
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
