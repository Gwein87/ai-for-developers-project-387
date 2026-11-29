import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import test from 'node:test'

const workflow = readFileSync(new URL('../../.github/workflows/opencode.yml', import.meta.url), 'utf8')
const guard = workflow.match(/allowed=\$\(node -e '\r?\n([\s\S]+?)\r?\n\s*' < target-pr\.json\)/)?.[1]
assert.ok(guard, 'Pull request command guard missing from workflow')

const repository = 'example/calendar'
const pr = {
  state: 'open',
  head: { repo: { full_name: repository }, ref: 'opencode/issue6' },
  base: { repo: { full_name: repository }, ref: 'main' },
}

function isAllowed(payload) {
  const result = spawnSync(process.execPath, ['-e', guard], {
    input: JSON.stringify(payload),
    env: { ...process.env, GITHUB_REPOSITORY: repository, DEFAULT_BRANCH: 'main' },
    encoding: 'utf8',
  })
  assert.equal(result.status, 0, result.stderr)
  return result.stdout.trim() === 'true'
}

test('permits an open PR targeting the repository from an editable local branch', () => {
  assert.equal(isAllowed(pr), true)
})

test('refuses fork, closed, deleted-head and default-branch PRs', () => {
  for (const change of [
    { state: 'closed' },
    { head: { ...pr.head, repo: { full_name: 'fork/calendar' } } },
    { head: { ...pr.head, repo: null } },
    { head: { ...pr.head, ref: 'main' } },
  ]) {
    assert.equal(isAllowed({ ...pr, ...change }), false)
  }
})
