"""Erzeugt das SVG für den Ablauf-Vergleich (wird von build.py eingebunden)."""

W, GAP, BH = 130, 22, 58


def x(i):
    return 29 + i * (W + GAP)


def box(i, y, l1, l2="", cls="b"):
    t = f"<tspan x='{x(i) + W / 2}' dy='0'>{l1}</tspan>" + (f"<tspan x='{x(i) + W / 2}' dy='17'>{l2}</tspan>" if l2 else "")
    ty = y + BH / 2 + (-3 if l2 else 5)
    return (f"<rect class='{cls}' x='{x(i)}' y='{y}' width='{W}' height='{BH}' rx='8'/>"
            f"<text class='t' text-anchor='middle' y='{ty}'>{t}</text>")


def arrow(x1, y1, x2, y2):
    return f"<line class='a' x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' marker-end='url(#ah)'/>"


def harrow(i, y):
    return arrow(x(i) + W + 2, y + BH / 2, x(i + 1) - 4, y + BH / 2)


def bar(x1, x2, y, cls, label):
    return (f"<rect class='{cls}' x='{x1}' y='{y}' width='{x2 - x1}' height='16' rx='4'/>"
            f"<text class='bl' x='{x1 + 8}' y='{y + 12}'>{label}</text>")


def svg():
    s = ["<svg viewBox='0 0 1100 500' role='img' aria-label='Ablauf: Standard gegen zwei Workflows' class='flow'>",
         "<defs><marker id='ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto'>"
         "<path class='ah' d='M0,0 L10,5 L0,10 z'/></marker></defs>"]
    # Standard
    y = 44
    s.append("<text class='h' x='29' y='26'>Übliche Vorlage: ein Workflow</text>")
    for i, (a, b) in enumerate([("Prompt", ""), ("Textencoder", "laden (27 GB)"), ("Prompt", "kodieren")]):
        s.append(box(i, y, a, b))
    s.append(box(3, y, "nichts wird", "freigegeben", "warn"))
    for i, (a, b) in zip(range(4, 7), [("Hauptmodell", "laden (21 GB)"), ("Rechnen", "(Sampler)"), ("Dekodieren", "→ Video")]):
        s.append(box(i, y, a, b))
    for i in range(6):
        s.append(harrow(i, y))
    s.append(bar(x(1), x(6) + W, 114, "te", "Textencoder 27 GB: bleibt bis zum Ende im Speicher"))
    s.append(bar(x(4), x(6) + W, 136, "un", "Hauptmodell 21 GB"))
    s.append("<text class='bad' x='29' y='180'>Beim Rechnen 59 GB belegt (von 64 GB): der Mac lagert aus, 39 min pro Video (Larry)</text>")
    # Unsere Konfiguration
    s.append("<line class='sep' x1='29' y1='204' x2='1071' y2='204'/>")
    s.append("<text class='h' x='29' y='234'>Unsere Konfiguration: zwei Workflows</text>")
    y1, y2 = 262, 372
    s.append(f"<text class='sub' x='29' y='{y1 - 8}'>Workflow 1: Prompt kodieren</text>")
    for i, (a, b) in enumerate([("Prompt", ""), ("Textencoder", "laden (27 GB)"), ("Prompt", "kodieren"), ("Ergebnis speichern,", "Speicher freigeben")]):
        s.append(box(i, y1, a, b, "good" if i == 3 else "b"))
    for i in range(3):
        s.append(harrow(i, y1))
    s.append(bar(x(1), x(3) + 70, y1 + BH + 10, "te", "Textencoder 27 GB: wird entladen"))
    s.append(f"<text class='sub' x='{x(3) + W + 14}' y='{y1 + 24}'>Datei mit dem kodierten Prompt</text>")
    s.append(f"<text class='sub' x='{x(3) + W + 14}' y='{y1 + 42}'>danach /free: Modelle entladen, Speicher an macOS zurück</text>")
    s.append(arrow(x(3) + 100, y1 + BH + 2, x(3) + 100, y2 - 4))
    s.append(f"<text class='sub' x='{x(3)}' y='{y2 - 8}'>Workflow 2: Video rechnen</text>")
    for i, (a, b) in zip(range(3, 7), [("Ergebnis", "laden"), ("Hauptmodell", "laden (21 GB)"), ("Rechnen", "(Sampler)"), ("Dekodieren", "→ Video")]):
        s.append(box(i, y2, a, b))
    for i in range(3, 6):
        s.append(harrow(i, y2))
    s.append(bar(x(4), x(6) + W, y2 + BH + 10, "un", "Hauptmodell 21 GB"))
    s.append(f"<text class='ok' x='29' y='{y2 + BH + 64}'>Beim Rechnen 40 bis 44 GB belegt, kein nennenswertes Auslagern: 28 min pro Video (Larry); der zusätzliche Schritt kostet etwa 45 s</text>")
    s.append("</svg>")
    return "".join(s)


CSS = """
.flow{width:100%;height:auto;display:block;margin:1rem 0}
.flow .b{fill:var(--soft);stroke:var(--line);stroke-width:1.5}
.flow .warn{fill:none;stroke:#d9480f;stroke-width:1.5;stroke-dasharray:5 4}
.flow .good{fill:var(--soft);stroke:#2b8a3e;stroke-width:2}
.flow .t{fill:var(--fg);font-size:13px}
.flow .h{fill:var(--fg);font-size:16px;font-weight:700}
.flow .sub{fill:var(--mute);font-size:12.5px}
.flow .a{stroke:var(--mute);stroke-width:1.5}
.flow .ah{fill:var(--mute)}
.flow .te{fill:#f08c00;opacity:.85}
.flow .un{fill:#1c7ed6;opacity:.85}
.flow .bl{fill:#fff;font-size:11.5px;font-weight:600}
.flow .bad{fill:#d9480f;font-size:13.5px;font-weight:600}
.flow .ok{fill:#2b8a3e;font-size:13.5px;font-weight:600}
.flow .sep{stroke:var(--line);stroke-width:1}
@media (prefers-color-scheme:dark){.flow .bad{fill:#ff8a50}.flow .ok{fill:#69db7c}.flow .good{stroke:#69db7c}}
"""
