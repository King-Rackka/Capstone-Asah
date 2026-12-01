import { Router } from 'express';
import authRouter from './auth.js';
import healthRouter from './health.js';
import usersRouter from './users.js';
import transactionsRouter from './transactions.js';
import storeRouter from './store.js';
import reportsRouter from './reports.js';
import opnameRouter from './opname.js';
import paketRouter from './paket.js';

const api = Router();

api.use('/health', healthRouter);
api.use('/auth', authRouter);
api.use('/users', usersRouter);
api.use('/transactions', transactionsRouter);
api.use('/store', storeRouter);
api.use('/reports', reportsRouter);
api.use('/opname', opnameRouter);
api.use('/paket-availability', paketRouter);

export default api;
