# Migraciones

- `../schema.sql` crea una base **nueva** desde cero (versión 001).
- Cada cambio posterior sobre una base existente va aquí como `NNN_descripcion.sql`
  (002, 003…), y se refleja también en `schema.sql` para que ambos coincidan.
- Antes de aplicar una migración que borre o transforme datos: identificar la base,
  hacer copia con `pg_dump` y pedir aprobación.
