import type { ReactElement } from "react";

/**
 * A deliberately small markdown renderer covering what agent-generated
 * reports actually use: headings, bold, paragraphs, lists (bulleted and
 * numbered), and "====" style divider lines. Not a full CommonMark
 * implementation — swap in `marked`/`react-markdown` if reports grow
 * more complex markdown features (tables, nested lists, etc).
 */
export function MarkdownRenderer({ content }: { content: string }) {
  const lines = content.trim().split("\n");
  const blocks: ReactElement[] = [];
  let listBuffer: string[] = [];

  const flushList = (key: string) => {
    if (listBuffer.length) {
      blocks.push(
        <ul key={key} className="list-disc pl-5 space-y-1 mb-4 text-[14.5px] text-text-secondary">
          {listBuffer.map((item, i) => (
            <li key={i} dangerouslySetInnerHTML={{ __html: inline(item) }} />
          ))}
        </ul>
      );
      listBuffer = [];
    }
  };

  lines.forEach((raw, i) => {
    const line = raw.trim();

    if (!line) {
      flushList(`ul-${i}`);
      return;
    }
    if (/^=+$/.test(line) || /^-{3,}$/.test(line)) {
      flushList(`ul-${i}`);
      blocks.push(<hr key={i} className="border-border my-5" />);
      return;
    }
    if (line.startsWith("### ")) {
      flushList(`ul-${i}`);
      blocks.push(
        <h4 key={i} className="text-[14px] font-semibold text-text-primary mt-5 mb-2">
          {line.slice(4)}
        </h4>
      );
    } else if (line.startsWith("## ")) {
      flushList(`ul-${i}`);
      blocks.push(
        <h3 key={i} className="text-[15px] font-semibold text-text-primary mt-5 mb-2">
          {line.slice(3)}
        </h3>
      );
    } else if (/^[A-Z0-9 ]{4,}$/.test(line) && line === line.toUpperCase() && !line.startsWith("-")) {
      // ALL-CAPS section labels some agent reports emit (e.g. "FINAL REPORT")
      flushList(`ul-${i}`);
      blocks.push(
        <h3 key={i} className="text-[13px] font-semibold text-text-primary uppercase tracking-wide mt-6 mb-2">
          {line}
        </h3>
      );
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      listBuffer.push(line.slice(2));
    } else if (/^\d+\.\s/.test(line)) {
      listBuffer.push(line.replace(/^\d+\.\s/, ""));
    } else {
      flushList(`ul-${i}`);
      blocks.push(
        <p
          key={i}
          className="text-[14.5px] text-text-secondary leading-relaxed mb-3"
          dangerouslySetInnerHTML={{ __html: inline(line) }}
        />
      );
    }
  });
  flushList("ul-end");

  return <div>{blocks}</div>;
}

function inline(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\*\*(.+?)\*\*/g, "<strong class='text-text-primary font-medium'>$1</strong>")
    .replace(/`(.+?)`/g, "<code class='text-accent bg-accent/10 rounded px-1 py-0.5 text-[13px]'>$1</code>");
}
