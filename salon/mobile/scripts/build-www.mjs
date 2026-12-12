// Kopiuje aplikację ze strony (salon/public/app.html) do folderu www aplikacji mobilnej.
// AURELIA_API_URL: adres serwera salonu, np. https://rezerwacje.aurelia.pl/ (bez niego aplikacja działa w trybie podglądu)
// AURELIA_SITE_URL: adres strony salonu (linki „Strona salonu”, „Panel” w profilu)
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const pub = join(here, "..", "..", "public");
const www = join(here, "..", "www");
const withSlash = u => (u && !u.endsWith("/") ? u + "/" : u || "");
const api = withSlash(process.env.AURELIA_API_URL), site = withSlash(process.env.AURELIA_SITE_URL || api);

rmSync(www, { recursive: true, force: true });
mkdirSync(www, { recursive: true });
for (const f of ["shared.js", "api.js"]) cpSync(join(pub, f), join(www, f));
cpSync(join(pub, "icons"), join(www, "icons"), { recursive: true });
writeFileSync(join(www, "config.js"),
  `window.AURELIA_API = ${JSON.stringify(api)};\nwindow.AURELIA_SITE = ${JSON.stringify(site)};\n`);
const html = readFileSync(join(pub, "app.html"), "utf8")
  .replace('<script src="shared.js"></script>', '<script src="config.js"></script>\n<script src="shared.js"></script>')
  .replace(/<link rel="manifest"[^>]*>\n/, "");
if (!html.includes('src="config.js"')) throw new Error("app.html: nie znaleziono miejsca na config.js");
writeFileSync(join(www, "index.html"), html);
console.log(`www gotowe · serwer: ${api || "brak (tryb podglądu)"} · strona: ${site || "brak"}`);
