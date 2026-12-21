import { useEffect, useRef, useState } from "react";
import * as pdfjs from "pdfjs-dist";
import workerSrc from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { pageLabels, readPages } from "./pages.js";
import { AnswerText } from "./markdown.jsx";

pdfjs.GlobalWorkerOptions.workerSrc = workerSrc;

const CHUNK = 1200;
const BATCH = 40;

// Empty by default: the API is on the same domain (Vercel Services in production, the Vite proxy in dev).
// Set VITE_API_URL only when the backend is deployed on its own domain.
const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

const getToken = () => {
  try {
    return localStorage.getItem("token") || "";
  } catch {
    return "";
  }
};

const send = async (method, url, body) => {
  const r = await fetch(API + url, {
    method,
    headers: {
      ...(body !== undefined && { "Content-Type": "application/json" }),
      Authorization: `Bearer ${getToken()}`,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (r.status === 401 && getToken()) {
    localStorage.removeItem("token");
    window.location.reload();
  }
  if (!r.ok)
    throw new Error(
      (await r.json().catch(() => ({}))).detail ||
        `Request failed (${r.status})`,
    );
  return r;
};
const request = async (method, url, body) =>
  (await send(method, url, body)).json();
const post = (url, body) => request("POST", url, body);

// POSTs and reads a newline-delimited JSON stream, calling onEvent for each event as it arrives.
// Resolves with the "result" event's data; rejects on an "error" event or if the stream ends early.
async function postStream(url, body, onEvent) {
  const r = await send("POST", url, body);
  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    const lines = buffer.split("\n");
    buffer = done ? "" : lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      if (event.type === "result") return event.data;
      if (event.type === "error") throw new Error(event.detail);
      onEvent(event);
    }
    if (done)
      throw new Error(
        "The connection closed before the answer arrived. Try again.",
      );
  }
}
const get = (url) => request("GET", url);

// Chapter start pages from the PDF's bookmarks, sorted by page. Top-level
// entries are used, plus the children of "Part ..." entries so books split into
// parts still get chapter names. Returns [] when the PDF has no outline.
async function getChapters(pdf) {
  let outline;
  try {
    outline = (await pdf.getOutline()) || [];
  } catch {
    return [];
  }
  const entries = [];
  for (const item of outline) {
    entries.push(item);
    if (/^part\b/i.test(item.title.trim())) entries.push(...(item.items || []));
  }
  const chapters = [];
  for (const item of entries) {
    try {
      const dest =
        typeof item.dest === "string"
          ? await pdf.getDestination(item.dest)
          : item.dest;
      if (!dest) continue;
      const ref = dest[0];
      const index = typeof ref === "number" ? ref : await pdf.getPageIndex(ref);
      const title = item.title.replace(/\s+/g, " ").trim();
      if (title) chapters.push({ page: index + 1, title });
    } catch {
      // skip bookmarks that point outside the document or use URLs
    }
  }
  return chapters.sort((a, b) => a.page - b.page);
}

const chapterAt = (chapters, page) => {
  let title = "";
  for (const c of chapters) {
    if (c.page > page) break;
    title = c.title;
  }
  return title;
};

const newUploadId = () =>
  crypto.randomUUID?.() ||
  `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;

export const PAGE_SOURCE = {
  pdf: "page numbers from the PDF’s page labels",
  printed: "page numbers read from the printed headers/footers",
  none: "no printed page numbers found, so citations use PDF page positions",
};

// PDFs are parsed in the browser so large books never hit Vercel's 4.5 MB request limit.
// Returns where the page numbers came from (a PAGE_SOURCE key).
async function ingestPdf(file, onProgress) {
  const pdf = await pdfjs.getDocument({ data: await file.arrayBuffer() })
    .promise;
  const chapters = await getChapters(pdf);
  const pages = await readPages(pdf, (f) => onProgress(f * 0.2));
  const { labels, source } = await pageLabels(pdf, pages);
  const uploadId = newUploadId();
  let batch = [];
  const flush = async () => {
    if (batch.length) {
      await post("/api/ingest", {
        file: file.name,
        upload_id: uploadId,
        chunks: batch,
      });
      batch = [];
    }
  };
  for (let p = 1; p <= pages.length; p++) {
    const { text } = pages[p - 1];
    const chapter = chapterAt(chapters, p); // outline entries point at file positions
    const label = labels[p - 1];
    for (let i = 0; i < text.length; i += CHUNK - 150) {
      batch.push({ page: p, label, chapter, text: text.slice(i, i + CHUNK) });
      if (batch.length >= BATCH) await flush();
    }
    onProgress(0.2 + (0.8 * p) / pages.length);
  }
  await flush();
  // Every batch landed: drop passages left over from an earlier upload of this book.
  await post("/api/books/finalize", { file: file.name, upload_id: uploadId });
  return source;
}

function Login({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const { token } = await post(`/api/${mode}`, { email, password });
      localStorage.setItem("token", token);
      onAuth();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="narrow">
      <header className="top">
        <h1>TL;DR Book Search App</h1>
      </header>
      <p className="sub">
        {mode === "login"
          ? "Sign in to search your library."
          : "Create your account."}
      </p>
      <form className="auth" onSubmit={submit}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email"
          aria-label="Email"
          autoComplete="email"
          required
        />
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password (8+ characters)"
          aria-label="Password"
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          required
        />
        <button>{mode === "login" ? "Sign in" : "Create account"}</button>
      </form>
      {error && <p className="err">{error}</p>}
      <button
        type="button"
        className="link"
        onClick={() => setMode(mode === "login" ? "register" : "login")}
      >
        {mode === "login"
          ? "Need an account? Create one"
          : "Have an account? Sign in"}
      </button>
    </main>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(!!getToken());
  if (!authed) return <Login onAuth={() => setAuthed(true)} />;
  return (
    <Library
      onLogout={() => {
        localStorage.removeItem("token");
        setAuthed(false);
      }}
    />
  );
}

function Answer({ data, onSearchWeb, onShowResult, onMarkIncorrect, busy }) {
  if (data.type === "web_approval") {
    return (
      <div className="turn">
        <div className="approval-actions">
          <button
            type="button"
            className="secondary"
            onClick={() => onShowResult(data.preview)}
            disabled={busy}
          >
            Show results
          </button>
          <button type="button" onClick={onSearchWeb} disabled={busy}>
            Search the web instead
          </button>
        </div>
      </div>
    );
  }
  if (data.type === "web_results") {
    return (
      <div className="turn">
        <p className="note">Web results for: {data.query}</p>
        {data.results.length ? (
          <div className="links">
            {data.results.map((result) => (
              <a
                key={result.url}
                href={result.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                {result.title}
                <span>{result.snippet}</span>
              </a>
            ))}
          </div>
        ) : (
          <p>No web results found.</p>
        )}
        <button
          type="button"
          className="link mark-incorrect"
          onClick={onMarkIncorrect}
          disabled={busy}
        >
          Mark Incorrect
        </button>
      </div>
    );
  }

  const c = data.check;
  return (
    <div className="turn">
      {data.type === "clarify" && (
        <p className="note">I need one more detail to search well.</p>
      )}
      {data.type === "answer" && c.mode === "direct" && (
        <p className="note">Answered from general knowledge, not your books.</p>
      )}
      {data.type === "answer" && c.mode === "books" && !c.verdict && (
        <p className="note">
          Not checked against the sources this time. Treat it with caution.
        </p>
      )}
      {c.verdict === "supported" && (
        <p className="ok">
          Checked against the sources
          {c.revised ? " and revised to remove unsupported claims" : ""}.
        </p>
      )}
      {c.verdict === "partly" && (
        <p className="note">
          Some claims may not be fully backed by the sources.
        </p>
      )}
      {c.verdict === "unsupported" && (
        <p className="note">
          I couldn’t verify this against your books. Treat it with caution.
        </p>
      )}
      {data.type === "answer" && (
        <button
          type="button"
          className="link mark-incorrect"
          onClick={onMarkIncorrect}
          disabled={busy}
        >
          Mark Incorrect
        </button>
      )}
      <AnswerText className="summary" text={data.text} />

      {c.unsupported.length > 0 && (
        <details>
          <summary>Claims I couldn’t verify</summary>
          <ul>
            {c.unsupported.map((u, i) => (
              <li key={i}>{u}</li>
            ))}
          </ul>
        </details>
      )}

      {data.sources.length > 0 && (
        <>
          <h2>Where to read more</h2>
          {data.sources.map((s) => (
            <div className={`src${s.kind === "web" ? " web" : ""}`} key={s.n}>
              {s.kind === "web" ? (
                <b>
                  [{s.n}] Web:{" "}
                  <a href={s.url} target="_blank" rel="noopener noreferrer">
                    {s.file}
                  </a>
                </b>
              ) : (
                <b>
                  [{s.n}] {s.file}
                  {s.chapter ? `, ${s.chapter}` : ""},{" "}
                  {s.label ? `page ${s.label}` : `PDF page ${s.page}`}
                </b>
              )}
              <small>{s.text.slice(0, 220)}…</small>
            </div>
          ))}
        </>
      )}

      {data.links.length > 0 && (
        <>
          <h2>Top links on the web</h2>
          <div className="links">
            {data.links.map((l) => (
              <a
                key={l.url}
                href={l.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                {l.title}
                <span>{l.snippet}</span>
              </a>
            ))}
          </div>
        </>
      )}

      <details>
        <summary>How I got this</summary>
        <ul>
          {c.steps.map((s, i) => (
            <li key={i}>{s}</li>
          ))}
        </ul>
      </details>
    </div>
  );
}

function groupConversation(turns) {
  const groups = [];
  for (const [index, turn] of turns.entries()) {
    const last = groups.at(-1);
    if (turn.role === "user" || !last || last.assistant) {
      groups.push({
        key: index,
        user: turn.role === "user" ? turn : null,
        assistant: turn.role === "assistant" ? turn : null,
        assistantIndex: turn.role === "assistant" ? index : null,
      });
    } else {
      last.assistant = turn;
      last.assistantIndex = index;
    }
  }
  return groups;
}

// Email from the session token, for display only (the server checks the token on every request).
const tokenEmail = () => {
  try {
    const part = getToken().split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(part)).sub || "";
  } catch {
    return "";
  }
};

function TopBar({ onSignOut, onSignOutEverywhere }) {
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);
  const email = tokenEmail();

  useEffect(() => {
    if (!open) return;
    const onClick = (e) => {
      if (!menuRef.current?.contains(e.target)) setOpen(false);
    };
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <nav className="topbar" aria-label="Account">
      <div className="topbar-inner">
        <span className="brand">
          TL;DR<span className="dot">.</span>
        </span>
        <div className="account" ref={menuRef}>
          <button
            type="button"
            className="account-btn"
            aria-haspopup="true"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            <span className="avatar" aria-hidden="true">
              {(email[0] || "?").toUpperCase()}
            </span>
            <span className="email">{email || "Account"}</span>
            <span className="caret" aria-hidden="true">
              ▾
            </span>
          </button>
          {open && (
            <div className="menu">
              {email && <p className="menu-email">Signed in as {email}</p>}
              <button type="button" onClick={onSignOut}>
                Sign out
              </button>
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  onSignOutEverywhere();
                }}
              >
                Sign out everywhere
              </button>
            </div>
          )}
        </div>
      </div>
    </nav>
  );
}

// Left sidebar. On narrow screens it collapses into a panel above the content (toggled by the heading).
function Books({ books, error, onDelete, onFiles, deleting, locked, progress, status }) {
  const [open, setOpen] = useState(false);
  const n = books ? books.length : 0;
  return (
    <aside
      className={`sidebar books${open ? " open" : ""}`}
      aria-labelledby="books-title"
    >
      <div className="books-heading">
        <h2 id="books-title">
          <button
            type="button"
            className="books-toggle"
            aria-expanded={open}
            aria-controls="books-list"
            onClick={() => setOpen(!open)}
          >
            Your books
            {n > 0 && <span className="count">{n}</span>}
            <span className="caret" aria-hidden="true">
              ▾
            </span>
          </button>
        </h2>
        <label
          className={`drop add-books${locked ? " disabled" : ""}`}
          title="Choose PDF books to index"
        >
          Add PDFs
          <input
            type="file"
            accept="application/pdf"
            multiple
            disabled={locked}
            onChange={onFiles}
          />
        </label>
      </div>
      {progress !== null && (
        <div className="bar">
          <i style={{ width: `${progress * 100}%` }} />
        </div>
      )}
      {status && <p className="sub upload-status">{status}</p>}
      <div id="books-list" className="books-body">
        {error && <p className="err">{error}</p>}
        {!books && !error && <p className="muted">Loading your books…</p>}
        {books && n === 0 && (
          <p className="muted">
            No books yet. Upload a PDF to start your library.
          </p>
        )}
        {n > 0 && (
          <ul>
            {books.map((b) => (
              <li key={b.file} title={b.file}>
                <span className="spine" aria-hidden="true" />
                <span className="info">
                  <span className="title">{b.file.replace(/\.pdf$/i, "")}</span>
                  <span className="meta">
                    {deleting === b.file
                      ? "Deleting…"
                      : `${b.passages.toLocaleString()} passage${b.passages === 1 ? "" : "s"}`}
                  </span>
                </span>
                <button
                  type="button"
                  className="book-del"
                  aria-label={`Delete ${b.file}`}
                  title={
                    locked
                      ? "Wait for the upload to finish"
                      : `Delete ${b.file}`
                  }
                  disabled={locked || deleting !== null}
                  onClick={() => onDelete(b.file)}
                >
                  <svg
                    viewBox="0 0 24 24"
                    width="16"
                    height="16"
                    aria-hidden="true"
                  >
                    <path
                      d="M9 3h6l1 2h4v2H4V5h4l1-2Zm-3 6h12l-1 12H7L6 9Zm4 2v8h2v-8h-2Zm4 0v8h2v-8h-2Z"
                      fill="currentColor"
                    />
                  </svg>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
}

function Library({ onLogout }) {
  const [progress, setProgress] = useState(null);
  const [status, setStatus] = useState("");
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState([]);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState([]); // steps streamed while the agent works
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [books, setBooks] = useState(null);
  const [booksError, setBooksError] = useState("");
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(null); // file name being deleted

  async function loadBooks() {
    try {
      setBooks((await get("/api/books")).books);
      setBooksError("");
    } catch (err) {
      setBooksError(`Couldn’t load your books: ${err.message}`);
    }
  }

  useEffect(() => {
    loadBooks();
  }, []);

  async function deleteBook(file) {
    if (
      !confirm(
        `Delete “${file}” from your library?\n\nThis permanently removes all of its passages and embeddings. ` +
          "New questions won’t use it. To get it back, upload the PDF again.",
      )
    )
      return;
    setDeleting(file);
    setBooksError("");
    try {
      const { deleted } = await post("/api/books/delete", { file });
      setStatus(`Deleted ${file} (${deleted.toLocaleString()} passages).`);
    } catch (err) {
      setBooksError(`Couldn’t delete ${file}: ${err.message}`);
    }
    setDeleting(null);
    loadBooks();
  }

  async function onFiles(e) {
    setError("");
    setUploading(true);
    for (const file of e.target.files) {
      try {
        setStatus(`Indexing ${file.name}…`);
        const source = await ingestPdf(file, setProgress);
        setStatus(`Indexed ${file.name}: ${PAGE_SOURCE[source]}.`);
      } catch (err) {
        setError(`${file.name}: ${err.message}`);
      }
    }
    setProgress(null);
    setUploading(false);
    e.target.value = "";
    loadBooks();
  }

  async function onSend(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    const userMessage = { role: "user", content: text };
    setTurns((current) => [...current, userMessage]);
    setInput("");
    setNotice("");
    await runChat(userMessage);
  }

  async function runChat(userMessage) {
    setBusy(true);
    setError("");
    setLive([]);
    try {
      const data = await postStream(
        "/api/chat",
        { messages: [{ role: userMessage.role, content: userMessage.content }] },
        (ev) => ev.type === "step" && setLive((steps) => [...steps, ev.text]),
      );
      setTurns((current) => [
        ...current,
        { role: "assistant", content: data.text, data },
      ]);
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  async function searchWebInstead() {
    if (busy) return;
    const pending = turns.at(-1);
    const question = turns
      .slice(0, -1)
      .filter((turn) => turn.role === "user")
      .at(-1)?.content;
    if (pending?.data?.type !== "web_approval" || !question) return;

    setBusy(true);
    setError("");
    try {
      const data = await post("/api/web-search", { query: question });
      setTurns([
        ...turns.slice(0, -1),
        {
          role: "assistant",
          content: `Web results for: ${data.query}`,
          data: { type: "web_results", ...data },
        },
      ]);
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  }

  function showBookResult(preview) {
    if (!preview || turns.at(-1)?.data?.type !== "web_approval") return;
    setTurns([
      ...turns.slice(0, -1),
      { role: "assistant", content: preview.text, data: preview },
    ]);
  }

  function markIncorrect(assistantIndex) {
    if (assistantIndex === null || assistantIndex === undefined) return;
    setTurns((current) =>
      current.filter((_, index) => index !== assistantIndex),
    );
    setNotice(
      "Marked incorrect. This answer was removed from the conversation.",
    );
  }

  const awaitingWebApproval = turns.at(-1)?.data?.type === "web_approval";
  const conversation = groupConversation(turns);

  async function signOutEverywhere() {
    if (!confirm("Sign out on every device, including this one?")) return;
    try {
      await post("/api/logout-all", {});
      onLogout();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <>
      <TopBar onSignOut={onLogout} onSignOutEverywhere={signOutEverywhere} />
      <div className="layout">
        <Books
          books={books}
          error={booksError}
          onDelete={deleteBook}
          onFiles={onFiles}
          deleting={deleting}
          locked={uploading}
          progress={progress}
          status={status}
        />
        <main>
          <header className="top">
            <h1>TL;DR Bookshelf Search</h1>
            <p className="sub">
              Ask about any topic across the books you have uploaded. Each
              question is answered independently; earlier turns aren’t sent as
              context.
            </p>
          </header>

          <section className="composer" aria-label="Ask your books">
            <form className="composer-form" onSubmit={onSend}>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  turns.length
                    ? "Ask another question"
                    : "e.g. how do B-tree indexes work?"
                }
                aria-label="Message"
                disabled={busy || awaitingWebApproval}
              />
              <button disabled={busy || awaitingWebApproval || !input.trim()}>
                Send
              </button>
            </form>
            {turns.length > 0 && (
              <button
                type="button"
                className="link"
                onClick={() => {
                  setTurns([]);
                  setNotice("");
                }}
              >
                Clear conversation
              </button>
            )}
          </section>

          <h2>Ask your books</h2>

          {busy && (
            <div className="live" role="status" aria-live="polite">
              <p className="live-title">
                <span className="spinner" aria-hidden="true" />
                {live.length ? "Working on it…" : "Thinking…"}
              </p>
              {live.length > 0 && (
                <ol>
                  {live.map((t, i) => (
                    <li key={i}>{t}</li>
                  ))}
                </ol>
              )}
            </div>
          )}
          {notice && (
            <p className="note" role="status">
              {notice}
            </p>
          )}
          {error && <p className="err">{error}</p>}

          {[...conversation].reverse().map((group) => (
            <div className="conversation-turn" key={group.key}>
              {group.user && <p className="ask">{group.user.content}</p>}
              {group.assistant && (
                <Answer
                  data={group.assistant.data}
                  onSearchWeb={searchWebInstead}
                  onShowResult={showBookResult}
                  onMarkIncorrect={() => markIncorrect(group.assistantIndex)}
                  busy={busy}
                />
              )}
            </div>
          ))}
        </main>
      </div>
    </>
  );
}
