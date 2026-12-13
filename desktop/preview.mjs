// Produce an offline, browser-only preview of the same built assets.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
const files = readdirSync("dist/assets");
const read = (file) => readFileSync("dist/assets/" + file);
const url = (file) =>
  "data:" +
  (file.endsWith(".svg") ? "image/svg+xml" : "font/woff2") +
  ";base64," +
  read(file).toString("base64");
const hash = (text) =>
  "'sha256-" + createHash("sha256").update(text).digest("base64") + "'";
let js = read(files.find((f) => f.endsWith(".js"))).toString();
let css = read(files.find((f) => f.endsWith(".css"))).toString();
for (const f of files.filter((f) => f.endsWith(".svg")))
  js = js.replaceAll(f, url(f));
for (const f of files.filter((f) => f.endsWith(".woff2")))
  css = css.replaceAll("./" + f, url(f));
if (/<\/script/i.test(js) || /<\/style/i.test(css))
  throw new Error("Unexpected closing tag");
const policy = `default-src 'none'; script-src ${hash(js)}; style-src ${hash(css)}; img-src data:; font-src data:; base-uri 'none'; form-action 'none'`;
const notices = [
  "@fontsource-variable/ibm-plex-sans",
  "@fontsource-variable/source-serif-4",
  "@fontsource-variable/space-grotesk",
  "@fontsource/barlow-condensed",
  "@fontsource/ibm-plex-mono",
  "react",
  "react-dom",
  "scheduler",
  "lucide-react",
  "@fontsource-variable/inter",
]
  .map(
    (pkg) =>
      pkg + "\n" + readFileSync("node_modules/" + pkg + "/LICENSE", "utf8"),
  )
  .join("\n")
  .replaceAll("--", "—");
writeFileSync(
  "AI-DevStation.html",
  `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="${policy}"><title>AI DevStation</title><style>${css}</style></head><body><div id="root"></div><script type="module">${js}</script><!--${notices}--></body></html>`,
);
