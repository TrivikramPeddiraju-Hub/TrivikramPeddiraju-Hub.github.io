"""Create the three static share-preview cards from the published synthetic case studies.

Requires Pillow and DejaVu Sans fonts (adjust FONT_ROOT if needed).
Run from any directory; files are written next to this script.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_ROOT = Path("/usr/share/fonts/truetype/dejavu")
INK = "#143c43"
TEAL = "#007e78"
MINT = "#a6e7d9"
MUTED = "#d1e9e4"


def draw_card(filename, kicker, title, sub, stats):
    img = Image.new("RGB", (1200, 630), INK)
    draw = ImageDraw.Draw(img)
    def font(n, bold=False):
        return ImageFont.truetype(str(FONT_ROOT / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), n)
    def label(x, y, value, size, color, bold=False):
        f = font(size, bold)
        assert draw.textbbox((x,y), value, font=f)[2] <= 1150, value
        draw.text((x,y), value, font=f, fill=color)
    draw.rectangle((0, 0, 14, 630), fill="#82ddc8")
    label(65, 50, kicker, 24, MINT, True)
    label(65, 102, title, 55, "white", True)
    label(67, 186, sub, 26, MUTED)
    for i, (value, desc) in enumerate(stats):
        x = 65 + i * 535
        draw.rounded_rectangle((x, 267, x+500, 475), radius=16, fill="#e7f3ef")
        label(x+25, 292, value, 58, TEAL, True)
        label(x+25, 383, desc, 24, INK)
    label(65, 516, "TRIVIKRAM PEDDIRAJU  ·  ANALYTICS PORTFOLIO", 24, "white", True)
    label(65, 557, "AI-assisted independent practice  /  All example data is fictional", 19, MUTED)
    img.save(ROOT / filename, optimize=True)


if __name__ == "__main__":
    draw_card("share-portfolio.png", "DATA ANALYTICS  /  LIVE PRACTICE DEMOS",
              "Trusted data. Clear answers.", "SQL  ·  Python  ·  BI  ·  Reconciliation",
              [("120", "fictional healthcare claims"), ("25", "fictional application events")])
    draw_card("share-claims.png", "HEALTHCARE ANALYTICS  /  INTERACTIVE DEMO",
              "Claims denial dashboard", "Explore payers, denial reasons and source validation.",
              [("120", "synthetic claims"), ("20.87%", "sample denial rate")])
    draw_card("share-funnel.png", "PRODUCT ANALYTICS  /  SQL CASE STUDY",
              "Application funnel quality", "Equal totals can still hide tracking discrepancies.",
              [("25", "synthetic events"), ("2", "unmatched journeys")])
