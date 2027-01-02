// Web parity: run the shipped browser package (docs/py/) under Pyodide
// (Node) over the same corpus as tools/web_parity_expected.py and compare
// verdict + finding sets exactly against CPython.
// Usage: PYODIDE_DIR=/path/to/node_modules/pyodide node tools/web_parity.mjs /tmp/icslint-expected.json
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const dir = process.env.PYODIDE_DIR;
if (!dir) { console.error("set PYODIDE_DIR to the pyodide npm package dir"); process.exit(2); }
const { loadPyodide } = await import(pathToFileURL(dir + "/pyodide.mjs").href);
const pyodide = await loadPyodide({ indexURL: dir + "/" });

pyodide.FS.mkdir("/pkg"); pyodide.FS.mkdir("/pkg/icslint");
for (const f of ["__init__.py", "__main__.py", "cli.py", "core.py", "report.py"]) {
  pyodide.FS.writeFile("/pkg/icslint/" + f, readFileSync("docs/py/icslint/" + f, "utf8"));
}
pyodide.runPython("import sys; sys.path.insert(0, '/pkg')");

const expected = JSON.parse(readFileSync(process.argv[2], "utf8"));
let fail = 0;
for (const item of expected) {
  const bytes = new Uint8Array(readFileSync(item.file));
  pyodide.globals.set("inp", bytes); pyodide.globals.set("fname", item.file);
  const got = JSON.parse(pyodide.runPython([
    "import json",
    "from icslint.core import lint_bytes",
    "_fs = sorted(lint_bytes(bytes(inp.to_py()), fname), key=lambda f: f.sort_key())",
    "json.dumps([[f.line, f.rule, f.severity, f.component, f.message, f.source] for f in _fs])",
  ].join("\n")));
  if (JSON.stringify(got) !== JSON.stringify(item.findings)) {
    fail++; console.log("MISMATCH " + item.file);
    console.log("  cpython:", JSON.stringify(item.findings));
    console.log("  pyodide:", JSON.stringify(got));
  }
}
console.log(`web parity: ${expected.length - fail}/${expected.length} files match`);
process.exit(fail ? 1 : 0);
