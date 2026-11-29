#!/bin/sh
# Records the tutorial video (tools/tutorial/tutorial_video.tscn) with Godot's Movie Maker and
# turns it into docs/tutorial.mp4, and docs/buddies.gif (the README's top picture: three seconds
# of the first seven buddies dancing, then three of the other eight, each in a dance of its own).
# Needs ffmpeg for the last steps.
#
#   sh tools/tutorial/render_video.sh                 (uses "godot" from the PATH)
#   sh tools/tutorial/render_video.sh path/to/godot
#
# Run it from the project folder. A window opens while the video is recorded (it runs faster
# than real time) and closes by itself.
set -e
GODOT="${1:-godot}"
# The recording needs its own override.cfg for a moment. One that is there already is yours:
# it is not touched, and the recording does not start.
if [ -e override.cfg ]; then
	echo "There is an override.cfg in this folder already. Move it away first, then run this again." >&2
	exit 1
fi
cp tools/tutorial/movie_override.cfg override.cfg
trap 'rm -f override.cfg' EXIT
mkdir -p build
"$GODOT" --path . --fixed-fps 30 --write-movie build/tutorial.avi res://tools/tutorial/tutorial_video.tscn
ffmpeg -y -loglevel error -i build/tutorial.avi -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow \
	-movflags +faststart -an docs/tutorial.mp4
echo "Made docs/tutorial.mp4"
# The dancers stand on a floor at y = 600; the GIF is the strip above it, 70 ms a frame.
ffmpeg -y -loglevel error -i build/tutorial.avi -filter_complex \
"[0:v]trim=start=6.5:end=9.5,setpts=PTS-STARTPTS[a];[0:v]trim=start=18.5:end=21.5,setpts=PTS-STARTPTS[b];\
[a][b]concat=n=2:v=1:a=0,crop=1280:340:0:290,scale=800:-1:flags=lanczos,fps=100/7,split[x][y];\
[x]palettegen=max_colors=192:stats_mode=diff[p];[y][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" \
	-loop 0 docs/buddies.gif
echo "Made docs/buddies.gif"
