from io import BytesIO
import re
from flask import Flask, Response, render_template_string, request
from fpdf import FPDF

app = Flask(__name__)

PAGE_HTML = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Study Sheet PDF Builder</title>
  <style>
    :root {
      --bg: #eef2f7;
      --card: #ffffff;
      --ink: #0f172a;
      --muted: #475569;
      --accent: #1d4ed8;
      --accent-dark: #1e3a8a;
      --border: #cbd5e1;
      --soft: #f8fafc;
    }
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      margin: 0;
      padding: 20px 14px 40px;
      background: linear-gradient(160deg, #e2e8f0 0%, #f1f5f9 55%, #dbeafe 100%);
      color: var(--ink);
      min-height: 100vh;
    }
    .wrap {
      max-width: 780px;
      margin: 0 auto;
    }
    .hero {
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #fff;
      padding: 22px 24px;
      border-radius: 16px 16px 0 0;
      border-bottom: 4px solid #38bdf8;
    }
    .hero-tag {
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 1px;
      text-transform: uppercase;
      background: rgba(255,255,255,0.14);
      padding: 4px 10px;
      border-radius: 999px;
      margin-bottom: 8px;
    }
    .hero h1 {
      margin: 0 0 6px 0;
      font-size: 24px;
      letter-spacing: -0.2px;
    }
    .hero p {
      margin: 0;
      color: #dbeafe;
      font-size: 14px;
      line-height: 1.45;
    }
    .card {
      background: var(--card);
      padding: 22px 24px 26px;
      border-radius: 0 0 16px 16px;
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.10);
      border: 1px solid #e2e8f0;
      border-top: none;
    }
    .row {
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }
    .col {
      flex: 1;
      min-width: 210px;
    }
    label {
      display: block;
      font-weight: 700;
      margin-top: 14px;
      margin-bottom: 6px;
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.4px;
      color: #334155;
    }
    input, select, textarea {
      width: 100%;
      padding: 11px 13px;
      border: 1.5px solid var(--border);
      border-radius: 10px;
      font-size: 14px;
      background: var(--soft);
      color: var(--ink);
      transition: border-color 0.15s, box-shadow 0.15s, background 0.15s;
    }
    input:focus, select:focus, textarea:focus {
      outline: none;
      border-color: var(--accent);
      background: #ffffff;
      box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.14);
    }
    textarea {
      min-height: 220px;
      line-height: 1.5;
      resize: vertical;
    }
    .hint {
      font-size: 12px;
      color: var(--muted);
      margin-top: 6px;
      line-height: 1.4;
    }
    .btn {
      margin-top: 20px;
      width: 100%;
      padding: 14px 18px;
      background: linear-gradient(135deg, #1d4ed8 0%, #0f172a 100%);
      color: #ffffff;
      border: none;
      border-radius: 11px;
      font-size: 16px;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 6px 16px rgba(29, 78, 216, 0.25);
    }
    .btn:hover {
      background: linear-gradient(135deg, #1e40af 0%, #020617 100%);
    }
    .btn:disabled {
      opacity: 0.65;
      cursor: not-allowed;
    }
    #status {
      margin-top: 12px;
      font-size: 13px;
      font-weight: 600;
      color: #1e3a8a;
      min-height: 20px;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="hero-tag">Single &amp; Multi-Page PDF Studio</div>
      <h1>Study Sheet PDF Builder</h1>
      <p>Paste your text into categories—Vocabulary, Speaking, Reading, or Answer Keys—and automatically download a sharp, styled PDF.</p>
    </div>

    <div class="card">
      <form id="pdfForm" method="POST" action="/generate-pdf">
        <div class="row">
          <div class="col">
            <label for="level">Level</label>
            <select id="level" name="level">
              <option value="Beginner">Beginner</option>
              <option value="Elementary" selected>Elementary</option>
              <option value="Pre-Intermediate">Pre-Intermediate</option>
            </select>
          </div>
          <div class="col">
            <label for="fit_mode">Page Fit Mode</label>
            <select id="fit_mode" name="fit_mode">
              <option value="auto_one" selected>Smart Fit (1 page if it fits, 2+ if long)</option>
              <option value="force_one">Compact 1-Page Fit</option>
              <option value="natural">Spacious Multi-Page</option>
            </select>
          </div>
        </div>

        <label for="title">Sheet Title</label>
        <input id="title" name="title" type="text" placeholder="e.g., 8A Travel & Decisions — Vocabulary & Reading" required>

        <label for="raw_text">Paste Your Text Here</label>
        <textarea id="raw_text" name="raw_text" placeholder="Vocabulary:&#10;destination - the place where someone is going&#10;&#10;Speaking Questions:&#10;1. Where do you want to travel next?&#10;&#10;Reading:&#10;Last month, Samira planned a short trip..." required></textarea>
        <div class="hint">
          Use category headers ending with <strong>:</strong> (such as <code>Vocabulary:</code>, <code>Speaking:</code>, <code>Reading:</code>, <code>Answers:</code>) to place items into styled category boxes.
        </div>

        <button id="downloadBtn" class="btn" type="submit">Download PDF Automatically</button>
        <div id="status"></div>
      </form>
    </div>
  </div>

  <script>
    const form = document.getElementById("pdfForm");
    const btn = document.getElementById("downloadBtn");
    const statusEl = document.getElementById("status");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      btn.disabled = true;
      statusEl.textContent = "Generating and starting automatic download...";

      try {
        const formData = new FormData(form);
        const res = await fetch("/generate-pdf", {
          method: "POST",
          body: formData
        });

        if (!res.ok) {
          const msg = await res.text();
          throw new Error(msg || "Could not generate PDF.");
        }

        const blob = await res.blob();
        const pdfBlob = new Blob([blob], { type: "application/octet-stream" });
        const disposition = res.headers.get("Content-Disposition") || "";
        const match = disposition.match(/filename="?([^";]+)"?/i);
        const filename = match ? match[1] : "study_sheet.pdf";

        const blobUrl = window.URL.createObjectURL(pdfBlob);
        const link = document.createElement("a");
        link.href = blobUrl;
        link.download = filename;
        link.rel = "noopener";
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => window.URL.revokeObjectURL(blobUrl), 4000);

        statusEl.textContent = "Download started: " + filename;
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


def clean_pdf_text(text: str) -> str:
  replacements = {
      "\u2014": "-",
      "\u2013": "-",
      "\u2019": "'",
      "\u2018": "'",
      "\u201c": '"',
      "\u201d": '"',
      "\u2022": "-",
      "\u00a0": " ",
  }
  for k, v in replacements.items():
    text = text.replace(k, v)
  return text.encode("latin-1", errors="replace").decode("latin-1")


def category_palette(sec_title: str):
  low = sec_title.lower()
  if any(k in low for k in ("vocab", "word", "phrase", "lexis", "term")):
    # Royal indigo accent + soft ice tint
    return ((30, 64, 175), (239, 246, 255), (191, 219, 254))
  if any(k in low for k in ("speak", "question", "discuss", "prompt", "task")):
    # Teal accent + soft mint tint
    return ((15, 118, 110), (240, 253, 250), (153, 246, 228))
  if any(k in low for k in ("read", "story", "text", "passage", "article")):
    # Amber/bronze accent + warm cream tint
    return ((180, 83, 9), (255, 251, 235), (253, 230, 138))
  if any(k in low for k in ("answer", "key", "solution", "grammar")):
    # Slate/violet accent + soft lavender tint
    return ((109, 40, 217), (245, 243, 255), (221, 214, 254))
  # Default category style
  return ((15, 23, 42), (248, 250, 252), (226, 232, 240))


def parse_sections(raw_text: str):
  sections = []
  current_title = "Study Notes"
  current_items = []

  for raw_line in raw_text.splitlines():
    line = raw_line.strip()
    if not line:
      continue

    header_match = re.match(r"^(?:#+\s*)?([A-Za-z][A-Za-z0-9 /&_-]{1,45}):$", line)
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


class StyledSheetPDF(FPDF):
  def __init__(self, level_label: str, sheet_title: str):
    super().__init__(orientation="P", unit="mm", format="A4")
    self.level_label = clean_pdf_text(level_label.upper())
    self.sheet_title = clean_pdf_text(sheet_title)
    self.set_auto_page_break(auto=True, margin=12)

  def footer(self):
    self.set_y(-8)
    self.set_font("Helvetica", style="I", size=7.5)
    self.set_text_color(120, 130, 145)
    self.cell(
        0,
        4,
        clean_pdf_text(f"{self.level_label} | {self.sheet_title} — Page {self.page_no()}"),
        align="R",
    )


def render_fpdf_bytes(level: str, title: str, sections, font_pt: float, line_h: float, sec_gap: float):
  pdf = StyledSheetPDF(level, title)
  pdf.add_page()

  usable_w = pdf.w - pdf.l_margin - pdf.r_margin
  x0 = pdf.l_margin

  # Decorative top header banner
  banner_h = max(14.0, line_h * 2.7 + 5.0)
  y_top = pdf.get_y()
  pdf.set_fill_color(15, 23, 42)
  pdf.rect(x0, y_top, usable_w, banner_h, style="F")
  pdf.set_fill_color(56, 189, 248)
  pdf.rect(x0, y_top + banner_h - 1.2, usable_w, 1.2, style="F")

  pdf.set_xy(x0 + 3.5, y_top + 1.8)
  pdf.set_font("Helvetica", style="B", size=max(7.2, font_pt - 1.8))
  pdf.set_text_color(125, 211, 252)
  pdf.cell(usable_w - 7, 4.0, clean_pdf_text(level.upper()), ln=1)

  pdf.set_x(x0 + 3.5)
  pdf.set_font("Helvetica", style="B", size=font_pt + 4.5)
  pdf.set_text_color(255, 255, 255)
  pdf.multi_cell(usable_w - 7, line_h + 1.4, clean_pdf_text(title))

  pdf.set_y(y_top + banner_h + sec_gap)

  # Category cards
  for sec_title, items in sections:
    accent_rgb, fill_rgb, border_rgb = category_palette(sec_title)
    safe_sec_title = clean_pdf_text(sec_title)
    safe_items = [clean_pdf_text(it) for it in items]

    # Measure height first so we can draw a clean framed category block
    header_h = max(6.2, line_h + 2.2)
    body_h = 0.0
    for it in safe_items:
      # Estimate wrapped line count
      chars_per_line = max(25, int((usable_w - 10) / max(1.6, font_pt * 0.21)))
      wrapped_lines = max(1, (len(it) + chars_per_line - 1) // chars_per_line)
      body_h += wrapped_lines * line_h + 0.8

    box_h = header_h + body_h + 3.2

    # Start a new page if the category header + first line won't fit comfortably
    if pdf.get_y() + header_h + line_h > pdf.h - pdf.b_margin:
      pdf.add_page()

    y_box = pdf.get_y()
    max_avail_h = (pdf.h - pdf.b_margin) - y_box
    draw_h = min(box_h, max_avail_h)

    # Soft tinted category card + left accent bar + border
    pdf.set_fill_color(*fill_rgb)
    pdf.set_draw_color(*border_rgb)
    pdf.set_line_width(0.35)
    pdf.rect(x0, y_box, usable_w, draw_h, style="DF")

    pdf.set_fill_color(*accent_rgb)
    pdf.rect(x0, y_box, 1.8, draw_h, style="F")

    # Category title
    pdf.set_xy(x0 + 4.0, y_box + 1.3)
    pdf.set_font("Helvetica", style="B", size=font_pt + 1.2)
    pdf.set_text_color(*accent_rgb)
    pdf.cell(usable_w - 6.0, header_h - 1.5, safe_sec_title, ln=1)

    # Category items
    pdf.set_font("Helvetica", style="", size=font_pt)
    pdf.set_text_color(20, 28, 45)
    y_cur = y_box + header_h + 0.6
    for it in safe_items:
      if y_cur + line_h > pdf.h - pdf.b_margin:
        pdf.add_page()
        y_cur = pdf.get_y()
        pdf.set_font("Helvetica", style="I", size=max(7.5, font_pt - 1.0))
        pdf.set_text_color(*accent_rgb)
        pdf.set_x(x0 + 2)
        pdf.cell(usable_w - 2, line_h, f"{safe_sec_title} (continued)", ln=1)
        y_cur = pdf.get_y()
        pdf.set_font("Helvetica", style="", size=font_pt)
        pdf.set_text_color(20, 28, 45)

      pdf.set_xy(x0 + 4.2, y_cur)
      pdf.multi_cell(usable_w - 6.2, line_h, f"* {it}")
      y_cur = pdf.get_y() + 0.8

    pdf.set_y(y_cur + sec_gap * 0.55)

  raw_out = pdf.output()
  if isinstance(raw_out, (bytes, bytearray)):
    return bytes(raw_out), len(pdf.pages)
  return raw_out.encode("latin-1"), len(pdf.pages)


def build_fitted_pdf(level: str, title: str, raw_text: str, fit_mode: str) -> bytes:
  sections = parse_sections(raw_text)
  if not sections:
    sections = [("Study Notes", ["No text provided."])]

  if fit_mode == "natural":
    pdf_bytes, _ = render_fpdf_bytes(
        level, title, sections, font_pt=10.2, line_h=4.9, sec_gap=3.8
    )
    return pdf_bytes

  candidates = [
      (9.8, 4.5, 3.0),
      (8.8, 4.0, 2.3),
      (8.0, 3.6, 1.8),
      (7.4, 3.3, 1.4),
  ]

  last_bytes = None
  for font_pt, line_h, sec_gap in candidates:
    pdf_bytes, page_count = render_fpdf_bytes(
        level, title, sections, font_pt=font_pt, line_h=line_h, sec_gap=sec_gap
    )
    last_bytes = pdf_bytes
    if page_count <= 1:
      return pdf_bytes

  if fit_mode == "force_one":
    return last_bytes

  clean_bytes, _ = render_fpdf_bytes(
      level, title, sections, font_pt=9.4, line_h=4.3, sec_gap=2.8
  )
  return clean_bytes


@app.get("/")
def index():
  return render_template_string(PAGE_HTML)


@app.post("/generate-pdf")
def generate_pdf():
  try:
    level = request.form.get("level", "Elementary").strip()
    title = request.form.get("title", "Study Sheet").strip()
    raw_text = request.form.get("raw_text", "").strip()
    fit_mode = request.form.get("fit_mode", "auto_one").strip()

    pdf_bytes = build_fitted_pdf(level, title, raw_text, fit_mode)
    safe_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "study_sheet"
    filename = f"{safe_slug}.pdf"

    return Response(
        pdf_bytes,
        status=200,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Transfer-Encoding": "binary",
            "X-Content-Type-Options": "nosniff",
        },
    )
  except Exception as e:
    return Response(f"PDF generation failed: {e}", status=500, mimetype="text/plain")


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
