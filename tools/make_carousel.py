"""Render a Peaklip carousel (1080x1350 JPEG slides) from a small spec.

    python tools/make_carousel.py carousels/howto-01.json   ->  images/howto-01/1.jpg, 2.jpg, ...

Spec: {"id": "howto-01", "slides": [
  {"kind": "cover", "kicker": "HOW TO", "title": "3 hours of stream. 5 clips.", "sub": "The whole process, in 5 steps."},
  {"kind": "step", "n": 1, "title": "Import your stream", "text": "…", "visual": "import|moments|look|approve|post|split|bubble|reaction|fill|fit|auto|voices|talk|switch|words|voicefix|when|background|power|platforms|payoff|react|alone|others|pc|original|bin|frames|preview|scrub|start|end|keys"},
  {"kind": "cta", "title": "10 free clips, no card.", "sub": "Link in bio."}]}
Look: dark #0E0E12 / paper #F2F0EB, yellow #FFC94A, Poppins + Montserrat Black. Every slide carries "swipe" and a page count.
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
ROOT = HERE.parent
F = HERE / "fonts"
FACES = "".join(f"@font-face{{font-family:Poppins;font-weight:{w};src:url('file://{F}/poppins-latin-{w}-normal.woff2')}}"
                for w in (400, 500, 600, 700)) + \
    f"@font-face{{font-family:Montserrat;font-weight:900;src:url('file://{F}/montserrat-latin-900-normal.woff2')}}"
INK, PAPER, YEL = "#0E0E12", "#F2F0EB", "#FFC94A"
CARD = "#18181E"
VOICE2, SPOKEN = "#5CE1FF", "#FFD400"     # the app's second-voice and spoken-word colours (Classic style)

CSS = f"""{FACES}
*{{box-sizing:border-box}} body{{margin:0}}
.s{{width:1080px;height:1350px;position:relative;overflow:hidden;font-family:Poppins;padding:90px 84px;display:flex;flex-direction:column}}
.dark{{background:{INK};color:{PAPER}}} .paper{{background:{PAPER};color:{INK}}} .yel{{background:{YEL};color:{INK}}}
.top{{display:flex;justify-content:space-between;font-size:28px;font-weight:600;letter-spacing:3px}}
.top .r{{opacity:.6}}
.big{{font-family:Montserrat;font-weight:900;letter-spacing:-4px;line-height:.98}}
.body{{flex:1;display:flex;flex-direction:column;justify-content:center;gap:34px}}
.txt{{font-size:42px;line-height:1.36;font-weight:500;max-width:860px}}
.dark .txt{{opacity:.82}}
.num{{font-family:Montserrat;font-weight:900;font-size:150px;line-height:1;color:{YEL}}}
.paper .num{{color:{INK};background:{YEL};display:inline-block;padding:0 34px;border-radius:30px;font-size:120px;line-height:1.22;width:max-content}}
.foot{{display:flex;justify-content:space-between;align-items:center;font-size:28px;font-weight:600}}
.dots{{display:flex;gap:12px}} .dots i{{width:14px;height:14px;border-radius:50%;background:currentColor;opacity:.25}} .dots i.on{{opacity:1;background:{YEL}}}
.paper .dots i.on{{background:{INK}}} .yel .dots i.on{{background:{INK}}}
.vis{{height:300px;display:flex;align-items:center}}
.card{{background:{CARD};color:{PAPER};border-radius:28px;padding:26px 30px;font-size:30px;font-weight:600}}
.paper .card{{box-shadow:0 18px 40px rgba(14,14,18,.18)}}
.row{{display:flex;align-items:center;gap:20px}}
.chip{{border-radius:99px;padding:6px 20px;font-size:24px;font-weight:700;background:{YEL};color:{INK}}}
.chip.g{{background:#3a3a44;color:{PAPER}}}
.bar{{height:14px;border-radius:7px;background:#3a3a44;position:relative;width:100%}}
.bar b{{position:absolute;top:-6px;height:26px;border-radius:7px;background:{YEL}}}
.clip{{width:150px;height:260px;border-radius:22px;background:linear-gradient(160deg,#2a2a34,#14141a);border:3px solid #2e2e38;position:relative}}
.clip.on{{border-color:{YEL}}} .clip:after{{content:"";position:absolute;left:18px;right:18px;bottom:30px;height:12px;border-radius:6px;background:{PAPER};opacity:.85}}
.vis.lay{{height:390px}}
.ph{{width:190px;height:338px;flex:none;border-radius:30px;border:4px solid #2e2e38;overflow:hidden;position:relative;background:#14141a}}
.ph.on{{border-color:{YEL}}}
.wide{{width:286px;height:161px;flex:none;border-radius:20px;border:4px solid #2e2e38;overflow:hidden;position:relative}}
.wide.on{{border-color:{YEL}}}
.crop{{position:absolute;top:0;bottom:0;left:146px;width:86px;border:4px solid {YEL};border-radius:12px;background:rgba(255,201,74,.14)}}
.gm{{background:radial-gradient(circle at var(--dx,68%) 42%,rgba(255,201,74,.6) 0 18px,transparent 19px),linear-gradient(160deg,#3a3a48,#16161c)}}
.blr{{background:radial-gradient(circle at 68% 42%,rgba(255,201,74,.3),transparent 62%),linear-gradient(160deg,#2c2c38,#1a1a22)}}
.cm{{background:{PAPER};position:relative;overflow:hidden}}
.cm:before{{content:"";position:absolute;left:50%;top:20%;width:34%;aspect-ratio:1;transform:translateX(-50%);border-radius:50%;background:#8f8a80}}
.cm:after{{content:"";position:absolute;left:50%;top:58%;width:64%;height:70%;transform:translateX(-50%);border-radius:50% 50% 0 0;background:#8f8a80}}
.cm.full:before{{width:46%;top:24%}} .cm.full:after{{width:88%;top:62%}}
.bub{{position:absolute;left:16px;top:28px;width:76px;height:76px;border-radius:50%;border:6px solid {YEL}}}
.inset{{position:absolute;left:10px;bottom:10px;width:54px;height:54px;border-radius:12px}}
.arr{{font-size:64px;font-weight:700;line-height:1}}
.lab{{font-size:28px;font-weight:600;line-height:1.2;opacity:.75;text-align:center}}
.col{{display:flex;flex-direction:column;align-items:center;gap:10px}}
.paper .ph,.paper .wide{{box-shadow:0 14px 30px rgba(14,14,18,.22)}}
.frm{{width:100%;height:232px;border-radius:28px;background:linear-gradient(160deg,#3a3a48,#16161c);display:flex;align-items:flex-end;justify-content:center;padding-bottom:36px}}
.paper .frm{{box-shadow:0 14px 30px rgba(14,14,18,.22)}}
.cap{{font-family:Montserrat;font-weight:900;font-size:46px;line-height:1.1;color:#fff;white-space:nowrap;-webkit-text-stroke:9px #000;paint-order:stroke fill}}
.cap.v2{{color:{VOICE2}}} .cap em{{font-style:normal;color:{SPOKEN}}}
.who{{width:250px;flex:none}} .trk{{flex:1;height:30px}} .trk b{{display:block;height:30px;border-radius:15px}}
.cell{{border:3px solid #3a3a44;border-radius:14px;padding:8px 18px;width:270px;flex:none;white-space:nowrap}}
.tick{{width:40px;height:40px;flex:none;border-radius:10px;background:{YEL};display:flex;align-items:center;justify-content:center}}
.radio{{width:32px;height:32px;flex:none;border-radius:50%;border:4px solid #6a6a76}} .radio.on{{border:10px solid {YEL}}}
.tile{{flex:1 1 0;min-width:0;height:290px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;text-align:center;padding:20px 10px;border:3px solid #2e2e38;white-space:nowrap}}
.tile.on{{border-color:{YEL}}} .tile small{{font-size:27px;line-height:1.3;font-weight:500;opacity:.7}}
"""

def visual(key):
    if key == "import":
        return """<div class=card style="width:100%"><div class=row style="justify-content:space-between"><span>Friday stream.mp4</span><span class=chip>3:02:41</span></div>
        <div class=bar style="margin-top:26px"><b style="left:0;width:100%;background:#4a4a56;opacity:.6"></b></div></div>"""
    if key == "moments":
        rows = "".join(f"<div class=row style='justify-content:space-between;padding:10px 0'><span>{t}</span><span class='chip{c}'>{v}</span></div>"
                       for t, v, c in (("1:12:08", "Great", ""), ("2:03:55", "Great", ""), ("0:41:20", "Good", " g")))
        return f"<div class=card style='width:100%'>{rows}</div>"
    if key == "look":
        return "<div class=row style='gap:26px'>" + "".join(f"<div class='clip{' on' if i == 1 else ''}'></div>" for i in range(3)) + "</div>"
    if key == "approve":
        return f"""<div class=card style="width:100%"><div class=row style="justify-content:space-between"><span>Clip 2 of 5</span><span class=chip>Approve</span></div>
        <div class=bar style="margin-top:26px"><b style="left:18%;width:30%"></b></div></div>"""
    if key == "post":
        return "<div class=row style='gap:22px'>" + "".join(f"<div class=card style='font-size:34px;padding:30px 36px'>{n}</div>" for n in ("YouTube", "Instagram", "TikTok")) + "</div>"
    if key in LAYOUT_VISUALS:
        return LAYOUT_VISUALS[key]()
    if key in CAPTION_VISUALS:
        return CAPTION_VISUALS[key]()
    if key in SCHEDULE_VISUALS:
        return SCHEDULE_VISUALS[key]()
    if key in PICK_VISUALS:
        return PICK_VISUALS[key]()
    if key in KEEP_VISUALS:
        return KEEP_VISUALS[key]()
    if key in TRIM_VISUALS:
        return TRIM_VISUALS[key]()
    return ""

# Caption slides: captions as they look on a clip, and where the voice of a line is changed.
def _frame(text, who):
    return f"<div class=col style='flex:1'><div class=frm>{text}</div><div class=lab>{who}</div></div>"
def _talk():
    rows = "".join(f"<div class=row style='padding:22px 0'><span class=who style='color:{c}'>{w}</span>"
                   f"<div class=trk><b style='width:{pc}%;background:{c}'></b></div></div>"
                   for w, c, pc in (("Main voice", "#FFFFFF", 100), ("Voice 2", VOICE2, 30)))
    return f"<div class=card style='width:100%'>{rows}</div>"
def _switch():
    lines = "".join(f"<div class='cap{v}' style='align-self:{side};padding:14px 24px'>{t}</div>"
                    for t, v, side in (("watch this", "", "flex-start"), ("behind you!", " v2", "flex-end"),
                                       ("where?!", "", "flex-start")))
    return f"<div class=frm style='height:300px;flex-direction:column;justify-content:center;align-items:stretch;padding:0 40px'>{lines}</div>"
def _words():
    said = ("that", "was", "close")
    lines = "".join("<div class=cap style='padding:12px 0'>" +
                    " ".join(f"<em>{w}</em>" if k == i else w for k, w in enumerate(said)) + "</div>" for i in range(3))
    return f"<div class=frm style='height:300px;flex-direction:column;justify-content:center;align-items:center;padding:0'>{lines}</div>"
def _voicefix():
    def row(t, voice, words, style=""):
        return (f"<div class=row style='padding:12px 0'><span style='width:100px;flex:none;opacity:.6'>{t}</span>"
                f"<span class=cell style='{style}'>{voice} &#9662;</span><span style='white-space:nowrap'>{words}</span></div>")
    head = ("<div class=row style='font-size:24px;opacity:.55;padding-bottom:6px'><span style='width:100px'>Time</span>"
            "<span style='width:270px'>Voice</span><span>Words</span></div>")
    return (f"<div class=card style='width:100%'>{head}{row('0:04', 'Main voice', 'watch this')}"
            f"{row('0:06', 'Voice 2', 'behind you!', f'border-color:{YEL};color:{VOICE2}')}</div>")
CAPTION_VISUALS = {
    "voices": lambda: ("<div class=row style='gap:28px;width:100%'>" +
                       _frame("<div class=cap>watch this</div>", "You") +
                       _frame("<div class='cap v2'>behind you!</div>", "Your friend") + "</div>"),
    "talk": _talk,
    "switch": _switch,
    "words": _words,
    "voicefix": _voicefix,
}

# Scheduled-post slides: the publish window's "When", the background run, PC states, who posts where.
def _icon(path, colour, size):
    return (f"<svg width={size} height={size} viewBox='0 0 24 24' fill=none stroke='{colour}' stroke-width=3.4 "
            f"stroke-linecap=round stroke-linejoin=round><path d='{path}'/></svg>")
CHECK, CROSS = "M5 12.5l4.5 4.5L19 7", "M6 6l12 12M18 6L6 18"
def _when():
    tick = f"<span class=tick>{_icon(CHECK, INK, 30)}</span>"
    return ("<div class=card style='width:100%;padding:30px 34px'>"
            f"<div class=row style='gap:16px'>{tick}<span style='margin-right:36px'>YouTube Shorts</span>{tick}<span>Instagram Reels</span></div>"
            "<div class=row style='margin-top:34px;gap:16px;white-space:nowrap'><span class=radio></span>"
            "<span style='opacity:.6;margin-right:22px'>Now</span><span class='radio on'></span><span>Schedule for</span>"
            f"<span class=cell style='width:auto;border-color:{YEL}'>04 Dec&nbsp; 18:00</span></div>"
            "<div style='display:flex;justify-content:flex-end;margin-top:30px'><span class=chip style='font-size:28px;padding:10px 34px'>Schedule</span></div></div>")
def _background():
    def tile(head, small, on=False):
        return f"<div class='card tile{' on' if on else ''}' style='height:200px'><span style='font-size:38px'>{head}</span><small>{small}</small></div>"
    return ("<div class=row style='gap:18px;width:100%'>" + tile("Closed", "you're away") + ARR +
            tile(f"<span style='color:{YEL}'>18:00</span>", "uploading", True) + ARR + tile("Closed", "job done") + "</div>")
def _power():
    def tile(head, small, ok):
        mark = _icon(CHECK, YEL, 84) if ok else _icon(CROSS, "#8a8a96", 84)
        return f"<div class='card tile{' on' if ok else ''}'>{mark}<span style='font-size:38px'>{head}</span><small>{small}</small></div>"
    return ("<div class=row style='gap:22px;width:100%'>" + tile("On", "posts<br>on time", True) +
            tile("Asleep", "wakes<br>to post", True) + tile("Shut down", "posts when<br>you're back", False) + "</div>")
def _platforms():
    rows = "".join(f"<div class=row style='justify-content:space-between;padding:16px 0'><span>{t}</span><span class='chip{c}'>{v}</span></div>"
                   for t, v, c in (("YouTube Shorts", "Scheduled", ""), ("Instagram Reels", "Scheduled", ""), ("TikTok", "You post it", " g")))
    return f"<div class=card style='width:100%'>{rows}</div>"
SCHEDULE_VISUALS = {"when": _when, "background": _background, "power": _power, "platforms": _platforms}

# "Worth posting" slides: tension with and without a payoff, a voice spike, a new viewer, the other candidates.
THUMB_UP = ("M7 10v12M15 5.9 14 10h5.8a2 2 0 0 1 1.9 2.6l-2.3 8a2 2 0 0 1-1.9 1.4H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.8"
            "a2 2 0 0 0 1.8-1.1L12 2a3.1 3.1 0 0 1 3 3.9z")
THUMB_DOWN = ("M17 14V2M9 18.1 10 14H4.2a2 2 0 0 1-1.9-2.6l2.3-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.8"
              "a2 2 0 0 0-1.8 1.1L12 22a3.1 3.1 0 0 1-3-3.9z")
def _payoff():
    def tile(small, ok):
        mark = _icon(CHECK, YEL, 84) if ok else _icon(CROSS, "#8a8a96", 84)
        return (f"<div class='card tile{' on' if ok else ''}' style='height:270px'>{mark}"
                f"<span style='font-size:38px'>Sneaking...</span><small>{small}</small></div>")
    return "<div class=row style='gap:22px;width:100%'>" + tile("then nothing", False) + tile("then a jump scare", True) + "</div>"
def _react():
    heights = (16, 24, 18, 30, 22, 14, 26, 20, 34, 24, 18, 28, 22, 40, 96, 150, 128, 162, 112, 70, 38, 24, 30, 18, 22, 16)
    bars = "".join(f"<i style='display:block;width:18px;height:{h}px;border-radius:9px;background:{YEL if h > 60 else '#4a4a56'}'></i>"
                   for h in heights)
    return ("<div class=card style='width:100%;padding:30px 34px'><div class=row style='justify-content:space-between'>"
            "<span>Your voice</span><span class=chip>Reaction</span></div>"
            f"<div class=row style='justify-content:space-between;gap:0;height:180px;margin-top:14px'>{bars}</div></div>")
def _alone():
    def phone(inner, label, on=False):
        return f"<div class=col style='width:260px'>{_ph(inner, on)}<div class=lab>{label}</div></div>"
    def badge(content, bg):
        return (f"<div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:112px;height:112px;"
                f"border-radius:50%;background:{bg};display:flex;align-items:center;justify-content:center;"
                f"font-family:Montserrat;font-weight:900;font-size:70px;color:{PAPER}'>{content}</div>")
    lost = f"<div style='height:100%;opacity:.45'>{SPLIT}</div>" + badge("?", "#3a3a44")
    clear = SPLIT + badge(_icon(CHECK, INK, 70), YEL)
    return "<div class=row style='gap:44px;align-items:flex-start'>" + phone(lost, "needs backstory") + phone(clear, "gets it", True) + "</div>"
def _others():
    def thumb(path):
        return ("<span style='width:62px;height:52px;flex:none;border:2px solid #3a3a44;border-radius:14px;display:flex;"
                f"align-items:center;justify-content:center'><svg width=28 height=28 viewBox='0 0 24 24' fill=none stroke='{PAPER}' "
                f"stroke-width=2 stroke-linecap=round stroke-linejoin=round><path d='{path}'/></svg></span>")
    def row(t, verdict):
        return (f"<div class=row style='padding:14px 0;gap:16px;white-space:nowrap'><span style='width:122px;flex:none'>{t}</span>"
                f"<span class='chip g'>{verdict}</span><span style='flex:1'></span>{thumb(THUMB_UP)}{thumb(THUMB_DOWN)}"
                f"<span class=cell style='width:auto;border-color:{YEL};color:{YEL};padding:6px 24px'>Pick</span></div>")
    return ("<div class=card style='width:100%;padding:26px 34px'><div style='font-size:24px;opacity:.55;padding-bottom:6px'>"
            f"Other candidates</div>{row('0:27:14', 'Weak')}{row('1:48:02', 'Nothing happens')}</div>")
PICK_VISUALS = {"payoff": _payoff, "react": _react, "alone": _alone, "others": _others}

# "Your files" slides: the recording stays on the PC, the original is never touched, deletes go to the Recycle Bin,
# a few small frames get rated (with the Smart picks switch).
TRASH = "M4 7h16M10 11v6M14 11v6M5 7l1 12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2l1-12M9 7V4h6v3"
def _pc():
    def line(mark, text, dim=False):
        bg = "#3a3a44" if dim else YEL
        colour = PAPER if dim else INK
        return (f"<div class=row style='margin-top:22px;gap:18px{';opacity:.6' if dim else ''}'>"
                f"<span class=tick style='background:{bg}'>{_icon(mark, colour, 26)}</span><span>{text}</span></div>")
    return ("<div class=card style='width:100%;padding:30px 34px'>"
            "<div class=row style='justify-content:space-between'><span>Friday stream.mp4</span><span class=chip>3:02:41</span></div>"
            f"{line(CHECK, 'Stays on your PC')}{line(CROSS, 'Whole file uploaded', True)}</div>")
def _original():
    clips = "".join("<div class=clip style='width:84px;height:150px;border-radius:14px'></div>" for _ in range(3))
    return ("<div class=row style='gap:22px;width:100%'>"
            "<div class=card style='flex:1;padding:30px 30px'><div style='white-space:nowrap'>Friday stream.mp4</div>"
            "<div style='margin-top:20px'><span class=chip>Untouched</span></div></div>" + ARR +
            f"<div class=col><div class=row style='gap:12px'>{clips}</div><div class=lab>new clips</div></div></div>")
def _bin():
    return ("<div class=row style='gap:22px;width:100%'>"
            "<div class=card style='flex:1;padding:30px 30px'><div style='white-space:nowrap'>clip-03.mp4</div>"
            "<div style='margin-top:20px'><span class='chip g'>Deleted</span></div></div>" + ARR +
            f"<div class='card tile on' style='height:200px;gap:10px'>{_icon(TRASH, YEL, 64)}"
            "<span style='font-size:34px'>Recycle Bin</span><small>you can restore it</small></div></div>")
def _frames():
    shots = "".join(f"<div class='wide gm' style='width:168px;height:96px;border-radius:14px;border-width:3px;--dx:{dx}%'></div>"
                    for dx in (38, 56, 70))
    switch = (f"<span style='width:88px;height:48px;border-radius:24px;background:{YEL};position:relative;display:block;flex:none'>"
              f"<i style='position:absolute;right:5px;top:5px;width:38px;height:38px;border-radius:50%;background:{INK}'></i></span>")
    return ("<div style='display:flex;flex-direction:column;gap:26px;width:100%'>"
            f"<div class=row style='gap:18px'>{shots}<span class=lab style='text-align:left;margin-left:6px'>small<br>frames</span></div>"
            f"<div class=card style='padding:22px 34px'><div class=row style='justify-content:space-between'>"
            f"<span>Smart picks</span>{switch}</div></div></div>")
KEEP_VISUALS = {"pc": _pc, "original": _original, "bin": _bin, "frames": _frames}

# "Trim a moment" slides: the moment preview's timeline with start and end handles, the Start here / End here
# buttons, and the keys that work in the preview.
LEFT_ARROW, RIGHT_ARROW = "M19 12H5M11 6l-6 6 6 6", "M5 12h14M13 6l6 6-6 6"
def _handle(x, ghost=False):
    look = "border:4px dashed #6a6a76;background:transparent" if ghost else f"background:{YEL}"
    return f"<i style='position:absolute;left:calc({x}% - 12px);top:4px;width:24px;height:56px;border-radius:9px;{look}'></i>"
def _track(a, b, ghost_a=None, ghost_b=None, playhead=None):
    out = ("<div style='position:relative;height:64px;width:100%'>"
           "<i style='position:absolute;left:0;right:0;top:25px;height:14px;border-radius:7px;background:#3a3a44'></i>"
           f"<i style='position:absolute;left:{a}%;width:{b - a}%;top:25px;height:14px;background:{YEL}'></i>")
    for g in (ghost_a, ghost_b):
        if g is not None:
            out += _handle(g, ghost=True)
    out += _handle(a) + _handle(b)
    if playhead is not None:
        out += (f"<i style='position:absolute;left:calc({playhead}% - 3px);top:-6px;width:6px;height:76px;border-radius:3px;background:{PAPER}'></i>")
    return out + "</div>"
def _buttons(active):
    def btn(t, on):
        look = f"border-color:{YEL};color:{YEL}" if on else "opacity:.45"
        return f"<span class=cell style='width:auto;padding:10px 30px;font-size:30px;{look}'>{t}</span>"
    return f"<div class=row style='gap:18px'>{btn('Start here', active == 'start')}{btn('End here', active == 'end')}</div>"
def _preview():
    play = ("<div style='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:76px;height:76px;border-radius:50%;"
            "background:rgba(14,14,18,.6);display:flex;align-items:center;justify-content:center'>"
            f"<svg width=34 height=34 viewBox='0 0 24 24' fill='{PAPER}'><path d='M8 5v14l11-7z'/></svg></div>")
    frame = ("<div class=wide style='width:100%;height:150px;border-radius:18px;border-width:3px;"
             f"background:linear-gradient(160deg,#3a3a48,#16161c)'>{play}</div>")
    return ("<div class=card style='width:100%;padding:26px 30px;display:flex;flex-direction:column;gap:22px'>"
            f"{frame}{_track(30, 70)}</div>")
def _scrub():
    chip = (f"<span class=chip style='position:absolute;left:52%;top:0;transform:translateX(-50%);font-size:28px;padding:6px 22px'>1:12:08</span>")
    return (f"<div class=card style='width:100%;padding:26px 30px 30px'><div style='position:relative;height:56px'>{chip}</div>"
            f"{_track(30, 70, playhead=52)}</div>")
def _start():
    return ("<div class=card style='width:100%;padding:26px 30px;display:flex;flex-direction:column;gap:26px'>"
            f"{_track(44, 72, ghost_a=30)}{_buttons('start')}</div>")
def _end():
    return ("<div class=card style='width:100%;padding:26px 30px;display:flex;flex-direction:column;gap:26px'>"
            f"{_track(30, 58, ghost_b=72)}{_buttons('end')}</div>")
def _keys():
    def key(inner, w=112):
        return (f"<span style='width:{w}px;height:112px;flex:none;border-radius:22px;background:{CARD};color:{PAPER};"
                "border-bottom:9px solid #2e2e38;box-shadow:0 14px 30px rgba(14,14,18,.22);display:flex;align-items:center;"
                f"justify-content:center;font-family:Montserrat;font-weight:900;font-size:54px'>{inner}</span>")
    return ("<div class=row style='gap:18px'>" + key("<span style='font-size:38px'>Space</span>", 250) +
            key(_icon(LEFT_ARROW, PAPER, 52)) + key(_icon(RIGHT_ARROW, PAPER, 52)) + key("[") + key("]") + "</div>")
TRIM_VISUALS = {"preview": _preview, "scrub": _scrub, "start": _start, "end": _end, "keys": _keys}

# Layout slides: a wide stream picture (with a webcam in the corner) turning into a tall 9:16 frame.
ARR = "<div class=arr>&rarr;</div>"
def _wide(crop=False, on=False):
    return (f"<div class='wide gm{' on' if on else ''}'><div class='inset cm'></div>"
            f"{'<div class=crop></div>' if crop else ''}</div>")
def _ph(inner, on=False):
    return f"<div class='ph{' on' if on else ''}'>{inner}</div>"
SPLIT = "<div class=cm style='height:40%'></div><div class=gm style='height:60%'></div>"
FIT = ("<div class=blr style='height:100%'></div><div class=gm style='position:absolute;left:0;right:0;top:34%;height:32%'>"
       "<div class='inset cm' style='width:28px;height:28px;border-radius:7px;left:7px;bottom:7px'></div></div>")
def _row(*parts):
    return "<div class=row style='gap:26px'>" + "".join(parts) + "</div>"
LAYOUT_VISUALS = {
    "split": lambda: _row(_wide(), ARR, _ph(SPLIT)),
    "bubble": lambda: _row(_wide(), ARR, _ph("<div class=gm style='height:100%'></div><div class='bub cm'></div>")),
    "reaction": lambda: _row(_ph(SPLIT), ARR, _ph("<div class='cm full' style='height:100%'></div>", on=True)),
    "fill": lambda: _row(_wide(crop=True), ARR, _ph("<div class=gm style='height:100%;--dx:50%'></div>")),
    "fit": lambda: _row(_wide(on=True), ARR, _ph(FIT)),
    "auto": lambda: ("<div class=row style='gap:44px;align-items:flex-start'>"
                     f"<div class=col>{_ph(SPLIT)}<div class=lab>has a webcam</div></div>"
                     f"<div class=col>{_ph(FIT)}<div class=lab>no webcam</div></div></div>"),
}

def slide(i, n, s):
    dots = "<div class=dots>" + "".join(f"<i class='{'on' if k == i else ''}'></i>" for k in range(n)) + "</div>"
    swipe = "<span style='opacity:.6'>swipe →</span>" if i < n - 1 else "<span style='opacity:.6'>peaklip.com</span>"
    foot = f"<div class=foot>{swipe}{dots}</div>"
    top = f"<div class=top><div>PEAKLIP</div><div class=r>{s.get('tag', '')}</div></div>"
    k = s["kind"]
    if k == "cover":
        body = (f"<div class=body><div style='font-size:34px;font-weight:700;letter-spacing:4px;color:{YEL}'>{s.get('kicker', '')}</div>"
                f"<div class=big style='font-size:118px'>{s['title']}</div><div class=txt>{s.get('sub', '')}</div></div>")
        cls = "dark"
    elif k == "step":
        body = (f"<div class=body><div class=num>{s['n']}</div><div class=big style='font-size:96px'>{s['title']}</div>"
                f"<div class=txt>{s['text']}</div><div class='vis{' lay' if s.get('visual') in LAYOUT_VISUALS or s.get('visual') == 'alone' else ''}'>{visual(s.get('visual', ''))}</div></div>")
        cls = "paper" if s["n"] % 2 else "dark"
    else:
        body = (f"<div class=body><div class=big style='font-size:128px'>{s['title']}</div><div class=txt style='font-weight:600'>{s.get('sub', '')}</div></div>")
        cls = "yel"
    return f"<div class='s {cls}'>{top}{body}{foot}</div>"

def main(spec_path):
    spec = json.loads(Path(spec_path).read_text())
    slides = spec["slides"]
    out = ROOT / "images" / spec["id"]
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, s in enumerate(slides):
            html = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{slide(i, len(slides), s)}</body></html>"
            f = out / f"_{i + 1}.html"
            f.write_text(html)
            pg.goto(f"file://{f}")
            pg.evaluate("document.fonts.ready")
            over = pg.evaluate("document.querySelector('.s').scrollHeight")
            pg.screenshot(path=str(out / f"{i + 1}.jpg"), type="jpeg", quality=94)
            f.unlink()
            print(i + 1, "overflow!" if over > 1350 else "ok")
        b.close()

if __name__ == "__main__":
    main(sys.argv[1])
