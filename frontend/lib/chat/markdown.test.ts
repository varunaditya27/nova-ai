import { describe, expect, it } from "vitest";
import { blocks, inline } from "./markdown";

const plain = (text: string) => [{ kind: "text", text }];

describe("what Nova writes", () => {
  it("keeps code exactly, spaces and all", () => {
    const got = blocks("Try this:\n\n```python\nif x:\n    y = 1\n```\nDone.");
    expect(got).toEqual([
      { kind: "paragraph", lines: [plain("Try this:")] },
      { kind: "code", language: "python", text: "if x:\n    y = 1" },
      { kind: "paragraph", lines: [plain("Done.")] },
    ]);
  });
  it("shows an unfinished code block while it is still arriving", () => {
    expect(blocks("```\nlet a")).toEqual([{ kind: "code", language: "", text: "let a" }]);
  });
  it("reads lists, and separates them from the words around", () => {
    const got = blocks("Two ways:\n1. One\n2. Two\nPick one.");
    expect(got.map((b) => b.kind)).toEqual(["paragraph", "list", "paragraph"]);
    expect(got[1]).toMatchObject({ ordered: true, start: 1, items: [plain("One"), plain("Two")] });
  });
  it("breaks paragraphs on blank lines and keeps single line breaks", () => {
    expect(blocks("a\nb\n\n\nc")).toEqual([
      { kind: "paragraph", lines: [plain("a"), plain("b")] },
      { kind: "paragraph", lines: [plain("c")] },
    ]);
  });
  it("marks bold and inline code, and leaves a lone asterisk alone", () => {
    expect(inline("use `a*b` for **real**, 2 * 3")).toEqual([
      { kind: "text", text: "use " },
      { kind: "code", text: "a*b" },
      { kind: "text", text: " for " },
      { kind: "bold", text: "real" },
      { kind: "text", text: ", 2 * 3" },
    ]);
  });
  it("never turns her words into markup", () => {
    expect(blocks("<img src=x onerror=alert(1)>")).toEqual([
      { kind: "paragraph", lines: [plain("<img src=x onerror=alert(1)>")] },
    ]);
  });
});
