extends Node
## WHAT GODOT STARTS WITH (boot.tscn): it starts the app, [code]main.tscn[/code], unless this copy
## was started only to play a sound and quit ([code]--play-sound <file>[/code], see [SoundHelper]).
##
## It is a scene of its own, in front of the app's, so that the copy that plays a sound never
## reads the app's scripts: that copy is started every time a reminder's sound plays (see
## [Sounds]), and should be there at once and gone again a moment later. For the same reason
## nothing of the app is named in this script but [SoundHelper], which names nothing else either.

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		# An exported game passes its options without a "--" in front.
		args = OS.get_cmdline_args()
	var at := args.find("--play-sound")
	if at < 0:
		# (Once this scene is on the tree for good: it cannot be taken off it while it is being put on.)
		get_tree().change_scene_to_file.call_deferred("res://main.tscn")
		return
	if at + 1 >= args.size() or args[at + 1].begins_with("--"):
		printerr("--play-sound needs a sound file after it")
		get_tree().quit(2)
		return
	var helper := SoundHelper.new()
	helper.name = "SoundHelper"
	helper.path = args[at + 1]
	var volume := args.find("--volume")
	if volume >= 0 and volume + 1 < args.size() and args[volume + 1].is_valid_float():
		helper.volume = clampf(args[volume + 1].to_float(), 0.0, 1.0)
	add_child(helper)
