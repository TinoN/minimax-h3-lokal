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


def svg(lang="de"):
    L = LABELS[lang]
    s = [f"<svg viewBox='0 0 1100 500' role='img' aria-label='{L['aria']}' class='flow'>",
         "<defs><marker id='ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto'>"
         "<path class='ah' d='M0,0 L10,5 L0,10 z'/></marker></defs>"]
    # Standard
    y = 44
    s.append(f"<text class='h' x='29' y='26'>{L['h_one']}</text>")
    for i, (a, b) in enumerate([(L["prompt"], ""), (L["te"], L["load27"]), (L["prompt"], L["encode"])]):
        s.append(box(i, y, a, b))
    s.append(box(3, y, L["nothing1"], L["nothing2"], "warn"))
    for i, (a, b) in zip(range(4, 7), [(L["main"], L["load21"]), (L["compute"], "(Sampler)"), (L["decode"], "→ Video")]):
        s.append(box(i, y, a, b))
    for i in range(6):
        s.append(harrow(i, y))
    s.append(bar(x(1), x(6) + W, 114, "te", L["te_stays"]))
    s.append(bar(x(4), x(6) + W, 136, "un", L["main21"]))
    s.append(f"<text class='bad' x='29' y='180'>{L['bad']}</text>")
    # Unsere Konfiguration
    s.append("<line class='sep' x1='29' y1='204' x2='1071' y2='204'/>")
    s.append(f"<text class='h' x='29' y='234'>{L['h_two']}</text>")
    y1, y2 = 262, 372
    s.append(f"<text class='sub' x='29' y='{y1 - 8}'>{L['wf1']}</text>")
    for i, (a, b) in enumerate([(L["prompt"], ""), (L["te"], L["load27"]), (L["prompt"], L["encode"]), (L["save1"], L["save2"])]):
        s.append(box(i, y1, a, b, "good" if i == 3 else "b"))
    for i in range(3):
        s.append(harrow(i, y1))
    s.append(bar(x(1), x(3) + 70, y1 + BH + 10, "te", L["te_unload"]))
    s.append(f"<text class='sub' x='{x(3) + W + 14}' y='{y1 + 24}'>{L['file']}</text>")
    s.append(f"<text class='sub' x='{x(3) + W + 14}' y='{y1 + 42}'>{L['free']}</text>")
    s.append(arrow(x(3) + 100, y1 + BH + 2, x(3) + 100, y2 - 4))
    s.append(f"<text class='sub' x='{x(3) + 110}' y='{y2 - 8}'>{L['wf2']}</text>")
    for i, (a, b) in zip(range(3, 7), [(L["result"], L["load"]), (L["main"], L["load21"]), (L["compute"], "(Sampler)"), (L["decode"], "→ Video")]):
        s.append(box(i, y2, a, b))
    for i in range(3, 6):
        s.append(harrow(i, y2))
    s.append(bar(x(4), x(6) + W, y2 + BH + 10, "un", L["main21"]))
    s.append(f"<text class='ok' x='29' y='{y2 + BH + 64}'>{L['ok']}</text>")
    s.append("</svg>")
    return "".join(s)



LABELS = {
    "de": {"aria": "Ablauf: ein Workflow gegen zwei Workflows", "h_one": "Übliche Vorlage: ein Workflow", "h_two": "Unsere Konfiguration: zwei Workflows",
           "prompt": "Prompt", "te": "Textencoder", "load27": "laden (27 GB)", "encode": "kodieren", "main": "Hauptmodell", "load21": "laden (21 GB)",
           "compute": "Rechnen", "decode": "Dekodieren", "nothing1": "nichts wird", "nothing2": "freigegeben",
           "te_stays": "Textencoder 27 GB: bleibt bis zum Ende im Speicher", "main21": "Hauptmodell 21 GB", "te_unload": "Textencoder 27 GB: wird entladen",
           "save1": "Ergebnis speichern,", "save2": "Speicher freigeben", "result": "Ergebnis", "load": "laden",
           "wf1": "Workflow 1: Prompt kodieren", "wf2": "Workflow 2: Video rechnen", "file": "Datei mit dem kodierten Prompt",
           "free": "danach /free: Modelle entladen, Speicher an macOS zurück",
           "bad": "Beim Rechnen 59 GB belegt (von 64 GB): der Mac lagert aus, 39 min pro Video (Larry)",
           "ok": "Beim Rechnen 40 bis 44 GB belegt, kein nennenswertes Auslagern: 28 min pro Video (Larry); der zusätzliche Schritt kostet etwa 45 s"},
    "en": {"aria": "Pipeline: one workflow versus two workflows", "h_one": "Usual template: one workflow", "h_two": "Our configuration: two workflows",
           "prompt": "Prompt", "te": "Text encoder", "load27": "load (27 GB)", "encode": "encode", "main": "Main model", "load21": "load (21 GB)",
           "compute": "Compute", "decode": "Decode", "nothing1": "nothing is", "nothing2": "freed",
           "te_stays": "Text encoder 27 GB: stays in memory until the end", "main21": "Main model 21 GB", "te_unload": "Text encoder 27 GB: unloaded",
           "save1": "Save result,", "save2": "free memory", "result": "Load", "load": "result",
           "wf1": "Workflow 1: encode prompt", "wf2": "Workflow 2: compute video", "file": "File with the encoded prompt",
           "free": "then /free: unload models, return memory to macOS",
           "bad": "59 GB in use while computing (of 64 GB): the Mac swaps, 39 min per video (Larry)",
           "ok": "40 to 44 GB in use while computing, no significant swapping: 28 min per video (Larry); the extra step costs about 45 s"},
}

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
