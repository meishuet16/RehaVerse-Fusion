import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { EXERCISE_IDS, SCHEMA_VERSION } from '../src/shared/types/contracts';

/*
 * Cross-language contract check: the TypeScript enumerations must match the
 * JSON Schema exported from the backend Pydantic models (single source of truth).
 * Regenerate the schema with `python scripts/export_contract_schemas.py`.
 */
const schemaPath = resolve(__dirname, '../../contracts/jsonschema/v1/contracts.schema.json');
const schema = JSON.parse(readFileSync(schemaPath, 'utf8')) as {
  'x-schema-version': string;
  $defs: Record<string, { enum?: string[] }>;
};

describe('shared contract', () => {
  it('uses the same schema version as the backend', () => {
    expect(schema['x-schema-version']).toBe(SCHEMA_VERSION);
  });

  it('supports exactly the exercise IDs defined by the backend', () => {
    expect([...EXERCISE_IDS].sort()).toEqual([...(schema.$defs.ExerciseId.enum ?? [])].sort());
  });
});
