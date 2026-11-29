import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const workflow = readFileSync(new URL('../../.github/workflows/pr-review.yml', import.meta.url), 'utf8')
// Run the inline gate used by Actions. It lives in the YAML because the job checks out the base revision.
const gate = workflow.match(/if ! node -e '\r?\n([\s\S]+?)\r?\n\s*' < review-response\.json > review\.md; then/)?.[1]
assert.ok(gate, 'Review publication gate missing from the workflow')

function runGate(text) {
  const response = {
    info: { role: 'assistant' },
    parts: [
      { type: 'reasoning', text: 'Private reasoning' },
      { type: 'text', text },
    ],
  }
  return spawnSync(process.execPath, ['-e', gate], {
    input: JSON.stringify(response),
    encoding: 'utf8',
  })
}

test('rejects a truncated review without a completion marker and emits no publishable text', () => {
  const result = runGate('## Verdict\nThe calendar criteria were par')
  assert.equal(result.status, 1, result.stderr)
  assert.equal(result.stdout, '')
  assert.equal(result.stderr, '')
})

test('emits a completed review without the marker or reasoning', () => {
  const review = '## Verdict\nNo findings.'
  const result = runGate(review + '\nREVIEW_COMPLETE\n')
  assert.equal(result.status, 0, result.stderr)
  assert.equal(result.stdout, review + '\n')
})
