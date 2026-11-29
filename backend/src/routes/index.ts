import { Router } from 'express';
import authRouter from './auth.js';
import healthRouter from './health.js';
import usersRouter from './users.js';

const api = Router();

api.use('/health', healthRouter);
api.use('/auth', authRouter);
api.use('/users', usersRouter);

export default api;
