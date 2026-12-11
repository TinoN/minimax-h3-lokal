"""Erzeugt die GitHub Page in zwei Sprachen aus den Messdaten in data/.

index.html = Englisch (Standard), de.html = Deutsch; Texte in templates/, gemeinsamer Kopf in templates/head.html.

Aufruf: python3 build.py             index.html und de.html, Videos als Platzhalter (bis zur Freigabe durch MiniMax)
        python3 build.py --videos    index.html und de.html mit Videos aus videos/ (nach der Freigabe)
        python3 build.py --vorschau  vorschau.html und vorschau-de.html mit Videos (lokale Vorschau, nicht im Repo)
"""

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import diagram  # noqa: E402

PREVIEW = "--vorschau" in sys.argv
SHOW_VIDEOS = PREVIEW or "--videos" in sys.argv
ORDER = ["pi", "larry", "base20", "base28"]
PRE = {"pi": "pi4", "larry": "larry6", "base20": "base20", "base28": "base28"}
URL = {"base": "https://huggingface.co/MiniMaxAI/MiniMax-H3", "larry": "https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora",
       "pi": "https://huggingface.co/Lakonik/pi-H3"}
PANDA = ("A red panda stepping along a mossy log in a misty forest, soft morning light, cinematic, shallow depth of field.\n\n"
         "Audio: quiet forest ambience, distant birdsong, the soft crunch of moss under paws.")
MINIMAX_PROMPT_URL = "https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/scripts/readme/reproducible-768p-t2va-request.sh"
MINIMAX_VIDEO_URL = "https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/assets/t2va.mp4"
SPEECH = 0.5  # Whisper: Wahrscheinlichkeit für Sprache, ab der ein Video als "sprachähnlich" zählt

T = {
    "de": {
        "title": "MiniMax H3 lokal auf dem Mac Studio", "dec": ",",
        "mode": {"pi": ("pi-H3", "4 Schritte"), "larry": ("Larry", "6 Schritte"), "base20": ("Grundmodell", "20 Schritte"), "base28": ("Grundmodell", "28 Schritte")},
        "first": "erster Lauf, Speicher ausgelagert", "repeat": "Wiederholung", "bright": "Helligkeit",
        "ph": "Video folgt<br><small>nach Freigabe durch MiniMax</small>", "of3": "von 3",
        "groups": ["Panda, Seed 42", "Panda, Seed 43", "Panda, Seed 44", "MiniMax-Beispielprompt, Seed 0", "Gleicher Seed zweimal: Larry, Seed 42"],
        "mm": ("<p>Der Beispielprompt von MiniMax (etwa 2.500 Zeichen, Szene mit Raumschiff und gesprochenem Text) steht im "
               f"<a href='{MINIMAX_PROMPT_URL}'>Modell-Repo von MiniMax</a>. "
               f"MiniMax' eigenes Ergebnis (768p, 10 s, volle Genauigkeit): <a href='{MINIMAX_VIDEO_URL}'>Referenzvideo</a>.</p>"),
        "note": ("<p class='note'>Die Videos werden erst gezeigt, wenn MiniMax bestätigt hat, dass Beispielvideos weltweit öffentlich gezeigt werden dürfen "
                 "(Lizenz, Abschnitt V.4). Bis dahin stehen hier Platzhalter.</p>"),
    },
    "en": {
        "title": "MiniMax H3 locally on a Mac Studio", "dec": ".",
        "mode": {"pi": ("pi-H3", "4 steps"), "larry": ("Larry", "6 steps"), "base20": ("Base model", "20 steps"), "base28": ("Base model", "28 steps")},
        "first": "first run, memory swapped", "repeat": "repeat", "bright": "brightness",
        "ph": "Video to follow<br><small>once MiniMax has approved</small>", "of3": "of 3",
        "groups": ["Panda, seed 42", "Panda, seed 43", "Panda, seed 44", "MiniMax example prompt, seed 0", "Same seed twice: Larry, seed 42"],
        "mm": ("<p>MiniMax's example prompt (about 2,500 characters, a scene with a spaceship and spoken lines) is in "
               f"<a href='{MINIMAX_PROMPT_URL}'>MiniMax's model repository</a>. "
               f"MiniMax's own result (768p, 10 s, full precision): <a href='{MINIMAX_VIDEO_URL}'>reference video</a>.</p>"),
        "note": ("<p class='note'>The videos will only be shown once MiniMax has confirmed that sample videos may be displayed publicly worldwide "
                 "(licence, section V.4). Until then, placeholders are shown here.</p>"),
    },
}


def esc(s):
    return html.escape(str(s))


def num(x, lang, nd=1):
    return f"{x:.{nd}f}".replace(".", T[lang]["dec"]) if isinstance(x, (int, float)) else str(x)


def mean(xs):
    return sum(xs) / len(xs) if xs else 0


def variant(d):
    return "base20" if d["mode"] == "base" and d["steps"] == 20 else "base28" if d["mode"] == "base" else d["mode"]


def mode_link(v, lang):
    name, rest = T[lang]["mode"][v]
    return f"<a href='{URL['base' if v.startswith('base') else v]}'>{esc(name)}</a>, {esc(rest)}"


def key(kind, v, s):
    return f"{kind}_{PRE[v]}_{s}" + ("_wdh" if v == "larry" and s == "s42" else "")


def load():
    runs = {}
    for line in open(os.path.join(ROOT, "data", "runs.jsonl")):
        d = json.loads(line)
        if d.get("ok") == "success" and d.get("files"):
            runs[d["prefix"]] = d
    hell = json.load(open(os.path.join(ROOT, "data", "helligkeit.json")))
    qual = json.load(open(os.path.join(ROOT, "data", "qualitaet.json")))
    return runs, hell, qual


def timing_rows(runs, lang):
    full = [d for d in runs.values() if d["width"] == 864 and d["prefix"] != "panda_larry6_s42"]
    out = ""
    for v in ORDER:
        ds = [d for d in full if variant(d) == v]
        out += (f"<tr><td>{mode_link(v, lang)}</td><td>{num(mean([d['seconds'] for d in ds]) / 60, lang)} min</td>"
                f"<td>{len(ds)}</td><td>{max(d.get('peak_footprint_gb', 0) for d in ds):.0f} GB</td></tr>")
    return out


def quality_rows(hell, qual, lang):
    out = ""
    for v in ORDER:
        ks = [key("panda", v, s) for s in ("s42", "s43", "s44")]
        q = [qual[k] for k in ks]
        sp = sum(1 for x in q if x["sprache_wahrsch"] >= SPEECH)
        out += (f"<tr><td>{mode_link(v, lang)}</td><td>{num(mean([hell[k] for k in ks]), lang)}</td>"
                f"<td>{num(mean([x['schaerfe'] for x in q]), lang, 0)}</td><td>{num(mean([x['bewegung'] for x in q]), lang)}</td>"
                f"<td>{num(mean([x['flackern'] for x in q]), lang, 2)}</td><td>{num(max(x['spruenge'] for x in q), lang)}</td>"
                f"<td>{num(mean([x['lautheit_dbfs'] for x in q]), lang)} dB</td><td>{sp} {T[lang]['of3']}</td></tr>")
    return out


def video_cell(d, hell, lang):
    t = T[lang]
    fn = d["files"][0].split("/")[-1]
    note = f" · {t['first']}" if d["prefix"] == "panda_larry6_s42" else f" · {t['repeat']}" if d["prefix"].endswith("_wdh") else ""
    cap = (f"<b>{mode_link(variant(d), lang)}</b><br>{num(d['seconds'] / 60, lang)} min · "
           f"{t['bright']} {num(hell.get(d['prefix'], '-'), lang)}{note}")
    if SHOW_VIDEOS and os.path.exists(os.path.join(ROOT, "videos", fn)):
        media = f"<video controls preload='metadata' src='videos/{esc(fn)}'></video>"
    else:
        media = f"<div class='ph'>{t['ph']}</div>"
    return f"<figure>{media}<figcaption>{cap}</figcaption></figure>"


def gallery(runs, hell, lang, title, prefixes, prompt_html=None):
    cells = "".join(video_cell(runs[p], hell, lang) for p in prefixes if p in runs)
    det = f"<details><summary>Prompt</summary>{prompt_html}</details>" if prompt_html else ""
    return f"<section><h3>{esc(title)}</h3>{det}<div class='grid'>{cells}</div></section>"


def galleries(runs, hell, lang):
    g = T[lang]["groups"]
    return (gallery(runs, hell, lang, g[0], [key("panda", v, "s42") for v in ORDER])
            + gallery(runs, hell, lang, g[1], [key("panda", v, "s43") for v in ORDER])
            + gallery(runs, hell, lang, g[2], [key("panda", v, "s44") for v in ORDER])
            + gallery(runs, hell, lang, g[3], [f"minimax_{PRE[v]}_s0" for v in ORDER], T[lang]["mm"])
            + gallery(runs, hell, lang, g[4], ["panda_larry6_s42", "panda_larry6_s42_wdh"]))


def fill(template, values):
    """Ersetzt {name} durch values[name]; andere geschweifte Klammern (CSS) bleiben unberührt."""
    return re.sub(r"\{([a-z_]+)\}", lambda m: values.get(m.group(1), m.group(0)), template)


def main():
    runs, hell, qual = load()
    head = open(os.path.join(ROOT, "templates", "head.html")).read()
    names = {"en": "vorschau.html", "de": "vorschau-de.html"} if PREVIEW else {"en": "index.html", "de": "de.html"}
    for lang, other in (("en", "de"), ("de", "en")):
        body = open(os.path.join(ROOT, "templates", f"{lang}.html")).read()
        values = {
            "lang": lang, "title": T[lang]["title"], "other_page": names[other],
            "diagram": diagram.svg(lang), "diagram_css": diagram.CSS,
            "timing": timing_rows(runs, lang), "quality": quality_rows(hell, qual, lang),
            "galleries": galleries(runs, hell, lang), "panda_prompt": esc(PANDA),
            "n": str(len(runs)), "video_note": "" if SHOW_VIDEOS else T[lang]["note"],
        }
        page = fill(head, values) + fill(body, values)
        open(os.path.join(ROOT, names[lang]), "w").write(page)
    print(f"{names['en']} und {names['de']} geschrieben, {len(runs)} Läufe, Videos {'eingebunden' if SHOW_VIDEOS else 'als Platzhalter'}")


if __name__ == "__main__":
    main()
