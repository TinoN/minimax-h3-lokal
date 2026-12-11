#!/bin/zsh
# Messreihe MiniMax H3 auf dem Mac Studio. Läuft unbeaufsichtigt; wiederaufnehmbar (fertige Läufe werden übersprungen).
# Voraussetzung: ComfyUI läuft (scripts/comfy.sh).
cd ~/programming/h3-test
LOG=logs/run_all.log
log() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
PY=venv/bin/python
W=864; H=480; LEN=124   # 5 s bei 24 fps (17k+5)

# 1) Warten, bis der Download der Comfy-Org-Dateien fertig und geprüft ist
until grep -q "ENDE fail=0" <(tail -1 logs/download.log); do
  grep -q "ENDE fail=1" <(tail -1 logs/download.log) && { log "Download fehlgeschlagen, Abbruch"; exit 1; }
  if ! pgrep -f "scripts/download.sh" > /dev/null; then  # Download beendet ohne ENDE (z. B. Sitzung zu): fortsetzen
    log "Download läuft nicht, setze fort"; nohup scripts/download.sh >> logs/download.log 2>&1 &
  fi
  sleep 60
done
log "Download fertig"

# 2) pi-H3-Adapter (0,5 GB) laden und prüfen
PI=ComfyUI/models/loras/pi_h3_1_5_4step_adapter.safetensors
PISHA=5cef4a7638cca4d8f0d2c26cc33ae02c3180ff7645d30d4bbb80b077ec4e0e65
if [[ ! -f $PI.ok ]]; then
  curl -L --fail -sS --limit-rate 4900K -C - --retry 5 -o $PI \
    https://huggingface.co/Lakonik/pi-H3/resolve/main/pi_h3_1_5_4step_adapter/diffusion_pytorch_model.safetensors
  if [[ $(shasum -a 256 $PI | cut -d' ' -f1) == $PISHA ]]; then touch $PI.ok; log "pi-H3-Adapter OK"; else log "pi-H3-Adapter Prüfsumme FALSCH"; fi
fi

ensure_comfy() {  # startet ComfyUI neu, falls es nicht antwortet (z. B. nach Absturz wegen Speicher)
  curl -s -o /dev/null --max-time 5 http://127.0.0.1:8188/ && return 0
  log "ComfyUI antwortet nicht, starte neu"
  nohup scripts/comfy.sh >> logs/comfyui.log 2>&1 &
  for i in {1..60}; do sleep 2; curl -s -o /dev/null --max-time 5 http://127.0.0.1:8188/ && { log "ComfyUI läuft wieder"; return 0; }; done
  log "ComfyUI startet nicht, Abbruch"; exit 1
}
done_run() { grep -q "\"prefix\": \"$1\"" logs/runs.jsonl 2>/dev/null && grep "\"prefix\": \"$1\"" logs/runs.jsonl | tail -1 | grep -q '"ok": "success"'; }
run() {  # run PREFIX ARGS...
  local pre=$1; shift
  if done_run $pre; then log "übersprungen (schon fertig): $pre"; return 0; fi
  ensure_comfy
  log "START $pre ${@[1,2]}"
  $PY scripts/run.py --prefix $pre "$@" >> logs/run_all.out 2>&1
  local line=$(grep "\"prefix\": \"$pre\"" logs/runs.jsonl | tail -1)
  log "ENDE  $pre: $(echo $line | python3 -I -c 'import json,sys; d=json.loads(sys.stdin.read() or "{}"); print(d.get("ok"), d.get("seconds"), "s, RSS", d.get("peak_rss_gb"), "GB, Swap", d.get("swap_peak_gb"), "GB")')"
  done_run $pre
}

# 3) Kurztest: scheitert er, hört die Reihe auf
run smoke_larry_s42 --mode larry --width 608 --height 352 --length 56 --seed 42 || { log "Kurztest fehlgeschlagen, Abbruch"; exit 1; }

# 4) Reihenfolge nach Wichtigkeit (die ganze Matrix braucht länger als eine Nacht):
#    erst alle Turbo-Läufe, dann je ein Lauf ohne Turbo, dann der MiniMax-Prompt, zuletzt die übrigen Seeds ohne Turbo.
MP="$(cat scripts/prompt_minimax_t2va.txt)"
for s in 42 43 44; do run panda_larry6_s$s --mode larry --width $W --height $H --length $LEN --seed $s; done
run panda_larry6_s42_wdh --mode larry --width $W --height $H --length $LEN --seed 42
for s in 42 43 44; do run panda_pi4_s$s --mode pi --width $W --height $H --length $LEN --seed $s; done
run panda_base20_s42 --mode base --steps 20 --width $W --height $H --length $LEN --seed 42
run minimax_larry6_s0 --mode larry --width $W --height $H --length $LEN --seed 0 --prompt "$MP"
run minimax_pi4_s0 --mode pi --width $W --height $H --length $LEN --seed 0 --prompt "$MP"
run panda_base28_s42 --mode base --steps 28 --width $W --height $H --length $LEN --seed 42
run minimax_base20_s0 --mode base --steps 20 --width $W --height $H --length $LEN --seed 0 --prompt "$MP"
for s in 43 44; do run panda_base20_s$s --mode base --steps 20 --width $W --height $H --length $LEN --seed $s; done
run minimax_base28_s0 --mode base --steps 28 --width $W --height $H --length $LEN --seed 0 --prompt "$MP"
for s in 43 44; do run panda_base28_s$s --mode base --steps 28 --width $W --height $H --length $LEN --seed $s; done

log "MESSREIHE FERTIG"
