#!/usr/bin/env bash
# Measure a finished video file the way the delivery gate asks, and make the things you must LOOK at.
#
#   deliver_check.sh <video.mp4> [outdir] [sheet_every_seconds]
#
# Writes into outdir (default: <video dir>/check):
#   probe.txt        container / streams (codec, size, fps, duration of video and audio)
#   loudness.txt     ffmpeg ebur128 summary measured on the ENCODED file: integrated LUFS, LRA, true peak
#   black.txt        blackdetect hits (d >= 1 s); expected ones are fades and cards - check each time
#   sheet.jpg        contact sheet, one frame every N seconds (default 12) with burnt-in timestamps - open it
#   <name>_preview.mp4   854-wide CRF 30 copy small enough for chat apps
# Prints a summary and exits 1 if loudness or true peak miss the targets
# (TARGET_LUFS=-16 +-1, MAX_TP=-1.5 dBTP; override with environment variables).
# Needs ffmpeg and ffprobe on PATH.  Reads the video only; never modifies it.
set -euo pipefail
v="${1:?usage: deliver_check.sh <video.mp4> [outdir] [sheet_every_seconds]}"
out="${2:-$(dirname "$v")/check}"
every="${3:-12}"
TARGET_LUFS="${TARGET_LUFS:--16}"
MAX_TP="${MAX_TP:--1.5}"
mkdir -p "$out"
name="$(basename "${v%.*}")"

ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,duration,nb_frames \
        -of default=noprint_wrappers=1 "$v" > "$out/probe.txt"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$v")

ffmpeg -hide_banner -nostats -i "$v" -vn -af ebur128=peak=true -f null - 2>&1 | awk '/Summary:/{p=1} p' > "$out/loudness.txt"
lufs=$(awk '/I:/{print $2; exit}' "$out/loudness.txt")
tp=$(awk '/Peak:/{print $2; exit}' "$out/loudness.txt")

ffmpeg -hide_banner -nostats -i "$v" -an -vf "blackdetect=d=1.0:pix_th=0.06" -f null - 2>&1 | grep -o 'black_start:[0-9.]* black_end:[0-9.]* black_duration:[0-9.]*' > "$out/black.txt" || true

n=$(awk -v d="$dur" -v e="$every" 'BEGIN{print int(d/e)+1}')
rows=$(( (n + 5) / 6 ))
ffmpeg -hide_banner -loglevel error -y -i "$v" \
       -vf "fps=1/${every},scale=320:-2,drawtext=text='%{pts\:hms}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black,tile=6x${rows}" \
       -frames:v 1 -q:v 3 "$out/sheet.jpg"

ffmpeg -hide_banner -loglevel error -y -i "$v" -vf "scale=854:-2" -c:v libx264 -crf 30 -preset medium -pix_fmt yuv420p \
       -c:a aac -b:a 96k -movflags +faststart "$out/${name}_preview.mp4"

echo "file      $v"
echo "duration  $(awk -v d="$dur" 'BEGIN{printf "%d:%04.1f", int(d/60), d-60*int(d/60)}')"
grep -E '^(codec_name|width|height|r_frame_rate)=' "$out/probe.txt" | paste -sd' ' -
echo "loudness  I = ${lufs} LUFS (target ${TARGET_LUFS} +-1)   true peak = ${tp} dBTP (max ${MAX_TP})"
echo "black     $(wc -l < "$out/black.txt") stretch(es) of >= 1 s  -> $out/black.txt"
echo "sheet     $out/sheet.jpg  (${n} frames, one per ${every} s)  <- LOOK at it"
echo "preview   $out/${name}_preview.mp4 ($(du -h "$out/${name}_preview.mp4" | cut -f1))"
fail=0
awk -v l="$lufs" -v t="$TARGET_LUFS" 'BEGIN{exit !(l < t-1 || l > t+1)}' && { echo "FAIL: integrated loudness off target"; fail=1; }
awk -v p="$tp" -v m="$MAX_TP" 'BEGIN{exit !(p > m)}' && { echo "FAIL: true peak above ${MAX_TP} dBTP on the encoded file (de-ess / EQ the offending line, or lower the master ceiling)"; fail=1; }
exit $fail
