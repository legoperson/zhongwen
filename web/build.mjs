import { cp, mkdir, readFile, writeFile } from "node:fs/promises";

const root = new URL("../", import.meta.url);
const read = (name) => readFile(new URL(name, root), "utf8");
const [csv, definitions] = await Promise.all([read("fast45.csv"), read("english_meanings.json")]);

const characters = csv.replace(/^\uFEFF/, "").trim().split(/\r?\n/)
  .map((row) => row.split(",").map((value) => value.trim()))
  .filter((row) => row.every(Boolean)).flat();
const allowed = new Set(characters);
const words = Object.entries(JSON.parse(definitions))
  .filter(([word]) => [...word].length >= 2 && [...word].every((character) => allowed.has(character)));

if (!characters.length || !words.length || words.some(([, meaning]) => !meaning?.trim())) {
  throw new Error("The character list and English glossary must contain usable practice data.");
}

const output = new URL("dist/", root);
await mkdir(output, { recursive: true });
await Promise.all([
  ...["index.html", "app.js", "styles.css"].map((name) =>
    cp(new URL(name, import.meta.url), new URL(name, output))
  ),
  writeFile(new URL("practice.json", output), JSON.stringify({ characters, words })),
]);
console.log(`Prepared ${characters.length} character positions and ${words.length} words.`);
