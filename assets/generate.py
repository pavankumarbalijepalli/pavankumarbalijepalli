#!/usr/bin/env python3
"""Generates the animated SVGs used in the profile README (the "trailer").

    pip install fonttools brotli
    python3 assets/generate.py        # rewrites assets/*.svg

Art is drawn with monospace glyphs on a character grid, in the balijepallipavan
palette (D:/bunnybethinking/design-system/project/tokens.json). Fonts (assets/fonts, SIL OFL) are subset and embedded in each SVG,
so GitHub shows real type and the ASCII stays aligned on every machine.
"""
import base64
import io
import os
import random
from html import escape

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = "@balijepallipavan"

# palette (design-system tokens)
BG, SURFACE, INK, INK_MUTED = "#F4FAFF", "#FFFFFF", "#00314F", "#2F6280"   # surface, surface-raised, ink, ink-muted
COBALT, MIST, BORDER = "#006199", "#8ACFF8", "#B9D9EC"               # blue, sky, border
SUN, MUTED_NIGHT = "#FFD444", "#A9CFE6"                                # sun; ink-muted on the night ground

FS, LH = 14, 18           # grid font size and line height (px)
CW = FS * 0.6             # JetBrains Mono advance is exactly 0.6em
COLS = 138
WIDTH = int(COLS * CW + 56)
X0, Y0 = 26, 32

MONO = "'PKB Mono', ui-monospace, Menlo, Consolas, monospace"
DISPLAY = "'PKB Grotesk', 'Space Grotesk', 'Helvetica Neue', Arial, sans-serif"
SERIF = "'PKB Lora', Georgia, serif"
SANS = "'PKB Grotesk', 'Helvetica Neue', Arial, sans-serif"
ASCII = "".join(chr(c) for c in range(32, 127)) + "·"


# --------------------------------------------------------------------------- fonts
def font_face(alias, file, text, weight=400, style="normal"):
    """@font-face with the font subset to `text`, as an embedded woff2 data URI."""
    font = TTFont(os.path.join(HERE, "fonts", file))
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"]          # no ligatures: keeps ASCII art literal
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{alias}';font-weight:{weight};font-style:{style};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


def mono_face():
    return font_face("PKB Mono", "JetBrainsMono-Regular.woff2", ASCII)


# --------------------------------------------------------------------------- grid
class Canvas:
    def __init__(self, rows, cols=COLS):
        self.rows, self.cols = rows, cols
        self.g = [[(" ", None) for _ in range(cols)] for _ in range(rows)]

    def put(self, r, c, text, cls, opaque=False):
        for i, ch in enumerate(text):
            if 0 <= r < self.rows and 0 <= c + i < self.cols and (ch != " " or opaque):
                self.g[r][c + i] = (ch, cls)

    def art(self, r, c, lines, cls, masks=None, palette=None):
        for i, line in enumerate(lines):
            mask = masks[i] if masks and i < len(masks) else ""
            for j, ch in enumerate(line):
                k = mask[j] if j < len(mask) else "."
                self.put(r + i, c + j, ch, palette.get(k, cls) if palette else cls)

    def svg(self, x0=X0, y0=Y0):
        out = []
        for r, row in enumerate(self.g):
            if all(ch == " " for ch, _ in row):
                continue
            last = max(i for i, (ch, _) in enumerate(row) if ch != " ")
            runs = []
            for ch, cls in row[: last + 1]:
                key = cls if ch != " " else None
                if runs and runs[-1][0] == key:
                    runs[-1][1] += ch
                else:
                    runs.append([key, ch])
            parts = "".join(escape(t) if c is None else f'<tspan class="{c}">{escape(t)}</tspan>'
                            for c, t in runs)
            out.append(f'<text x="{x0}" y="{y0 + r * LH}">{parts}</text>')
        return "\n".join(out)


class Anim:
    """CSS keyframes for timed reveals within a looping cycle."""

    def __init__(self, period):
        self.T, self.css, self.n = period, [], 0

    def reveal(self, t_on, hide_at=0.955):
        self.n += 1
        name = f"k{self.n}"
        on = max(0.01, min(t_on / self.T, hide_at - 0.01)) * 100
        off = hide_at * 100
        self.css.append(
            f".{name}{{animation:{name} {self.T}s linear infinite}}"
            f"@keyframes {name}{{0%,{on - 0.01:.2f}%{{fill-opacity:0}}"
            f"{on:.2f}%,{off - 0.01:.2f}%{{fill-opacity:1}}{off:.2f}%,100%{{fill-opacity:0}}}}")
        return name


def wrap_svg(h, style, body, title, desc, fonts, light=False):
    """Dark (navy ground) by default; light=True gives the paper ground with a blueprint grid."""
    w = WIDTH
    if light:
        colors = f".p{{{{fill:{INK}}}}} .m{{{{fill:{COBALT}}}}} .d{{{{fill:{INK_MUTED}}}}}"
        ground = (f'<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
                  f'<path d="M40 0H0V40" fill="none" stroke="{BORDER}" stroke-width="1"/></pattern></defs>'
                  f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>'
                  f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="url(#grid)" opacity=".45"/>')
    else:
        colors = f".p{{{{fill:{BG}}}}} .m{{{{fill:{MIST}}}}} .d{{{{fill:{MUTED_NIGHT}}}}}"
        ground = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{INK}"/>'
    colors = colors.replace("{{", "{").replace("}}", "}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d" xml:space="preserve">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(desc)}</desc>
<style>
{chr(10).join(fonts)}
text{{font-family:{MONO};font-size:{FS}px;white-space:pre;font-variant-ligatures:none}}
{colors}
{style}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important;fill-opacity:1!important;opacity:1!important}}}}
</style>
{ground}
{body}
</svg>
"""


def frame(cv, fig, label, sheet):
    rows = cv.rows
    cv.put(0, 0, "+--", "d"); cv.put(0, COLS - 3, "--+", "d")
    cv.put(rows - 1, 0, "+--", "d"); cv.put(rows - 1, COLS - 3, "--+", "d")
    cv.put(0, 5, fig, "m"); cv.put(0, 6 + len(fig), label, "d")
    cv.put(rows - 1, COLS - 40, BRAND, "m")
    cv.put(rows - 1, COLS - 22, f"// sheet {sheet} of 3", "d")


def stars(cv, n, avoid, seed, classes):
    rnd = random.Random(seed)
    placed = 0
    while placed < n:
        r, c = rnd.randrange(1, cv.rows - 1), rnd.randrange(1, cv.cols - 1)
        if any(r0 <= r <= r1 and c0 <= c <= c1 for r0, c0, r1, c1 in avoid) or cv.g[r][c][0] != " ":
            continue
        cv.put(r, c, rnd.choice("..+·"), rnd.choice(classes))
        placed += 1


TWINKLE = """.tw0,.tw1,.tw2,.tw3{animation:tw 4s ease-in-out infinite}
.tw1{animation-delay:1s} .tw2{animation-delay:2.2s} .tw3{animation-delay:3.1s}
@keyframes tw{0%,100%{fill-opacity:.25}50%{fill-opacity:1}}"""


# ============================================================================ HERO
PORTRAIT_RAMP = " .:-=+*#%@"


def portrait_svg(x, y, fs, dev_step):
    """assets/portrait.txt in ink, blue and sky strokes by tone."""
    lh = fs * 1.2
    lines = open(os.path.join(HERE, "portrait.txt"), encoding="utf-8").read().split("\n")
    tone = lambda ch: ("pa" if PORTRAIT_RAMP.index(ch) >= 6 else
                       "pb" if PORTRAIT_RAMP.index(ch) >= 3 else "pc")
    out = []
    for r, line in enumerate(lines):
        if not line.strip():
            continue
        runs = []
        for ch in line:
            k = None if ch == " " else tone(ch)
            if runs and runs[-1][0] == k:
                runs[-1][1] += ch
            else:
                runs.append([k, ch])
        body = "".join(escape(t) if k is None else f'<tspan class="{k}">{escape(t)}</tspan>' for k, t in runs)
        out.append(f'<text class="dev" style="font-size:{fs}px;animation-delay:{r * dev_step:.2f}s" '
                   f'x="{x}" y="{y + (r + 1) * lh:.1f}">{body}</text>')
    return "\n".join(out), len(lines), max(map(len, lines)) * fs * 0.6, len(lines) * lh


def hero():
    ROWS, T = 26, 16.0
    a = Anim(T)
    cv = Canvas(ROWS)
    frame(cv, "FIG. 01", " PAVAN", 1)

    # portrait: chalk strokes, developing top to bottom, a soft light sweeping over
    px, py = 46, 52
    portrait, p_rows, p_w, p_h = portrait_svg(px, py, 7.0, 0.045)
    sweep = (f'<clipPath id="pclip"><rect x="{px}" y="{py}" width="{p_w:.0f}" height="{p_h:.0f}"/></clipPath>'
             f'<g clip-path="url(#pclip)"><rect class="scan" x="{px}" y="{py - 40}" width="{p_w:.0f}" '
             f'height="40" fill="url(#sweep)"/></g>')

    # name block, set in the brand's type
    tx = 424
    name = (f'<text x="{tx}" y="118" style="font-family:{DISPLAY};font-weight:700;font-size:56px;'
            f'letter-spacing:-0.5px" class="p rise">Pavan Kumar Balijepalli</text>'
            f'<text x="{tx + 2}" y="158" style="font-family:{SERIF};font-style:italic;font-size:21px" '
            f'class="m rise r2">building things that think, ship, and hold up in production.</text>'
            f'<text x="{tx + 2}" y="196" style="font-family:{SANS};font-weight:500;font-size:16px" class="rise r3">'
            f'<tspan class="p">AI Lead</tspan><tspan class="m"> @ Cigna</tspan>'
            f'<tspan class="d">   ·   </tspan><tspan class="p">7+ yrs in AI/ML</tspan></text>'
            f'<rect x="{tx + 2}" y="214" width="96" height="2" fill="{COBALT}" class="rise r3"/>')

    # terminal
    TR, TC, TW = 12, 47, 87
    title = " pavan@balijepallipavan: ~ "
    cv.put(TR, TC, ".--" + title + "-" * (TW - 5 - len(title)) + ".", "d")
    cv.put(TR, TC + 3, title, "m")
    for i in range(1, 10):
        cv.put(TR + i, TC, "|", "d"); cv.put(TR + i, TC + TW - 1, "|", "d")
    cv.put(TR + 10, TC, "'" + "-" * (TW - 2) + "'", "d")

    t, row = 1.2, TR + 1

    def cmd(text, pause=0.45):
        nonlocal t, row
        cv.put(row, TC + 2, "$", "m " + a.reveal(t))
        for j, ch in enumerate(text):
            t += 0.06
            cv.put(row, TC + 4 + j, ch, "p " + a.reveal(t))
        t += pause
        return TC + 4 + len(text)

    def out(segs, gap=0.12):
        nonlocal t, row
        cls_t = a.reveal(t)
        col = TC + 4
        for text, c in segs:
            cv.put(row, col, text, f"{c} {cls_t}")
            col += len(text)
        t += gap
        row += 1

    cmd("cat now.txt"); row += 1
    for k, v in [("shipping", "agentic systems, built to last"),
                 ("studying", "pretraining slms, and finetuning"),
                 ("teaching", "guest lectures @ BITS Pilani WILP"),
                 ("open", "TeLLM, phi2-sqlcoder on Hugging Face")]:
        out([(f"{k} ", "m"), ("." * (11 - len(k)), "d"), ("  " + v, "p")])
    row += 1; t += 0.5
    end = cmd("./think --hard --no-hype", pause=0.2)
    bar_c, bar_w = end + 3, 24
    cv.put(row, bar_c, "[", "m " + a.reveal(t)); cv.put(row, bar_c + bar_w + 1, "]", "m " + a.reveal(t))
    for j in range(bar_w):
        cv.put(row, bar_c + 1 + j, ".", "d " + a.reveal(t))
        cv.put(row, bar_c + 1 + j, "#", "p " + a.reveal(t + 0.1 + j * 0.06), opaque=True)
    t += 0.1 + bar_w * 0.06 + 0.4
    row += 1
    out([("> ", "m"), ("what is the model ", "p"), ("actually", "m"), (" doing?", "p")], gap=0.8)
    cv.put(row, TC + 2, "$", "m " + a.reveal(t))
    cursor_x, cursor_y, cursor_on = X0 + (TC + 4) * CW, Y0 + row * LH - 13, t / T * 100

    stars(cv, 22, [(0, 0, ROWS - 1, 46), (1, 46, 11, COLS - 1), (TR, TC - 1, TR + 10, TC + TW)],
          seed=5, classes=["s tw0", "s tw1", "s tw2", "m tw3"])

    H = ROWS * LH + 30
    style = f"""
.pa{{fill:{INK}}} .pb{{fill:{COBALT}}} .pc{{fill:{MIST}}} .s{{fill:{MIST}}}
.dev{{animation:dev 1.4s ease-out both}}
@keyframes dev{{0%{{fill-opacity:0}}40%{{fill-opacity:.35}}100%{{fill-opacity:1}}}}
.scan{{animation:scan 7s ease-in-out 2.2s infinite}}
@keyframes scan{{0%{{transform:translateY(0)}}70%,100%{{transform:translateY({p_h + 40:.0f}px)}}}}
.rise{{animation:rise 1s ease-out .3s both}} .r2{{animation-delay:.6s}} .r3{{animation-delay:.9s}}
@keyframes rise{{0%{{opacity:0;transform:translateY(8px)}}100%{{opacity:1;transform:none}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.curwrap{{animation:cw {T}s linear infinite}}
@keyframes cw{{0%,{cursor_on - 0.01:.2f}%{{opacity:0}}{cursor_on:.2f}%,95.49%{{opacity:1}}95.5%,100%{{opacity:0}}}}
{TWINKLE}
{chr(10).join(a.css)}
"""
    used = "Pavan Kumar Balijepalli"
    fonts = [mono_face(),
             font_face("PKB Lora", "Lora-Italic.woff2",
                       "building things that think, ship, and hold up in production.", 400, "italic"),
             font_face("PKB Grotesk", "SpaceGrotesk-Medium.woff2",
                       used + "Lead Data Scientist / AI Lead @ Cigna · 7+ yrs in AI/ML", 500)]
    defs = (f'<defs><linearGradient id="sweep" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{COBALT}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{COBALT}" stop-opacity=".14"/></linearGradient></defs>')
    cursor = (f'<g class="curwrap"><rect class="cur" x="{cursor_x:.1f}" y="{cursor_y}" width="8" '
              f'height="16" fill="{COBALT}"/></g>')
    body = defs + portrait + "\n" + sweep + "\n" + name + "\n" + cv.svg() + "\n" + cursor
    return wrap_svg(H, style, body, "Pavan Kumar Balijepalli",
                    "An ASCII self-portrait in blue, beside the name Pavan Kumar "
                    "Balijepalli, the line 'building things that think, ship, and hold up in production', "
                    "Lead Data Scientist / AI Lead at Cigna, 7+ years in AI/ML, and a terminal: shipping "
                    "agentic systems, studying M.Tech AIML at BITS Pilani, guest lecturing at BITS Pilani "
                    "WILP, TeLLM and phi2-sqlcoder on Hugging Face.", fonts, light=True)


# =========================================================================== BRAND
def brand():
    ROWS = 12
    cv = Canvas(ROWS)
    frame(cv, "FIG. 02", " THE VILLAGE", 2)

    line1 = "AI/ML for people who feel like outsiders in AI."
    line2 = "be the mentor I never had."
    text = (f'<text x="48" y="104" style="font-family:{DISPLAY};font-weight:700;font-size:48px" '
            f'class="p">{BRAND}</text>'
            f'<text x="50" y="146" style="font-family:{SANS};font-size:19px" class="p">{escape(line1)}</text>'
            f'<text x="50" y="180" style="font-family:{SERIF};font-style:italic;font-size:19px" class="m">'
            f'{escape(line2)}</text>')

    # a little village, windows lighting up one by one (houses share one ground line)
    small = ["   /\\   ", "  /  \\  ", " /____\\ ", " | [] | ", " |_[]_| "]
    tall = ["   /\\   ", "  /  \\  ", " /____\\ ", " | [] | ", " | [] | ", " |_[]_| "]
    wide = ["    /\\      ", "   /  \\____ ", "  /____\\   \\", "  | [] | [] |", "  |_[]_|____|"]
    ground, c, win = 8, 80, 0
    for art in [small, tall, wide, small, tall, small]:
        top = ground - len(art)
        for i, line in enumerate(art):
            for j, ch in enumerate(line):
                if ch != " ":
                    cv.put(top + i, c + j, ch, "m")
            k = line.find("[]")
            while k != -1:
                cv.put(top + i, c + k, "[]", f"win w{win % 6}")
                win += 1
                k = line.find("[]", k + 2)
        c += max(map(len, art))
    cv.put(ground, 79, "-" * (c - 79 + 1), "d")
    cv.put(ground + 1, 80, "a village, not an audience.", "d")
    cv.put(1, 96, "+", "m tw0"); cv.put(1, 84, ".", "d tw1"); cv.put(2, 112, "+", "d tw2"); cv.put(1, 124, ".", "m tw3")

    H = ROWS * LH + 30
    style = f"""
.win{{fill:{INK_MUTED};animation:win 6s ease-in-out infinite}}
.w1{{animation-delay:.8s}} .w2{{animation-delay:1.9s}} .w3{{animation-delay:2.7s}} .w4{{animation-delay:3.6s}} .w5{{animation-delay:4.4s}}
@keyframes win{{0%,100%{{fill:{INK_MUTED}}}30%,70%{{fill:{BG}}}}}
{TWINKLE}
"""
    fonts = [mono_face(),
             font_face("PKB Lora", "Lora-Italic.woff2", line2, 400, "italic"),
             font_face("PKB Grotesk", "SpaceGrotesk-Medium.woff2", BRAND + line1, 500)]
    return wrap_svg(H, style, text + "\n" + cv.svg(), BRAND,
                    f"{BRAND}: {line1} {line2} A little ASCII village: a village, not an audience.", fonts)


# ========================================================================== FOOTER
def footer():
    """The roadmap: step dots filling in one at a time (design system StepDots), no water imagery."""
    ROWS = 12
    cv = Canvas(ROWS)
    frame(cv, "FIG. 03", " THE ROADMAP", 3)
    stops = ["first video", "build first", "ten minutes a day", "the village"]
    n, T = len(stops), 10.0
    x0, x1, y = 90, WIDTH - 150, 112
    step = (x1 - x0) / (n - 1)
    css, dots = [], [f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{MUTED_NIGHT}" stroke-width="2" stroke-dasharray="2 8"/>']
    for i, label in enumerate(stops):
        x = x0 + i * step
        on, off = i / n * 100, (i + 1) / n * 100 if i < n - 1 else 100
        css.append(f".now{i}{{animation:now{i} {T}s steps(1) infinite}}"
                   f"@keyframes now{i}{{0%{{opacity:0}}{on:.1f}%{{opacity:1}}{off:.1f}%,100%{{opacity:0}}}}")
        css.append(f".done{i}{{animation:done{i} {T}s steps(1) infinite}}"
                   f"@keyframes done{i}{{0%{{opacity:0}}{off:.1f}%{{opacity:1}}}}")
        dots.append(f'<circle cx="{x:.0f}" cy="{y}" r="9" fill="{INK}" stroke="{BG}" stroke-width="2"/>'
                    f'<circle class="done{i}" cx="{x:.0f}" cy="{y}" r="9" fill="{MIST}" stroke="{MIST}" stroke-width="2"/>'
                    f'<circle class="now{i}" cx="{x:.0f}" cy="{y}" r="13" fill="{SUN}" stroke="{BG}" stroke-width="2"/>'
                    f'<text x="{x:.0f}" y="{y + 44}" text-anchor="middle" style="font-family:{SANS};font-weight:500;font-size:18px" class="p">{escape(label)}</text>')
    # still frame for reduced motion: earlier stops done, one current, the last still to come
    still = n - 2
    css.append("@media (prefers-reduced-motion: reduce){"
               + "".join(f".now{i}{{opacity:{int(i == still)}!important}}.done{i}{{opacity:{int(i < still)}!important}}"
                         for i in range(n)) + "}")
    motto = "Learn AI without the panic."
    body = (cv.svg() + "\n" + "\n".join(dots) +
            f'\n<text x="48" y="{ROWS * LH - 2}" style="font-family:{SERIF};font-style:italic;font-size:20px" class="m">{motto}</text>')
    fonts = [mono_face(), font_face("PKB Lora", "Lora-Italic.woff2", motto, 400, "italic"),
             font_face("PKB Grotesk", "SpaceGrotesk-Medium.woff2", "".join(stops), 500)]
    return wrap_svg(ROWS * LH + 30, "\n".join(css), body, "The roadmap",
                    "A roadmap of step dots filling in one at a time: first video, build first, ten minutes a day, "
                    "the village. Learn AI without the panic.", fonts)


if __name__ == "__main__":
    for name, fn in [("hero", hero), ("brand", brand), ("footer", footer)]:
        path = os.path.join(HERE, f"{name}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(fn())
        print("wrote", path, os.path.getsize(path), "bytes")
