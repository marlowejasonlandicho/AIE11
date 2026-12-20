// Printed page numbers ("xii", "47") for each page of a PDF, so citations match the book rather than
// the file's page positions (a cover and front matter usually push printed page 1 to file page 15-30).
//
// 1. The PDF's own page labels: what Acrobat/Preview show in their page box. Exact when present.
// 2. Otherwise, numbers printed in the header/footer band. Each page votes for an offset
//    (printed number - file position); if one offset clearly wins, it is applied to every page.
// 3. Otherwise no labels: the app falls back to "PDF page N".

const BAND = 0.12; // top and bottom 12% of the page count as header/footer
const ROMAN = /^[ivxlcdm]{1,6}$/i;

// "47", "Page 47", "47 | Chapter 3", "Chapter 3 · 47"
function numberIn(s) {
  const m =
    s.match(/^(?:page\s+)?(\d{1,4})$/i) ||
    s.match(/^(\d{1,4})\s*[|•·–—]/) ||
    s.match(/[|•·–—]\s*(\d{1,4})$/);
  return m ? Number(m[1]) : null;
}

// Reads every page once: its text, plus page-number candidates found in the header/footer band.
export async function readPages(pdf, onProgress) {
  const pages = [];
  for (let p = 1; p <= pdf.numPages; p++) {
    const page = await pdf.getPage(p);
    const { height } = page.getViewport({ scale: 1 });
    const content = await page.getTextContent();
    const text = content.items
      .map((i) => i.str)
      .join(" ")
      .replace(/\s+/g, " ")
      .trim();
    const marks = [];
    for (const item of content.items) {
      const y = item.transform?.[5];
      const s = (item.str || "").trim();
      if (y == null || !s || (y > height * BAND && y < height * (1 - BAND)))
        continue;
      const n = numberIn(s);
      if (n !== null) marks.push({ n });
      else if (ROMAN.test(s)) marks.push({ roman: s.toLowerCase() });
    }
    pages.push({ text, marks });
    onProgress?.(p / pdf.numPages);
  }
  return pages;
}

// Finds the one offset most pages agree on. Returns null when the evidence is weak or mixed.
export function inferLabels(pages) {
  const votes = new Map();
  pages.forEach((pg, i) => {
    const offsets = new Set(
      pg.marks.filter((m) => m.n != null).map((m) => m.n - (i + 1)),
    );
    for (const d of offsets) votes.set(d, (votes.get(d) || 0) + 1);
  });
  const ranked = [...votes].sort((a, b) => b[1] - a[1]);
  if (!ranked.length) return null;
  const [[offset, count], runnerUp] = ranked;
  if (count < Math.max(3, pages.length * 0.2)) return null; // too few pages show a number
  if (runnerUp && count < 2 * runnerUp[1]) return null; // no clear winner
  const labels = pages.map((pg, i) => {
    const n = i + 1 + offset;
    if (n >= 1) return String(n);
    // Front matter before printed page 1: use a roman numeral if one is printed, else unknown.
    return pg.marks.find((m) => m.roman)?.roman || "";
  });
  return { labels, offset };
}

// { labels: string[] (one per page, "" = unknown), source: "pdf" | "printed" | "none", offset? }
export async function pageLabels(pdf, pages) {
  let fromPdf = null;
  try {
    fromPdf = await pdf.getPageLabels();
  } catch {
    // malformed /PageLabels: ignore and try the printed numbers
  }
  // Labels that just repeat 1..N carry no information (some tools write them by default).
  const useful =
    fromPdf &&
    fromPdf.length === pages.length &&
    fromPdf.some(
      (l, i) => (l || "").trim() && (l || "").trim() !== String(i + 1),
    );
  if (useful)
    return { labels: fromPdf.map((l) => (l || "").trim()), source: "pdf" };
  const guessed = inferLabels(pages);
  if (guessed) return { ...guessed, source: "printed" };
  return { labels: pages.map(() => ""), source: "none" };
}
