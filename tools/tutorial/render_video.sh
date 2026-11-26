#!/bin/sh
# Records the tutorial video (tools/tutorial/tutorial_video.tscn) with Godot's Movie Maker and
# turns it into docs/tutorial.mp4. Needs ffmpeg for the last step.
#
#   sh tools/tutorial/render_video.sh                 (uses "godot" from the PATH)
#   sh tools/tutorial/render_video.sh path/to/godot
#
# Run it from the project folder. A window opens while the video is recorded (it runs faster
# than real time) and closes by itself.
set -e
GODOT="${1:-godot}"
cp tools/tutorial/movie_override.cfg override.cfg
trap 'rm -f override.cfg' EXIT
mkdir -p build
"$GODOT" --path . --fixed-fps 30 --write-movie build/tutorial.avi res://tools/tutorial/tutorial_video.tscn
ffmpeg -y -loglevel error -i build/tutorial.avi -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow \
	-movflags +faststart -an docs/tutorial.mp4
echo "Made docs/tutorial.mp4"
