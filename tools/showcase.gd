extends SceneTree
## Draws a buddy in a row of poses, the way the README shows them (the picture buddies' own
## scripts now draw their README pictures themselves, with `make_frames.py --showcase`),
## with the app's own drawing: the floor shadow, the pool of light while dancing, and the
## character itself. Needs a screen to draw on (on a server, run it under xvfb-run):
## [codeblock]
## godot --rendering-driver opengl3 --resolution 1880x700 -s tools/showcase.gd -- \
##     lark docs/lark.png idle:3.4:Idle walk:0.15:Walking dance_ballad:0.5:Ballad ...
## [/codeblock]
## Each pose is clip:seconds:label (the label as it appears under it).

const HEIGHT := 300.0          # how tall each buddy is drawn, in pixels
const TOP := Color("#1f2142")
const BOTTOM := Color("#2c2b5e")


class Board:
	extends Node2D
	var character: CharacterBase
	var poses: Array = []      # [clip, seconds, label]
	var size := Vector2(1880, 700)

	func _draw() -> void:
		draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)]),
			PackedColorArray([TOP, TOP, BOTTOM, BOTTOM]))
		var step := size.x / poses.size()
		var font := ThemeDB.fallback_font
		for i in range(poses.size()):
			var clip: String = poses[i][0]
			var seconds: float = poses[i][1]
			var dancing := clip.begins_with("dance")
			var feet := Vector2(step * (i + 0.5), size.y - 90)
			var frame := CharacterFrame.new()
			frame.clip = clip
			frame.clip_time = seconds
			frame.time = seconds
			frame.beat = seconds * 2.0
			frame.energy = 1.0 if dancing else 0.0
			MateRenderer.draw_floor(self, feet, HEIGHT, character.aspect_ratio, 0.0, frame.energy, frame.beat)
			MateRenderer.draw_character(self, character, HEIGHT, feet, BodyPose.identity(), 1, frame)
			draw_string(font, Vector2(step * i + 20, size.y - 24), poses[i][2], HORIZONTAL_ALIGNMENT_LEFT, -1, 22,
				Color(1, 1, 1, 0.92))


var _board: Board
var _out := ""
var _frames := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 3:
		printerr("Usage: -s tools/showcase.gd -- <character id> <out.png> clip:seconds:label ...")
		quit(1)
		return
	var config := BuddyConfig.new()
	config.characters_search = PackedStringArray(["res://characters"])
	BuddyConfig.use(config)
	var library := CharacterLibrary.new()
	library.clips_on_demand = false
	library.scan()
	_board = Board.new()
	_board.character = library.load_character(args[0])
	_out = args[1]
	for spec in args.slice(2):
		var parts := spec.split(":")
		_board.poses.append([parts[0], float(parts[1]), parts[2] if parts.size() > 2 else parts[0]])
	root.transparent_bg = false
	root.add_child(_board)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 2:
		# (The window has its size by now; the project's own window starts small and see-through.)
		_board.size = Vector2(root.get_visible_rect().size)
		_board.queue_redraw()
	if _frames == 8:
		root.get_texture().get_image().save_png(_out)
		print("Saved %s" % _out)
		return true
	return false
