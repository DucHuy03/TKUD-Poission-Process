"""Build the Vietnamese slide deck  ->  slides/Poisson_Process.pptx

    python slides/build_slides.py
Figures must exist (python code/run_all.py).
"""
import copy
import os
import re

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from pptx.enum.shapes import PP_PLACEHOLDER

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(HERE, "Poisson_Process.pptx")
# Lecturer's HUST template (kept out of git; must sit in the project root)
TEMPLATE = os.path.join(ROOT, "Chủ đề bài tập lớn.pptx")

# ---------------------------------------------------------------- theme (from the HUST template)
RED = RGBColor(0xC0, 0x00, 0x00)      # template accent red
BLUE = RGBColor(0x2F, 0x55, 0x97)     # dark blue (simulation/data in figures)
HDR = RGBColor(0x44, 0x72, 0xC4)      # template table header blue
TINT = RGBColor(0xE9, 0xEB, 0xF5)     # template table row tint
TINT2 = RGBColor(0xFB, 0xE5, 0xE5)    # light red tint
INK = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEAL, CORAL = BLUE, RED               # names used by the slide code below
HEAD, BODY, MONO = "Calibri", "Calibri", "Courier New"
W, H = 13.333, 7.5
OFF = [0.0]                           # vertical offset: content slides start under the red title band

prs = Presentation(TEMPLATE)
LAYOUT_CONTENT = next(l for l in prs.slide_layouts if l.name == "Section Header")   # red title band + footer
TOTAL = [2]                           # template keeps cover (1) and title slide (2)


def Y(y):
    return Inches(y + OFF[0])


# ---------------------------------------------------------------- helpers
def runs(par, text, size=16, color=INK, bold=False, italic=False, font=BODY):
    """Add text to a paragraph; ^{..} -> superscript, _{..} -> subscript, **..** -> bold."""
    for tok in re.split(r"(\^\{[^}]*\}|_\{[^}]*\}|\*\*[^*]+\*\*)", text):
        if not tok:
            continue
        base, b = None, bold
        if tok.startswith("^{"):
            tok, base = tok[2:-1], "30000"
        elif tok.startswith("_{"):
            tok, base = tok[2:-1], "-25000"
        elif tok.startswith("**"):
            tok, b = tok[2:-2], True
        r = par.add_run()
        r.text = tok
        f = r.font
        f.size, f.bold, f.italic, f.name = Pt(size), b, italic, font
        f.color.rgb = color
        if base:
            r.font._rPr.set("baseline", base)
    return par


def bullet(par, char="•", indent=0.28):
    pPr = par._p.get_or_add_pPr()
    pPr.set("marL", str(Emu(Inches(indent))))
    pPr.set("indent", str(-Emu(Inches(indent))))
    bf = etree.SubElement(pPr, qn("a:buFont"))
    bf.set("typeface", "Arial")
    bc = etree.SubElement(pPr, qn("a:buChar"))
    bc.set("char", char)


def textbox(slide, x, y, w, h, lines, size=16, color=INK, font=BODY, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, bullets=False, space=6, bold=False, italic=False, name=None):
    """lines: str or list of str.  A line starting with '- ' becomes a bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Y(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    lines = [lines] if isinstance(lines, str) else lines
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        is_b = bullets or line.startswith("- ")
        runs(p, line[2:] if line.startswith("- ") else line, size, color, bold, italic, font)
        if is_b:
            bullet(p)
    return tb


def rect(slide, x, y, w, h, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, radius=0.06, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Y(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if name:
        s.name = name
    return s


def badge(slide, x, y, d, label, fill=BLUE, size=14, color=WHITE):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Y(y), Inches(d), Inches(d))
    c.fill.solid(); c.fill.fore_color.rgb = fill
    c.line.fill.background(); c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    runs(p, label, size, color, True, font=HEAD)
    return c


def card(slide, x, y, w, h, title, body, badge_text=None, fill=TINT, size=14, title_size=17, accent=BLUE):
    rect(slide, x, y, w, h, fill)
    tx = x + 0.25
    if badge_text:
        badge(slide, x + 0.22, y + 0.22, 0.55, badge_text, accent, 13)
        tx = x + 0.95
    textbox(slide, tx, y + 0.2, w - (tx - x) - 0.2, 0.6, title, title_size, INK, HEAD, bold=True,
            anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, x + 0.25, y + 0.9, w - 0.45, h - 1.0, body, size, INK)


def picture(slide, path, x, y, w, h, align="center"):
    """Fit an image inside the box, keep aspect ratio."""
    full = os.path.join(FIG, path)
    iw, ih = Image.open(full).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(full, Inches(px), Y(py), Inches(pw), Inches(ph))
    pic.name = os.path.basename(path)
    return pic


def stat(slide, x, y, w, value, label, color=BLUE, vsize=36, lsize=13):
    textbox(slide, x, y, w, 0.75, value, vsize, color, HEAD, bold=True)
    textbox(slide, x, y + 0.72, w, 0.8, label, lsize, MUTED)


def table(slide, x, y, w, rows, col_w, size=12, header_fill=HDR, highlight=None, row_h=0.42):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Y(y), Inches(w), Inches(row_h * nr))
    t = gt.table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = header_fill
            elif highlight is not None and i == highlight:
                c.fill.fore_color.rgb = TINT2
            else:
                c.fill.fore_color.rgb = TINT if i % 2 else WHITE
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            runs(p, str(val), size, WHITE if i == 0 else INK, bold=(i == 0 or j == 0))
    return gt


def new_slide(title=None, section=None, dark=False, notes=""):
    """Content slide on the template's red-title-band layout (section label is not shown)."""
    s = prs.slides.add_slide(LAYOUT_CONTENT)
    TOTAL[0] += 1
    OFF[0] = -0.5
    for ph in list(s.placeholders):                       # keep only the title placeholder
        if ph.placeholder_format.idx != 0:
            ph._element.getparent().remove(ph._element)
    if title:
        s.shapes.title.text = title
    for ph in LAYOUT_CONTENT.placeholders:                # slide number like the template
        if ph.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
            s.shapes._spTree.append(copy.deepcopy(ph._element))
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


# ================================================================ template slides
# remove the lecturer's 3 topic-list slides (3, 4, 5); keep cover (1), title (2), thank-you (6)
sld_ids = prs.slides._sldIdLst
for el in list(sld_ids)[2:5]:
    prs.part.drop_rel(el.rId)
    sld_ids.remove(el)
THANKS = prs.slides[2]

# 2 ------------------------------------------------------------- title slide (template slide 2)
s = prs.slides[1]
for sh in s.shapes:
    if sh.has_text_frame and "Presentation Assignment" in sh.text_frame.text:
        sh.text_frame.paragraphs[0].runs[0].text = "Quá trình Poisson"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
s.notes_slide.notes_text_frame.text = ("Giới thiệu đề tài: quá trình Poisson, đề số 4 phần Stochastic Process. Bài gồm lý thuyết, "
                                       "so sánh với các quá trình khác, code Python tự cài đặt và 3 ứng dụng trên dữ liệu thật.")
textbox(s, 0.42, 3.35, 8.4, 0.55, "Poisson Process", 26, MUTED, HEAD, italic=True)
textbox(s, 0.42, 4.0, 8.4, 0.9, "Lý thuyết · Mô phỏng tự cài đặt bằng Python · 3 ứng dụng trên dữ liệu thật:"
        " hạt phóng xạ, động đất lớn, tấn công SSH", 18, INK)
textbox(s, 0.42, 5.05, 8.4, 0.5, "Nhóm 10", 22, RED, HEAD, bold=True)
textbox(s, 0.42, 5.55, 8.4, 0.45, "Thống kê ứng dụng — Bài tập lớn · 12/2026", 16, MUTED)

# 2 ------------------------------------------------------------- problem
s = new_slide("Bài toán: đếm sự kiện ngẫu nhiên theo thời gian",
              notes="Ba hiện tượng rất khác nhau (vật lý, địa chất, an ninh mạng) nhưng cùng một câu hỏi: "
                    "có bao nhiêu sự kiện và chúng xảy ra lúc nào. Mô hình chung là quá trình Poisson.")
textbox(s, 0.6, 1.45, 12.1, 0.6, "Trong khoảng thời gian t, **có bao nhiêu** sự kiện xảy ra — và chúng xảy ra **lúc nào**?",
        20, INK)
for i, (b, t, body) in enumerate((
        ("α", "Hạt alpha phóng xạ", ["Rutherford & Geiger (1910)", "10.097 hạt trong 5,4 giờ", "≈ 3,9 hạt mỗi 7,5 giây"]),
        ("M7", "Động đất lớn toàn cầu", ["USGS, 12/1996 – 11/2026", "447 trận M ≥ 7", "≈ 15 trận mỗi năm"]),
        ("SSH", "IP tấn công SSH", ["Honeypot, 07 – 11/2025", "13.897 IP tấn công", "≈ 110 IP mới mỗi ngày"]))):
    card(s, 0.6 + i * 4.1, 2.35, 3.85, 3.0, t, ["- " + x for x in body], b, size=15,
         accent=CORAL if i == 2 else TEAL)
rect(s, 0.6, 5.7, 12.1, 0.95, TINT2)
textbox(s, 0.85, 5.8, 11.6, 0.75, "Chung một mô hình: **quá trình Poisson** với cường độ λ (số sự kiện trung bình / đơn vị thời gian)",
        18, INK, anchor=MSO_ANCHOR.MIDDLE)

# 3 ------------------------------------------------------------- agenda
s = new_slide("Nội dung", notes="Trình bày theo đúng 4 yêu cầu của giảng viên: định nghĩa, khác biệt so với các quá trình khác, "
              "ít nhất 3 ứng dụng thực tế, code Python không dùng hàm có sẵn và demo.")
items = [("1", "Định nghĩa & tính chất", "3 định nghĩa tương đương, chứng minh ngắn, nghịch lý xe buýt"),
         ("2", "So sánh với các quá trình khác", "Bernoulli · Random walk · Wiener · Markov"),
         ("3", "Mô phỏng bằng Python (tự cài đặt)", "4 thuật toán, chỉ dùng U(0,1); kiểm chứng với lý thuyết"),
         ("4", "Ba ứng dụng trên dữ liệu thật", "Phóng xạ · Động đất · Phát hiện tấn công SSH"),
         ("5", "Kết luận & demo", "Khi nào Poisson đúng, khi nào sai")]
for i, (n, t, d) in enumerate(items):
    y = 1.6 + i * 1.03
    badge(s, 0.8, y, 0.7, n, CORAL if i == 3 else TEAL, 20)
    textbox(s, 1.75, y - 0.05, 10, 0.45, t, 20, INK, HEAD, bold=True)
    textbox(s, 1.75, y + 0.38, 10, 0.4, d, 15, MUTED)

# 4 ------------------------------------------------------------- definition
s = new_slide("Định nghĩa quá trình Poisson", "1 · ĐỊNH NGHĨA",
              notes="Ba tiên đề. Gia số độc lập: chuyện xảy ra ở khoảng này không ảnh hưởng khoảng khác. "
                    "Gia số dừng: phân phối chỉ phụ thuộc độ dài khoảng, không phụ thuộc vị trí. "
                    "Từ đó E[N(t)] = Var[N(t)] = λt.")
textbox(s, 0.6, 1.5, 6.6, 0.5, "{N(t), t ≥ 0} là quá trình Poisson cường độ λ > 0 nếu:", 18, INK)
for i, (t, d) in enumerate((("N(0) = 0", "bắt đầu đếm từ 0"),
                            ("Gia số độc lập", "số sự kiện trên các khoảng rời nhau là độc lập"),
                            ("Gia số dừng, phân phối Poisson", "N(t + s) − N(s) ~ Poisson(λt) với mọi s, t ≥ 0"))):
    y = 2.2 + i * 1.3
    badge(s, 0.7, y, 0.6, str(i + 1), TEAL, 16)
    textbox(s, 1.5, y - 0.08, 5.7, 0.45, t, 18, INK, HEAD, bold=True)
    textbox(s, 1.5, y + 0.38, 5.7, 0.7, d, 15, MUTED)
rect(s, 7.6, 1.6, 5.1, 4.9, TINT)
textbox(s, 7.9, 1.8, 4.6, 0.4, "Xác suất có đúng k sự kiện trong [0, t]", 15, MUTED)
textbox(s, 7.9, 2.4, 4.6, 1.0, "P(N(t) = k) = e^{−λt} (λt)^{k} / k!", 26, TEAL, HEAD, bold=True,
        align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
textbox(s, 7.9, 3.5, 4.6, 0.4, "k = 0, 1, 2, …", 15, MUTED, align=PP_ALIGN.CENTER)
textbox(s, 7.9, 4.2, 4.6, 2.2, ["- λ: số sự kiện trung bình / đơn vị thời gian",
                                "- E[N(t)] = Var[N(t)] = λt",
                                "- Quỹ đạo: hàm bậc thang, mỗi lần nhảy +1"], 15, INK)

# 5 ------------------------------------------------------------- equivalent definitions
s = new_slide("Ba định nghĩa tương đương", "1 · ĐỊNH NGHĨA",
              notes="Ba cách nhìn khác nhau cho cùng một đối tượng. Mỗi cách nhìn cho ra một thuật toán mô phỏng: "
                    "khoảng chờ cho thuật toán A, giới hạn Bernoulli cho thuật toán C. "
                    "Hình bên phải: Binomial(n, λt/n) tiến dần tới Poisson khi n tăng.")
defs = [("A", "Khoảng thời gian chờ", "T_{1}, T_{2}, … độc lập, cùng phân phối Exp(λ);  S_{n} = T_{1} + … + T_{n}"),
        ("B", "Dạng vi phân (sự kiện hiếm)", "P(1 sự kiện trong h) = λh + o(h);  P(≥ 2 sự kiện) = o(h)"),
        ("C", "Giới hạn của Bernoulli", "Chia [0, t] thành n ô, mỗi ô p = λt/n:  Binomial(n, p) → Poisson(λt)")]
for i, (b, t, d) in enumerate(defs):
    y = 1.55 + i * 1.75
    rect(s, 0.6, y, 6.3, 1.55, TINT)
    badge(s, 0.8, y + 0.25, 0.55, b, CORAL if i == 2 else TEAL, 15)
    textbox(s, 1.55, y + 0.18, 5.2, 0.45, t, 17, INK, HEAD, bold=True)
    textbox(s, 1.55, y + 0.65, 5.2, 0.85, d, 15, INK)
picture(s, "core/04_bernoulli_limit.png", 7.2, 1.55, 5.5, 5.05)

# 6 ------------------------------------------------------------- properties
s = new_slide("Tính chất và chứng minh ngắn", "1 · ĐỊNH NGHĨA",
              notes="Mỗi tính chất chỉ cần 1-2 dòng chứng minh. Quan trọng nhất: khoảng chờ có phân phối mũ "
                    "vì P(T1 > t) = P(N(t) = 0) = e^{-λt}. Tính không nhớ suy ra trực tiếp từ phân phối mũ.")
table(s, 0.6, 1.5, 12.1, [
    ["Tính chất", "Chứng minh / ý nghĩa"],
    ["E[N(t)] = Var[N(t)] = λt", "Tính chất của phân phối Poisson → kiểm tra dữ liệu bằng Var/Mean ≈ 1"],
    ["Khoảng chờ T_{1} ~ Exp(λ)", "P(T_{1} > t) = P(N(t) = 0) = e^{−λt}"],
    ["Không nhớ (memoryless)", "P(T > s + t | T > s) = e^{−λ(s+t)} / e^{−λs} = e^{−λt} = P(T > t)"],
    ["S_{n} ~ Gamma(n, λ)", "P(S_{n} ≤ t) = P(N(t) ≥ n)"],
    ["Biết N(t) = n ⇒ thời điểm phân bố đều", "S_{1} < … < S_{n} là thống kê thứ tự của n biến U(0, t) → thuật toán B"],
    ["Gộp (superposition)", "Poisson(λ_{1}) + Poisson(λ_{2}) độc lập = Poisson(λ_{1} + λ_{2})"],
    ["Tách (thinning)", "Giữ mỗi sự kiện với xác suất p → Poisson(pλ), độc lập với phần bị bỏ"],
], [4.3, 7.8], size=14, row_h=0.6)

# 7 ------------------------------------------------------------- distribution vs process
s = new_slide("Phân phối Poisson ≠ Quá trình Poisson", "1 · ĐỊNH NGHĨA",
              notes="Hay bị nhầm. Phân phối là một biến ngẫu nhiên (một con số). Quá trình là cả một quỹ đạo theo thời gian: "
                    "code của chúng ta sinh ra dãy thời điểm, không chỉ sinh ra một con số đếm. "
                    "Hình: 3 quỹ đạo từ 3 thuật toán khác nhau, các vạch nhỏ ở dưới là thời điểm xảy ra sự kiện.")
card(s, 0.6, 1.55, 4.6, 2.35, "Phân phối Poisson",
     ["- Một biến ngẫu nhiên N", "- Trả lời: \"bao nhiêu?\"", "- Mô phỏng → một con số"], "N", size=15)
card(s, 0.6, 4.15, 4.6, 2.55, "Quá trình Poisson",
     ["- Họ biến {N(t), t ≥ 0}", "- Trả lời: \"bao nhiêu và khi nào?\"",
      "- Mô phỏng → dãy S_{1} < S_{2} < … (đồ thị bậc thang)"], "N(t)", size=15, accent=CORAL, fill=TINT2)
picture(s, "core/01_sample_paths.png", 5.5, 1.55, 7.2, 5.15)

# 8 ------------------------------------------------------------- simulation matches theory
s = new_slide("Mô phỏng khớp lý thuyết", "1 · ĐỊNH NGHĨA",
              notes="20.000 quỹ đạo mô phỏng bằng code tự viết. Ba phân phối lý thuyết đều khớp: "
                    "N(T) Poisson, khoảng chờ mũ, thời điểm sự kiện thứ 3 Gamma. Kiểm định bằng hàm tự cài đặt.")
picture(s, "core/03_distributions.png", 0.6, 1.5, 12.1, 3.25)
for i, (v_, l) in enumerate((("p = 0,27", "χ²: N(4) ~ Poisson(8)\n→ không bác bỏ H₀"),
                             ("p = 0,16", "KS: khoảng chờ ~ Exp(2)\n→ không bác bỏ H₀"),
                             ("30,11 / 29,25", "Trung bình / phương sai của N(10)\nlý thuyết λt = 30"))):
    stat(s, 0.9 + i * 4.1, 5.05, 3.8, v_, l, TEAL, 32, 14)

# 9 ------------------------------------------------------------- bus paradox
s = new_slide("Nghịch lý chờ xe buýt (inspection paradox)", "1 · ĐỊNH NGHĨA",
              notes="Xe buýt đến theo Poisson, trung bình 10 phút một chuyến. Ra trạm ngẫu nhiên thì phải chờ trung bình 10 phút, "
                    "không phải 5. Lý do 1: tính không nhớ. Lý do 2: khoảng dài dễ bị 'rơi trúng' hơn khoảng ngắn, "
                    "nên khoảng mình rơi vào dài trung bình 20 phút. Mô phỏng 50.000 hành khách xác nhận điều này.")
textbox(s, 0.6, 1.5, 5.6, 1.2, "Xe buýt đến theo quá trình Poisson, trung bình **10 phút** một chuyến. "
        "Bạn ra trạm vào thời điểm ngẫu nhiên — phải chờ bao lâu?", 17, INK)
stat(s, 0.6, 2.95, 5.6, "10,0 phút", "thời gian chờ trung bình (trực giác nói 5 phút)", CORAL, 40, 15)
stat(s, 0.6, 4.4, 5.6, "20,0 phút", "độ dài trung bình của khoảng bạn rơi vào", TEAL, 40, 15)
textbox(s, 0.6, 5.85, 5.6, 0.9, "Vì: tính không nhớ + khoảng dài dễ bị \"rơi trúng\" hơn (length-biased sampling)",
        14, MUTED, italic=True)
picture(s, "core/06_bus_paradox.png", 6.5, 1.6, 6.2, 4.9)

# 10 ------------------------------------------------------------ comparison table
s = new_slide("So sánh với các quá trình ngẫu nhiên khác", "2 · SO SÁNH",
              notes="Đặc trưng riêng của Poisson: thời gian liên tục, trạng thái là số nguyên không âm, quỹ đạo không giảm, "
                    "mỗi lần nhảy đúng +1, không có trí nhớ. Wiener cũng thời gian liên tục nhưng quỹ đạo liên tục và có thể giảm.")
table(s, 0.6, 1.5, 12.1, [
    ["Quá trình", "Thời gian", "Trạng thái", "Gia số", "Quỹ đạo", "Quan hệ với Poisson"],
    ["Bernoulli", "Rời rạc", "Đếm {0, 1, 2, …}", "Bernoulli(p) mỗi bước", "Bậc thang theo bước", "Poisson là giới hạn khi n → ∞, p = λt/n"],
    ["Random walk", "Rời rạc", "ℤ", "±1", "Lên và xuống", "Poisson chỉ tăng, thời gian liên tục"],
    ["Poisson", "Liên tục", "{0, 1, 2, …}", "Poisson(λt), độc lập", "Bậc thang, nhảy +1", "—"],
    ["Wiener", "Liên tục", "ℝ", "N(0, t), độc lập", "Liên tục, không khả vi", "(N(t) − λt)/√λ → Wiener khi λ → ∞"],
    ["Markov", "Rời rạc / liên tục", "Tổng quát", "Phụ thuộc trạng thái hiện tại", "Tùy loại",
     "Poisson = xích Markov liên tục, chỉ \"sinh\", tốc độ λ"],
], [1.7, 1.55, 1.85, 2.2, 2.0, 2.8], size=13, highlight=3, row_h=0.72)
textbox(s, 0.6, 6.25, 12.1, 0.6, "Poisson: thời gian **liên tục** · giá trị **nguyên** · quỹ đạo **không giảm** · "
        "nhảy đúng **+1** · **không nhớ**", 16, TEAL)

# 11 ------------------------------------------------------------ comparison figure
s = new_slide("Quỹ đạo mẫu: Poisson nằm ở đâu trong \"gia đình\"?", "2 · SO SÁNH",
              notes="Hàng trên: Bernoulli, random walk, Wiener. Hàng dưới: Poisson, Poisson dưới dạng xích Markov chỉ sinh, "
                    "và hội tụ của Poisson chuẩn hóa về Wiener khi λ lớn. Tất cả sinh từ U(0,1) bằng code tự viết "
                    "(Wiener dùng Box-Muller).")
picture(s, "core/05_compare_processes.png", 1.4, 1.45, 10.5, 5.0)
textbox(s, 0.6, 6.45, 12.1, 0.5, "Bernoulli  —(n → ∞)→  Poisson  —(λ → ∞, chuẩn hóa)→  Wiener          Poisson ⊂ Markov",
        17, TEAL, BODY, align=PP_ALIGN.CENTER, bold=True)

# 12 ------------------------------------------------------------ algorithms
s = new_slide("Bốn thuật toán mô phỏng — chỉ dùng U(0, 1)", "3 · MÔ PHỎNG",
              notes="Nguồn ngẫu nhiên duy nhất là số ngẫu nhiên đều U(0,1). Exp sinh bằng nghịch đảo hàm phân phối: -ln(U)/λ. "
                    "Poisson sinh bằng thuật toán Knuth hoặc nghịch đảo tuần tự. Bốn thuật toán tương ứng với các định nghĩa "
                    "và tính chất ở phần 1. Thinning dùng cho cường độ thay đổi theo thời gian.")
rect(s, 0.6, 1.45, 12.1, 0.62, TINT2)
textbox(s, 0.85, 1.5, 11.6, 0.52, "Không dùng np.random.poisson / exponential, scipy.stats, random.expovariate. "
        "Exp(λ) = −ln(U)/λ (nghịch đảo hàm phân phối)", 14, INK, anchor=MSO_ANCHOR.MIDDLE)
algos = [("A", "Cộng dồn khoảng chờ", "t ← 0\nlặp: t ← t − ln(U)/λ\n     nếu t > T: dừng\n     ghi nhận t"),
         ("B", "Điều kiện Uniform", "n ← Poisson(λT)   # Knuth\nS ← sort(T·U₁, …, T·Uₙ)"),
         ("C", "Xấp xỉ Bernoulli", "chia [0, T] thành ô Δt\nô i có sự kiện nếu U ≤ λΔt"),
         ("D", "Thinning — λ(t) thay đổi", "sinh Poisson(λ_max) bằng A\ngiữ điểm s nếu U ≤ λ(s)/λ_max")]
for i, (b, t, code) in enumerate(algos):
    x, y = 0.6 + (i % 2) * 6.15, 2.3 + (i // 2) * 2.35
    rect(s, x, y, 5.95, 2.15, TINT)
    badge(s, x + 0.2, y + 0.2, 0.55, b, CORAL if b == "D" else TEAL, 15)
    textbox(s, x + 0.95, y + 0.2, 4.8, 0.5, t, 17, INK, HEAD, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, x + 0.35, y + 0.85, 5.4, 1.25, code.split("\n"), 14, INK, MONO, space=0)

# 13 ------------------------------------------------------------ verification + timing
s = new_slide("Kiểm chứng code và tốc độ", "3 · MÔ PHỎNG",
              notes="Mọi hàm thống kê đều tự viết: pmf, cdf, hàm gamma không đầy đủ, chi-square, KS. "
                    "scipy chỉ dùng trong file test để chứng minh code đúng. Về tốc độ: thuật toán A vectơ hóa nhanh nhất; "
                    "C chậm vì phải tung đồng xu cho từng ô nhỏ.")
badge(s, 0.6, 1.55, 0.9, "27/27", TEAL, 15)
textbox(s, 1.7, 1.6, 4.6, 0.8, "kiểm tra PASS\n(tests/test_against_scipy.py)", 15, INK, bold=True)
textbox(s, 0.6, 2.75, 5.7, 3.9, [
    "- PMF, CDF, SF tự cài khớp scipy đến sai số 10^{−9} (cả đuôi 10^{−294})",
    "- χ², KS, hàm gamma không đầy đủ tự cài khớp scipy",
    "- E[N(T)], Var[N(T)] của thuật toán A, B, C khớp λT",
    "- Thinning: tốc độ 1,512 so với lý thuyết 1,5",
    "- scipy chỉ dùng trong file test để đối chiếu"], 15, INK, space=9)
cd = CategoryChartData()
cd.categories = ["C. Bernoulli", "A. vòng lặp", "B. Uniform", "A. vectơ hóa"]
cd.add_series("ms / quỹ đạo", (11.5, 9.66, 0.91, 0.13))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6.7), Y(1.5), Inches(6.0), Inches(5.2), cd)
ch = gf.chart
ch.has_title = True
ch.chart_title.text_frame.text = "Thời gian mô phỏng 1 quỹ đạo (ms), λ = 50, T = 100"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
ch.chart_title.text_frame.paragraphs[0].runs[0].font.name = BODY
ch.has_legend = False
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format = "0.00"
pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size = Pt(13)
pl.data_labels.font.color.rgb = INK
ser = pl.series[0]
ser.format.fill.solid()
ser.format.fill.fore_color.rgb = TEAL
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
ch.category_axis.tick_labels.font.size = Pt(13)
ch.category_axis.tick_labels.font.color.rgb = INK
ch.category_axis.format.line.color.rgb = RGBColor(0xC8, 0xD3, 0xD9)

# 14 ------------------------------------------------------------ app 1
s = new_slide("Ứng dụng 1 — Hạt alpha: Rutherford & Geiger (1910)", "4 · ỨNG DỤNG 1: PHÓNG XẠ",
              notes="Thí nghiệm kinh điển đã xác lập phân phối Poisson trong vật lý: 2608 khoảng 7,5 giây, 10.097 hạt. "
                    "λ ước lượng 3,872 hạt mỗi khoảng. Kiểm định chi-square tự cài: p = 0,23, không bác bỏ. "
                    "Var/Mean = 0,955 rất gần 1.")
picture(s, "alpha/01_rutherford_vs_poisson.png", 0.6, 1.5, 8.2, 4.6)
stat(s, 9.2, 1.55, 3.5, "3,872", "hạt / 7,5 s  (λ̂, KTC 95%: 3,80 – 3,95)", TEAL, 38)
stat(s, 9.2, 3.15, 3.5, "p = 0,23", "kiểm định χ² → không bác bỏ Poisson", CORAL, 38)
stat(s, 9.2, 4.75, 3.5, "0,955", "Var/Mean ≈ 1  (p = 0,10)", TEAL, 38)
textbox(s, 0.6, 6.3, 12, 0.5, "Dữ liệu: 2608 khoảng × 7,5 s ≈ 5,4 giờ · 10.097 hạt alpha từ nguồn polonium", 14, MUTED)

# 15 ------------------------------------------------------------ why poisson
s = new_slide("Vì sao phóng xạ là Poisson? — Mô phỏng từ nguyên tử", "4 · ỨNG DỤNG 1: PHÓNG XẠ",
              notes="Mô phỏng 8,9 triệu nguyên tử Po-210, mỗi nguyên tử có thời gian sống mũ với chu kỳ bán rã 138 ngày. "
                    "Trong 5,4 giờ mỗi nguyên tử chỉ có 0,11% khả năng phân rã: tổng của rất nhiều sự kiện hiếm và độc lập "
                    "cho ra quá trình Poisson. Hình phải: đồng vị sống ngắn thì λ giảm dần, đây là Poisson không thuần nhất; "
                    "ước lượng lại chu kỳ bán rã 60,1 giây so với 60 giây thật.")
picture(s, "alpha/02_atoms_to_poisson.png", 0.6, 1.45, 12.1, 3.0)
textbox(s, 0.6, 4.65, 6.4, 2.2, [
    "- **8,9 triệu** nguyên tử Po-210, mỗi nguyên tử chỉ có **0,11%** khả năng phân rã trong 5,4 giờ",
    "- Nhiều sự kiện **hiếm + độc lập** ⇒ Poisson (luật sự kiện hiếm)",
    "- Mô phỏng: χ² p = 0,42 · KS p = 0,08 · Var/Mean = 1,00"], 15, INK, space=8)
picture(s, "alpha/03_short_lived_decay.png", 7.2, 4.6, 5.5, 2.3)

# 16 ------------------------------------------------------------ app 2
s = new_slide("Ứng dụng 2 — Động đất lớn (USGS, 1996 – 2026)", "4 · ỨNG DỤNG 2: ĐỘNG ĐẤT",
              notes="Dữ liệu USGS 30 năm. Dữ liệu thô M≥6 không phải Poisson vì dư chấn: ví dụ ngày 11/03/2011 (Tohoku) "
                    "có 42 trận M≥6. Dùng thuật toán Gardner-Knopoff loại dư chấn: trận chính M≥7 khớp Poisson (p = 0,17 và 0,34). "
                    "Kết luận: Poisson mô tả trận chính, không mô tả dư chấn, vì dư chấn vi phạm giả định độc lập.")
picture(s, "earthquake/01_m7_vs_m6.png", 0.6, 1.45, 8.1, 4.5)
table(s, 8.85, 1.5, 3.85, [
    ["Dữ liệu", "Var/Mean", "χ² p", "KS p"],
    ["M≥7 thô", "1,13", "0,029", "0,047"],
    ["M≥7 trận chính", "1,08", "0,17", "0,34"],
    ["M≥6 thô", "2,78", "4·10^{−12}", "5·10^{−24}"],
    ["M≥6 trận chính", "1,33", "0,014", "0,004"],
], [1.3, 0.95, 0.8, 0.8], size=11, highlight=2, row_h=0.55)
textbox(s, 8.85, 4.4, 3.85, 1.6, ["- Dư chấn ⇒ vi phạm **độc lập**",
                                  "- 11/03/2011 (Tohoku M9,1): 42 trận M≥6 trong 1 ngày",
                                  "- Loại dư chấn: Gardner–Knopoff (1974)"], 13, INK, space=5)
textbox(s, 0.6, 6.15, 12.1, 0.7, "Trận chính M ≥ 7 khớp Poisson với **λ̂ = 13,9 trận/năm**; dữ liệu thô có dư chấn thì không.",
        16, TEAL)

# 17 ------------------------------------------------------------ forecast
s = new_slide("Dùng mô hình: xác suất và kịch bản cho 12 tháng tới", "4 · ỨNG DỤNG 2: ĐỘNG ĐẤT",
              notes="Khi đã có λ, xác suất có ít nhất một trận M≥7 trong d ngày là 1 - e^{-λd}. "
                    "Mô phỏng 10.000 năm bằng thuật toán A: trung bình 14,9 trận, khoảng 90% từ 9 đến 22. "
                    "Số trận thực tế mỗi năm 1997-2026 (vạch dưới hình) nằm gọn trong phân phối này.")
picture(s, "earthquake/02_forecast.png", 0.6, 1.45, 12.1, 3.9)
for i, (v_, l) in enumerate((("25%", "P(≥ 1 trận M≥7 trong 7 ngày)"), ("71%", "P(≥ 1 trận M≥7 trong 30 ngày)"),
                             ("14,9", "trận M≥7 dự kiến năm 2027\n(90%: 9 – 22 trận)"),
                             ("12%", "P(≥ 20 trận trong 1 năm)\nmô phỏng 0,117 · lý thuyết 0,119"))):
    stat(s, 0.7 + i * 3.05, 5.45, 2.9, v_, l, CORAL if i < 2 else TEAL, 32, 13)

# 18 ------------------------------------------------------------ app 3 structure
s = new_slide("Ứng dụng 3 — SSH honeypot 2025: tấn công có phải Poisson?", "4 · ỨNG DỤNG 3: AN NINH MẠNG",
              notes="Dữ liệu honeypot SSH 2025: 145 nghìn sự kiện, 13.897 IP. Mọi kết nối: Var/Mean = 122, rất bùng nổ, "
                    "không phải Poisson. Nhưng thời điểm một IP tấn công mới xuất hiện thì trong một ngày gần Poisson "
                    "(Var/Mean ≈ 1,6). Theo tuần λ thay đổi: Poisson không thuần nhất. Giống động đất: từng lần thử như dư chấn, "
                    "chiến dịch tấn công như trận chính.")
picture(s, "ssh/01_traffic_structure.png", 0.6, 1.45, 12.1, 3.25)
for i, (t, d, a) in enumerate((("(a) Mọi kết nối", "Var/Mean = **122** → không Poisson (bot tấn công dồn dập)", CORAL),
                               ("(b) IP mới, trong 1 ngày", "Var/Mean ≈ **1,58** → gần Poisson", TEAL),
                               ("(b) IP mới, theo tuần", "λ thay đổi → **Poisson không thuần nhất**", TEAL))):
    x = 0.6 + i * 4.1
    rect(s, x, 4.9, 3.85, 1.45, TINT2 if i == 0 else TINT)
    textbox(s, x + 0.2, 4.98, 3.5, 0.45, t, 16, INK, HEAD, bold=True)
    textbox(s, x + 0.2, 5.45, 3.5, 0.85, d, 14, INK)
textbox(s, 0.6, 6.5, 12.1, 0.4, "Dữ liệu: 145.425 sự kiện, 13.897 IP, 27/07 – 14/11/2025 (Boiko & Niiakyi, Zenodo, CC-BY 4.0)",
        12, MUTED)

# 19 ------------------------------------------------------------ detector real
s = new_slide("Bộ phát hiện tấn công dựa trên Poisson — dữ liệu thật", "4 · ỨNG DỤNG 3: AN NINH MẠNG",
              notes="Ý tưởng: dưới giả thuyết Poisson ta tính được chính xác xác suất thấy nhiều IP mới như vậy. "
                    "Nếu xác suất nhỏ hơn 10^-4 thì cảnh báo. Bộ phát hiện bắt trọn đợt botnet 11-14/08/2025, "
                    "ngày 12/08 có 787 IP mới trong khi nền chỉ khoảng 149. Có thêm vài cảnh báo nhỏ do λ dao động.")
picture(s, "ssh/02_detector_real.png", 0.6, 1.45, 12.1, 3.9)
steps = [("1", "λ₀ = trung vị số IP mới của 7 ngày trước"), ("2", "p = P(N ≥ n | λ₀) — hàm tự cài"),
         ("3", "Cảnh báo nếu p < 10^{−4}")]
for i, (b, t) in enumerate(steps):
    badge(s, 0.6, 5.55 + i * 0.47, 0.38, b, TEAL, 11)
    textbox(s, 1.1, 5.5 + i * 0.47, 6.3, 0.45, t, 15, INK)
stat(s, 7.9, 5.4, 4.8, "787 IP mới · 12/08/2025", "nền ≈ 149/ngày → p ≈ 10^{−294}: đợt botnet 11 – 14/08 bị phát hiện trọn",
     CORAL, 26, 14)

# 20 ------------------------------------------------------------ detector simulated
s = new_slide("Mô phỏng có \"đáp án\": báo động giả và khả năng phát hiện", "4 · ỨNG DỤNG 3: AN NINH MẠNG",
              notes="Trong mô phỏng ta biết chính xác khi nào bị tấn công, nên đo được tỷ lệ báo động giả và khả năng phát hiện. "
                    "Tỷ lệ báo động giả mô phỏng khớp công thức lý thuyết P(N >= k). Đường cong bên phải: tấn công phải mạnh "
                    "gấp khoảng 3,5 lần bình thường thì mới bị phát hiện trên 60% với alpha = 10^-4: đánh đổi giữa "
                    "báo động giả và bỏ sót.")
picture(s, "ssh/03_detector_simulation.png", 0.6, 1.45, 12.1, 3.65)
table(s, 0.6, 5.25, 6.6, [
    ["α", "Ngưỡng k", "Báo động giả (lý thuyết)", "Mô phỏng"],
    ["10^{−2}", "11", "7,78·10^{−3}", "7,77·10^{−3}"],
    ["10^{−3}", "13", "9,79·10^{−4}", "9,55·10^{−4}"],
    ["10^{−4}", "15", "9,34·10^{−5}", "8,50·10^{−5}"],
], [0.9, 1.1, 2.6, 2.0], size=12, row_h=0.38)
textbox(s, 7.5, 5.25, 5.2, 1.6, ["- Lưu lượng bình thường 4,6 IP/giờ, tấn công sinh bằng **thinning**",
                                 "- Báo động giả mô phỏng **khớp công thức**",
                                 "- Đánh đổi: α nhỏ → ít báo động giả nhưng dễ bỏ sót"], 14, INK, space=5)

# 21 ------------------------------------------------------------ conclusion
s = new_slide("Kết luận: khi nào Poisson đúng — khi nào sai?", "5 · KẾT LUẬN",
              notes="Ba ứng dụng là ba mức độ: phóng xạ Poisson gần như hoàn hảo; động đất Poisson đúng sau khi loại dư chấn; "
                    "SSH dùng chính độ lệch khỏi Poisson để phát hiện tấn công. Khi giả định bị vi phạm có các mô hình mở rộng.")
cols = [("α", "Phóng xạ", "Poisson gần như hoàn hảo", ["- χ² p = 0,23", "- Nhiều sự kiện hiếm, độc lập"]),
        ("M7", "Động đất", "Đúng sau khi xử lý dữ liệu", ["- Trận chính: p = 0,17 – 0,34", "- Dư chấn vi phạm độc lập"]),
        ("SSH", "An ninh mạng", "Dùng độ lệch để phát hiện", ["- Traffic thô: Var/Mean = 122",
                                                             "- Bắt được botnet, p ≈ 10^{−294}"])]
for i, (b, t, sub, body) in enumerate(cols):
    x = 0.6 + i * 4.1
    rect(s, x, 1.5, 3.85, 3.15, TINT2 if i == 2 else TINT)
    badge(s, x + 0.22, 1.7, 0.65, b, CORAL if i == 2 else TEAL, 14)
    textbox(s, x + 1.05, 1.72, 2.7, 0.6, t, 19, INK, HEAD, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, x + 0.25, 2.5, 3.4, 0.5, sub, 15, TEAL if i < 2 else CORAL, bold=True)
    textbox(s, x + 0.25, 3.05, 3.4, 1.5, body, 15, INK)
table(s, 0.6, 4.95, 12.1, [
    ["Giả định bị vi phạm", "Ví dụ", "Mô hình thay thế"],
    ["λ thay đổi theo thời gian", "IP tấn công theo tuần, nguồn phóng xạ sống ngắn", "Poisson không thuần nhất (thinning)"],
    ["Sự kiện kéo theo sự kiện", "Dư chấn, đợt botnet", "Hawkes process (tự kích thích)"],
    ["Nhiều sự kiện cùng lúc", "Một bot gửi hàng trăm kết nối", "Compound Poisson"],
], [3.6, 4.6, 3.9], size=13, row_h=0.45)

# 22 ------------------------------------------------------------ demo
s = new_slide("Demo và mã nguồn", "5 · KẾT LUẬN",
              notes="Demo trực tiếp: chạy python code/demo_live.py. Kéo thanh trượt λ và T, đổi thuật toán, "
                    "bấm Attack để xem bộ phát hiện, bấm Bus paradox. Toàn bộ code và dữ liệu có trên GitHub.")
textbox(s, 0.6, 1.5, 5.8, 0.5, "Chạy lại toàn bộ:", 17, INK, HEAD, bold=True)
textbox(s, 0.6, 2.05, 5.8, 1.6, ["python code/fetch_data.py", "python code/run_all.py", "python code/demo_live.py"],
        15, TEAL, MONO, space=6)
textbox(s, 0.6, 3.55, 5.8, 2.4, ["- **rng.py**: Exp, Poisson, Box–Muller từ U(0,1)",
                                 "- **poisson_process.py**: thuật toán A, B, C, D",
                                 "- **validation.py**: χ², KS, Var/Mean, MLE tự cài",
                                 "- **app_alpha / app_earthquake / app_ssh**: 3 ứng dụng"], 15, INK, space=6)
textbox(s, 0.6, 6.0, 5.8, 0.5, "github.com/DucHuy03/TKUD-Poission-Process", 15, CORAL, bold=True)
picture(s, "demo_live_preview.png", 6.7, 1.5, 6.0, 5.2)

# 23 ------------------------------------------------------------ references
s = new_slide("Tài liệu tham khảo", notes="")
textbox(s, 0.6, 1.5, 12.1, 5.4, [
    "- Ross, S. M. (2019). Introduction to Probability Models, 12th ed. Academic Press.",
    "- Rutherford, E., Geiger, H. (1910). The probability variations in the distribution of α particles. Phil. Mag. 20, 698–707.",
    "- U.S. Geological Survey. ANSS Comprehensive Earthquake Catalog (ComCat). earthquake.usgs.gov",
    "- Gardner, J. K., Knopoff, L. (1974). Is the sequence of earthquakes in Southern California, with aftershocks removed, Poissonian? BSSA 64(5).",
    "- Boiko, V., Niiakyi, O. (2026). A 4-Month Dataset of SSH Botnet Interactions and Command Payloads. Zenodo, doi:10.5281/zenodo.19629700.",
    "- Lewis, P. A. W., Shedler, G. S. (1979). Simulation of nonhomogeneous Poisson processes by thinning. Naval Res. Logistics Q. 26(3).",
    "- Knuth, D. E. (1997). The Art of Computer Programming, Vol. 2: Seminumerical Algorithms, 3rd ed.",
    "- Press, W. H. et al. (2007). Numerical Recipes, 3rd ed. Cambridge University Press (incomplete gamma, KS)."],
    14, INK, space=8)

# 24 ------------------------------------------------------------ thanks
# reuse the template's THANK YOU slide and move it to the end
OFF[0] = 0.0
s = THANKS
for sh in s.shapes:
    if sh.has_text_frame and "THANK YOU" in sh.text_frame.text:
        sh.text_frame.paragraphs[0].runs[0].text = "XIN CẢM ƠN!"
        for r in sh.text_frame.paragraphs[0].runs[1:]:
            r.text = ""
textbox(s, 6.13, 4.3, 5.93, 0.6, "Hỏi & đáp", 26, MUTED, HEAD, italic=True, align=PP_ALIGN.CENTER)
textbox(s, 6.13, 5.0, 5.93, 0.5, "github.com/DucHuy03/TKUD-Poission-Process", 15, MUTED, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = "Cảm ơn thầy cô và các bạn, mời đặt câu hỏi."
el = next(e for e in sld_ids if prs.part.related_part(e.rId) is s.part)
sld_ids.remove(el)
sld_ids.append(el)

# give every slide (and notes) part a unique sequential name: deleting template slides
# makes python-pptx hand out names that collide with the kept thank-you slide
from pptx.opc.packuri import PackURI  # noqa: E402
for i, sl in enumerate(prs.slides, 1):
    sl.part.partname = PackURI(f"/ppt/slides/slide{i}.xml")
    if sl.has_notes_slide:
        sl.notes_slide.part.partname = PackURI(f"/ppt/notesSlides/notesSlide{i}.xml")

prs.save(OUT)
print("saved", OUT, "-", len(prs.slides), "slides")
