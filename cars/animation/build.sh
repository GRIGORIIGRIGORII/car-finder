#!/bin/sh
set -eu
mkdir -p ../media
python score.py
for mode in h v; do
 python motion.py "$mode"
 ffmpeg -v error -y -i "silent$mode.mp4" -i score.wav -c:v copy -c:a aac -b:a 160k -movflags +faststart "../media/FindThree-$mode.mp4"
done
