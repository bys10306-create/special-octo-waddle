// Copy the static frontend into dist/ so Tauri bundles only what it needs
// (and never node_modules or src-tauri).
import { cpSync, mkdirSync, rmSync } from "node:fs";

rmSync("dist", { recursive: true, force: true });
mkdirSync("dist", { recursive: true });
cpSync("index.html", "dist/index.html");
cpSync("src", "dist/src", { recursive: true });

console.log("frontend copied to dist/");
