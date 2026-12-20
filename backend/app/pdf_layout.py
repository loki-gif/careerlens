"""Bounded A4 layout. All document strings are drawn as literal text."""
from io import BytesIO
from pathlib import Path
import re
from threading import Lock

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

LOCK = Lock()  # ReportLab's dynamic font registry is shared.
W, H = A4
LEFT = 42
WIDTH = W - 2*LEFT
NAVY, TEAL, MID = "#10283D", "#006E65", "#405A70"
FONT, BOLD = "CareerRegular", "CareerBold"
SECRET = re.compile(r"(?i)\b(?:gsk_|sk-|ghp_)[\w-]{8,}|\b(?:bearer|password|api[_ -]?key|token)\s*[:= ]\s*\S+|"
                    r"[\w.+-]+@[\w.-]+\.\w+|(?<!\w)\+?\d[\d ().-]{8,}\d(?!\w)")


def fonts():
    if FONT in pdfmetrics.getRegisteredFontNames():
        return
    roots = [(Path("C:/Windows/Fonts"), "arial", "arialbd"),
             (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans", "DejaVuSans-Bold"),
             (Path(reportlab.__file__).parent/"fonts", "Vera", "VeraBd")]
    for root, regular, bold in roots:
        paths = [root/(s+".ttf") for s in (regular, bold)]
        if all(p.is_file() for p in paths):
            for name, path in zip((FONT, BOLD), paths):
                pdfmetrics.registerFont(TTFont(name, str(path)))
            return
    raise ValueError("No local font")


def clean(value):
    text = re.sub(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", " ", str(value))
    return SECRET.sub("[redacted]", " ".join(text.split()))


class Document:
    def __init__(self, title, stamp):
        fonts()
        self.buf = BytesIO()
        self.c = Canvas(self.buf, pagesize=A4, pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor("CareerLens")
        self.title, self.stamp = title, stamp
        self.page = 0
        self.new_page()

    def draw(self, x, y, text, size=10, color=NAVY, font=FONT):
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        self.c.drawString(x, y, text)

    def new_page(self):
        if self.page:
            self.c.showPage()
        self.page += 1
        if self.page > 160:
            raise ValueError("Report exceeds page limit")
        self.c.setFillColor(HexColor(NAVY))
        self.c.rect(0, H-52, W, 52, fill=1, stroke=0)
        self.c.setStrokeColor(HexColor("#65E0CD"))
        self.c.setLineWidth(2.3)
        self.c.circle(LEFT+8,H-24,8)
        self.c.line(LEFT+14,H-30,LEFT+20,H-36)
        self.draw(LEFT+27, H-31, "CareerLens", 15, "#FFFFFF", BOLD)
        self.draw(W-205, H-30, self.stamp, 9, "#FFFFFF")
        self.c.setStrokeColor(HexColor("#AAC6C9"))
        self.c.setLineWidth(.65)
        self.c.line(LEFT, 43, W-LEFT, 43)
        self.draw(LEFT, 26, "PRIVATE   /   "+self.title, 9, MID)
        self.draw(W-95, 26, f"Page {self.page}", 9, TEAL, BOLD)
        self.y = H-82

    def need(self, points):
        if self.y-points < 48:
            self.new_page()

    def text(self, value, size=10.5, color=MID, font=FONT, keep=0):
        text = clean(value)
        if not text:
            return
        widths = pdfmetrics.getFont(font).face.charWidths
        line, length, last_space = "", 0, 0
        lines = []
        for ch in text:
            if ord(ch) not in widths:
                raise ValueError("Unsupported glyph")
            width = widths[ord(ch)]*size/1000
            if length+width > WIDTH-2:
                cut = last_space or len(line)
                lines.append(line[:cut].rstrip())
                line = line[cut:]
                length = pdfmetrics.stringWidth(line, font, size)
                last_space = 0
            line += ch
            length += width
            if ch == " ":
                last_space = len(line)
        lines.append(line)
        leading = size*1.38
        for i, part in enumerate(lines):
            self.need(leading+(keep if i==len(lines)-1 else min(2, len(lines)-1-i)*leading))
            self.draw(LEFT, self.y, part, size, color, font)
            self.y -= leading
        self.y -= 4

    def section(self, title):
        self.need(164)
        self.y -= 10
        self.c.setFillColor(HexColor(TEAL))
        self.c.rect(LEFT, self.y-2, 3, 14, fill=1, stroke=0)
        self.draw(LEFT+11, self.y, title, 13, TEAL, BOLD)
        self.y -= 24

    def item(self, label):
        self.need(44)
        self.y -= 4
        self.text(label, 11.5, NAVY, BOLD, 20)

    def metrics(self, items):
        self.need(85)
        width = (WIDTH+8)/len(items)
        for i, (label, value) in enumerate(items):
            x = LEFT + i*width
            self.c.setFillColor(HexColor("#E1F5F0" if not i else "#EFF4F8"))
            self.c.roundRect(x, self.y-53, width-8, 57, 6, fill=1, stroke=0)
            self.draw(x+9,self.y-14,label,9,MID)
            self.draw(x+9,self.y-38,str(value),15,TEAL if not i else NAVY,BOLD)
        self.y -= 74

    def outcomes(self, groups):
        # Fixed headings and integer counts only. User content stays in flow text.
        keys = ("SUPPORTED","PARTIALLY_SUPPORTED","MENTION_ONLY","UNRESOLVED","NO_EVIDENCE","BELOW")
        rows = [("Priority","Groups","Supported","Partial","Mention","Unresolved","No evidence","Below")]
        for tier in ("REQUIRED","PREFERRED","UNSPECIFIED"):
            subset = [g for g in groups if g.priority.value == tier]
            rows.append((tier.capitalize(), str(len(subset)),
                         *(str(sum(g.outcome == k for g in subset)) for k in keys)))
        self.need(98)
        for i, row in enumerate(rows):
            if i%2 == 0:
                self.c.setFillColor(HexColor("#E4F1F4" if not i else "#F4F7FA"))
                self.c.rect(LEFT,self.y-6,WIDTH,22,fill=1,stroke=0)
            for offset, value in zip((7,92,145,212,259,316,388,467),row,strict=True):
                self.draw(LEFT+offset,self.y,value,9,NAVY,BOLD if not i else FONT)
            self.y -= 22

    def finish(self):
        self.c.save()
        return self.buf.getvalue()
