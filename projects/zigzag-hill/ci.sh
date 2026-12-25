#!/usr/bin/env bash
# CI pipeline for the Zigzag Hill B6 short. Stage comes from ci.json:
#   calib   - calibration frames only
#   probe   - full film, probe frames + motion contact sheets
#   preview - probe + full-length 540p preview with sound (autopilot preview)
#   final   - preview + 1080p render
set -euo pipefail
REPO=$(pwd)
HERE=$REPO/projects/zigzag-hill
SKILL=$REPO/skills/directing-stickman-videos
STUDIO=$SKILL/assets/b6/studio
PY=${B6_PYTHON}
OUT=$RUNNER_TEMP/out
mkdir -p "$OUT"
exec > >(tee "$OUT/log.txt") 2>&1
AUTH=$(git config --get http.https://github.com/.extraheader)
STAGE=$(python3 -c "import json;print(json.load(open('$HERE/ci.json'))['stage'])")
echo "Stage: $STAGE"

publish() {  # copy $OUT (except big videos) to the b6-renders branch under run-N
  local dir=$RUNNER_TEMP/renders
  rm -rf "$dir"
  if git ls-remote --exit-code --heads origin b6-renders >/dev/null; then
    git -c http.https://github.com/.extraheader="$AUTH" clone -q --depth 1 --branch b6-renders "$(git remote get-url origin)" "$dir"
    git -C "$dir" config http.https://github.com/.extraheader "$AUTH"
  else
    mkdir -p "$dir" && git -C "$dir" init -q -b b6-renders && git -C "$dir" remote add origin "$(git remote get-url origin)"
    git -C "$dir" config http.https://github.com/.extraheader "$AUTH"
  fi
  mkdir -p "$dir/run-$RUN_ID"
  find "$OUT" -maxdepth 1 -type f ! -name '*.mp4' -exec cp {} "$dir/run-$RUN_ID/" \;
  # 540p preview is small enough to keep in git for review
  [ -f "$OUT/preview.mp4" ] && cp "$OUT/preview.mp4" "$dir/run-$RUN_ID/"
  git -C "$dir" add -A
  git -C "$dir" -c user.name="b6-render-bot" -c user.email="b6-render-bot@users.noreply.github.com" commit -q -m "Renders from run $RUN_ID ($STAGE)" || true
  git -C "$dir" push -q origin HEAD:b6-renders
}
trap publish EXIT

# 1. Narration (Kokoro). Recorded once and committed so later runs reuse the same take.
if [ "$STAGE" != "calib" ] || [ ! -f "$HERE/voice/voice.wav" ]; then
  if [ ! -f "$HERE/voice/voice.wav" ]; then
    [ -x ~/venv-tts/bin/python ] || python3 -m venv ~/venv-tts
    ~/venv-tts/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu
    ~/venv-tts/bin/pip install -q "kokoro>=0.9.4" soundfile "misaki[en]"
    ~/venv-tts/bin/python "$HERE/tts.py" "$HERE/voice" | tee "$OUT/tts.txt"
    git add projects/zigzag-hill/voice
    git -c user.name="b6-render-bot" -c user.email="b6-render-bot@users.noreply.github.com" \
      commit -q -m "Record Kokoro narration (am_michael)"
    git push -q origin HEAD:kiro/b6-zigzag-hill
  fi
  cp "$HERE/voice/timeline.json" "$HERE/voice/words.json" "$OUT/"
fi

if [ "$STAGE" = "calib" ]; then
  P=$RUNNER_TEMP/calib
  "$PY" -B "$HERE/calib.py" "$P" | tee "$OUT/calib.txt"
  mkdir -p "$P/frames"
  cd "$STUDIO"
  start=$(date +%s)
  "$PY" -B studio.py probe "$P" --times 1,3,5,7,9 --out "$P/frames" 2>&1 | tail -5
  echo "probe 5 frames @540: $(( $(date +%s) - start ))s" | tee -a "$OUT/timing.txt"
  start=$(date +%s)
  mkdir -p "$P/frames1080"
  sed -i 's/1080 if args.cmd==.render. else 540/1080 if args.cmd in ("render","probe") else 540/' studio.py
  "$PY" -B studio.py probe "$P" --times 3 --out "$P/frames1080" 2>&1 | tail -3
  git checkout -- studio.py
  echo "probe 1 frame @1080: $(( $(date +%s) - start ))s" | tee -a "$OUT/timing.txt"
  cd "$REPO"
  "$PY" "$HERE/sheet.py" "$P/frames" "$OUT/calib" 5 360
  cp "$P/frames1080/"*.png "$OUT/calib-1080.png"
  exit 0
fi

# 2. Build the B6 project from the recorded take.
P=$RUNNER_TEMP/zigzag-hill
cd "$SKILL"
node scripts/autopilot.mjs init "$P" --style B6 --ratio 9:16 > /dev/null
cp "$HERE/voice/story.txt" "$P/story.txt"
"$PY" -B "$HERE/build.py" "$P" "$HERE/voice" | tee "$OUT/build.txt"
node scripts/autopilot.mjs preflight "$P" > "$OUT/preflight.json"
python3 -c "import json;d=json.load(open('$OUT/preflight.json'));print('frames',d.get('frames'),'shots',d.get('shots'));[print('WARN',w) for w in d.get('warnings',[])]"
cp "$P/shots.json" "$P/captions.json" "$P/sound-events.json" "$OUT/"

# Probe frames at cuts/contacts, plus a regular 0.5 s motion strip.
node scripts/autopilot.mjs probe "$P" --times "$(cat "$P/probe-times.txt")" > /dev/null
"$PY" "$HERE/sheet.py" "$P/frames" "$OUT/probe" 6 240
mkdir -p "$P/strip"
cd "$STUDIO"
"$PY" -B studio.py probe "$P" --times "$(python3 -c "print(','.join(str(round(i*0.5,2)) for i in range(120)))")" --out "$P/strip" > /dev/null
cd "$SKILL"
"$PY" "$HERE/sheet.py" "$P/strip" "$OUT/strip" 8 200
[ "$STAGE" = "probe" ] && exit 0

start=$(date +%s)
node scripts/autopilot.mjs preview "$P" > "$OUT/preview.json"
cp "$P/preview.mp4" "$OUT/preview.mp4"
echo "preview: $(( $(date +%s) - start ))s" | tee -a "$OUT/timing.txt"
[ "$STAGE" = "preview" ] && exit 0

# 3. Full 1080x1920 render with the same engine command the autopilot render step uses.
start=$(date +%s)
cd "$STUDIO"
"$PY" -B studio.py render "$P" --out "$OUT/zigzag-hill-1080x1920.mp4"
echo "render 1080: $(( $(date +%s) - start ))s" | tee -a "$OUT/timing.txt"
ffprobe -v error -show_entries stream=codec_name,width,height,duration,nb_frames -of compact "$OUT/zigzag-hill-1080x1920.mp4" | tee "$OUT/render-probe.txt"
