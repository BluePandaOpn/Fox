#!/usr/bin/env node
/**
 * Puente Node.js para Fox Shell.
 * Uso:
 *   node bridge/node_adapter.js version
 *   node bridge/node_adapter.js run ./archivo.js
 */

const { spawnSync } = require("node:child_process");

function printVersion() {
  console.log(process.version);
}

function runFile(target) {
  const child = spawnSync(process.execPath, [target], {
    stdio: "inherit",
  });
  process.exit(child.status ?? 1);
}

function main() {
  const [cmd, arg] = process.argv.slice(2);
  if (cmd === "version") {
    printVersion();
    return;
  }
  if (cmd === "run" && arg) {
    runFile(arg);
    return;
  }
  console.error("Uso: node_adapter.js <version|run> [file]");
  process.exit(1);
}

main();
