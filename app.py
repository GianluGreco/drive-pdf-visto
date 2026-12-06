import io
import math
import os
import fitz
from flask import Flask, request, send_file

app = Flask(__name__)


def apply_diagonal_visto(pdf_bytes: bytes, label: str = "VISTO") -> bytes:
  doc = fitz.open(stream=pdf_bytes, filetype="pdf")
  try:
    if len(doc) == 0:
      raise ValueError("PDF senza pagine")

    page = doc[0]
    rect = page.rect

    center_x = rect.width / 2.0
    center_y = rect.height / 2.0
    angle_deg = -35.0
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    font_size = 56.0
    font = fitz.Font("helv")
    text_width = font.text_length(label, fontsize=font_size)
    text_height = font_size * 0.72

    local_x = -text_width / 2.0
    local_y = text_height / 2.0
    start_x = center_x + (local_x * cos_a - local_y * sin_a)
    start_y = center_y + (local_x * sin_a + local_y * cos_a)

    writer = fitz.TextWriter(rect)
    writer.append(fitz.Point(start_x, start_y), label, font=font, fontsize=font_size)
    writer.write_text(
        page,
        color=(0.78, 0.12, 0.12),
        opacity=0.42,
        morph=(fitz.Point(center_x, center_y), fitz.Matrix(cos_a, sin_a, -sin_a, cos_a, 0, 0)),
    )

    out_buf = io.BytesIO()
    doc.save(out_buf)
    return out_buf.getvalue()
  finally:
    doc.close()


@app.get("/health")
def health():
  return {"status": "ok"}, 200


@app.post("/stamp-visto")
def stamp_visto():
  expected_key = os.environ.get("STAMP_API_KEY")
  if expected_key:
    provided_key = request.headers.get("X-API-Key", "")
    if provided_key != expected_key:
      return {"error": "Non autorizzato"}, 401

  uploaded = request.files.get("file")
  if not uploaded:
    return {"error": "File PDF mancante"}, 400

  label = request.form.get("stamp_text", "VISTO")
  stamped_bytes = apply_diagonal_visto(uploaded.read(), label=label)

  return send_file(
      io.BytesIO(stamped_bytes),
      mimetype="application/pdf",
      as_attachment=False,
      download_name=uploaded.filename or "stamped.pdf",
  )


if __name__ == "__main__":
  port = int(os.environ.get("PORT", "8080"))
  app.run(host="0.0.0.0", port=port)