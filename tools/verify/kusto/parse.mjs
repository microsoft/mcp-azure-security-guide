// Reads a JSON array of KQL queries on stdin and writes the syntax diagnostics of each query as JSON on stdout:
// [[{"line": 2, "severity": "Error", "message": "KS006: Missing expression"}], []]
// Semantic diagnostics are left out, because table and column names cannot be resolved without a database schema.
//
// Usage: node tools/verify/kusto/parse.mjs < queries.json, after npm ci in this folder.
// To change the pinned version, run npm install --omit-lockfile-registry-resolved so the lockfile names no registry.
import { createRequire } from "node:module";
import { text } from "node:stream/consumers";

const require = createRequire(import.meta.url);
require("@kusto/language-service-next/bridge.min.js");
require("@kusto/language-service-next/Kusto.Language.Bridge.min.js");

const queries = JSON.parse(await text(process.stdin));
const results = queries.map((query) => {
  const diagnostics = Kusto.Language.KustoCode.Parse(query).GetSyntaxDiagnostics();
  return Array.from({ length: diagnostics.Count }, (_, index) => {
    const diagnostic = diagnostics.getItem(index);
    return {
      line: query.slice(0, diagnostic.Start).split("\n").length,
      severity: diagnostic.Severity,
      message: `${diagnostic.Code}: ${diagnostic.Message}`,
    };
  });
});
process.stdout.write(JSON.stringify(results));
