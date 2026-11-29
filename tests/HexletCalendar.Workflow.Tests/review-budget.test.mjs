import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'

const workflow = readFileSync(new URL('../../.github/workflows/pr-review.yml', import.meta.url), 'utf8')
const gate = workflow.match(/node -e '\r?\n([\s\S]+?)\r?\n\s*' < review-runs\.json/)?.[1]
assert.ok(gate, 'Review attempt budget missing from workflow')
const headSha = 'a'.repeat(40)
const runUrl = 'https://github.com/example/calendar/actions/runs/2'

function checkBudget(t, runs, attempt) {
  const directory = mkdtempSync(join(tmpdir(), 'calendar-review-budget-'))
  t.after(() => rmSync(directory, { recursive: true, force: true }))
  const summary = join(directory, 'summary.md')
  const result = spawnSync(process.execPath, ['-e', gate], {
    input: JSON.stringify([{ total_count: runs.length, workflow_runs: runs }]),
    encoding: 'utf8',
    env: {
      ...process.env,
      PR_NUMBER: '17',
      HEAD_SHA: headSha,
      GITHUB_RUN_ID: '2',
      GITHUB_RUN_ATTEMPT: String(attempt),
      GITHUB_SERVER_URL: 'https://github.com',
      GITHUB_REPOSITORY: 'example/calendar',
      GITHUB_STEP_SUMMARY: summary,
    },
  })
  return { ...result, summary }
}

const runs = [
  { id: 1, display_title: 'Calendar review for PR #17', run_attempt: 4 },
  { id: 2, display_title: 'Calendar review for PR #17', run_attempt: 1 },
  { id: 3, display_title: 'Calendar review for PR #18', run_attempt: 9 },
]

test('allows the last attempt and ignores runs from another PR', t => {
  const result = checkBudget(t, runs, 1)
  assert.equal(result.status, 0, result.stderr)
  assert.match(result.stdout, /5\/5/)
})

test('rejects a manual rerun before the API reflects the new attempt', t => {
  const result = checkBudget(t, runs, 2)
  assert.equal(result.status, 1)
  assert.match(result.stderr, /budget exhausted \(6\/5\)/)
  const summary = readFileSync(result.summary, 'utf8')
  assert.ok(summary.includes(headSha))
  assert.ok(summary.includes(runUrl))
})

test('rejects when Actions history omits the current run', t => {
  const result = checkBudget(t, runs.filter(run => run.id !== 2), 1)
  assert.equal(result.status, 1)
  assert.match(result.stderr, /Current run is missing from matching Actions history for PR #17/)
})
