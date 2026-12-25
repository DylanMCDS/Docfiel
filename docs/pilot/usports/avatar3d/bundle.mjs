// Uso: node bundle.mjs RUTA_USPORTS/web CARPETA_DE_SALIDA  (usa el vite y el three de USports, sin escribir en su repo)
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const [web, out] = process.argv.slice(2).map((p) => resolve(p));
const here = dirname(fileURLToPath(import.meta.url));
const { build } = await import(pathToFileURL(createRequire(`${web}/package.json`).resolve("vite")).href);
await build({
  configFile: false, root: here, logLevel: "warn", publicDir: false,
  resolve: { alias: [
    { find: /^@\//, replacement: `${web}/src/` },
    { find: /^three$/, replacement: `${web}/node_modules/three/build/three.module.js` },
    { find: /^three\/examples/, replacement: `${web}/node_modules/three/examples` },
  ] },
  build: { outDir: out, emptyOutDir: false, minify: false, lib: { entry: `${here}/entry.ts`, formats: ["iife"], name: "AV", fileName: () => "av.js" } },
});
