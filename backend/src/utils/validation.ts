import Joi from 'joi';

// Tanggal operasional WIB: format YYYY-MM-DD DAN harus tanggal kalender sah
// (regex saja menerima 2025-02-30 yang lalu meledak 500 di lapisan Postgres).
export const dateField = Joi.string()
  .pattern(/^\d{4}-\d{2}-\d{2}$/)
  .custom((value, helpers) => {
    if (Number.isNaN(Date.parse(`${value}T00:00:00+07:00`))) {
      return helpers.error('any.invalid');
    }
    return value;
  })
  .messages({
    'any.invalid': '{{#label}} bukan tanggal kalender yang sah',
  });
