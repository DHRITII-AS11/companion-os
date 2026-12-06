import React from "react";
import { createRoot } from "react-dom/client";
import * as Babel from "@babel/standalone";

const mount = document.getElementById("root");
if (!mount) throw new Error("React preview mount element is missing");
const root = createRoot(mount);

const serialize = (value: unknown) => {
  if (typeof value === "string") return value;
  try { return JSON.stringify(value); } catch { return String(value); }
};
const report = (level: string, args: unknown[]) => {
  parent.postMessage({
    type: "companion-react-preview-console",
    level,
    message: args.map(serialize).join(" "),
  }, "*");
};

(["log", "info", "warn", "error", "debug", "table"] as const).forEach((level) => {
  const original = console[level].bind(console);
  console[level] = ((...args: unknown[]) => {
    original(...args);
    report(level, args);
  }) as typeof console[typeof level];
});
console.clear = () => parent.postMessage({ type: "companion-react-preview-console-clear" }, "*");
window.addEventListener("error", (event) => report("error", [`${event.message} (${event.lineno}:${event.colno})`]));
window.addEventListener("unhandledrejection", (event) => report("error", [event.reason?.stack || event.reason]));

function renderSource(source: string) {
  try {
    const compiled = Babel.transform(
      `${source}\n; if (!exports.default && typeof App !== "undefined") exports.default = App;`,
      { filename: "CompanionPreview.jsx", presets: [["env", { modules: "commonjs" }], "react"] },
    );
    const module = { exports: {} as any };
    const localRequire = (name: string) => {
      if (name === "react") return React;
      if (name === "react-dom/client") return { createRoot };
      throw new Error(`Preview import blocked: ${name}`);
    };
    const execute = new Function("React", "module", "exports", "require", compiled.code || "");
    execute(React, module, module.exports, localRequire);
    const Component = module.exports.default || module.exports.App || module.exports;
    if (typeof Component !== "function") {
      throw new Error("Export a default React component named App to render the preview.");
    }
    root.render(React.createElement(Component));
    report("info", ["React preview rendered in an isolated sandbox."]);
  } catch (error: any) {
    root.render(React.createElement("pre", { style: { color: "#b45353", whiteSpace: "pre-wrap", padding: 12 } }, error?.stack || error?.message || String(error)));
    report("error", [error?.stack || error?.message || String(error)]);
  }
}

window.addEventListener("message", (event: MessageEvent) => {
  if (event.source !== parent || event.data?.type !== "companion-react-preview") return;
  renderSource(String(event.data.code || ""));
});
parent.postMessage({ type: "companion-react-preview-ready" }, "*");
