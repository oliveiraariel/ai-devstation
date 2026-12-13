import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
const data = execFileSync(
  "cargo",
  ["run", "--locked", "--quiet", "--example", "desktop_profiles"],
  { cwd: ".." },
);
writeFileSync("src/profiles.json", JSON.stringify(JSON.parse(data)));
