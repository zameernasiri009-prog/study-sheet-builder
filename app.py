from io import BytesIO
import re
from flask import Flask, render_template_string, request, send_file
from fpdf import FPDF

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
      <input id="title" name="title" type="text" placeholder="e.g., 8A Travel & Decisions" required>

      <label for="raw_text">Paste Your Text Here</label>
      <textarea id="raw_text" name="raw_text" placeholder="Vocabulary:&#10;destination - the place where someone is going&#10;&#10;Reading:&#10;Last month, Samira planned a short trip..." required></textarea>
      <div class="hint">Lines ending with ":" automatically start a clean category section.</div>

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
          const errText = await res.text();
          throw new Error(errText || "Could not generate PDF.");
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


def clean_pdf_text(text: str) -> str:
  # Normalize common dashes/quotes so core PDF fonts render cleanly
  replacements = {
      "—": "-",
      "–": "-",
      "’": "'",
      "‘": "'",
      "“": '"',
      "”": '"',
      "•": "-",
      "\u00a0": " ",
  }
  for k, v in replacements.items():
    text = text.replace(k, v)
  return text.encode("latin-1", errors="replace").decode("latin-1")


def parse_sections(raw_text: str):
  sections = []
  current_title = "Study Content"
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


def render_fpdf_bytes(level: str, title: str, sections, font_pt: float, line_h: float, sec_gap: float):
  pdf = FPDF(orientation="P", unit="mm", format="A4")
  pdf.set_auto_page_break(auto=True, margin=10)
  pdf.add_page()

  usable_w = pdf.w - pdf.l_margin - pdf.r_margin

  # Top level tag
  pdf.set_font("Helvetica", style="B", size=max(7.5, font_pt - 1.5))
  pdf.set_text_color(100, 116, 139)
  pdf.cell(usable_w, 4.5, clean_pdf_text(level.upper()), ln=1)

  # Title
  pdf.set_font("Helvetica", style="B", size=font_pt + 5.5)
  pdf.set_text_color(17, 24, 39)
  pdf.multi_cell(usable_w, line_h + 2.2, clean_pdf_text(title))

  # Divider line
  y_line = pdf.get_y() + 1.5
  pdf.set_draw_color(17, 24, 39)
  pdf.set_line_width(0.5)
  pdf.line(pdf.l_margin, y_line, pdf.w - pdf.r_margin, y_line)
  pdf.ln(sec_gap)

  # Sections
  for sec_title, items in sections:
    pdf.set_font("Helvetica", style="B", size=font_pt + 1.5)
    pdf.set_text_color(17, 24, 39)
    pdf.cell(usable_w, line_h + 1.0, clean_pdf_text(sec_title), ln=1)

    pdf.set_draw_color(209, 213, 219)
    pdf.set_line_width(0.25)
    y_sec = pdf.get_y()
    pdf.line(pdf.l_margin, y_sec, pdf.w - pdf.r_margin, y_sec)
    pdf.ln(1.8)

    pdf.set_font("Helvetica", style="", size=font_pt)
    pdf.set_text_color(31, 41, 55)
    for item in items:
      bullet_line = f"- {item}"
      pdf.set_x(pdf.l_margin + 2)
      pdf.multi_cell(usable_w - 2, line_h, clean_pdf_text(bullet_line))

    pdf.ln(sec_gap)

  raw_out = pdf.output()
  if isinstance(raw_out, (bytes, bytearray)):
    return bytes(raw_out), len(pdf.pages)
  return raw_out.encode("latin-1"), len(pdf.pages)


def build_fitted_pdf(level: str, title: str, raw_text: str, fit_mode: str) -> bytes:
  sections = parse_sections(raw_text)
  if not sections:
    sections = [("Notes", ["No text provided."])]

  if fit_mode == "natural":
    pdf_bytes, _ = render_fpdf_bytes(level, title, sections, font_pt=10.5, line_h=5.2, sec_gap=4.0)
    return pdf_bytes

  # Try progressively tighter layouts to fit on 1 A4 page cleanly
  candidates = [
      (10.0, 4.7, 3.2),
      (9.0, 4.2, 2.5),
      (8.2, 3.8, 2.0),
      (7.5, 3.4, 1.5),
  ]

  last_bytes = None
  for font_pt, line_h, sec_gap in candidates:
    pdf_bytes, page_count = render_fpdf_bytes(level, title, sections, font_pt=font_pt, line_h=line_h, sec_gap=sec_gap)
    last_bytes = pdf_bytes
    if page_count <= 1:
      return pdf_bytes

  if fit_mode == "force_one":
    return last_bytes

  clean_bytes, _ = render_fpdf_bytes(level, title, sections, font_pt=9.5, line_h=4.5, sec_gap=3.0)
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

    return send_file(
        BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{safe_slug}.pdf",
    )
  except Exception as e:
    return f"PDF generation failed: {e}", 500


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
