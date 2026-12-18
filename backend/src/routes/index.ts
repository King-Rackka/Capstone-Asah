import { Router } from 'express';
import authRouter from './auth.js';
import healthRouter from './health.js';
import usersRouter from './users.js';
import productsRouter from './products.js';
import paketResepRouter from './paket-resep.js';
import paketAvailabilityRouter from './paket.js';
import stockRouter from './stock.js';
import transactionsRouter from './transactions.js';
import storeRouter from './store.js';
import reportsRouter from './reports.js';
import opnameRouter from './opname.js';
import chatRouter from './chat.js';
import reviewsRouter from './reviews.js';
import forecastsRouter from './forecasts.js';
import notificationsRouter from './notifications.js';
import internalRouter from './internal.js';

const api = Router();

api.use('/health', healthRouter);
api.use('/auth', authRouter);
api.use('/users', usersRouter);
api.use('/products', productsRouter);
api.use('/paket', paketResepRouter);
api.use('/paket-availability', paketAvailabilityRouter);
api.use('/stock', stockRouter);
api.use('/transactions', transactionsRouter);
api.use('/store', storeRouter);
api.use('/reports', reportsRouter);
api.use('/opname', opnameRouter);
api.use(chatRouter);
api.use('/reviews', reviewsRouter);
api.use('/forecasts', forecastsRouter);
api.use('/notifications', notificationsRouter);
api.use('/internal', internalRouter);

export default api;
