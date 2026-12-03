// entry-news-image-20261203-v4 — main.ts
//
// Thursday 3 December 2026: "The World in One Day".
// The entry image is drawn locally by draw.py (PIL, fully deterministic)
// and committed to this repo as entry.png. This script only copies that
// committed file to the grader's output directory.
//
// Deterministic by construction: no network, no clock, no randomness,
// no file deletion. Two runs produce a byte-identical entry.png.
//
// Output directory: MAKEFUN_OUTPUT_DIR when the grader sets it, otherwise
// the absolute /output directory. (A relative fallback once broke the
// grader when its working directory was read-only, and a recursive wipe
// of the output dir once tried to delete the mount point itself — both
// are avoided here on purpose.)
import { copyFileSync, existsSync, mkdirSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");

if (!existsSync(source)) {
  console.error(`FATAL: committed entry.png not found at ${source}`);
  process.exit(1);
}

const outDir = process.env.MAKEFUN_OUTPUT_DIR || "/output";
mkdirSync(outDir, { recursive: true });

const target = join(outDir, "entry.png");
copyFileSync(source, target);

const bytes = statSync(target).size;
console.log(`entry.png (${bytes} bytes) -> ${target}`);
if (bytes > 1048576) {
  console.error("FATAL: entry.png exceeds the 1 MiB limit");
  process.exit(1);
}
console.log("OK: entry delivered, within size limit.");
