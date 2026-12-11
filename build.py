"""Erzeugt index.html (GitHub Page) aus data/runs.jsonl und data/helligkeit.json.

Aufruf: python3 build.py            Videos als Platzhalter (bis zur Freigabe durch MiniMax)
        python3 build.py --videos   Videos aus videos/ einbinden
"""

import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagram  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOW_VIDEOS = "--videos" in sys.argv

MODE = {"pi": "pi-H3, 4 Schritte", "larry": "Larry, 6 Schritte", "base20": "Grundmodell, 20 Schritte", "base28": "Grundmodell, 28 Schritte"}
ORDER = ["pi", "larry", "base20", "base28"]
URL = {"base": "https://huggingface.co/MiniMaxAI/MiniMax-H3", "comfy": "https://huggingface.co/Comfy-Org/MiniMax-H3",
       "larry": "https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora", "pi": "https://huggingface.co/Lakonik/pi-H3"}


def mode_link(v):
    """Variante mit Link auf Modell bzw. Adapter."""
    name, rest = MODE[v].split(", ")
    key = "base" if v.startswith("base") else v
    return f"<a href='{URL[key]}'>{html.escape(name)}</a>, {html.escape(rest)}"
PANDA = ("A red panda stepping along a mossy log in a misty forest, soft morning light, cinematic, shallow depth of field.\n\n"
         "Audio: quiet forest ambience, distant birdsong, the soft crunch of moss under paws.")
MINIMAX_PROMPT_URL = "https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/scripts/readme/reproducible-768p-t2va-request.sh"
MINIMAX_VIDEO_URL = "https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/assets/t2va.mp4"


def load():
    runs = {}
    for line in open(os.path.join(ROOT, "data", "runs.jsonl")):
        d = json.loads(line)
        if d.get("ok") == "success" and d.get("files"):
            runs[d["prefix"]] = d
    hell = json.load(open(os.path.join(ROOT, "data", "helligkeit.json")))
    return runs, hell


def variant(d):
    return "base20" if d["mode"] == "base" and d["steps"] == 20 else "base28" if d["mode"] == "base" else d["mode"]


def de(x, nd=1):
    """Zahl mit deutschem Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",") if isinstance(x, (int, float)) else str(x)


def esc(s):
    return html.escape(str(s))


def video_cell(d, hell):
    fn = d["files"][0].split("/")[-1]
    note = ""
    if d["prefix"] == "panda_larry6_s42":
        note = " · erster Lauf, Speicher ausgelagert"
    if d["prefix"].endswith("_wdh"):
        note = " · Wiederholung"
    cap = f"<b>{mode_link(variant(d))}</b><br>{de(d['seconds'] / 60)} min · Helligkeit {de(hell.get(d['prefix'], '-'))}{note}"
    if SHOW_VIDEOS and os.path.exists(os.path.join(ROOT, "videos", fn)):
        media = f"<video controls preload='metadata' src='videos/{esc(fn)}'></video>"
    else:
        media = "<div class='ph'>Video folgt<br><small>nach Freigabe durch MiniMax</small></div>"
    return f"<figure>{media}<figcaption>{cap}</figcaption></figure>"


def gallery(runs, hell, title, prefixes, prompt_html):
    items = [runs[p] for p in prefixes if p in runs]
    cells = "".join(video_cell(d, hell) for d in items)
    return f"<section><h3>{esc(title)}</h3><details><summary>Prompt</summary>{prompt_html}</details><div class='grid'>{cells}</div></section>"


def mean(xs):
    return sum(xs) / len(xs) if xs else 0


def main():
    runs, hell = load()
    full = [d for p, d in runs.items() if d["width"] == 864]
    by = {v: [d for d in full if variant(d) == v and d["prefix"] != "panda_larry6_s42"] for v in ORDER}
    timing = "".join(
        f"<tr><td>{mode_link(v)}</td><td>{de(mean([d['seconds'] for d in by[v]]) / 60)} min</td>"
        f"<td>{len(by[v])}</td><td>{max(d.get('peak_footprint_gb', 0) for d in by[v]):.0f} GB</td></tr>"
        for v in ORDER)
    seeds = [("Seed 42", "s42"), ("Seed 43", "s43"), ("Seed 44", "s44"), ("MiniMax-Prompt", "s0")]
    pre = {"pi": "pi4", "larry": "larry6", "base20": "base20", "base28": "base28"}
    bright_rows = ""
    for v in ORDER:
        cells = ""
        for _, s in seeds:
            p = f"{'minimax' if s == 's0' else 'panda'}_{pre[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "")
            cells += f"<td>{de(hell.get(p, '-'))}</td>"
        bright_rows += f"<tr><td>{mode_link(v)}</td>{cells}</tr>"

    panda_prompt = f"<pre>{esc(PANDA)}</pre>"
    mm_prompt = (f"<p>Der Beispielprompt von MiniMax (etwa 2.500 Zeichen, Szene mit Raumschiff und gesprochenem Text) steht im "
                 f"<a href='{MINIMAX_PROMPT_URL}'>Modell-Repo von MiniMax</a>. "
                 f"MiniMax' eigenes Ergebnis (768p, 10 s, volle Genauigkeit): <a href='{MINIMAX_VIDEO_URL}'>Referenzvideo</a>.</p>")

    def ps(kind, s):
        return [f"{kind}_{pre[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "") for v in ORDER]

    galleries = (gallery(runs, hell, "Panda, Seed 42", ps("panda", "s42"), panda_prompt)
                 + gallery(runs, hell, "Panda, Seed 43", ps("panda", "s43"), panda_prompt)
                 + gallery(runs, hell, "Panda, Seed 44", ps("panda", "s44"), panda_prompt)
                 + gallery(runs, hell, "MiniMax-Beispielprompt, Seed 0", ps("minimax", "s0"), mm_prompt)
                 + gallery(runs, hell, "Gleicher Seed zweimal: Larry, Seed 42", ["panda_larry6_s42", "panda_larry6_s42_wdh"], panda_prompt))

    page = TEMPLATE.format(diagram=diagram.svg(), diagram_css=diagram.CSS.replace('{', '{{').replace('}', '}}').format(), timing=timing, bright=bright_rows, galleries=galleries,
                           n=len(runs), video_note="" if SHOW_VIDEOS else VIDEO_NOTE)
    open(os.path.join(ROOT, "index.html"), "w").write(page)
    print(f"index.html geschrieben, {len(runs)} Läufe, Videos {'eingebunden' if SHOW_VIDEOS else 'als Platzhalter'}")


VIDEO_NOTE = ("<p class='note'>Die Videos werden erst gezeigt, wenn MiniMax bestätigt hat, dass Beispielvideos weltweit öffentlich gezeigt werden dürfen "
              "(Lizenz, Abschnitt V.4). Bis dahin stehen hier Platzhalter.</p>")

TEMPLATE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MiniMax H3 lokal auf dem Mac Studio</title>
<style>
:root{{--fg:#1d1d1f;--mute:#6e6e73;--line:#e5e5ea;--bg:#fff;--soft:#f5f5f7;--acc:#0a58ca}}
@media (prefers-color-scheme:dark){{:root{{--fg:#f5f5f7;--mute:#a1a1a6;--line:#38383a;--bg:#111;--soft:#1c1c1e;--acc:#6ea8fe}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:2.5rem 1.25rem 4rem}}
h1{{font-size:2rem;line-height:1.2;margin:0 0 .4rem}}
h2{{scroll-margin-top:1rem;margin-top:3rem;padding-top:1rem;border-top:1px solid var(--line)}}
h3{{margin:2rem 0 .5rem}}
.lead{{color:var(--mute);font-size:1.1rem;margin-top:0}}
.ai{{display:inline-block;background:#fff3cd;color:#664d03;border-radius:6px;padding:.35rem .7rem;font-size:.9rem;font-weight:600}}
@media (prefers-color-scheme:dark){{.ai{{background:#4d3b00;color:#ffe69c}}}}
.note{{background:var(--soft);border-left:4px solid var(--acc);padding:.8rem 1rem;border-radius:4px}}
table{{border-collapse:collapse;width:100%;margin:1rem 0;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:.5rem .7rem;border-bottom:1px solid var(--line)}}
th{{color:var(--mute);font-weight:600;font-size:.9rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,270px),1fr));gap:1rem}}
figure{{margin:0;min-width:0}}
video,.ph{{width:100%;aspect-ratio:864/480;border-radius:8px;background:#000;display:block}}
.ph{{background:var(--soft);color:var(--mute);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;border:1px dashed var(--line)}}
figcaption{{font-size:.88rem;color:var(--mute);margin-top:.35rem}}
figcaption b{{color:var(--fg)}}
details{{margin:.2rem 0 .8rem}} summary{{cursor:pointer;color:var(--acc)}}
pre,code{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85rem}}
pre{{white-space:pre-wrap;background:var(--soft);padding:.8rem 1rem;border-radius:6px;overflow-x:auto}}
code{{background:var(--soft);padding:.1rem .3rem;border-radius:4px}}
a{{color:var(--acc)}}
ul{{padding-left:1.2rem}}
footer{{margin-top:3rem;color:var(--mute);font-size:.88rem;border-top:1px solid var(--line);padding-top:1rem}}
{diagram_css}</style>
</head>
<body>
<main>
<h1>MiniMax H3 lokal auf dem Mac Studio</h1>
<p class="lead">Text zu Video mit Ton, auf einem Mac Studio M1 Max mit 64 GB, ohne NVIDIA-Grafikkarte: was läuft, wie lange es dauert und worauf man achten muss.</p>
<p class="ai">Alle Videos auf dieser Seite sind KI-generiert (MiniMax H3).</p>
{video_note}

<h2>Kurzfassung</h2>
<ul>
<li>MiniMax H3 läuft auf einem Mac Studio M1 Max mit 64 GB über ComfyUI, mit den int8-Dateien von Comfy-Org. Alle {n} Läufe waren erfolgreich.</li>
<li>Ein Video mit 864×480, 5 s und Ton dauert mit dem Turbo-Adapter pi-H3 etwa 18,5 min, mit dem Grundmodell 80 bis 112 min.</li>
<li>pi-H3 kommt dem Grundmodell im Aussehen am nächsten. Larry ist schneller als das Grundmodell, aber durchgehend etwa 20 % dunkler.</li>
<li>Verglichen: das <a href="https://huggingface.co/MiniMaxAI/MiniMax-H3">Grundmodell MiniMax H3</a> (als <a href="https://huggingface.co/Comfy-Org/MiniMax-H3">int8-Version von Comfy-Org</a>) mit 20 und 28 Schritten sowie die Turbo-Adapter <a href="https://huggingface.co/Lakonik/pi-H3">pi-H3</a> (Lakonik) und <a href="https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora">Larry</a> (larryvrh).</li>
<li>Zwei Einstellungen sind auf dem Mac entscheidend: <code>--gpu-only</code> und ein <a href="#ablauf">eigener Schritt zum Kodieren des Prompts</a> (siehe <a href="#ablauf">Ablauf</a> und <a href="#fallstricke">Fallstricke</a>).</li>
</ul>

<h2>Rechenzeit pro Video</h2>
<p>864×480, 124 Frames (5 s bei 24 fps), mit Ton; Zeit einschließlich Laden, Prompt und Dekodieren.</p>
<table><thead><tr><th>Variante</th><th>Dauer im Mittel</th><th>Läufe</th><th>Speicher von ComfyUI, höchstens</th></tr></thead><tbody>{timing}</tbody></table>
<p>Die Zeiten schwanken zwischen den Seeds um weniger als eine Minute. Ein Schritt dauert bei dieser Größe etwa 4 min; beim Kurztest mit 608×352 und 2 s waren es 43 s.</p>

<h2>Helligkeit</h2>
<p>Mittlere Helligkeit aller Bilder eines Videos (0 schwarz, 255 weiß).</p>
<table><thead><tr><th>Variante</th><th>Seed 42</th><th>Seed 43</th><th>Seed 44</th><th>MiniMax-Prompt</th></tr></thead><tbody>{bright}</tbody></table>
<ul>
<li>Larry liegt in allen Fällen etwa 15 Punkte unter dem Grundmodell.</li>
<li>pi-H3 liegt im Mittel etwa 3 Punkte unter dem Grundmodell.</li>
<li>20 und 28 Schritte unterscheiden sich in der Helligkeit praktisch nicht.</li>
</ul>

<h2>Videos</h2>
<p>Gleicher Prompt und gleicher Seed in allen vier Varianten. Der Seed legt das Startrauschen fest; gleicher Seed heißt gleicher Ausgangspunkt, nur die Variante wechselt.</p>
<p class="note"><b>Zum Ton:</b> In einigen Videos ist etwas zu hören, das wie Sprache klingt, aber keine echten Wörter enthält. Der Panda-Prompt verlangt keine Sprache, nur Waldgeräusche. H3 erzeugt Bild und Ton gemeinsam und wurde vermutlich auch mit vielen Videos trainiert, in denen gesprochen wird. Ohne vorgegebenen Text füllt das Modell den Ton deshalb manchmal mit sprachähnlichen Lauten, die nach Sprache klingen, aber nichts bedeuten. Echte Sprache ist erst zu erwarten, wenn der Prompt den gesprochenen Text vorgibt, wie im Beispielprompt von MiniMax.</p>
{galleries}
<p>Der gleiche Seed zweimal ergibt fast dasselbe Video, aber nicht pixelgleich: Die mittlere Abweichung beträgt 9 von 255 je Bildpunkt. Ursachen sind Rundungen auf der Mac-Grafik und das geänderte Verfahren zwischen den beiden Läufen.</p>

<h2>Aufbau</h2>
<table><thead><tr><th>Teil</th><th>Datei</th><th>Quelle</th></tr></thead><tbody>
<tr><td>Original-Modell (Referenz)</td><td>MiniMax H3, volle Genauigkeit</td><td><a href="https://huggingface.co/MiniMaxAI/MiniMax-H3">MiniMaxAI/MiniMax-H3</a></td></tr>
<tr><td>Hauptmodell (beschnitten, int8)</td><td><code>minimax_h3_fl2va_pruned_int8_convrot.safetensors</code>, 21 GB</td><td><a href="https://huggingface.co/Comfy-Org/MiniMax-H3">Comfy-Org/MiniMax-H3</a></td></tr>
<tr><td>Textencoder Qwen3-VL-32B (int8)</td><td><code>qwen3vl_32b_minimax_h3_int8_convrot.safetensors</code>, 27 GB</td><td>Comfy-Org/MiniMax-H3</td></tr>
<tr><td>Video- und Audio-VAE</td><td><code>minimax_h3_video_vae_fp16</code>, <code>minimax_h3_audio_vae_fp32</code></td><td>Comfy-Org/MiniMax-H3</td></tr>
<tr><td>Turbo-Adapter Larry</td><td><code>minimax_h3_turbo_v4_step600_ema.safetensors</code></td><td><a href="https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora">larryvrh/MiniMax-H3-Turbo-Lora</a> mit <a href="https://github.com/Larryvrh/ComfyUI-MiniMax-H3-Turbo">ComfyUI-Node</a></td></tr>
<tr><td>Turbo-Adapter pi-H3</td><td>4-Schritt-Adapter</td><td><a href="https://huggingface.co/Lakonik/pi-H3">Lakonik/pi-H3</a> mit <a href="https://github.com/Lakonik/ComfyUI-piFlow">ComfyUI-piFlow</a></td></tr>
</tbody></table>
<p>Software: ComfyUI 0.48 mit PyTorch 2.15 (MPS), Python 3.11. Grundmodell nach der offiziellen ComfyUI-Vorlage (Sampler <code>res_multistep</code>, 20 Schritte); 28 Schritte entsprechen dem Standard der diffusers-Pipeline.</p>

<h2 id="ablauf">Ablauf: Standard und unsere Konfiguration</h2>
<p>Auf dem Mac teilen sich Prozessor und Grafik denselben Speicher. Im Standardablauf bleibt der Textencoder geladen, während das Hauptmodell rechnet. Wir kodieren den Prompt deshalb in einem eigenen Workflow, speichern das Ergebnis, entladen den Textencoder und rechnen erst dann.</p>
{diagram}

<h2 id="fallstricke">Fallstricke auf dem Mac</h2>
<ul>
<li><b>Textencoder auf dem Prozessor:</b> ComfyUI rechnet den Textencoder auf dem Mac standardmäßig auf dem Prozessor. In int8 dauert ein Prompt dort etwa 100 min, auf der Grafik etwa 8 s. Abhilfe: <code>--gpu-only</code>.</li>
<li><b>Textencoder bleibt im Speicher:</b> ComfyUI misst die Größe zwischengespeicherter Modelle nur am Arbeitsspeicher des Prozessors. Auf dem Mac liegt alles im gemeinsamen Speicher, daher wird der 27 GB große Textencoder nie freigegeben; mit dem Hauptmodell waren es 59 GB, der Mac lagerte aus, und ein Lauf dauerte 39 statt 28 min. Abhilfe: Prompt in einem eigenen Workflow kodieren und speichern (<code>comfyui-nodes/h3_condcache.py</code>), dann <code>/free</code>, dann rechnen.</li>
<li><b>GGUF-Dateien:</b> Die GGUF-Dateien von unsloth und leejet sind für stable-diffusion.cpp gebaut und laden nicht mit ComfyUI-GGUF.</li>
<li><b>Larry auf beschnittenen Modellen:</b> Larry wurde auf dem vollen Modell trainiert. Auf dem beschnittenen Modell wirkt er vollständig nur über seinen eigenen ComfyUI-Node.</li>
<li><b>pi-H3:</b> Der Adapter funktioniert nur mit beschnittenen Modellen. Die Vorlage von Lakonik enthält zusätzlich den Node <code>BlockSparseAttention</code>, der Rechenzeit spart, indem er nur einen Teil der Attention berechnet. Seine schnellen Varianten laufen nur auf NVIDIA-Grafikkarten, und die übrige Variante verschlechtert laut Lakonik das Bild. Deshalb lief pi-H3 hier ohne diesen Node, mit normaler Attention. Die Zeiten oben gelten dafür.</li>
</ul>

<h2>Länger als 5 Sekunden?</h2>
<p>H3 ist auf 5 bis 15 s trainiert. Die Rechenzeit wächst stärker als die Länge, weil die Attention quadratisch mit der Zahl der Bildstücke wächst. Grob hochgerechnet aus zwei Messpunkten: 15 s mit Larry etwa 2 h, 30 s am Stück etwa 6 bis 7 h, und das passt dann nicht mehr in 64 GB. Längere Videos setzt man aus mehreren Clips zusammen.</p>

<h2>Selbst ausprobieren</h2>
<ul>
<li><code>scripts/download.sh</code>: lädt die Dateien und prüft SHA-256.</li>
<li><code>scripts/comfy.sh</code>: startet ComfyUI mit <code>--gpu-only --cache-ram 30</code> nur auf localhost.</li>
<li><code>scripts/run.py</code>: ein Lauf über die ComfyUI-API (<code>--mode base|larry|pi</code>), misst Zeit, Speicher und Swap.</li>
<li><code>scripts/run_all.sh</code>: die ganze Messreihe.</li>
<li><code>workflows/</code>: Workflows zum Importieren in ComfyUI.</li>
<li><code>data/runs.jsonl</code>: alle Messwerte.</li>
</ul>

<footer>
<p>MiniMax H3 is licensed under the MiniMax H3 Community License Agreement, Copyright © 2026 MiniMax. All Rights Reserved. Dieses Repo enthält keine Modelldateien. Die Nutzung erfolgte mit Genehmigung von MiniMax.</p>
<p>Alle gezeigten Videos und Standbilder sind maschinengeneriert.</p>
</footer>
</main>
</body>
</html>
"""

if __name__ == "__main__":
    main()
