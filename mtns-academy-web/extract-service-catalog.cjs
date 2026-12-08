const fs = require("fs");
const path = require("path");
const ts = require("typescript");

const root = __dirname;

function loadCatalog(file, exportName) {
  const source = fs.readFileSync(file, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2020
    }
  }).outputText;

  const mod = { exports: {} };
  new Function("exports", "require", "module", compiled)(
    mod.exports, require, mod
  );

  return mod.exports[exportName];
}

const data = {
  it: loadCatalog(path.join(root, "src/lib/it-services.ts"), "itServices"),
  rd: loadCatalog(path.join(root, "src/lib/rd-services.ts"), "rdServices")
};

if (data.it.length !== 10 || data.rd.length !== 19) {
  throw new Error(`Unexpected catalog count: IT=${data.it.length}, RD=${data.rd.length}`);
}

fs.writeFileSync(
  path.join(root, "service-catalog-seed.json"),
  JSON.stringify(data, null, 2),
  "utf8"
);

console.log(`Export successful: IT=${data.it.length}, RD=${data.rd.length}`);