// Bundle the dashboard with esbuild 0.28. Usage: node build.mjs [srcDir] [outDir]
// esbuild strips TypeScript types without checking them.
import { build } from "esbuild";
import { copyFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const src = process.argv[2] ?? "src";
const out = process.argv[3] ?? "dist";
mkdirSync(out, { recursive: true });
await build({
  entryPoints: [join(src, "main.tsx")],
  bundle: true,
  outfile: join(out, "app.js"),
  jsx: "automatic",
  minify: true,
  define: { "process.env.NODE_ENV": '"production"' },
  logLevel: "error",
});
copyFileSync(join(src, "tokens.css"), join(out, "tokens.css"));
copyFileSync("index.html", join(out, "index.html"));
