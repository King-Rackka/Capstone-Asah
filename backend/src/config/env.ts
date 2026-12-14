import 'dotenv/config';
import Joi from 'joi';

export interface Env {
  NODE_ENV: 'development' | 'test' | 'production';
  PORT: number;
  SUPABASE_URL: string;
  SUPABASE_ANON_KEY: string;
  SUPABASE_SERVICE_KEY: string;
  CORS_ORIGIN: string;
  AI_SERVICE_URL: string;
  AI_SERVICE_TOKEN: string;
  AI_REQUEST_TIMEOUT_MS: number;
  INTERNAL_SERVICE_TOKEN: string;
  INCLUDE_DUMMY_DATA: boolean;
  LOG_LEVEL: string;
}

const schema = Joi.object({
  NODE_ENV: Joi.string().valid('development', 'test', 'production').default('development'),
  PORT: Joi.number().port().default(3000),
  SUPABASE_URL: Joi.string().uri({ scheme: ['https', 'http'] }).required(),
  SUPABASE_ANON_KEY: Joi.string().required(),
  SUPABASE_SERVICE_KEY: Joi.string().required(),
  CORS_ORIGIN: Joi.string().default('http://localhost:5173'),
  AI_SERVICE_URL: Joi.string().uri({ scheme: ['https', 'http'] }).allow('').default(''),
  AI_SERVICE_TOKEN: Joi.string().allow('').min(24).default(''),
  AI_REQUEST_TIMEOUT_MS: Joi.number().integer().min(1000).default(25000),
  INTERNAL_SERVICE_TOKEN: Joi.string().allow('').min(24).default(''),
  INCLUDE_DUMMY_DATA: Joi.boolean().truthy('true').falsy('false').default(false),
  LOG_LEVEL: Joi.string().valid('fatal', 'error', 'warn', 'info', 'debug', 'trace').default('info'),
});

let cached: Env | null = null;

export function getEnv(): Env {
  if (cached) return cached;
  const { value, error } = schema.validate(process.env, {
    abortEarly: false,
    convert: true,
    allowUnknown: true,
  });
  if (error) {
    const detail = error.details.map((d) => d.message).join('; ');
    throw new Error(`ENV tidak valid: ${detail}`);
  }
  cached = value as Env;
  return cached;
}

export function resetEnvCache(): void {
  cached = null;
}
