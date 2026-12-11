from pathlib import Path
import json
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/assets"
OUT.mkdir(parents=True, exist_ok=True)

BG = "#080F1D"
PANEL = "#111F32"
CYAN = "#22D3EE"
PURPLE = "#A78BFA"
WHITE = "#F1F5F9"
MUTED = "#94A3B8"


def text(x, y, value, size=20, color=WHITE, bold=False,
         anchor="start"):
    weight = "700" if bold else "400"
    return (
        f'<text x="{x}" y="{y}" fill="{color}" '
        f'font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{escape(str(value))}</text>'
    )


def rect(x, y, w, h, color, radius=12, stroke="none"):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        f'rx="{radius}" fill="{color}" stroke="{stroke}"/>'
    )


def save(name, width, height, body):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
viewBox="0 0 {width} {height}"
font-family="Arial, Helvetica, sans-serif"
role="img">
<title>{escape(name.replace("_", " "))}</title>
<defs>
  <linearGradient id="accent">
    <stop offset="0%" stop-color="{CYAN}"/>
    <stop offset="100%" stop-color="{PURPLE}"/>
  </linearGradient>
  <pattern id="grid" width="32" height="32"
           patternUnits="userSpaceOnUse">
    <path d="M32 0 H0 V32" fill="none"
          stroke="#24354B" stroke-width="0.5"/>
  </pattern>
</defs>
{rect(0, 0, width, height, BG, 20)}
{rect(0, 0, width, height, "url(#grid)", 20)}
{body}
</svg>"""
    (OUT / name).write_text(svg, encoding="utf-8")
    print("Generated:", name)


# 1. Hero banner

body = text(
    45, 45,
    "AI  /  COMPUTER VISION  /  ACCESSIBILITY",
    17, CYAN, True
)

body += text(45, 115, "Indian Sign Language", 55, WHITE, True)
body += text(45, 180, "Recognition", 66, "url(#accent)", True)
body += text(48, 222, "MediaPipe + Optimized Bidirectional GRU",
             24, MUTED)

body += rect(45, 250, 480, 45, PANEL, 8, "#24506B")
body += text(65, 280, "40 CLASSES  |  32 FRAMES  |  CPU", 19, CYAN, True)

body += text(48, 348, "DEVELOPED BY", 14, MUTED)
body += text(48, 380, "Aribam Aditya Sharma", 28, WHITE, True)

layers = [
    [(820, 120), (820, 210), (820, 300)],
    [(930, 75), (930, 165), (930, 255), (930, 345)],
    [(1040, 120), (1040, 210), (1040, 300)]
]

for left, right in zip(layers, layers[1:]):
    for x1, y1 in left:
        for x2, y2 in right:
            body += (
                f'<line x1="{x1}" y1="{y1}" '
                f'x2="{x2}" y2="{y2}" '
                f'stroke="{CYAN}" opacity="0.35"/>'
            )

for layer in layers:
    for x, y in layer:
        body += (
            f'<circle cx="{x}" cy="{y}" r="15" '
            f'fill="{PANEL}" stroke="{CYAN}" stroke-width="2"/>'
        )

save("banner.svg", 1200, 420, body)


# 2. Verified performance dashboard

metrics_path = (
    ROOT / "outputs/new_model/test_evaluation/test_metrics.json"
)

metrics = json.loads(metrics_path.read_text(encoding="utf-8-sig"))

items = [
    ("TEST ACCURACY", metrics["test_accuracy"]),
    ("MACRO PRECISION", metrics["macro_precision"]),
    ("MACRO RECALL", metrics["macro_recall"]),
    ("MACRO F1 SCORE", metrics["macro_f1"])
]

body = text(40, 55, "Baseline Performance Dashboard", 33, WHITE, True)
body += text(40, 88, "Held-out video-level evaluation", 18, MUTED)

for i, (label, value) in enumerate(items):
    x = 40 + (i % 2) * 570
    y = 115 + (i // 2) * 165

    body += rect(x, y, 550, 145, PANEL, 14, "#263D55")
    body += text(x + 25, y + 35, label, 17, MUTED, True)
    body += text(x + 25, y + 90, f"{value:.2%}", 47, CYAN, True)
    body += rect(x + 25, y + 112, 500, 8, "#263D55", 4)
    body += rect(x + 25, y + 112, 500 * value, 8, CYAN, 4)

body += text(
    40, 475,
    "116 test videos | 40 classes | Optimized results pending",
    18, MUTED
)

save("baseline.svg", 1200, 510, body)


# 3. Dataset distribution

body = text(40, 55, "Dataset Distribution", 34, WHITE, True)
body += text(40, 90, "Selected INCLUDE subset - 800 videos", 20, MUTED)

parts = [
    ("Training", 568, CYAN),
    ("Validation", 116, PURPLE),
    ("Testing", 116, "#F59E0B")
]

x = 40

for label, count, color in parts:
    width = 1120 * count / 800
    body += rect(x, 130, width, 50, color, 0)
    body += text(x + width/2, 162, f"{count/800:.1%}",
                 19, BG, True, "middle")
    x += width

for i, (label, count, color) in enumerate(parts):
    x = 40 + i * 380
    body += rect(x, 215, 360, 125, PANEL)
    body += text(x + 20, 250, label, 20, color, True)
    body += text(x + 20, 305, count, 43, WHITE, True)

save("dataset_distribution.svg", 1200, 380, body)


# 4. Feature representation

body = text(40, 55, "Landmark Feature Representation",
            32, WHITE, True)

groups = [
    ("LEFT HAND", "21 x 3", 63, CYAN),
    ("RIGHT HAND", "21 x 3", 63, PURPLE),
    ("UPPER BODY", "6 x 2", 12, "#34D399"),
    ("DETECTION FLAGS", "3 indicators", 3, "#F59E0B")
]

for i, (label, detail, count, color) in enumerate(groups):
    x = 40 + i * 285
    body += rect(x, 100, 270, 155, PANEL)
    body += text(x + 18, 135, label, 16, color, True)
    body += text(x + 18, 188, count, 42, WHITE, True)
    body += text(x + 18, 225, detail, 17, MUTED)

body += rect(40, 290, 1120, 70, "#143047")
body += text(600, 335, "32 frames x 141 features = 4,512 values",
             29, CYAN, True, "middle")

save("feature_representation.svg", 1200, 400, body)


# 5. Architecture pipeline

body = text(40, 55, "Recognition Architecture", 34, WHITE, True)

stages = [
    ("01", "VIDEO INPUT", "INCLUDE / Webcam"),
    ("02", "MEDIAPIPE", "Landmark extraction"),
    ("03", "PREPROCESS", "32 x 141 features"),
    ("04", "BIGRU", "2 layers / hidden 96"),
    ("05", "CLASSIFIER", "Temporal mean pooling"),
    ("06", "OUTPUT", "40 isolated sign classes")
]

for i, (number, title, detail) in enumerate(stages):
    x = 40 + (i % 3) * 380
    y = 100 + (i // 3) * 165

    body += rect(x, y, 350, 125, PANEL, 12, "#29455E")
    body += text(x + 20, y + 28, number, 17, CYAN, True)
    body += text(x + 20, y + 65, title, 23, WHITE, True)
    body += text(x + 20, y + 97, detail, 18, MUTED)

    if i % 3 != 2:
        body += text(x + 365, y + 68, ">", 24, CYAN, True, "middle")

body += text(600, 420, "Landmark-based temporal classification",
             19, MUTED, False, "middle")

save("architecture.svg", 1200, 455, body)


# 6. Developer identity

body = rect(40, 35, 140, 140, "#143047", 70, CYAN)
body += text(110, 122, "AAS", 43, CYAN, True, "middle")
body += text(220, 70, "PROJECT DEVELOPER", 18, CYAN, True)
body += text(220, 118, "Aribam Aditya Sharma", 37, WHITE, True)
body += text(220, 152, "Computer Vision | Machine Learning", 20, MUTED)
body += text(220, 180, "github.com/shadow-leaked", 18, PURPLE)

save("developer.svg", 1200, 215, body)

print("\nAll repository graphics generated successfully.")
