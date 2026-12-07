"""Generate the monochrome SVG assets for the GitHub profile README.

Fonts (Geist, OFL) are subset to the glyphs each SVG uses and embedded as
base64 woff2, so the images render the same in every browser.
"""
import base64
import io
import os
import sys
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

FONT_DIR, AVATAR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

FONTS = {
    "r": ("Geist-Regular.ttf", "geist-sans"),
    "m": ("Geist-Medium.ttf", "geist-sans"),
    "sb": ("Geist-SemiBold.ttf", "geist-sans"),
    "mono": ("GeistMono-Regular.ttf", "geist-mono"),
}
TT = {k: TTFont(os.path.join(FONT_DIR, d, f)) for k, (f, d) in FONTS.items()}
CMAP = {k: t.getBestCmap() for k, t in TT.items()}
HMTX = {k: t["hmtx"] for k, t in TT.items()}
UPEM = {k: t["head"].unitsPerEm for k, t in TT.items()}

W = 1200
BG = "#0a0a0a"
LINE = "#232323"
FG = "#ededed"
MUTED = "#a1a1a1"
DIM = "#6e6e6e"
PAD = 56


def width(s, font, size, ls=0.0):
    total = 0
    for ch in s:
        g = CMAP[font].get(ord(ch))
        if g is None:
            raise SystemExit(f"glyph missing in {font}: U+{ord(ch):04X}")
        total += HMTX[font][g][0]
    return total * size / UPEM[font] + ls * max(len(s) - 1, 0)


def wrap(s, font, size, maxw, ls=0.0):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = f"{cur} {word}".strip()
        if cur and width(trial, font, size, ls) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


class Svg:
    def __init__(self, h, label, w=W):
        self.w, self.h, self.label = w, h, label
        self.els, self.css = [], []
        self.used = {k: set() for k in FONTS}

    def add(self, el):
        self.els.append(el)

    def text(self, x, y, s, font="r", size=16, fill=FG, ls=0.0, anchor="start", cls="", attrs=""):
        self.used[font].update(s)
        c = f' class="{cls}"' if cls else ""
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        l = f' letter-spacing="{ls:.2f}"' if ls else ""
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="g{font}" font-size="{size}" '
            f'fill="{fill}"{l}{a}{c} {attrs}>{escape(s)}</text>'
        )

    def card(self, x=0.5, y=0.5, w=None, h=None, r=16):
        w = (self.w - 1) if w is None else w
        h = (self.h - 1) if h is None else h
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{BG}" stroke="{LINE}"/>')

    def hline(self, x1, x2, y, color=LINE):
        self.add(f'<path d="M{x1} {y + 0.5}H{x2}" stroke="{color}"/>')

    def arrow(self, x, y, size=14, color=FG):
        # north-east arrow drawn as a path: (x, y) is its bottom-left corner
        s = size
        self.add(
            f'<path d="M{x} {y}L{x + s} {y - s}M{x + s * 0.3} {y - s}H{x + s}V{y - s * 0.3}" '
            f'stroke="{color}" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def font_css(self):
        out = []
        for k, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga", "calt"]
            opts.name_IDs = []
            opts.notdef_outline = True
            sub = subset.Subsetter(opts)
            font = TTFont(os.path.join(FONT_DIR, FONTS[k][1], FONTS[k][0]))
            sub.populate(text="".join(sorted(chars)))
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:g{k};src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        return "".join(out)

    def save(self, name):
        css = self.font_css() + "text{font-kerning:normal;text-rendering:geometricPrecision}" + "".join(self.css)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" fill="none" '
            f'role="img" aria-label="{escape(self.label)}">'
            f"<title>{escape(self.label)}</title><style>{css}</style>" + "".join(self.els) + "</svg>"
        )
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print(f"{name}: {len(svg) // 1024} KB")


# ---------------------------------------------------------------- hero
def hero():
    lines = ["Most AI projects die between the", "demo and the first real user."]
    tail = "That's where I work."
    maxw = W - 2 * PAD
    size = 74
    while max(width(l, "sb", size, -0.045 * size) for l in lines) > maxw:
        size -= 1
    ls = -0.045 * size
    lh = size * 1.04
    top = PAD + 64 + 92
    h = int(top + lh * 2 + size * 0.22 + PAD * 0.85)
    s = Svg(h, "Lucas Leite. Specialist software engineer, applied AI. Most AI projects die between the demo and the first real user. That's where I work.")
    s.add(
        '<defs>'
        '<radialGradient id="glow" cx="0.92" cy="0" r="0.75"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#fff"/></pattern>'
        '<radialGradient id="fade" cx="0.9" cy="0.05" r="0.6"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<mask id="m"><rect width="100%" height="100%" fill="url(#fade)"/></mask>'
        f'<clipPath id="card"><rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16"/></clipPath>'
        '<clipPath id="av"><rect width="64" height="64" rx="14"/></clipPath>'
        '<filter id="gray"><feColorMatrix type="saturate" values="0"/></filter>'
        '</defs>'
    )
    s.card()
    s.add(f'<g clip-path="url(#card)"><rect width="100%" height="100%" fill="url(#glow)"/>'
          f'<rect width="100%" height="100%" fill="url(#dots)" opacity=".09" mask="url(#m)"/></g>')
    with open(AVATAR, "rb") as f:
        av = base64.b64encode(f.read()).decode()
    s.add(f'<g transform="translate({PAD} {PAD})"><g clip-path="url(#av)">'
          f'<image width="64" height="64" filter="url(#gray)" xlink:href="data:image/jpeg;base64,{av}"/></g>'
          f'<rect x="0.5" y="0.5" width="63" height="63" rx="14" stroke="#2e2e2e"/></g>')
    x = PAD + 64 + 20
    s.text(x, PAD + 28, "Hi, I'm Lucas.", "sb", 22, FG, -0.3)
    s.text(x, PAD + 52, "specialist software engineer, applied AI · curitiba, brazil · UTC−3", "mono", 14, MUTED)
    for i, l in enumerate(lines):
        s.text(PAD, top + i * lh, l, "sb", size, FG, ls)
    ty = top + 2 * lh
    s.text(PAD, ty, tail, "sb", size, "#7a7a7a", ls)
    cx = PAD + width(tail, "sb", size, ls) + size * 0.1
    s.css.append("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:blink 1.1s steps(1) infinite}")
    s.add(f'<rect class="cur" x="{cx:.1f}" y="{ty - size * 0.72:.1f}" width="{size * 0.36:.1f}" height="{size * 0.82:.1f}" fill="{FG}"/>')
    s.save("hero.svg")


# ---------------------------------------------------------------- about + trace
def about():
    h = 470
    s = Svg(h, "Evals that gate every release. Agents with permissions, budgets and traces. RAG that knows when not to answer. Focus: LLM agents, RAG, evals, harness engineering. 10+ years.")
    s.card()
    lx, lw = PAD, 520
    para = ("Evals that gate every release. Agents with permissions, budgets, and traces. "
            "RAG that knows when not to answer. And the integration work with the systems a "
            "business actually runs on — ten years of it, from public-sector infrastructure to national retail.")
    y = PAD + 22
    for l in wrap(para, "r", 19, lw):
        s.text(lx, y, l, "r", 19, "#d4d4d4", -0.1)
        y += 31
    y += 22
    rows = [
        ("FOCUS", "LLM agents · RAG · evals · harness engineering"),
        ("EXPERIENCE", "10+ years · health, retail, automotive, finance, public sector"),
        ("BASED IN", "Curitiba, Brazil · UTC−3"),
    ]
    for k, v in rows:
        s.hline(lx, lx + lw, y)
        vl = wrap(v, "r", 15, lw - 140)
        s.text(lx, y + 30, k, "mono", 12, DIM, 1.6)
        for i, part in enumerate(vl):
            s.text(lx + 140, y + 30 + i * 22, part, "r", 15, FG)
        y += 46 + (len(vl) - 1) * 22
    s.hline(lx, lx + lw, y)

    # trace card
    tx, tw, ty0 = 640, W - 640 - PAD, PAD
    th = 330
    s.add(f'<rect x="{tx + 0.5}" y="{ty0 + 0.5}" width="{tw - 1}" height="{th}" rx="12" fill="#0f0f0f" stroke="#262626"/>')
    s.text(tx + 20, ty0 + 30, "trace · run 2481", "mono", 12.5, DIM)
    s.css.append(
        "@keyframes row{0%{opacity:0;transform:translateY(5px)}3%{opacity:1;transform:none}86%{opacity:1}92%,100%{opacity:0}}"
        ".row{opacity:0;animation:row 12s ease-out infinite both}"
        "@keyframes run{0%,33%{opacity:1}34%,100%{opacity:0}}@keyframes done{0%,33%{opacity:0}34%,88%{opacity:1}92%,100%{opacity:0}}"
        ".run{animation:run 12s infinite}.done{animation:done 12s infinite}"
        "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}.pulse{animation:pulse 1s ease-in-out infinite}"
    )
    rx = tx + tw - 20
    s.add(f'<g class="run"><circle class="pulse" cx="{rx - width("running", "mono", 12.5) - 10}" cy="{ty0 + 26}" r="3" fill="{MUTED}"/></g>')
    s.text(rx, ty0 + 30, "running", "mono", 12.5, MUTED, anchor="end", cls="run")
    s.add(f'<g class="done"><circle cx="{rx - width("done", "mono", 12.5) - 10}" cy="{ty0 + 26}" r="3" fill="{FG}"/></g>')
    s.text(rx, ty0 + 30, "done", "mono", 12.5, FG, anchor="end", cls="done")
    s.hline(tx + 1, tx + tw - 1, ty0 + 46, "#222")
    s.text(tx + 20, ty0 + 80, "task", "mono", 13, DIM)
    s.text(tx + 72, ty0 + 80, "triage support ticket #8812", "mono", 13, FG)
    steps = [
        ("tool", "read_ticket(8812)", "88 ms"),
        ("tool", 'search_docs("refund policy")', "212 ms"),
        ("tool", "draft_reply(tone: calm)", "1.4 s"),
        ("guard", "pii_check", "pass"),
        ("eval", "groundedness", "0.94"),
    ]
    yy = ty0 + 116
    for i, (kind, call, val) in enumerate(steps):
        d = 0.5 + i * 0.7
        s.add(f'<g class="row" style="animation-delay:{d:.1f}s">')
        s.text(tx + 20, yy, kind, "mono", 13, DIM)
        s.text(tx + 90, yy, call, "mono", 13, "#d4d4d4" if kind == "tool" else MUTED)
        s.text(tx + tw - 20, yy, val, "mono", 13, FG if kind != "tool" else MUTED, anchor="end")
        s.add("</g>")
        yy += 32
    d = 0.5 + len(steps) * 0.7
    s.add(f'<g class="row" style="animation-delay:{d:.1f}s">')
    s.hline(tx + 20, tx + tw - 20, yy - 8, "#222")
    s.text(tx + 20, yy + 22, "done", "mono", 13, DIM)
    s.text(tx + 72, yy + 22, "3 turns · 4.1k tokens · $0.006", "mono", 13, FG)
    s.add("</g>")
    cap = "Every run leaves a trace: tools, guards, evals, and cost. That's the part I build."
    cy = ty0 + th + 36
    for l in wrap(cap, "r", 14, tw):
        s.text(tx, cy, l, "r", 14, DIM)
        cy += 22
    s.save("about.svg")


# ---------------------------------------------------------------- section label
def label(num, name, fname):
    h = 64
    s = Svg(h, f"{num} {name}")
    s.text(2, 40, num, "mono", 13, "#8b8b8b", 1.2)
    s.text(40, 40, name.upper(), "mono", 13, "#8b8b8b", 2.4)
    nx = 40 + width(name.upper(), "mono", 13, 2.4) + 20
    s.add(f'<path d="M{nx:.1f} 35.5H{W}" stroke="#8b8b8b" stroke-opacity=".35"/>')
    s.save(fname)


# ---------------------------------------------------------------- what I build
def build():
    items = [
        ("LLM agents", "Orchestration, tools as APIs, idempotency, async workers. Permissions, budgets, and a trace for every run."),
        ("Production RAG", "Hybrid search with pgvector, golden-set evaluation, and abstention when there is no grounded answer."),
        ("Context & MCP", "Context assembly as code: versioned skills for procedure, MCP for live systems, token budgets."),
        ("Product & LLMOps", "Metrics, validation, MLOps/LLMOps with registry stages, and custom software that ships."),
        ("Distributed systems", "Microservices, event-driven with Kafka and RabbitMQ, gRPC, and versioned contracts."),
        ("Platform & delivery", "CI/CD, Docker, Kubernetes, and AWS. Observability to catch regressions after deploy."),
    ]
    cols, cw = 3, W / 3
    rh = 210
    h = rh * 2
    s = Svg(h, "What I build: " + "; ".join(f"{t}: {d}" for t, d in items))
    s.card()
    s.add(f'<path d="M{cw:.1f} 1V{h - 1}M{2 * cw:.1f} 1V{h - 1}M1 {rh + 0.5}H{W - 1}" stroke="{LINE}"/>')
    for i, (t, d) in enumerate(items):
        x = (i % cols) * cw + 36
        y = (i // cols) * rh
        s.text(x, y + 52, f"{i + 1:02d}", "mono", 12, DIM, 1.2)
        s.text(x, y + 92, t, "sb", 22, FG, -0.4)
        for j, l in enumerate(wrap(d, "r", 15, cw - 72)):
            s.text(x, y + 124 + j * 23, l, "r", 15, MUTED)
    s.save("build.svg")


# ---------------------------------------------------------------- stack chips
def stack():
    groups = [
        ("APPLIED AI", ["LLM agents", "RAG", "pgvector", "Evals", "MCP", "MLflow", "Vapi"]),
        ("BACKEND", ["TypeScript", "Node.js", "NestJS", "Go", "C# / .NET", "ASP.NET Core", "gRPC", "REST", "GraphQL"]),
        ("FRONTEND", ["React", "Next.js", "Tailwind"]),
        ("DATA", ["PostgreSQL", "Kafka", "RabbitMQ", "SQS"]),
        ("INFRA", ["AWS", "Docker", "Kubernetes", "GitHub Actions", "Observability"]),
        ("PRACTICE", ["DDD", "Clean Architecture", "Event-driven", "CI/CD"]),
    ]
    rows, y = [], 44
    for g, chips in groups:
        x, line = 200, []
        for c in chips:
            cw = width(c, "r", 14) + 28
            if x + cw > W - 36:
                rows.append((g, line, y)); g = ""; line = []; x = 200; y += 46
            line.append((c, x, cw))
            x += cw + 10
        rows.append((g, line, y))
        y += 58
    h = int(y - 58 + 34 + 36)
    s = Svg(h, "Stack: " + "; ".join(f"{g.title()}: {', '.join(c)}" for g, c in groups))
    s.card()
    for g, line, ry in rows:
        if g:
            s.text(36, ry + 22, g, "mono", 12, DIM, 1.6)
        for c, x, cw in line:
            s.add(f'<rect x="{x + 0.5}" y="{ry + 0.5}" width="{cw - 1:.1f}" height="33" rx="16.5" fill="#111" stroke="#2a2a2a"/>')
            s.text(x + cw / 2, ry + 22, c, "r", 14, "#d4d4d4", anchor="middle")
    s.save("stack.svg")


# ---------------------------------------------------------------- list rows
def row(fname, idx, title, desc, meta, alt):
    h = 128 if meta else 104
    s = Svg(h, alt)
    s.card(r=14)
    s.text(36, 50, idx, "mono", 12, DIM, 1.2)
    s.text(92, 50, title, "sb", 21, FG, -0.3)
    s.text(92, 78, desc, "r", 15, MUTED)
    if meta:
        s.text(92, 104, meta, "mono", 12.5, DIM, 0.4)
    s.arrow(W - 52, 58, 13, "#8b8b8b")
    s.save(fname)


def projects():
    ps = [
        ("go-notes-api", "Go Notes API", "Go microservices with an API gateway, Postgres per service, async audit via Kafka, and a React frontend.", "Go · Kafka · PostgreSQL · React · Docker"),
        ("kafka-serverless-simulator", "Kafka Serverless Simulator", "Visual Kafka serverless simulator: partitions, consumer groups, offsets, and DLT in the browser.", "React · Kafka · AWS · TypeScript"),
        ("simulador-motor-api", "Simulador Motor API", "Backend API for automotive simulation with maintainable REST contracts and modular architecture.", "Node · TypeScript · REST"),
        ("grpc-microservice-demo", "gRPC Microservice Demo", "Service-to-service communication with gRPC and Protocol Buffers.", "gRPC · Node · Protobuf"),
        ("quby-br", "Quby", "RAG with text and voice agents for the Brazilian market, on a modern web stack.", "TypeScript · React · Next.js"),
    ]
    for i, (slug, t, d, m) in enumerate(ps, 1):
        row(f"project-{slug}.svg", f"{i:02d}", t, d, m, f"{t}: {d} ({m})")


def writing():
    ps = [
        ("agent-harness-engineering", "The agent harness: the engineering around the model", "Loop, tools, context budget, permissions, recovery, and evals."),
        ("llm-agents-production-reliability", "LLM agents in production: orchestration, tools, and idempotency", "State machines own the funnel; the model owns the sentence."),
        ("rag-production-hybrid-search-eval", "Production RAG: hybrid retrieval, eval, and when to skip it", "Chunking, embedding drift, tenant-safe hybrid search, abstention."),
        ("context-engineering-agent-skills-mcp", "Context engineering: agent skills, MCP, and governed context", "Versioned skills for procedure, MCP for live systems, token budgets."),
        ("mlops-llmops-deploy-code-production", "MLOps and LLMOps in production", "Deploy code, registry stages, and a score that survives next week."),
    ]
    for i, (slug, t, d) in enumerate(ps, 1):
        row(f"post-{slug}.svg", f"{i:02d}", t, d, None, f"{t}. {d}")


# ---------------------------------------------------------------- link pills
def pill(fname, text, primary=False):
    tw = width(text, "m", 14)
    w = int(tw + 40 + 22)
    h = 40
    s = Svg(h, text, w=w)
    bg, fg, st = ("#ededed", "#0a0a0a", "#bdbdbd") if primary else ("#0a0a0a", "#ededed", "#2e2e2e")
    s.add(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{(h - 1) / 2}" fill="{bg}" stroke="{st}"/>')
    s.text(20, 25, text, "m", 14, fg)
    s.arrow(20 + tw + 9, 25, 8, fg)
    s.save(fname)


# ---------------------------------------------------------------- footer
def footer():
    h = 230
    s = Svg(h, "Let's talk. AI products or production systems. me@olucasleite.dev")
    s.card()
    s.text(PAD, 104, "Let's talk.", "sb", 56, FG, -2.2)
    s.text(PAD, 146, "AI products or production systems.", "r", 18, MUTED)
    s.text(PAD, 182, "me@olucasleite.dev", "mono", 15, FG)
    s.text(W - PAD, 104, "curitiba · UTC−3", "mono", 13, DIM, anchor="end")
    s.text(W - PAD, 182, "olucasleite.dev", "mono", 13, DIM, anchor="end")
    s.save("footer.svg")


hero()
about()
label("01", "What I build", "label-build.svg")
label("02", "Stack", "label-stack.svg")
label("03", "Projects", "label-projects.svg")
label("04", "Writing", "label-writing.svg")
build()
stack()
projects()
writing()
pill("link-site.svg", "olucasleite.dev", primary=True)
pill("link-linkedin.svg", "LinkedIn")
pill("link-x.svg", "X")
pill("link-email.svg", "Email")

footer()
