// Turns an Istanbul json-summary file (Vitest, Jest) into a Markdown table
// for the GitHub job summary. Usage: node coverage-summary.mjs <title> <file>
import { readFileSync } from 'node:fs'

const [title, file] = process.argv.slice(2)
const summary = JSON.parse(readFileSync(file, 'utf8'))
const cwd = process.cwd() + '/'

const icon = (pct) => (pct >= 80 ? '🟢' : pct >= 50 ? '🟡' : '🔴')
const cell = ({ pct, covered, total }) => `${icon(pct)} ${pct}% (${covered}/${total})`
const row = (name, m) =>
  `| ${name} | ${cell(m.lines)} | ${cell(m.statements)} | ${cell(m.functions)} | ${cell(m.branches)} |`

const header = ['| File | Lines | Statements | Functions | Branches |', '| --- | --- | --- | --- | --- |']
const files = Object.entries(summary)
  .filter(([name]) => name !== 'total')
  .sort(([, a], [, b]) => a.lines.pct - b.lines.pct)
  .map(([name, m]) => row(name.replace(cwd, ''), m))

console.log(
  [
    `### ${title} coverage`,
    '',
    ...header,
    row('**Total**', summary.total),
    '',
    `<details><summary>Per file (${files.length}), least covered first</summary>`,
    '',
    ...header,
    ...files,
    '',
    '</details>',
  ].join('\n'),
)
