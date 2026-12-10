"""Build a full-site subset of Noto Sans SC (variable, wght 380-700).

Usage:  uv run --no-project --with "fonttools[woff]" python tools/subset_font.py
Scans all HTML, JSON, and JS files under site/ so every page renders with HY Sans.
"""
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
OUT = SITE / "assets" / "fonts" / "noto-sans-sc-sub.woff2"

chunks = []
for ext in ("*.html", "*.json", "*.js"):
    for p in SITE.rglob(ext):
        s = p.read_text(encoding="utf-8")
        if p.suffix == ".html":
            s = re.sub(r"<pre\b[^>]*>.*?</pre>", " ", s, flags=re.S)
            s = re.sub(r"<[^>]+>", " ", s)
        chunks.append(s)

text = " ".join(chunks)
text += "".join(chr(c) for c in range(0x20, 0x7F))
text += "·—–“”‘’…、，。：；！？（）《》〈〉「」『』→←↑↓↗×±∓≈≠≤≥₂₃°μ"
chars = sorted(set(c for c in text if not c.isspace()) | {" "})
print("glyph chars:", len(chars))

font = TTFont(SRC)
font = instancer.instantiateVariableFont(font, {"wght": (380, 700)})
opts = subset.Options()
opts.flavor = "woff2"
opts.layout_features = ["kern", "liga", "palt", "vpal", "locl"]
opts.name_IDs = ["*"]
opts.hinting = False
opts.desubroutinize = True
sub = subset.Subsetter(opts)
sub.populate(text="".join(chars))
sub.subset(font)
OUT.parent.mkdir(parents=True, exist_ok=True)
font.flavor = "woff2"
font.save(OUT)
print(OUT, OUT.stat().st_size // 1024, "KB")
