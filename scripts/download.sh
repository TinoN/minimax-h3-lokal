#!/bin/zsh
# Lädt die fünf Modelldateien und prüft SHA-256. Fortsetzbar (curl -C -).
M=~/programming/h3-test/ComfyUI/models
U=https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/main
L=https://huggingface.co/larryvrh/MiniMax-H3-Turbo-Lora/resolve/main
files=(
"$U/vae/minimax_h3_audio_vae_fp32.safetensors|$M/vae/minimax_h3_audio_vae_fp32.safetensors|8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48"
"$U/vae/minimax_h3_video_vae_fp16.safetensors|$M/vae/minimax_h3_video_vae_fp16.safetensors|7c1f131492e7eddacaac9069a61b81bdd39de5cc96561e677c5eab1cdce5e522"
"$L/minimax_h3_turbo_v4_step600_ema.safetensors|$M/loras/minimax_h3_turbo_v4_step600_ema.safetensors|5f3a626cd72c93a8b9318d6760c510bc5092d2ab13aaba1f932c5bab07a416d3"
"$U/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors|$M/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors|bc2ced0fbea64757fa9acddccfc0b3f4819d1dcf1da6c124d690d368be283923"
"$U/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors|$M/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors|e889202c41dafb67b10d67b97f0d8541508036a6090af23425a5c2615d03c47a"
)
fail=0
for e in $files; do
  url=${e%%|*}; rest=${e#*|}; out=${rest%%|*}; sha=${rest#*|}
  echo "$(date '+%F %T') START $(basename $out)"
  if [[ -f $out.ok ]]; then echo "  schon geprüft"; continue; fi
  for try in 1 2 3; do
    curl -L --fail -sS --limit-rate ${RATE:-4900K} -C - --retry 5 --retry-delay 10 -o "$out" "$url" && break
    echo "  curl-Fehler, Versuch $try"; sleep 30
  done
  got=$(shasum -a 256 "$out" | cut -d' ' -f1)
  if [[ $got == $sha ]]; then touch "$out.ok"; echo "$(date '+%F %T') OK $(basename $out)"
  else echo "$(date '+%F %T') FEHLER Prüfsumme $(basename $out): $got"; fail=1; fi
done
echo "$(date '+%F %T') ENDE fail=$fail"
exit $fail
