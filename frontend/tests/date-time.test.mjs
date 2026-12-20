import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import ts from 'typescript'

const source = readFileSync(new URL('../src/utils/status.ts', import.meta.url), 'utf8')
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText
const exported = {}
new Function('exports', compiled)(exported)
const { formatDateTime } = exported

test('timestamps display to seconds, with no milliseconds or timezone conversion', () => {
  for (const suffix of ['', '.123456', '.123Z', '+08:00', '.987654+08:00', '-0430']) {
    assert.equal(formatDateTime(`2026-09-04T10:22:35${suffix}`), '2026-09-04 10:22:35')
  }
  assert.equal(formatDateTime('2026-09-04 23:59:59.999'), '2026-09-04 23:59:59')
  assert.equal(formatDateTime('2026-09-04T00:00:00'), '2026-09-04 00:00:00')
})

test('minute-only input gains seconds; date-only input does not invent a time', () => {
  assert.equal(formatDateTime('2026-09-04T10:22'), '2026-09-04 10:22:00')
  assert.equal(formatDateTime('10:22'), '10:22:00')
  assert.equal(formatDateTime('10:22:35.789'), '10:22:35')
  assert.equal(formatDateTime('2026-09-04'), '2026-09-04')
})

test('missing or invalid input shows a placeholder', () => {
  for (const input of [null, undefined, '', '  ', 'invalid', '2026-09-04T25:61:62']) {
    assert.equal(formatDateTime(input), '--')
  }
})
