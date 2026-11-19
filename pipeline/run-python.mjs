// Runs Python with whatever command this computer has, so the npm scripts work
// on Windows (python / py) as well as Mac and Linux (python3).
//
//   node pipeline/run-python.mjs <args passed to python>
//
// On Windows, "python3" can be a Microsoft Store placeholder that only prints
// an install hint, so each candidate is checked with --version first.
import { spawnSync } from 'node:child_process'

const candidates = [['python3'], ['python'], ['py', '-3']]

function works([cmd, ...pre]) {
  const r = spawnSync(cmd, [...pre, '--version'], { encoding: 'utf8' })
  return r.status === 0 && /Python 3\./.test(`${r.stdout}${r.stderr}`)
}

const python = candidates.find(works)
if (!python) {
  console.error('Python 3 was not found. Install it from https://www.python.org/downloads/')
  console.error('(on Windows, tick "Add python.exe to PATH" in the installer), then reopen the terminal.')
  process.exit(1)
}

const [cmd, ...pre] = python
const r = spawnSync(cmd, [...pre, ...process.argv.slice(2)], { stdio: 'inherit' })
process.exit(r.status ?? 1)
