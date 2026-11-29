#!/usr/bin/env python3
"""Multiverse Rift contribution map.

A red/blue rift tears open over a dark void. Every active day of the
contribution calendar tumbles out of the portal and lands in its slot,
each quarter of the year drawn in a different "universe" style (comic
halftone, 8-bit, neon, noir). Then the multiverse snaps into one graph,
the rift seals, and at the end of the loop it reopens and pulls the
year back in. Pure SVG + CSS, no external assets.

usage: multiverse_rift.py <contributions.json> <out.svg>
The JSON is the raw `gh api graphql` response for
user.contributionsCollection.contributionCalendar
{ totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } }
"""
import datetime as dt
import json
import math
import random
import sys

RED, BLUE, PINK, CYAN = "#E23636", "#1F6FEB", "#FF2D95", "#3FD0FF"
LVL = {"FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
UNIFIED = {1: "#5C1016", 2: "#962027", 3: "#D12F35", 4: "#FF5A5F"}
PIXEL = {1: ("#0C2D6B", "#123A85"), 2: ("#1A4FA8", "#2259BD"), 3: ("#2F6FEB", "#4A84F0"), 4: ("#6EA8FF", "#9CC4FF")}
NOIR = {1: "#3A3A3A", 2: "#6B6B6B", 3: "#A8A8A8", 4: "#F0F0F0"}
UNIVERSES = ["EARTH-COMIC", "EARTH-8BIT", "EARTH-NEON", "EARTH-NOIR"]

W, H = 1000, 370
CELL, PITCH = 13, 16
GX0, GY0 = 78, 206
RX, RY = 500, 100          # rift centre
T = 12.0                   # loop length (s)
OPEN, OUT0, OUT1, FLY = 0.3, 1.0, 5.2, 1.05
SNAP, CLOSE, REOPEN, SUCK0, SUCK1 = 5.5, 5.9, 10.5, 10.8, 11.35


def pct(t):
    return max(0.0, min(100.0, t / T * 100))


def P(t):
    return f"{pct(t):.2f}%"


def jagged_rift(cx, top, bot, half_w, seed):
    rnd = random.Random(seed)
    n = 14
    left, right = [], []
    for i in range(n + 1):
        y = top + (bot - top) * i / n
        w = half_w * math.sin(math.pi * i / n) ** 0.8
        left.append((cx - w - rnd.uniform(0, 7) * (0 < i < n), y))
        right.append((cx + w + rnd.uniform(0, 7) * (0 < i < n), y + rnd.uniform(-3, 3) * (0 < i < n)))
    pts = left + right[::-1]
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


def cell_art(style, x, y, k):
    """inner art for one day in a given universe style."""
    if style == 0:  # comic halftone
        dots = "".join(f'<circle cx="{x+3.5+i*6:.1f}" cy="{y+3.5+j*6:.1f}" r="1.3"/>' for i in range(2) for j in range(2))
        return (f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{UNIFIED[k]}" stroke="#000" stroke-width="1.6"/>'
                f'<g fill="#000" fill-opacity=".38">{dots}</g>')
    if style == 1:  # 8-bit
        a, b = PIXEL[k]
        return (f'<rect x="{x}" y="{y}" width="6.5" height="6.5" fill="{a}"/><rect x="{x+6.5}" y="{y}" width="6.5" height="6.5" fill="{b}"/>'
                f'<rect x="{x}" y="{y+6.5}" width="6.5" height="6.5" fill="{b}"/><rect x="{x+6.5}" y="{y+6.5}" width="6.5" height="6.5" fill="{a}"/>')
    if style == 2:  # neon
        return (f'<rect x="{x+1}" y="{y+1}" width="{CELL-2}" height="{CELL-2}" rx="3" fill="{PINK}" fill-opacity="{0.08*k:.2f}" '
                f'stroke="{PINK if k % 2 else CYAN}" stroke-width="1.8" stroke-opacity="{0.45 + 0.14*k:.2f}" filter="url(#neon)"/>')
    return (f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="1" fill="{NOIR[k]}"/>'  # noir
            f'<path d="M{x},{y+CELL} L{x+CELL},{y}" stroke="#000" stroke-opacity=".35" stroke-width="1.2"/>')


def build(cal):
    weeks, total = cal["weeks"], cal["totalContributions"]
    rnd = random.Random(181)
    css, slots, cells, months, labels = [], [], [], [], []

    active = []
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            x, y = GX0 + wi * PITCH, GY0 + day["weekday"] * PITCH
            slots.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3"/>')
            if day["contributionLevel"] in LVL:
                active.append((wi, x, y, LVL[day["contributionLevel"]]))
    seg = math.ceil(len(weeks) / 4)

    order = list(range(len(active)))
    rnd.shuffle(order)
    rank = {idx: r for r, idx in enumerate(order)}
    n = max(1, len(active))
    eb_out = "cubic-bezier(.3,.75,.35,1.12)"
    for idx, (wi, x, y, k) in enumerate(active):
        launch = OUT0 + (OUT1 - OUT0 - FLY) * rank[idx] / n
        land = launch + FLY
        s0 = SUCK0 + rnd.uniform(0, SUCK1 - SUCK0 - 0.3)
        s1 = s0 + 0.3
        dx, dy = RX - (x + CELL / 2), RY - (y + CELL / 2)
        r = rnd.choice([-1, 1]) * rnd.randint(200, 620)
        css.append(
            f"@keyframes k{idx}{{0%,{P(launch)}{{transform:translate({dx:.0f}px,{dy:.0f}px) rotate({r}deg) scale(.15);opacity:0}}"
            f"{pct(launch)+0.01:.2f}%{{transform:translate({dx:.0f}px,{dy:.0f}px) rotate({r}deg) scale(.15);opacity:1;animation-timing-function:{eb_out}}}"
            f"{P(land)},{P(s0)}{{transform:none;opacity:1;animation-timing-function:cubic-bezier(.6,0,.9,.4)}}"
            f"{P(s1)},100%{{transform:translate({dx:.0f}px,{dy:.0f}px) rotate({-r}deg) scale(0);opacity:0}}}}"
            f".k{idx}{{animation:k{idx} {T}s linear infinite}}")
        style = min(3, wi // seg)
        cells.append(f'<g class="c k{idx}"><g class="u">{cell_art(style, x, y, k)}</g>'
                     f'<rect class="z" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{UNIFIED[k]}"/></g>')

    for s in range(4):
        cx = GX0 + (s * seg + min(seg, len(weeks) - s * seg) / 2) * PITCH
        labels.append(f'<text x="{cx:.0f}" y="{GY0-9}" text-anchor="middle" class="uni">{UNIVERSES[s]}</text>')

    last_m, last_x = None, -999
    for wi, week in enumerate(weeks):
        m = dt.date.fromisoformat(week["contributionDays"][0]["date"]).month
        x = GX0 + wi * PITCH
        if m != last_m and wi < len(weeks) - 2:
            if months and x - last_x < 3 * PITCH:
                months.pop()
            months.append(f'<text x="{x}" y="{GY0-9}" class="mo">{dt.date(2000, m, 1).strftime("%b")}</text>')
            last_m, last_x = m, x

    # rift
    rift_d = jagged_rift(RX, 22, 178, 44, 7)
    swirl = "".join(f'<path d="M{RX},{RY} L{RX + 140*math.cos(math.radians(a)):.0f},{RY + 140*math.sin(math.radians(a)):.0f}"/>' for a in range(0, 360, 12))

    # sparks out of the rift
    sparks = []
    for i in range(18):
        a = math.radians(rnd.uniform(0, 360))
        d = rnd.uniform(70, 170)
        dur, delay = rnd.uniform(0.7, 1.2), rnd.uniform(0, 1.0)
        css.append(f"@keyframes p{i}{{0%{{transform:translate(0,0);opacity:1}}100%{{transform:translate({d*math.cos(a):.0f}px,{d*math.sin(a)*0.7:.0f}px);opacity:0}}}}"
                   f".p{i}{{animation:p{i} {dur:.2f}s ease-out {delay:.2f}s infinite}}")
        sparks.append(f'<circle class="p{i}" cx="{RX}" cy="{RY}" r="{rnd.uniform(1.2, 2.6):.1f}" fill="{rnd.choice([RED, BLUE, PINK, CYAN, "#fff"])}"/>')

    # glitch strips + shake at open / snap / reopen
    hits = [OPEN, SNAP, REOPEN]
    strips = []
    for i in range(7):
        y, h = rnd.randint(0, H - 20), rnd.randint(4, 18)
        off = rnd.choice([-1, 1]) * rnd.randint(14, 60)
        frames = "".join(f"{P(t)}{{opacity:0}}{pct(t)+0.4:.2f}%{{opacity:.55;transform:translateX({off}px)}}{pct(t)+1.0:.2f}%{{opacity:.35;transform:translateX({-off//2}px)}}{pct(t)+1.6:.2f}%{{opacity:0;transform:none}}" for t in hits)
        css.append(f"@keyframes g{i}{{0%{{opacity:0}}{frames}100%{{opacity:0}}}}.g{i}{{animation:g{i} {T}s steps(1) infinite}}")
        strips.append(f'<rect class="g{i}" x="0" y="{y}" width="{W}" height="{h}" fill="{rnd.choice([PINK, CYAN, RED, BLUE])}" style="mix-blend-mode:screen"/>')
    shake = "".join(f"{P(t)}{{transform:none}}{pct(t)+0.5:.2f}%{{transform:translate(-6px,3px)}}{pct(t)+1.0:.2f}%{{transform:translate(5px,-3px)}}{pct(t)+1.5:.2f}%{{transform:translate(-3px,1px)}}{pct(t)+2.0:.2f}%{{transform:none}}" for t in hits)

    stars = "".join(f'<circle cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(0, H):.0f}" r="{rnd.uniform(.4, 1.3):.1f}" '
                    f'style="animation-delay:{rnd.uniform(0, 3):.1f}s" class="st"/>' for _ in range(90))

    font = "'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
    css_static = f"""
    .mo {{ font: 600 11px {font}; fill: #6E7681; }}
    .uni {{ font: 800 10px {font}; letter-spacing: 2px; fill: {PINK}; }}
    .lbl {{ font: 700 12px {font}; fill: #8B949E; letter-spacing: 2px; }}
    .big {{ font: 800 15px {font}; fill: #E6EDF3; letter-spacing: .4px; }}
    .st {{ fill: #fff; animation: tw 3s ease-in-out infinite; }}
    @keyframes tw {{ 50% {{ opacity: .15; }} }}
    .c {{ transform-box: fill-box; transform-origin: center; }}
    .u {{ animation: uo {T}s linear infinite; }}
    @keyframes uo {{ 0%,{P(SNAP)} {{ opacity:1 }} {P(SNAP+0.35)},{P(SUCK0)} {{ opacity:0 }} {P(SUCK0+0.01)},100% {{ opacity:1 }} }}
    .z {{ animation: zi {T}s linear infinite; }}
    @keyframes zi {{ 0%,{P(SNAP)} {{ opacity:0 }} {P(SNAP+0.35)},{P(SUCK0)} {{ opacity:1 }} {P(SUCK0+0.01)},100% {{ opacity:0 }} }}
    .rift {{ transform-box: fill-box; transform-origin: center; animation: rift {T}s infinite; }}
    @keyframes rift {{
      0%,{P(OPEN)} {{ transform: scale(.02,0); opacity:0; animation-timing-function: cubic-bezier(.2,1.6,.4,1); }}
      {P(OPEN+0.01)} {{ transform: scale(.02,.1); opacity:1; animation-timing-function: cubic-bezier(.2,1.6,.4,1); }}
      {P(OPEN+0.8)},{P(CLOSE)} {{ transform: scale(1,1); opacity:1; animation-timing-function: cubic-bezier(.7,0,.9,.5); }}
      {P(CLOSE+0.45)},{P(REOPEN)} {{ transform: scale(0,.6); opacity:0; animation-timing-function: cubic-bezier(.2,1.6,.4,1); }}
      {P(REOPEN+0.35)},{P(SUCK1)} {{ transform: scale(1.1,1); opacity:1; animation-timing-function: cubic-bezier(.7,0,.9,.5); }}
      {P(SUCK1+0.4)},100% {{ transform: scale(0,.6); opacity:0; }} }}
    .wob {{ transform-box: fill-box; transform-origin: center; animation: wob .18s steps(2) infinite; }}
    @keyframes wob {{ 50% {{ transform: translateX(2px) skewY(1deg); }} }}
    .swirl {{ transform-origin: {RX}px {RY}px; animation: spin 2.4s linear infinite; }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .sparks {{ animation: sp {T}s steps(1) infinite; }}
    @keyframes sp {{ 0%,{P(OPEN+0.3)} {{ opacity:0 }} {P(OPEN+0.31)},{P(CLOSE)} {{ opacity:1 }} {P(CLOSE+0.01)},{P(REOPEN+0.2)} {{ opacity:0 }} {P(REOPEN+0.21)},{P(SUCK1)} {{ opacity:1 }} {P(SUCK1+0.01)},100% {{ opacity:0 }} }}
    .flash {{ animation: fl {T}s linear infinite; }}
    @keyframes fl {{ 0%,{P(SNAP)} {{ opacity:0 }} {P(SNAP+0.06)} {{ opacity:.32 }} {P(SNAP+0.5)},100% {{ opacity:0 }} }}
    .shake {{ animation: sh {T}s linear infinite; }}
    @keyframes sh {{ 0% {{ transform:none }} {shake} 100% {{ transform:none }} }}
    .unis {{ animation: un {T}s linear infinite; }}
    @keyframes un {{ 0%,{P(OUT0)} {{ opacity:0 }} {P(OUT0+0.4)},{P(SNAP)} {{ opacity:1 }} {P(SNAP+0.3)},100% {{ opacity:0 }} }}
    .mos {{ animation: mo {T}s linear infinite; }}
    @keyframes mo {{ 0%,{P(SNAP)} {{ opacity:0 }} {P(SNAP+0.4)},{P(SUCK0)} {{ opacity:1 }} {P(SUCK0+0.3)},100% {{ opacity:0 }} }}
    .scar {{ animation: scar {T}s linear infinite; }}
    @keyframes scar {{ 0%,{P(CLOSE+0.35)} {{ opacity:0 }} {P(CLOSE+0.6)} {{ opacity:.9 }} {P(CLOSE+1.6)} {{ opacity:.35 }} {P(CLOSE+2.6)} {{ opacity:.7 }} {P(CLOSE+3.6)} {{ opacity:.3 }} {P(REOPEN-0.4)} {{ opacity:.75 }} {P(REOPEN)},100% {{ opacity:0 }} }}
    .tot {{ animation: tot {T}s ease-out infinite; }}
    @keyframes tot {{ 0%,{P(CLOSE+0.3)} {{ opacity:0; transform: translateY(8px) }} {P(CLOSE+0.8)},{P(REOPEN)} {{ opacity:1; transform:none }} {P(REOPEN+0.3)},100% {{ opacity:0 }} }}
    """

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Multiverse rift: {total} contributions pulled from across the multiverse">
  <defs>
    <clipPath id="f"><rect width="{W}" height="{H}" rx="16"/></clipPath>
    <clipPath id="rc"><path d="{rift_d}"/></clipPath>
    <radialGradient id="void" cx=".5" cy=".3" r=".8"><stop offset="0" stop-color="#160B24"/><stop offset=".55" stop-color="#0B0E17"/><stop offset="1" stop-color="#05060A"/></radialGradient>
    <radialGradient id="core" cx=".5" cy=".5" r=".6"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".25" stop-color="#FFD1E8"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="#2A0E5C"/></radialGradient>
    <radialGradient id="halo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{PINK}" stop-opacity=".35"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
    <linearGradient id="rule" x1="0" x2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset=".25" stop-color="{BLUE}"/><stop offset=".75" stop-color="{RED}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
    <filter id="neon" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="glow" x="-60%" y="-30%" width="220%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>
  </defs>
  <style>{css_static}{"".join(css)}</style>
  <g clip-path="url(#f)">
    <rect width="{W}" height="{H}" fill="url(#void)"/>
    {stars}
    <g class="shake">
      <g class="scar" transform="translate({RX},{RY}) scale(.05,.92) translate({-RX},{-RY})">
        <path d="{rift_d}" fill="{PINK}" filter="url(#glow)"/><path d="{rift_d}" fill="#fff"/>
      </g>
      <g class="rift"><g class="wob">
        <ellipse cx="{RX}" cy="{RY}" rx="150" ry="110" fill="url(#halo)"/>
        <path d="{rift_d}" fill="{BLUE}" filter="url(#glow)" transform="translate(-9,0)"/>
        <path d="{rift_d}" fill="{RED}" filter="url(#glow)" transform="translate(9,0)"/>
        <path d="{rift_d}" fill="url(#core)"/>
        <g clip-path="url(#rc)"><g class="swirl" stroke="#fff" stroke-opacity=".35" stroke-width="2">{swirl}</g></g>
        <path d="{rift_d}" fill="none" stroke="{CYAN}" stroke-width="2" transform="translate(-3,0)" stroke-opacity=".9"/>
        <path d="{rift_d}" fill="none" stroke="{RED}" stroke-width="2" transform="translate(3,0)" stroke-opacity=".9"/>
        <path d="{rift_d}" fill="none" stroke="#fff" stroke-width="1.4"/>
      </g></g>
      <g class="sparks">{"".join(sparks)}</g>
      <g fill="#161B22">{"".join(slots)}</g>
      <g class="unis">{"".join(labels)}</g>
      <g class="mos">{"".join(months)}</g>
      {"".join(cells)}
      <g class="tot">
        <text x="{GX0}" y="{GY0 + 7*PITCH + 26}" class="big"><tspan fill="{RED}">{total:,}</tspan> contributions pulled from across the multiverse</text>
        <text x="{GX0 + len(weeks)*PITCH - 3}" y="{GY0 + 7*PITCH + 26}" text-anchor="end" class="lbl">EARTH-181 · UMESH</text>
      </g>
    </g>
    {"".join(strips)}
    <rect class="flash" width="{W}" height="{H}" fill="#fff"/>
    <rect x="0" y="{H-4}" width="{W}" height="4" fill="url(#rule)"/>
  </g>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="none" stroke="{PINK}" stroke-opacity=".45" stroke-width="1.5"/>
</svg>'''


if __name__ == "__main__":
    raw = json.load(open(sys.argv[1]))
    cal = raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    open(sys.argv[2], "w").write(build(cal))
    print(f"wrote {sys.argv[2]}: {cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
