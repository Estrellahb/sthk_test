// Tiny offline bundler for the demo's single TSX entry and React's production runtime.
const fs = require("node:fs")
const path = require("node:path")
const ts = require("typescript")
const modules = {}
function include(name) {
  if (modules[name]) return
  const filename = name === "entry" ? path.join(__dirname, "page.tsx") : require.resolve(name)
  let source = fs.readFileSync(filename, "utf8")
  if (name === "entry") source = ts.transpileModule(source, {
    fileName: filename, compilerOptions: {
      target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.React,
    },
  }).outputText
  modules[name] = source.replace(/require\(["'](.+?)["']\)/g, (call, id) => {
    const resolved = id.startsWith(".") ? path.resolve(path.dirname(filename), id) : id
    if (!modules[resolved]) include(resolved)
    return 'require(' + JSON.stringify(resolved) + ')'
  })
}
include("entry")
const code = Object.entries(modules).map(([name, source]) =>
  JSON.stringify(name) + ':function(module,exports,require){\n' + source + '\n}').join(',\n')
fs.writeFileSync(path.join(__dirname,"page.js"),
  '(()=>{const process={env:{NODE_ENV:"production"}},' +
  'modules={' + code + '},cache={};function require(id){if(!cache[id]){' +
  'const m=cache[id]={exports:{}};modules[id](m,m.exports,require)}return cache[id].exports}require("entry")})();')
