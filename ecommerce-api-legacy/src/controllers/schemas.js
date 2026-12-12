const { z } = require('zod');
const { ValidationError } = require('../utils/errors');

const CARD_PATTERN = /^\d{13,19}$/;
const MAX_PAGE_SIZE = 100;

const positiveId = z.coerce.number().int().positive().safe();

// Os nomes dos campos são o contrato público da API.
const checkoutSchema = z.object({
  usr: z.string().trim().min(1),
  eml: z.string().trim().email(),
  pwd: z.string().min(1),
  c_id: positiveId,
  card: z.string().regex(CARD_PATTERN, 'Deve ter de 13 a 19 dígitos'),
});

const userIdSchema = z.object({ id: positiveId });

const paginationSchema = z.object({
  page: positiveId.optional(),
  limit: positiveId.max(MAX_PAGE_SIZE).optional(),
});

function validate(schema, data) {
  const result = schema.safeParse(data ?? {});
  if (!result.success) throw new ValidationError('Dados inválidos', result.error.flatten().fieldErrors);
  return result.data;
}

module.exports = { checkoutSchema, userIdSchema, paginationSchema, validate };
