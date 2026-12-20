import ReactMarkdown from "react-markdown";
import remarkBreaks from "remark-breaks";
import remarkGfm from "remark-gfm";

// Decides how an answer is displayed, based on what the content looks like:
//   "json"     the whole reply is a JSON object/array -> pretty-printed code block
//   "code"     raw source code without ``` fences      -> code block with a language label
//   "markdown" everything else (prose, lists, headings, tables, fenced code) -> rendered Markdown
// Markdown is the default: plain prose renders as paragraphs, and single line breaks are kept.

const CODE_LINE = [
  /^\s*(def|class|import|from|return|async|await|elif|except|raise|yield|lambda)\b/, // Python
  /^\s*(const|let|var|function|export|interface|type|enum)\b/, // JS / TS
  /^\s*(public|private|protected|static|package|using|namespace|fn|func|impl|struct)\b/, // Java, C#, Rust, Go
  /^\s*#include\b|^\s*#!\//, // C, shebang
  /^\s*(if|for|while|switch|catch|try)\s*\(/, // C-style control flow
  /^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|WITH)\b.*/i, // SQL
  /^\s*(\$ |sudo |npm |pip |uv |git |docker |kubectl |curl )/, // shell
  /[;{}]\s*$|^\s*[}\])]/, // ends with ; { }  or starts by closing a block
  /^\s*(\/\/|\/\*|\*\/?|--\s)/, // comments
  /^\s*<\/?[a-zA-Z][\w-]*(\s[^>]*)?>/, // HTML / XML tags
  /^\s*[\w.$[\]"']+\s*(=|\+=|-=|=>|:=)\s*\S/, // assignment
  /^\s*[\w.]+\(.*\)\s*;?$/, // a bare call: foo(bar)
];
const PROSE_LINE = /^[A-Z][^;{}=<>]*[.!?:](\s|\[\d+\]|$)/; // a sentence

function guessLanguage(text) {
  if (/^\s*<\/?[a-zA-Z]/m.test(text)) return "html";
  if (/^\s*(def |class |import |from \w+ import)/m.test(text)) return "python";
  if (/^\s*(SELECT|INSERT|UPDATE|CREATE|WITH)\b/im.test(text)) return "sql";
  if (/^\s*(\$ |sudo |npm |pip |git |docker |kubectl |curl )/m.test(text))
    return "shell";
  if (/^\s*(const|let|function|export|interface)\b|=>/m.test(text))
    return "javascript";
  if (/^\s*(public|private|package)\b/m.test(text)) return "java";
  if (/^\s*(fn|impl|struct)\b/m.test(text)) return "rust";
  if (/^\s*func\b/m.test(text)) return "go";
  return "code";
}

export function detectFormat(text) {
  const t = (text || "").trim();
  if (!t) return { kind: "markdown" };
  if (/^[[{]/.test(t)) {
    try {
      return { kind: "json", body: JSON.stringify(JSON.parse(t), null, 2) };
    } catch {
      // not JSON; keep checking
    }
  }
  if (/^\s*(```|~~~)/m.test(t)) return { kind: "markdown" }; // fenced code is Markdown's job
  const lines = t.split("\n").filter((l) => l.trim());
  if (lines.length >= 3) {
    const code = lines.filter((l) => CODE_LINE.some((re) => re.test(l))).length;
    const prose = lines.filter((l) => PROSE_LINE.test(l.trim())).length;
    if (code / lines.length >= 0.6 && prose / lines.length < 0.25)
      return {
        kind: "code",
        lang: guessLanguage(t),
        body: text.replace(/^\n+|\s+$/g, ""),
      };
  }
  return { kind: "markdown" };
}

const components = {
  // Model output can echo web pages, so links never get to act on this page.
  a: ({ node, ...props }) => (
    <a {...props} target="_blank" rel="noopener noreferrer nofollow" />
  ),
};

// Raw HTML is never rendered (react-markdown's default; code blocks are plain text too), and images are
// dropped: an image URL written by the model (possibly prompted by a web page it read) would be fetched
// by the browser automatically.
export function AnswerText({ text, className = "" }) {
  const f = detectFormat(text);
  if (f.kind === "json" || f.kind === "code")
    return (
      <div className={`${className} md`} data-format={f.kind}>
        <pre data-lang={f.kind === "json" ? "json" : f.lang}>
          <code>{f.body}</code>
        </pre>
      </div>
    );
  return (
    <div className={`${className} md`} data-format="markdown">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkBreaks]}
        components={components}
        disallowedElements={["img"]}
        unwrapDisallowed
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
