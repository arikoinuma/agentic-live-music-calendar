/**
 * T8 and T11: a source scan over every `.tsx` file under `app/` (Beta3-D11, source scan plus rendered-page scan).
 *
 * It fails when a link, button, form or control has no `data-track`, when a component from `@repo/ui` has not been
 * classified here as tracked or not, when a `data-track` value is not in `TRACK_NAMES`, and when a file other than
 * lib/analytics/service.ts names the analytics vendor. Reading the source covers states no test renders (error,
 * not-found, the gate) and any new page without being told about it. e2e/analytics-coverage.spec.ts covers what a
 * library renders, which the source cannot show.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";
import { describe, expect, it } from "vitest";
import { TRACK_NAMES, type TrackName } from "./events";

const APP_ROOT = fileURLToPath(new URL("../../", import.meta.url));

// Every `@repo/ui` export the app may import, and how it is tracked. A new one fails the scan until it is added:
// "tracked" needs `data-track`, "removeProps" needs it inside `removeProps`, "passive" cannot be interacted with.
const UI: Record<string, "tracked" | "removeProps" | "passive"> = {
  Combobox: "passive",
  ComboboxChip: "removeProps",
  ComboboxChips: "passive",
  ComboboxChipsInput: "tracked",
  ComboboxContent: "passive",
  ComboboxEmpty: "passive",
  ComboboxItem: "tracked",
  ComboboxList: "passive",
  ComboboxValue: "passive",
  useComboboxAnchor: "passive",
  Select: "passive",
  SelectContent: "passive",
  SelectItem: "tracked",
  SelectTrigger: "tracked",
  SelectValue: "passive",
};
const INTERACTIVE = new Set(["a", "Link", "Form", "button", "form", "summary", "select", "textarea", "input"]);

// Next's own link and form, whatever a file calls them on import.
const NEXT_CONTROLS: Record<string, string> = { "next/link": "Link", "next/form": "Form" };

// Which id each name must carry (the plan's vocabulary table), so a count per venue or artist cannot go quietly
// wrong (Beta3-CR1-2). "either" is the website link, which is a venue's or an artist's. The filter pickers' names
// are not literals in the source; filter-header.test.tsx checks their ids.
const REQUIRED_ID: Partial<Record<TrackName, "venue" | "artist" | "either">> = {
  "venue-link": "venue",
  "artist-link": "artist",
  "show-link": "venue",
  "source-link": "venue",
  "map-link": "venue",
  "website-link": "either",
  "venue-calendar-link": "venue",
  "phone-link": "venue",
  "email-link": "venue",
  "window-earlier": "venue",
  "window-later": "venue",
  "window-reset": "venue",
  "open-in-calendar": "venue",
};

// Every string written inside an attribute's value: the value itself, or one inside braces. A computed name such as
// `tracking.input` has none, and is held to `TRACK_NAMES` by its type instead.
function literals(node: ts.Node): string[] {
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) return [node.text];
  return node.getChildren().flatMap(literals);
}

/** The problems in one file's source. Exported shape is a list of sentences, so a failure says what to fix. */
function scan(source: string, name = "sample.tsx"): string[] {
  const file = ts.createSourceFile(name, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const problems: string[] = [];
  const uiNames = new Map<string, string>(); // local name -> exported name
  const nextNames = new Map<string, string>(); // local name -> "Link" or "Form"

  const visit = (node: ts.Node) => {
    if (ts.isImportDeclaration(node)) {
      const control = NEXT_CONTROLS[(node.moduleSpecifier as ts.StringLiteral).text];
      const local = node.importClause?.name?.text;
      if (control && local) nextNames.set(local, control);
    }
    if (ts.isImportDeclaration(node) && (node.moduleSpecifier as ts.StringLiteral).text.startsWith("@repo/ui")) {
      const bindings = node.importClause?.namedBindings;
      if (node.importClause?.name || !bindings || !ts.isNamedImports(bindings)) {
        problems.push(`${name}: import from @repo/ui by name, so each component can be classified`);
      } else {
        for (const element of bindings.elements) {
          const exported = (element.propertyName ?? element.name).text;
          uiNames.set(element.name.text, exported);
          if (!element.isTypeOnly && !(exported in UI)) problems.push(`${name}: ${exported} is not classified`);
        }
      }
    }
    if (ts.isJsxAttribute(node) && node.name.getText() === "data-track") {
      if (!node.initializer) problems.push(`${name}: data-track has no name`);
      for (const value of node.initializer ? literals(node.initializer) : []) {
        if (!TRACK_NAMES.includes(value as TrackName)) problems.push(`${name}: "${value}" is not in TRACK_NAMES`);
      }
    }
    if (ts.isJsxOpeningElement(node) || ts.isJsxSelfClosingElement(node)) check(node);
    ts.forEachChild(node, visit);
  };

  const check = (node: ts.JsxOpeningElement | ts.JsxSelfClosingElement) => {
    const tag = node.tagName.getText();
    const attributes = node.attributes.properties.filter(ts.isJsxAttribute);
    const attribute = (wanted: string) => attributes.find((a) => a.name.getText() === wanted);
    const type = attribute("type")?.initializer?.getText();
    if (tag === "input" && (type === '"hidden"' || type === '"password"')) return;

    const kind = UI[uiNames.get(tag) ?? ""];
    const line = `${name}:${file.getLineAndCharacterOfPosition(node.getStart()).line + 1} <${tag}>`;
    if (kind === "removeProps") {
      if (!attribute("removeProps")?.initializer?.getText().includes('"data-track"')) {
        problems.push(`${line} needs data-track in removeProps`);
      }
    } else if (
      (INTERACTIVE.has(nextNames.get(tag) ?? tag) || kind === "tracked" || attribute("onClick")) &&
      !attribute("data-track")
    ) {
      problems.push(`${line} needs data-track`);
    }

    const initializer = attribute("data-track")?.initializer;
    const needs = initializer && ts.isStringLiteral(initializer) && REQUIRED_ID[initializer.text as TrackName];
    const carries = (kind: string) => attribute(`data-track-${kind}`) !== undefined;
    if (needs && !(needs === "either" ? carries("venue") || carries("artist") : carries(needs))) {
      problems.push(`${line} needs its ${needs === "either" ? "venue or artist" : needs} id`);
    }
    // An id goes with the name the dashboard will show for it.
    for (const kind of ["venue", "artist"]) {
      if (carries(kind) && !carries(`${kind}-name`)) problems.push(`${line} needs its ${kind} name`);
    }
  };

  visit(file);
  return problems;
}

// Every source file under a directory, tests left out.
const sources = (directory: string) =>
  readdirSync(join(APP_ROOT, directory), { recursive: true, encoding: "utf8" })
    .filter((path) => /\.tsx?$/.test(path) && !/\.test\.tsx?$/.test(path))
    .map((path) => join(APP_ROOT, directory, path));

// --- T8: everything interactive is tracked --------------------------------------

describe("the source scan", () => {
  it("finds no untracked element in app/", () => {
    // Proves (Req-ANL-2): every clickable element in the source is marked.
    const files = sources("app").filter((path) => path.endsWith(".tsx"));
    expect(files.length).toBeGreaterThan(10);
    expect(files.flatMap((path) => scan(readFileSync(path, "utf8"), relative(APP_ROOT, path)))).toEqual([]);
  });

  it.each([
    ["a link", `<Link href="/x">x</Link>`],
    ["a plain anchor", `<a href="/x">x</a>`],
    ["a click handler on a div", `<div onClick={go}>x</div>`],
    ["a text input", `<input type="text" />`],
    ["a misspelled name", `<a data-track="venue-lnik">x</a>`],
    ["an unclassified library control", `import { Button } from "@repo/ui/components/button"; <p />`],
    [
      "a chip with an untracked remove button",
      `import { ComboboxChip } from "@repo/ui/components/combobox"; <ComboboxChip />`,
    ],
    ["a misspelled name in braces", `<a data-track={"nav-statsu"}>x</a>`],
    ["a name with no value", `<a data-track>x</a>`],
    ["a renamed Link", `import NextLink from "next/link"; <NextLink href="/x">x</NextLink>`],
    ["a Next form", `import Form from "next/form"; <Form action="/x" />`],
    ["a venue's link with no venue id", `<a data-track="source-link">x</a>`],
    ["an artist's link with no artist id", `<a data-track="artist-link" data-track-venue={id} data-track-venue-name={n}>x</a>`],
    ["a website link that says whose it is not", `<a data-track="website-link">x</a>`],
    ["a venue id with no name", `<a data-track="venue-link" data-track-venue={id}>x</a>`],
    ["an artist id with no name", `<a data-track="artist-link" data-track-artist={id}>x</a>`],
  ])("catches %s", (_what, sample) => {
    // Proves: the scanner is not passing by matching nothing.
    expect(scan(sample)).toHaveLength(1);
  });
});

// --- T11: one module names the service (Beta3-D7) -------------------------------

describe("the vendor's name", () => {
  it("appears in no file but lib/analytics/service.ts", () => {
    // Proves: changing service means changing one file.
    const naming = [...sources("app"), ...sources("lib")]
      .filter((path) => /umami/i.test(readFileSync(path, "utf8")))
      .map((path) => relative(APP_ROOT, path));
    expect(naming).toEqual([join("lib", "analytics", "service.ts")]);
  });
});
