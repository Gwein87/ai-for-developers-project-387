import { tool } from "@opencode-ai/plugin"

async function runAudit(command, input) {
  const child = Bun.spawn(
    ["python3", `${process.env.GITHUB_WORKSPACE}/.github/scripts/calendar_audit.py`, command],
    { stdin: new Blob([JSON.stringify(input)]), stdout: "pipe", stderr: "inherit" },
  )
  const output = await new Response(child.stdout).text()
  if ((await child.exited) !== 0) throw new Error(`Audit tool failed: ${command}`)
  return output
}

export const find = tool({
  description: "Look up an existing GitHub issue for the current report. A finding matches only with the same audit mode, URL and finding type, including the exact HTTP code.",
  args: {},
  execute: () => runAudit("find", {}),
})

export const publish = tool({
  description: "Publish the current report to GitHub after calling find. Creates a finding issue or saves the journal. An existing finding issue is returned without changes.",
  args: {
    summary: tool.schema.string().min(1).max(500).describe("The evidence and finding, in Russian"),
    action: tool.schema.string().max(500).describe("One proposed next action in Russian, or an empty string for a healthy report"),
  },
  execute: (args) => runAudit("publish", args),
})
