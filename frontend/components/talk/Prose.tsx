"use client";

import { Fragment, useMemo } from "react";
import { Copy } from "lucide-react";
import { useToast } from "@/lib/hooks/useToast";
import { blocks, type Inline } from "@/lib/chat/markdown";

function Words({ parts }: { parts: Inline[] }) {
  return parts.map((p, i) =>
    p.kind === "code" ? (
      <code key={i} className="bg-sunk px-1.5 py-0.5 font-mono text-[0.88em]">
        {p.text}
      </code>
    ) : p.kind === "bold" ? (
      <strong key={i}>{p.text}</strong>
    ) : (
      <Fragment key={i}>{p.text}</Fragment>
    ),
  );
}

function Code({ text, language }: { text: string; language: string }) {
  const { toast } = useToast();
  return (
    <figure className="tone-sunk max-w-full">
      <figcaption className="label flex items-center justify-between gap-4 px-5 pt-3 text-mute">
        {language || "code"}
        <button
          onClick={() => navigator.clipboard?.writeText(text).then(() => toast("Copied."))}
          className="inline-flex min-h-9 items-center gap-1.5 text-ink-soft hover:text-ink"
        >
          <Copy size={14} aria-hidden /> Copy
        </button>
      </figcaption>
      <pre
        tabIndex={0}
        aria-label={`${language || "Code"} example`}
        className="overflow-x-auto px-5 pb-4 pt-1 font-mono text-[0.88em] leading-relaxed"
      >
        <code>{text}</code>
      </pre>
    </figure>
  );
}

/** Nova's words, set properly: prose at reading width, lists as lists, code as code. */
export function Prose({ text }: { text: string }) {
  const parts = useMemo(() => blocks(text), [text]);
  return (
    <div className="read flex flex-col gap-4">
      {parts.map((b, i) => {
        if (b.kind === "code") return <Code key={i} text={b.text} language={b.language} />;
        if (b.kind === "list") {
          const List = b.ordered ? "ol" : "ul";
          return (
            <List
              key={i}
              start={b.ordered ? b.start : undefined}
              className={`flex max-w-[62ch] flex-col gap-1.5 pl-6 ${b.ordered ? "list-decimal" : "list-disc"}`}
            >
              {b.items.map((item, n) => (
                <li key={n}>
                  <Words parts={item} />
                </li>
              ))}
            </List>
          );
        }
        return (
          <p key={i} className="max-w-[62ch]">
            {b.lines.map((line, n) => (
              <Fragment key={n}>
                {n > 0 && <br />}
                <Words parts={line} />
              </Fragment>
            ))}
          </p>
        );
      })}
    </div>
  );
}
