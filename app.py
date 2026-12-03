# study-sheet-builderfrom io import BytesIO
import re
from flask import Flask, render_template_string, request, send_file
from weasyprint import HTML

app = Flask(__name__)

PAGE_HTML = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Study Sheet Builder</title>
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      max-width: 760px;
      margin: 24px auto;
      padding: 0 16px;
      background: #f3f4f6;
      color: #111827;
    }
    .card {
      background: #ffffff;
      padding: 22px;
      border-radius: 12px;
      box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
    }
    h1 { margin: 0 0 6px 0; font-size: 22px; }
    .sub { margin: 0 0 18px 0; color: #4b5563; font-size: 14px; }
    .row { display: flex; gap: 12px; flex-wrap: wrap; }
    .col { flex: 1; min-width: 200px; }
    label { display: block; font-weight: 600; margin-top: 12px; margin-bottom: 6px; font-size: 14px; }
    input, select, textarea {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid #d1d5db;
      border-radius: 8px;
      font-size: 14px;
      box-sizing: border-box;
      background: #fff;
    }
    textarea { min-height: 210px; line-height: 1.45; }
    .hint { font-size: 12px; color: #6b7280; margin-top: 4px; }
    .btn {
      margin-top: 18px;
      width: 100%;
      padding: 13px 16px;
      background: #111827;
      color: #ffffff;
      border: none;
      border-radius: 8px;
      font-size: 16px;
      font-weight: 700;
      cursor: pointer;
    }
    .btn:hover { background: #1f2937; }
    .btn:disabled { background: #6b7280; cursor: not-allowed; }
    #status { margin-top: 10px; font-size: 13px; color: #374151; min-height: 18px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Study Sheet PDF Builder</h1>
    <p class="sub">Paste your text—vocabularies, questions, or answer keys—and download a clean, auto-fitted PDF.</p>

    <form id="pdfForm">
      <div class="row">
        <div class="col">
          <label for="level">Level</label>
          <select id="level" name="level">
            <option value="Elementary">Elementary</option>
            <option value="Beginner">Beginner</option>
            <option value="Pre-Intermediate">Pre-Intermediate</option>
          </select>
        </div>
        <div class="col">
          <label for="fit_mode">Page Fit Mode</label>
          <select id="fit_mode" name="fit_mode">
            <option value="auto_one">Auto-fit to 1 page (2 pages if long)</option>
            <option value="force_one">Force onto 1 page</option>
            <option value="natural">Clean multi-page (no shrinking)</option>
          </select>
        </div>
      </div>

      <label for="title">Sheet Title</label>
      <input id="title" name="title" type="text" placeholder="e.g., 7C Happy New Year? — Vocabulary & Answers" required>

      <label for="raw_text">Paste Your Text Here</label>
      <textarea id="raw_text" name="raw_text" placeholder="Tip: You can use headings like Vocabulary:, Speaking Questions:, or Answer Keys:, or just paste lines directly.&#10;&#10;Vocabulary:&#10;celebration - a special event&#10;midnight - 12:00 at night&#10;&#10;Speaking:&#10;1. What did you do on New Year's Eve?&#10;&#10;Answers:&#10;drank&#10;bought" required></textarea>
      <div class="hint">Lines ending with ":" automatically start a clean category box.</div>

      <button id="downloadBtn" class="btn" type="submit">Download PDF</button>
      <div id="status"></div>
    </form>
  </div>

  <script>
    const form = document.getElementById("pdfForm");
    const btn = document.getElementById("downloadBtn");
    const statusEl = document.getElementById("status");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      btn.disabled = true;
      statusEl.textContent = "Building your PDF...";

      try {
        const formData = new FormData(form);
        const res = await fetch("/generate-pdf", { method: "POST", body: formData });
        if (!res.ok) {
          throw new Error("Could not generate PDF.");
        }

        const blob = await res.blob();
        const disposition = res.headers.get("Content-Disposition") || "";
        const match = disposition.match(/filename="?([^"]+)"?/i);
        const filename = match ? match[1] : "study_sheet.pdf";

        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);

        statusEl.textContent = "Downloaded " + filename;
      } catch (err) {
        statusEl.textContent = "Error: " + err.message;
      } finally {
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


def parse_sections(raw_text: str):
  sections = []
  current_title = "Study Content"
  current_items = []

  for raw_line in raw_text.splitlines():
    line = raw_line.strip()
    if not line:
      continue

    # Detect section headers like "Vocabulary:" or "## Vocabulary"
    header_match = re.match(r"^(?:#+\s*)?([A-Za-z][A-Za-z0-9 /&_-]{1,40}):$", line)
    if header_match:
      if current_items:
        sections.append((current_title, current_items))
      current_title = header_match.group(1).strip()
      current_items = []
    else:
      cleaned = re.sub(r"^[-*•]\s*", "", line)
      current_items.append(cleaned)

  if current_items:
    sections.append((current_title, current_items))

  return sections


def render_sheet_html(level: str, title: str, sections, font_pt: float, pad_px: int, compact: bool) -> str:
  section_blocks = []
  for sec_title, items in sections:
    lower = sec_title.lower()
    is_compact_grid = compact and any(k in lower for k in ("answer", "key", "vocab", "word", "verb"))

    if is_compact_grid:
      items_html = "".join(f"<div class='grid-item'>{item}</div>" for item in items)
      body_html = f"<div class='grid-box'>{items_html}</div>"
    else:
      items_html = "".join(f"<li>{item}</li>" for item in items)
      body_html = f"<ul class='list-box'>{items_html}</ul>"

    section_blocks.append(f"""
      <section class='sec'>
        <h2>{sec_title}</h2>
        {body_html}
      </section>
    """)

  sections_joined = "\n".join(section_blocks)
  return f"""
  <!doctype html>
  <html>
  <head>
    <meta charset="utf-8">
    <style>
      @page {{
        size: A4;
        margin: 10mm;
      }}
      body {{
        font-family: "DejaVu Sans", Arial, sans-serif;
        font-size: {font_pt}pt;
        line-height: 1.35;
        color: #111827;
        margin: 0;
        padding: 0;
      }}
      .header {{
        border-bottom: 2px solid #111827;
        padding-bottom: 6px;
        margin-bottom: {pad_px}px;
      }}
      .badge {{
        font-size: {max(7.5, font_pt - 1.5)}pt;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #4b5563;
        font-weight: 700;
      }}
      h1 {{
        margin: 2px 0 0 0;
        font-size: {font_pt + 5.5}pt;
        font-weight: 700;
      }}
      .sec {{
        margin-bottom: {pad_px}px;
        break-inside: avoid;
      }}
      h2 {{
        font-size: {font_pt + 1.5}pt;
        margin: 0 0 5px 0;
        padding-bottom: 2px;
        border-bottom: 1px solid #d1d5db;
        color: #111827;
      }}
      .list-box {{
        margin: 0;
        padding-left: 18px;
      }}
      .list-box li {{
        margin-bottom: 2px;
      }}
      .grid-box {{
        display: flex;
        flex-wrap: wrap;
        gap: 4px 6px;
      }}
      .grid-item {{
        background: #f9fafb;
        border: 1px solid #e5e7eb;
        border-radius: 4px;
        padding: 2px 7px;
        font-size: {max(7.5, font_pt - 0.8)}pt;
      }}
    </style>
  </head>
  <body>
    <div class="header">
      <div class="badge">{level}</div>
      <h1>{title}</h1>
    </div>
    {sections_joined}
  </body>
  </html>
  """


def build_fitted_pdf(level: str, title: str, raw_text: str, fit_mode: str) -> bytes:
  sections = parse_sections(raw_text)
  if not sections:
    sections = [("Notes", ["No text provided."])]

  if fit_mode == "natural":
    html_str = render_sheet_html(level, title, sections, font_pt=10.5, pad_px=12, compact=False)
    return HTML(string=html_str).write_pdf()

  # Try progressively tighter layouts so content fits 1 page when possible
  candidates = [
      (10.0, 10, True),
      (9.0, 8, True),
      (8.2, 6, True),
      (7.5, 5, True),
  ]

  last_pdf = None
  for font_pt, pad_px, compact in candidates:
    html_str = render_sheet_html(level, title, sections, font_pt=font_pt, pad_px=pad_px, compact=compact)
    doc = HTML(string=html_str).render()
    pdf_bytes = doc.write_pdf()
    last_pdf = pdf_bytes
    if len(doc.pages) <= 1:
      return pdf_bytes

  # If it's longer than 1 page (e.g., 2 pages), return clean readable layout
  if fit_mode == "force_one":
    return last_pdf

  clean_multi = render_sheet_html(level, title, sections, font_pt=9.5, pad_px=10, compact=True)
  return HTML(string=clean_multi).write_pdf()


@app.get("/")
def index():
  return render_template_string(PAGE_HTML)


@app.post("/generate-pdf")
def generate_pdf():
  level = request.form.get("level", "Elementary").strip()
  title = request.form.get("title", "Study Sheet").strip()
  raw_text = request.form.get("raw_text", "").strip()
  fit_mode = request.form.get("fit_mode", "auto_one").strip()

  pdf_bytes = build_fitted_pdf(level, title, raw_text, fit_mode)
  safe_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "study_sheet"

  return send_file(
      BytesIO(pdf_bytes),
      mimetype="application/pdf",
      as_attachment=True,
      download_name=f"{safe_slug}.pdf",
  )


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
