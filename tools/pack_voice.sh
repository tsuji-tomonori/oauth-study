#!/usr/bin/env bash
set -euo pipefail
case "$OAUTH_VOICE" in pocket|irodori|metan) ;; *) exit 1 ;; esac
mkdir -p package artifacts
name=oauth-study
folder=build/all
python tools/preview.py "$OAUTH_VOICE" build/voice artifacts
python tools/build.py
python tools/check_video.py "dist/$name.mp4" "$folder"
python studio/finish.py "dist/$name.mp4" "package/$name.mp4" --timeline "$folder/timeline.json"
python tools/check_video.py "package/$name.mp4" "$folder"
python studio/verify_strips.py "package/$name.mp4" "$folder/timeline.json"
python studio/verify_motion.py "package/$name.mp4" "$folder/timeline.json"
python studio/verify_audio.py "package/$name.mp4" "dist/$name.mp4" "$folder/timeline.json" | tee "package/$name-audio.txt"
cp "$folder/subtitles.srt" "package/$name.srt"
cp "$folder/chapters.txt" "package/$name-chapters.txt"
python tools/narrators.py > package/credit.txt
if [[ "$OAUTH_VOICE" != metan ]]; then name="$name-$OAUTH_VOICE"; fi
(cd package && zip -0 "../artifacts/$name.zip" ./*.mp4 ./*.txt ./*.srt)
unzip -t "artifacts/$name.zip"
