/**
 * Just enough Markdown for what Nova writes: paragraphs, lists, bold, and code. Everything else is
 * shown as she typed it. Returns data, never HTML, so nothing she writes can become markup.
 */
export type Inline = { kind: "text" | "bold" | "code"; text: string };
export type Block =
  | { kind: "code"; text: string; language: string }
  | { kind: "paragraph"; lines: Inline[][] }
  | { kind: "list"; ordered: boolean; start: number; items: Inline[][] };

const FENCE = /^```(\S*)\s*$/;
const ITEM = /^\s*(?:([-*•])|(\d+)[.)])\s+(.*)$/;

export function inline(text: string): Inline[] {
  const out: Inline[] = [];
  const mark = /`([^`\n]+)`|\*\*(.+?)\*\*/g;
  let from = 0;
  for (const m of text.matchAll(mark)) {
    if (m.index > from) out.push({ kind: "text", text: text.slice(from, m.index) });
    out.push(m[1] !== undefined ? { kind: "code", text: m[1] } : { kind: "bold", text: m[2] });
    from = m.index + m[0].length;
  }
  if (from < text.length) out.push({ kind: "text", text: text.slice(from) });
  return out;
}

export function blocks(source: string): Block[] {
  const out: Block[] = [];
  const lines = source.split("\n");
  for (let i = 0; i < lines.length; i++) {
    const fence = FENCE.exec(lines[i].trim());
    if (fence) {
      const code: string[] = [];
      for (i++; i < lines.length && lines[i].trim() !== "```"; i++) code.push(lines[i]);
      out.push({ kind: "code", language: fence[1], text: code.join("\n") });
      continue;
    }
    if (!lines[i].trim()) {
      const last = out.at(-1);
      if (last?.kind === "paragraph") out.push({ kind: "paragraph", lines: [] });
      continue;
    }
    const item = ITEM.exec(lines[i]);
    const last = out.at(-1);
    if (item) {
      const ordered = item[2] !== undefined;
      if (last?.kind === "list" && last.ordered === ordered) last.items.push(inline(item[3]));
      else out.push({ kind: "list", ordered, start: Number(item[2] ?? 1), items: [inline(item[3])] });
    } else if (last?.kind === "paragraph") last.lines.push(inline(lines[i]));
    else out.push({ kind: "paragraph", lines: [inline(lines[i])] });
  }
  return out.filter((b) => b.kind !== "paragraph" || b.lines.length > 0);
}
