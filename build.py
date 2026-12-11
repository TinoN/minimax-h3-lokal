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
    global QUAL
    QUAL = json.load(open(os.path.join(ROOT, "data", "qualitaet.json")))
    return runs, hell


QUAL = {}
SPEECH = 0.5  # Whisper: Wahrscheinlichkeit für Sprache, ab der ein Video als "sprachähnlich" zählt


def quality_rows(hell):
    pre = {"pi": "pi4", "larry": "larry6", "base20": "base20", "base28": "base28"}
    rows = ""
    for v in ORDER:
        q = [QUAL[f"panda_{pre[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "")] for s in ("s42", "s43", "s44")]
        sp = sum(1 for x in q if x["sprache_wahrsch"] >= SPEECH)
        keys = [f"panda_{pre[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "") for s in ("s42", "s43", "s44")]
        rows += (f"<tr><td>{mode_link(v)}</td><td>{de(mean([hell[k] for k in keys]))}</td><td>{de(mean([x['schaerfe'] for x in q]), 0)}</td>"
                 f"<td>{de(mean([x['bewegung'] for x in q]))}</td><td>{de(mean([x['flackern'] for x in q]), 2)}</td>"
                 f"<td>{de(max(x['spruenge'] for x in q))}</td><td>{de(mean([x['lautheit_dbfs'] for x in q]))} dB</td>"
                 f"<td>{sp} von 3</td></tr>")
    return rows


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
    det = f"<details><summary>Prompt</summary>{prompt_html}</details>" if prompt_html else ""
    return f"<section><h3>{esc(title)}</h3>{det}<div class='grid'>{cells}</div></section>"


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
    pre = {"pi": "pi4", "larry": "larry6", "base20": "base20", "base28": "base28"}
    panda_prompt = f"<pre>{esc(PANDA)}</pre>"
    mm_prompt = (f"<p>Der Beispielprompt von MiniMax (etwa 2.500 Zeichen, Szene mit Raumschiff und gesprochenem Text) steht im "
                 f"<a href='{MINIMAX_PROMPT_URL}'>Modell-Repo von MiniMax</a>. "
                 f"MiniMax' eigenes Ergebnis (768p, 10 s, volle Genauigkeit): <a href='{MINIMAX_VIDEO_URL}'>Referenzvideo</a>.</p>")

    def ps(kind, s):
        return [f"{kind}_{pre[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "") for v in ORDER]

    galleries = (gallery(runs, hell, "Panda, Seed 42", ps("panda", "s42"), None)
                 + gallery(runs, hell, "Panda, Seed 43", ps("panda", "s43"), None)
                 + gallery(runs, hell, "Panda, Seed 44", ps("panda", "s44"), None)
                 + gallery(runs, hell, "MiniMax-Beispielprompt, Seed 0", ps("minimax", "s0"), mm_prompt)
                 + gallery(runs, hell, "Gleicher Seed zweimal: Larry, Seed 42", ["panda_larry6_s42", "panda_larry6_s42_wdh"], None))

    page = TEMPLATE.format(diagram=diagram.svg(), diagram_css=diagram.CSS.replace('{', '{{').replace('}', '}}').format(), timing=timing, galleries=galleries, panda_prompt=esc(PANDA), quality=quality_rows(hell),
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
.toc{{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:.3rem .9rem;padding:.6rem 0;margin:1rem 0 0;background:var(--bg);border-bottom:1px solid var(--line);font-size:.92rem}}
.toc a{{text-decoration:none;white-space:nowrap}} .toc a:hover{{text-decoration:underline}}
h2{{scroll-margin-top:4.5rem}}
.toc + h2{{border-top:0;margin-top:1.5rem}}
{diagram_css}</style>
</head>
<body>
<main>
<h1>MiniMax H3 lokal auf dem Mac Studio</h1>
<p class="lead">Text zu Video mit Ton, auf einem Mac Studio M1 Max mit 64 GB, ohne NVIDIA-Grafikkarte: was läuft, wie lange es dauert und worauf man achten muss.</p>
<p class="ai">Alle Videos auf dieser Seite sind KI-generiert (MiniMax H3).</p>
<nav class="toc"><a href="#kurz">Kurzfassung</a><a href="#begriffe">Begriffe</a><a href="#videos">Videos</a><a href="#rechenzeit">Rechenzeit</a><a href="#qualitaet">Bild und Ton</a><a href="#laenger">Längere Videos</a><a href="#grenzen">Grenzen</a><a href="#aufbau">Aufbau</a><a href="#ablauf">Ablauf</a><a href="#fallstricke">Fallstricke</a><a href="#selbst">Selbst ausprobieren</a></nav>

{video_note}

<h2 id="kurz">Kurzfassung</h2>
<ul>
<li>Getestet: das <a href="https://huggingface.co/MiniMaxAI/MiniMax-H3">Grundmodell MiniMax H3</a> (in der <a href="https://huggingface.co/Comfy-Org/MiniMax-H3">int8-Version von Comfy-Org</a>) mit 20 und 28 Schritten sowie die beiden Turbo-Adapter <a href="https://huggingface.co/Lakonik/pi-H3">pi-H3</a> (Lakonik, 4 Schritte) und <a href="https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora">Larry</a> (larryvrh, 6 Schritte).</li>
<li>H3 läuft auf einem Mac Studio M1 Max mit 64 GB über ComfyUI. Alle {n} Läufe waren erfolgreich.</li>
<li>Ein Video mit 864×480, 5 s und Ton dauert mit pi-H3 etwa 19 min, mit Larry etwa 28 min und mit dem Grundmodell 81 bis 112 min.</li>
<li>Bild und Ton (<a href="#qualitaet">Messwerte</a>): pi-H3 kommt dem Grundmodell in der Helligkeit am nächsten und ist am schärfsten; Larry ist durchgehend etwa ein Viertel dunkler. Das Grundmodell flackert am wenigsten. Sprachähnliche Lautfetzen ohne echte Wörter kamen in unseren Videos nur mit den Turbo-Adaptern vor.</li>
<li>Auf dem Mac sind zwei Dinge entscheidend: der Startparameter <code>--gpu-only</code> und ein <a href="#ablauf">eigener Schritt zum Kodieren des Prompts</a>.</li>
</ul>

<h2 id="begriffe">Begriffe kurz erklärt</h2>
<ul>
<li><b>ComfyUI:</b> Ein Programm, in dem man die Verarbeitung aus Bausteinen (Nodes) zu einer Kette zusammensetzt, einem Workflow. Bedient wird es im Browser oder, wie hier, per Skript über seine Schnittstelle.</li>
<li><b>Schritte:</b> Ein Video entsteht aus Rauschen, das das Modell in mehreren Schritten entfernt. Mehr Schritte kosten mehr Zeit.</li>
<li><b>Turbo-Adapter:</b> Ein kleiner Zusatz zum Modell, nachtrainiert darauf, mit 4 bis 6 statt 20 bis 28 Schritten auszukommen. pi-H3 und Larry stammen nicht von MiniMax, sondern aus der Community.</li>
<li><b>Seed:</b> Startzahl für das Zufallsrauschen. Gleicher Seed heißt gleicher Ausgangspunkt; ein anderer Seed ergibt ein anderes Video zum selben Prompt.</li>
<li><b>Textencoder:</b> Ein eigenes Sprachmodell (Qwen3-VL, 27 GB), das den Prompt in Zahlen übersetzt, bevor das Video berechnet wird.</li>
<li><b>int8, beschnitten:</b> Die Comfy-Org-Dateien speichern die Gewichte mit 8 Bit statt 16 Bit und ersetzen einen großen Teil der Zeitsteuerung durch eine kleine Tabelle. Beides spart Speicher, ist aber nicht exakt das Original.</li>
</ul>

<h2 id="videos">Videos</h2>
<p>Je Gruppe gleicher Prompt und gleicher Seed, nur die Variante wechselt. Der Panda-Prompt:</p>
<pre>{panda_prompt}</pre>
<p class="note"><b>Zum Ton:</b> Manche Videos enthalten Laute, die wie Sprache klingen, aber keine Wörter sind; der Panda-Prompt verlangt keine Sprache. H3 erzeugt Bild und Ton gemeinsam und wurde vermutlich auch mit vielen Videos trainiert, in denen gesprochen wird. Ohne vorgegebenen Text füllt es den Ton deshalb manchmal mit solchen Lauten. Echte Sprache ist erst zu erwarten, wenn der Prompt den gesprochenen Text vorgibt. Messung dazu: <a href="#qualitaet">Bild und Ton</a>.</p>
{galleries}
<p>Der gleiche Seed zweimal ergibt fast dasselbe Video, aber nicht pixelgleich: Im Mittel weicht jeder Bildpunkt um 9 von 255 ab. Mögliche Ursachen sind Rundungen auf der Mac-Grafik und der zwischen den beiden Läufen geänderte <a href="#ablauf">Ablauf</a>; welche überwiegt, haben wir nicht getrennt.</p>

<h2 id="rechenzeit">Rechenzeit pro Video</h2>
<p>864×480, 124 Frames (5 s bei 24 fps), mit Ton. Die Zeit schließt Laden der Modelle, Kodieren des Prompts und Dekodieren des Videos ein. Je Variante gab es 4 Läufe: 3 Seeds mit dem Panda-Prompt und 1 Lauf mit dem Beispielprompt von MiniMax.</p>
<table><thead><tr><th>Variante</th><th>Dauer im Mittel</th><th>Läufe</th><th>Speicher von ComfyUI, höchstens</th></tr></thead><tbody>{timing}</tbody></table>
<p>Die Zeiten schwanken je Variante um weniger als 1 min (der MiniMax-Prompt dauert bis zu 3 min länger). Ein Schritt dauert bei dieser Größe in allen Varianten etwa 4 min; beim Kurztest mit 608×352 und 2 s waren es 43 s. Das Grundmodell belegt mehr Speicher als die Turbo-Varianten; die Ursache haben wir nicht untersucht.</p>

<h2 id="qualitaet">Bild und Ton: Messwerte</h2>
<p>Einfache Messgrößen, Mittel über die drei Panda-Videos je Variante (Skript <code>scripts/quality.py</code>, Werte je Video in <code>data/qualitaet.json</code>). Die Werte eignen sich zum Vergleich der Varianten untereinander, nicht als absolutes Qualitätsurteil.</p>
<table><thead><tr><th>Variante</th><th>Helligkeit</th><th>Schärfe</th><th>Bewegung</th><th>Flackern</th><th>Sprünge</th><th>Lautstärke</th><th>sprachähnlicher Ton</th></tr></thead><tbody>{quality}</tbody></table>
<ul>
<li><b>Helligkeit</b> (Mittel aller Bilder, 0 schwarz bis 255 weiß): Larry liegt 15 bis 19 Punkte unter dem Grundmodell, also etwa ein Viertel dunkler, bei jedem Seed und auch beim MiniMax-Prompt. pi-H3 liegt im Mittel 3 Punkte darunter; 20 und 28 Schritte unterscheiden sich praktisch nicht. Die Werte je Video stehen unter den Videos.</li>
<li><b>Schärfe</b> (Kantenstärke je Bild, höher = mehr Details): pi-H3 liegt vorn, vor dem Grundmodell mit 28 und 20 Schritten; Larry liegt hinten. Die Unterschiede sind mäßig. Bildrauschen zählt hier ebenfalls als Detail.</li>
<li><b>Bewegung</b> (mittlere Änderung von Bild zu Bild): Die Turbo-Adapter bewegen sich etwas mehr als das Grundmodell.</li>
<li><b>Flackern</b> (Helligkeitsschwankung von Bild zu Bild): Das Grundmodell ist am ruhigsten, Larry flackert am meisten, etwa doppelt so stark. Mit unter 1 von 255 sind alle Werte klein.</li>
<li><b>Sprünge</b> (größte Änderung zwischen zwei Bildern im Verhältnis zur üblichen): Werte um 1,1 bis 1,3 bedeuten keine Ruckler. Beim MiniMax-Prompt liegen sie bei 12 bis 17, weil dieser Prompt Schnitte zwischen Einstellungen vorgibt.</li>
<li><b>Lautstärke:</b> Das Grundmodell ist am leisesten (etwa −39 dB), pi-H3 am lautesten (etwa −22 dB). Der Prompt verlangt „quiet forest ambience“.</li>
<li><b>Sprachähnlicher Ton:</b> Die Spracherkennung Whisper hört in 3 der 12 Panda-Videos Sprache, je einmal bei Larry und zweimal bei pi-H3, und schreibt Kunstwörter wie „Asto-wations are the blade“ oder „Histoasian“ auf. Das bestätigt: Es klingt wie Sprache, enthält aber keine Wörter. Im Grundmodell fand Whisper keine Sprache. In den ersten 5 s des MiniMax-Prompts erkannte Whisper ebenfalls keine Sprache.</li>
<li><b>Beim Ansehen und Anhören</b> wirkte pi-H3 dem Grundmodell am ähnlichsten, für ein Viertel der Rechenzeit. Der Ton wirkte bis auf diese Lautfetzen sehr gut, bis hin zu Tritten des Pandas, die zu den Schritten im Bild passen.</li>
</ul>

<h2 id="laenger">Längere Videos: was ginge auf diesem Mac?</h2>
<p>Gemessen haben wir nur Videos mit 5 s. Für längere Videos gilt:</p>
<ul>
<li><b>Das Modell:</b> H3 ist laut ComfyUI auf Videos von 5 bis 15 s trainiert. Längere Videos am Stück liegen außerhalb dessen, was es gelernt hat.</li>
<li><b>Die Rechenzeit</b> wächst stärker als die Länge: Doppelte Länge kostet mehr als doppelte Zeit, weil jedes Bildstück mit jedem anderen verglichen wird (Attention).</li>
<li><b>Grob hochgerechnet</b> aus unseren zwei Messpunkten (Kurztest und 5 s), mit Larry bei 864×480: 15 s am Stück etwa 2 h; 30 s am Stück etwa 6 bis 7 h, und dafür reichen 64 GB nicht mehr.</li>
<li><b>Praktisch</b> setzt man längere Videos aus mehreren Clips zusammen: 30 s aus sechs Clips mit 5 s wären mit Larry etwa 3 h, mit pi-H3 etwa 2 h.</li>
</ul>

<h2 id="grenzen">Grenzen: was diese Messung nicht zeigt</h2>
<p>Die Ergebnisse sind ein erster Eindruck, kein umfassender Vergleich. Wer sie nutzt, sollte vier Dinge wissen:</p>
<ul>
<li><b>Wenig Material:</b> Wir haben einen einzigen Mac, zwei Prompts und je Variante vier Videos. Mit anderen Motiven, etwa Personen, Text im Bild oder schnellen Bewegungen, können die Varianten anders abschneiden.</li>
<li><b>Nicht das Original-Modell:</b> Alle Videos stammen aus der verkleinerten Fassung von Comfy-Org (8 Bit, beschnitten). Das Original in voller Genauigkeit passt nicht in 64 GB; es könnte bessere Bilder liefern.</li>
<li><b>Qualität nur angenähert:</b> Schärfe, Flackern, Lautstärke und Sprache sind einfache Messgrößen. Ob ein Video stimmig aussieht, die Bewegung natürlich wirkt und der Ton zum Bild passt, haben wir nur angesehen und angehört. Andere Betrachter können das anders beurteilen.</li>
<li><b>Stand Dezember 2026:</b> Modelle, Adapter und ComfyUI werden laufend verbessert. Neuere Versionen können schneller sein oder die hier beschriebenen Fallstricke beheben.</li>
</ul>

<h2 id="aufbau">Aufbau</h2>
<table><thead><tr><th>Teil</th><th>Datei</th><th>Quelle</th></tr></thead><tbody>
<tr><td>Original-Modell (zum Vergleich)</td><td>MiniMax H3 in voller Genauigkeit; hier nicht verwendet</td><td><a href="https://huggingface.co/MiniMaxAI/MiniMax-H3">MiniMaxAI/MiniMax-H3</a></td></tr>
<tr><td>Hauptmodell (beschnitten, int8)</td><td><code>minimax_h3_fl2va_pruned_int8_convrot.safetensors</code>, 21 GB</td><td><a href="https://huggingface.co/Comfy-Org/MiniMax-H3">Comfy-Org/MiniMax-H3</a></td></tr>
<tr><td>Textencoder Qwen3-VL-32B (int8)</td><td><code>qwen3vl_32b_minimax_h3_int8_convrot.safetensors</code>, 27 GB</td><td>Comfy-Org/MiniMax-H3</td></tr>
<tr><td>Video- und Audio-VAE (Umwandlung in Bild und Ton)</td><td><code>minimax_h3_video_vae_fp16</code>, <code>minimax_h3_audio_vae_fp32</code></td><td>Comfy-Org/MiniMax-H3</td></tr>
<tr><td>Turbo-Adapter Larry</td><td><code>minimax_h3_turbo_v4_step600_ema.safetensors</code></td><td><a href="https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora">larryvrh/MiniMax-H3-Turbo-Lora</a> mit <a href="https://github.com/Larryvrh/ComfyUI-MiniMax-H3-Turbo">ComfyUI-Node</a></td></tr>
<tr><td>Turbo-Adapter pi-H3</td><td>4-Schritt-Adapter</td><td><a href="https://huggingface.co/Lakonik/pi-H3">Lakonik/pi-H3</a> mit <a href="https://github.com/Lakonik/ComfyUI-piFlow">ComfyUI-piFlow</a></td></tr>
</tbody></table>
<p>Software: ComfyUI 0.48 mit PyTorch 2.15 (MPS), Python 3.11, gestartet mit <code>--gpu-only --cache-ram 30</code>. Grundmodell nach der offiziellen ComfyUI-Vorlage, auf die MiniMax verweist (Sampler <code>res_multistep</code>, 20 Schritte); 28 Schritte sind der Standard der diffusers-Pipeline von MiniMax. Turbo-Adapter mit den Einstellungen ihrer Autoren. Der Mac war während der Messungen sonst weitgehend unbelastet.</p>
<p>Wir haben 864×480 statt der von MiniMax genutzten 768p gewählt, damit ein Lauf in eine Nacht passt; die Rechenzeit wächst mit der Auflösung stark.</p>

<h2 id="ablauf">Ablauf: ein Workflow oder zwei</h2>
<p>Auf dem Mac teilen sich Prozessor und Grafik denselben Speicher. Mit der üblichen Vorlage (ein Workflow) bleibt der Textencoder geladen, während das Hauptmodell rechnet. Wir kodieren den Prompt deshalb in einem eigenen Workflow, speichern das Ergebnis, entladen den Textencoder und rechnen erst dann.</p>
{diagram}

<h2 id="fallstricke">Fallstricke auf dem Mac</h2>
<ul>
<li><b>Textencoder auf dem Prozessor:</b> ComfyUI rechnet den Textencoder auf dem Mac standardmäßig auf dem Prozessor. In int8 würde ein Prompt dort nach unserer Hochrechnung etwa 100 min dauern. Mit <code>--gpu-only</code> läuft er auf der Grafik; gemessen dauerte das Kodieren dann etwa 45 s, einschließlich Laden.</li>
<li><b>Textencoder bleibt im Speicher:</b> ComfyUI gibt zwischengespeicherte Modelle nur frei, wenn sie Arbeitsspeicher des Prozessors belegen. Mit <code>--gpu-only</code> liegt der Textencoder auf der Grafik und wird deshalb nicht freigegeben, obwohl es auf dem Mac derselbe Speicher ist. Abhilfe: der <a href="#ablauf">zweistufige Ablauf</a> mit <code>comfyui-nodes/h3_condcache.py</code>.</li>
<li><b>GGUF-Dateien:</b> Die GGUF-Dateien von unsloth sind für stable-diffusion.cpp gebaut und laden nicht mit ComfyUI-GGUF (getestet). Für die von leejet gilt nach Aufbau dasselbe (nicht getestet).</li>
<li><b>Larry auf beschnittenen Modellen:</b> Larry wurde auf dem vollen Modell trainiert. Auf dem beschnittenen Modell wirkt er vollständig nur über seinen eigenen ComfyUI-Node.</li>
<li><b>pi-H3:</b> Der Adapter funktioniert nur mit beschnittenen Modellen. Die Vorlage von Lakonik enthält zusätzlich den Node <code>BlockSparseAttention</code>, der Rechenzeit spart, indem er nur einen Teil der Attention berechnet. Seine schnellen Varianten laufen nur auf NVIDIA-Grafikkarten, und die übrige Variante verschlechtert laut Lakonik das Bild. Deshalb lief pi-H3 hier ohne diesen Node, mit normaler Attention; die Zeiten oben gelten dafür.</li>
</ul>

<h2 id="selbst">Selbst ausprobieren</h2>
<ul>
<li><code>scripts/download.sh</code>: lädt die Dateien und prüft SHA-256.</li>
<li><code>scripts/comfy.sh</code>: startet ComfyUI mit <code>--gpu-only --cache-ram 30</code>, nur auf localhost.</li>
<li><code>comfyui-nodes/h3_condcache.py</code>: in <code>ComfyUI/custom_nodes/</code> kopieren; nötig für den zweistufigen Ablauf.</li>
<li><code>scripts/run.py</code>: ein Lauf über die ComfyUI-API (<code>--mode base|larry|pi</code>), misst Zeit, Speicher und Swap.</li>
<li><code>scripts/run_all.sh</code>: die ganze Messreihe.</li>
<li><code>workflows/</code>: Workflows zum Importieren in ComfyUI (ein Workflow, ohne den zweistufigen Ablauf).</li>
<li><code>scripts/quality.py</code>: misst Schärfe, Flüssigkeit und Ton (braucht <code>faster-whisper</code>).</li>
<li><code>data/</code>: alle Messwerte.</li>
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
