extends Control
## ANIMATION EDITOR: set up a picture character's animations by pointing and clicking,
## instead of writing character.json by hand.
##
## Open res://tools/animation_editor.tscn and press F6 (Run Current Scene).
##
## 1. Pick a character at the top left. (Make a new one first with tools/new_character.gd,
##    or by making a folder with your pictures in it inside res://characters or the user's
##    characters folder.)
## 2. Pick an animation in the list, or type a name (walk, sit, dance_spin...) and press Add (or
##    Enter). "Rename animation" gives the one picked another name; "Remove animation" takes it
##    out.
## 3. On the right, choose the picture it comes from and say how the frames are laid out:
##    how many columns and rows the sheet has, which cell the animation starts at and how
##    many frames it uses. Several animations can share one big picture (a "sprite map")
##    by starting at different cells. Tick "Show the whole picture" to see the grid.
## 4. Set the speed, press Play to watch it, and click the picture to say where the feet are.
## 5. Press Save (Ctrl+S). That writes character.json in the character's folder.
##
## Until it is saved, "Not saved yet" shows next to Save, Undo (Ctrl+Z) takes back the last
## change, and picking another buddy (or closing Buddy Studio, or quitting the app while it is
## open) asks whether to save first.
##
## "Add pictures..." copies pictures and animated GIFs into the character's folder (a GIF is
## turned into a sprite sheet); a file named after an animation replaces that animation's
## pictures. "Replace this animation's pictures..." points the animation picked at a new
## picture or GIF, whatever it is called, or makes several pictures its frames. Both keep the
## character's other settings, and the changes here that are not saved yet. The old picture of an
## animation found by its file name (sleep.png, once sleep_4x1.png is added for sleep) is moved
## into the character's "_removed" folder, unless an animation here still uses it (sleep renamed
## doze here, say): then it stays. A picture that a new one of the same name and other pixels
## takes the place of (walk_8x1.png, once Replace gives walk run_8x1.png) is moved into
## "_removed", and the new one takes its name: the other animations here that use that name show
## the new picture too, and are named. But Replace gives only the animation picked a new
## picture: one of that name that another animation uses only in the changes not saved yet
## (sit.png, borrowed by perch, added here) stays theirs, and the new picture gets a name of its
## own (sit_2.png). Undo can take adding back, unless a new picture took the place of one an
## earlier step uses: then Undo starts again from there. Pictures added in Buddy Studio's other
## tabs (Add sprites, the AI tab) are taken in the same way, Undo included (see
## [method refresh]).
##
## Nothing is deleted: the pictures of an animation that was removed are moved into the
## character's "_removed" folder when it is saved (the app does not look in folders starting
## with "_"), as otherwise the app would find them by their names and bring it back.
##
## Changes made on disk while the editor is open (character.json written by hand, a picture put
## into the folder) are taken in part by part, keeping the changes here: by Save and Add
## pictures only when none of them clash with the changes here, and by Reload list always,
## settling clashes (see [method _merge_from_disk] and [method _take_in_first]).
##
## This editor is also the Animations tab of Buddy Studio (tools/buddy_studio.gd), which sets
## [member embedded] and listens to the signals below.
##
## Good to know: saving rewrites character.json, so any // comments in it are lost.

## Asks Buddy Studio to show the export settings for this animation (only shown when embedded).
signal export_requested(folder: String, clip: String)
## Asks Buddy Studio to write an AI prompt for this animation (only shown when embedded).
signal prompt_requested(folder: String, clip: String)
## Emitted after character.json was saved, or pictures were added.
signal saved(folder: String)
## Emitted when another buddy is picked in the editor's own list (or the user chose to carry on
## with this one rather than leave its changes), so Buddy Studio picks it in its other tabs too.
signal character_picked(folder: String)

const BACKGROUND := Color("#2b2f45")
const GRID_COLOR := Color(1.0, 1.0, 1.0, 0.25)
const USED_COLOR := Color("#3cf2ff")
const FEET_COLOR := Color("#ff5f5f")
const UNSAVED_COLOR := Color("#ffcf5c")
## Where the pictures of removed animations are put when the character is saved (the app
## ignores folders whose names start with "_"). Adding pictures moves an animation's old picture
## there too (see [method BuddyImporter.add_files]).
const SET_ASIDE := BuddyImporter.SET_ASIDE
## How many changes Undo can take back.
const UNDO_LIMIT := 100
## Said when an animation is one frame of a long picture (see [method _one_frame_of_a_sheet]).
const SHEET_HINT := "If it is a sheet of frames, set its columns and rows."
## Changes to the same box this close together (in milliseconds) are taken back together, so
## typing a name is one change rather than one per letter.
const UNDO_MERGE_MS := 1500
## The parts of an animation's character.json entry (see
## [method SpritePackLoader.ClipSource.to_manifest]) that say which pictures it uses...
const PICTURE_PARTS := ["file", "folder"]
## ...the parts that only fit those pictures: how the frames are laid out, their times, where the
## feet are and where a hand holds a fishing rod...
const FRAME_PARTS := ["frames", "columns", "rows", "start", "count", "durations", "anchor", "grip"]
## ...of which these say how the frames are laid out on the picture. They only make sense
## together (the first cell 5 of an 8 x 1 sheet is no cell of a 4 x 1 one), so they are merged
## as one part (see [method _take_layout])...
const LAYOUT_PARTS := ["frames", "columns", "rows", "start", "count"]
## ...and the parts about the animation itself: its speed, looping, name in the menu and size.
const OWN_PARTS := ["fps", "loop", "name", "scale"]
## What each part of an animation's entry is called in a message.
const PART_WORDS := {"file": "picture", "folder": "picture", "frames": "frames", "columns": "frames",
	"rows": "frames", "start": "frames", "count": "frames", "durations": "frame times", "anchor": "feet",
	"grip": "hand on the rod", "fps": "speed", "loop": "looping", "name": "name in the menu", "scale": "size"}
## What each of the character's own settings (see [method _options_entry]) is called in a message.
const OPTION_WORDS := {"name": "name", "height": "height", "facing": "facing", "pixelArt": "pixel art setting",
	"fps": "frames per second"}

## True when this editor is a tab inside Buddy Studio rather than a window of its own. Set it
## before the editor is added to the scene.
var embedded := false
## The characters to list. Buddy Studio passes its own (and looks for characters itself);
## on its own the editor makes one.
var library: CharacterLibrary = null

var _folders: Array[String] = []   # the folder of each character in the list
var _dir := ""                     # the folder being edited
var _manifest: Dictionary = {}     # character.json as it was read, to keep settings this tool does not edit
var _options: SpritePackLoader.PackOptions
var _sources: Dictionary = {}      # clip key -> SpritePackLoader.ClipSource
var _keys: Array[String] = []      # clip keys, in the order of the list
var _key := ""                     # the clip being edited
var _choices: Array[String] = []   # the files and folders offered in the "Picture" list
var _dirty := false                # true when there are changes that are not saved yet
var _unreadable := false           # true when character.json could not be read: saving would lose what is in it
var _problem := ""                 # what is wrong with it, then
var _disk_problem := ""            # what is wrong with character.json, broken on disk under changes here (see _merge_from_disk)
var _frames_problem := ""          # why the frames of the animation picked could not be read ("" if they could)
var _frames_said := ""             # the last thing said about the frames read (how many, how big, or a problem)
var _frames_from := ""             # what was in the pictures the frames shown were read from (see _pictures_of)
var _lost_said := ""               # the last thing said about pictures that went from the folder (see _say_lost)
var _base: Dictionary = {}         # the character as its files say (see _snapshot), to tell edits here from changes on disk
var _contents: Dictionary = {}     # picture path -> [when it was last changed and its size, what is in it] (see _content_of)
var _undo: Array[Dictionary] = []  # earlier states (see _state), the latest last
var _last_change := ""             # which box was changed last, and when (see _remember)
var _last_change_at := 0
var _question: ConfirmationDialog = null  # "save the changes?", while it is waiting for an answer
var _saved_message := ""           # what the last Save said

var _frames: Array[Texture2D] = []
var _frame_size := Vector2.ONE
var _sheet: Texture2D = null       # the whole picture, when the clip comes from a sheet
var _auto_feet := Vector2.ZERO     # where the app would put the feet by itself
var _frame := 0
var _playing := false
var _clock := 0.0
var _loading := false              # true while the form is being filled in, so that does not count as editing
var _view_scale := 1.0             # how the frame is placed on the canvas, for turning clicks into pixels
var _view_offset := Vector2.ZERO

# The controls.
var _character_list: OptionButton
var _save_button: Button
var _undo_button: Button
var _unsaved: Label
var _add_pictures_button: Button
var _replace_button: Button
var _export_button: Button
var _prompt_button: Button
var _status: Label
var _clip_list: ItemList
var _new_name: LineEdit
var _add_button: Button
var _rename_button: Button
var _remove_button: Button
var _canvas: Control
var _show_sheet: CheckBox
var _name_edit: LineEdit
var _height: SpinBox
var _facing: OptionButton
var _pixel_art: CheckBox
var _default_fps: SpinBox
var _picture: OptionButton
var _columns: SpinBox
var _rows: SpinBox
var _start: SpinBox
var _count: SpinBox
var _fps: SpinBox
var _loop: CheckBox
var _menu_name: LineEdit
var _scale: SpinBox
var _own_feet: CheckBox
var _feet_x: SpinBox
var _feet_y: SpinBox
var _frame_label: Label
var _frame_slider: HSlider
var _play: Button
var _frame_ms: SpinBox
var _same_time: Button


func _ready() -> void:
	if not embedded:
		_make_window_ordinary()
	if library == null:
		library = CharacterLibrary.new()
	_build_ui()
	_fill_characters()
	_update_controls()
	if _folders.is_empty():
		_say("No picture characters found. Make one in Buddy Studio, or with tools/new_character.gd.")
		return
	# Wait one frame so the window has its size before anything is drawn.
	await get_tree().process_frame
	if _dir == "":  # (Buddy Studio may have opened one already)
		_character_list.select(0)
		_open_character(0)


## Lists the picture characters again (after one was added or renamed), and reads the one that
## is open again if its files changed. Changes not saved yet are kept (see
## [method _merge_from_disk]; where they clash with what changed on disk, it says how that was
## settled), and so are the animation picked and the message shown. If its
## files did not change (as after Save), or only what is in some pictures did (one was touched
## up in a paint program, or replaced by another of the same name), nothing else about it
## changes, Undo included (unless those pictures were added in another tab: see below): the
## frames of the animation picked are read again only if what is in its pictures changed. The
## message shown before stays only if it still holds: not after
## character.json was fixed or broken, nor when it said how many frames there were and how big
## they are (the frames say it again if they were read again), nor when the frames can no longer
## be read. If an animation here has lost its picture meanwhile (see [method _lost_pictures]),
## that is said instead.
## [param added] says that pictures were just added to a buddy in another of Buddy Studio's tabs
## (Add sprites in the Buddies tab, or the AI tab): {"folder": its folder, "paths": the files
## added, "moved": what was moved into [constant SET_ASIDE] doing so (see
## [member BuddyImporter.Result.set_aside])}. If that is the buddy open here, they are taken in
## the way Add pictures here takes them (see [method _add_pictures]): the animations they were
## given to count as changed on disk whatever their files look like, so an animation renamed
## here whose old name the new pictures have is no clash, and Undo is kept, so it can take back
## adding them and what was done before. Undo starts again from there only if the files changed
## in other ways as well (beyond the name adding them gives a buddy that had none), or adding
## them moved aside a picture an earlier step uses, one of the same name included (see
## [method _undo_survives]); that is said then, and so are the animations here that show a new
## picture of the same name now (see [method _showing_new]).
func refresh(added: Dictionary = {}) -> void:
	var keep := _dir
	var message := _status.text
	var was := _base
	# (What the frames said, a problem with them above all, is said again if it still holds; so is
	# what was said about pictures that went, see _lost_pictures.)
	var still_holds := keep != "" and not _unreadable and _disk_problem == "" and message != _frames_said \
			and message != _lost_said
	var given := {}  # the animations given pictures in another tab, if they were given to this buddy
	var history: Array[Dictionary] = []  # Undo, and the state before they were added
	if keep != "" and not _unreadable and added.get("folder", "") == keep:
		given = _given_pictures(added.get("paths", PackedStringArray()), "")
		history.assign(_undo)
		history.append(_state())
	_fill_characters()
	var index := _folders.find(keep)
	if index < 0:
		# The character that was open has gone (it was deleted, say): there is nothing left to
		# save its changes to.
		var lost := _dirty and keep != ""
		_dir = ""
		_dirty = false
		if _folders.is_empty():
			_show_nothing()
		else:
			_character_list.select(0)
			_open_character(0)
		if lost:
			_say("%s is not there any more, so its changes that were not saved are gone too." % keep)
		return
	_character_list.select(index)
	var read := true
	var settled: Array[String] = []
	var undo_note := ""  # why Undo starts again from here, after pictures were added in another tab
	if _dirty and not _unreadable:
		read = _merge_from_disk(given, settled)
		if read and not given.is_empty():
			undo_note = _keep_history_if_safe(history, given, was, added.get("moved", PackedStringArray()))
	else:
		var now: Variant = _disk_snapshot() if not _unreadable else null
		if now is Dictionary and _only_pictures_changed(now):
			var was_broken := _disk_problem != ""
			_take_new_pictures(now)
			_say_fixed(was_broken)
		else:
			_open_character(index, _key)
		# (Even when only what is in some pictures changed, as when one of the same name took the
		# place of another, Undo is kept only if that is safe, as it is after Add pictures here.)
		if not given.is_empty() and not _unreadable:
			undo_note = _keep_history_if_safe(history, given, was, added.get("moved", PackedStringArray()))
	if not given.is_empty() and read and not _unreadable:
		undo_note = (_showing_note(_showing_new(added.get("moved", PackedStringArray()), given)) + " " + undo_note).strip_edges()
	var took_in := "" if settled.is_empty() else \
			"Took in what was changed on disk. Some of it clashed with your changes here, and was settled as the help page says: %s." % "; ".join(settled)
	if undo_note != "":
		took_in = (took_in + " " + undo_note).strip_edges()
	var lost := _lost_pictures(was) if read and not _unreadable else PackedStringArray()
	if not lost.is_empty():
		# (Saved like this, the buddy would not load: that comes first, then the rest.)
		var also := PackedStringArray()
		if _frames_problem != "":
			also.append(_status.text)
		if took_in != "":
			also.append(took_in)
		_say_lost(lost, " ".join(also))
		return
	if _frames_problem != "":
		return  # (the problem with the frames is what matters now)
	if took_in != "":
		_say(took_in)
	elif read and still_holds and not _unreadable:
		_say(message)  # (what was said before, such as "Saved...", still holds)


## Opens the character in [param folder], if it is a picture character. (Nothing happens if it
## is the one already open, so switching tabs never loses what is being edited.) If the one
## open has changes that are not saved, the user is asked first; choosing to carry on editing
## it picks it again in Buddy Studio (see [signal character_picked]).
func open_folder(folder: String) -> void:
	var index := _folders.find(folder)
	if index < 0 or folder == _dir:
		return  # a drawn character, which has no pictures to edit; or nothing to do
	if _dirty:
		var stay_with := _dir
		# (Once answered, Buddy Studio is told again which buddy is open: an earlier question
		# that this one replaced may have put it back on this one meanwhile.)
		_ask_to_save(_pick.bind(folder), func() -> void: character_picked.emit(stay_with))
		return
	_switch_to(folder)


## True when there are changes that are not saved yet.
func has_unsaved_changes() -> bool:
	return _dirty


## The folder of the character being edited ("" when there is none).
func edited_folder() -> String:
	return _dir


## The pictures and folders of frames in [param folder] that the changes not saved yet still use,
## for adding [param paths] to it from elsewhere (Buddy Studio's Buddies tab): adding leaves them
## where they are (see [method _places_still_used]). Empty if [param folder] is not the one being
## edited, or nothing here is waiting to be saved.
func pictures_in_use(folder: String, paths: PackedStringArray) -> PackedStringArray:
	if folder != _dir or not _dirty:
		return PackedStringArray()
	return _places_still_used(_given_pictures(paths, ""))


## Calls [param then] once the changes not saved yet (if any) have been saved or let go: the
## user is asked. If they choose to carry on editing, nothing happens. (Buddy Studio calls this
## before it closes.)
func finish_editing(then: Callable) -> void:
	if _dirty:
		_ask_to_save(then)
	else:
		then.call()


func _fill_characters() -> void:
	if not embedded:
		library.scan()  # (Buddy Studio has just looked)
	_folders.clear()
	_character_list.clear()
	for info in library.available():
		if not info.drawn:
			_folders.append(info.folder)
			_character_list.add_item("%s  (%s)" % [info.display_name, info.folder])


## The project makes its window see-through and frameless for the desktop mates. This tool
## wants an ordinary window instead.
func _make_window_ordinary() -> void:
	StudioUI.make_window_ordinary(get_window(), Labels.text("editor.title"), Vector2i(1280, 800))


# ---- Building the window ----------------------------------------------------------------

func _build_ui() -> void:
	var background := ColorRect.new()
	background.color = BACKGROUND
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)

	var column := VBoxContainer.new()
	column.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(column)

	# Top bar: which character, Save, Undo, and the buttons that add pictures.
	# A flow container wraps the buttons onto a second line when the window is narrow.
	var bar := HFlowContainer.new()
	column.add_child(bar)
	bar.add_child(_label(Labels.text("editor.character")))
	_character_list = OptionButton.new()
	_character_list.item_selected.connect(_on_character_picked)
	_character_list.fit_to_longest_item = false
	_character_list.custom_minimum_size = Vector2(220, 0)
	bar.add_child(_character_list)
	_save_button = _bar_button(bar, Labels.text("studio.save"), func() -> void: _save())
	_save_button.shortcut = _shortcut(KEY_S)
	_undo_button = _bar_button(bar, Labels.text("editor.undo"), _undo_last)
	_undo_button.shortcut = _shortcut(KEY_Z)
	_unsaved = _label(Labels.text("editor.unsaved"))
	_unsaved.add_theme_color_override("font_color", UNSAVED_COLOR)
	_unsaved.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_unsaved.visible = false
	bar.add_child(_unsaved)
	_add_pictures_button = _bar_button(bar, Labels.text("studio.anim_add_pictures"), _choose_pictures.bind(false))
	_replace_button = _bar_button(bar, Labels.text("studio.anim_replace"), _choose_pictures.bind(true))
	if embedded:
		_export_button = _bar_button(bar, Labels.text("studio.anim_export"), _request_export)
		_prompt_button = _bar_button(bar, Labels.text("studio.anim_prompt"),
			func() -> void: prompt_requested.emit(_dir, _key))
	# What just happened, on a line of its own so it is never squeezed out by the buttons.
	_status = Label.new()
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status.clip_text = true
	_status.mouse_filter = Control.MOUSE_FILTER_PASS  # (for its tooltip)
	column.add_child(_status)

	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(body)

	# Left: the list of animations.
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(220, 0)
	body.add_child(left)
	left.add_child(_label(Labels.text("editor.animations")))
	_clip_list = ItemList.new()
	_clip_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_clip_list.item_selected.connect(_on_clip_selected)
	left.add_child(_clip_list)
	_new_name = LineEdit.new()
	_new_name.placeholder_text = Labels.text("editor.new_name_hint")
	_new_name.text_submitted.connect(func(_text: String) -> void: _add_clip())
	left.add_child(_new_name)
	_add_button = _bar_button(left, Labels.text("editor.add"), _add_clip)
	_rename_button = _bar_button(left, Labels.text("editor.rename"), _ask_rename)
	_remove_button = _bar_button(left, Labels.text("editor.remove"), _remove_clip)

	# Middle: the picture, and the controls for stepping through the frames.
	var middle := VBoxContainer.new()
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(middle)
	_canvas = Control.new()
	_canvas.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_canvas.clip_contents = true
	_canvas.draw.connect(_draw_canvas)
	_canvas.gui_input.connect(_on_canvas_input)
	middle.add_child(_canvas)
	var player := HBoxContainer.new()
	middle.add_child(player)
	_play = Button.new()
	_play.text = Labels.text("editor.play")
	_play.custom_minimum_size = Vector2(70, 0)
	_play.pressed.connect(_toggle_play)
	player.add_child(_play)
	_frame_slider = HSlider.new()
	_frame_slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_frame_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_frame_slider.step = 1.0
	_frame_slider.value_changed.connect(_on_frame_slider)
	player.add_child(_frame_slider)
	_frame_label = _label(Labels.text("editor.frame_of", {"frame": 0, "count": 0}))
	_frame_label.custom_minimum_size = Vector2(120, 0)
	player.add_child(_frame_label)
	_show_sheet = CheckBox.new()
	_show_sheet.text = Labels.text("editor.show_sheet")
	_show_sheet.toggled.connect(_redraw)
	player.add_child(_show_sheet)

	# Right: the settings. Each box says which it is, so Undo can take back one box's
	# changes together (see _remember).
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(480, 0)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	var form := VBoxContainer.new()
	form.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(form)

	form.add_child(_heading(Labels.text("editor.heading_character")))
	_name_edit = LineEdit.new()
	_name_edit.text_changed.connect(_on_form_changed.bind("name"))
	_field(form, Labels.text("editor.name"), _name_edit)
	_height = _number(24, 1000, 1, _on_form_changed.bind("height"))
	_field(form, Labels.text("editor.height"), _height)
	_facing = OptionButton.new()
	_facing.add_item(Labels.text("editor.facing_right"))  # item 0 is "right" in character.json
	_facing.add_item(Labels.text("editor.facing_left"))   # item 1 is "left"
	_facing.item_selected.connect(_on_form_changed.bind("facing"))
	_field(form, Labels.text("editor.facing"), _facing)
	_pixel_art = CheckBox.new()
	_pixel_art.text = Labels.text("editor.pixel_art")
	_pixel_art.toggled.connect(_on_form_changed.bind("pixel_art"))
	form.add_child(_pixel_art)
	_default_fps = _number(0.5, 120, 0.5, _on_form_changed.bind("default_fps"))
	_field(form, Labels.text("editor.fps"), _default_fps)

	form.add_child(_heading(Labels.text("editor.heading_animation")))
	_picture = OptionButton.new()
	_picture.item_selected.connect(_on_form_changed.bind(""))
	_field(form, Labels.text("editor.picture"), _picture)
	_columns = _number(1, 256, 1, _on_form_changed.bind("columns"))
	_field(form, Labels.text("editor.columns"), _columns)
	_rows = _number(1, 256, 1, _on_form_changed.bind("rows"))
	_field(form, Labels.text("editor.rows"), _rows)
	_start = _number(0, 65535, 1, _on_form_changed.bind("start"))
	_field(form, Labels.text("editor.start"), _start)
	_count = _number(0, 65535, 1, _on_form_changed.bind("count"))
	_field(form, Labels.text("editor.count"), _count)
	_fps = _number(0, 120, 0.5, _on_form_changed.bind("fps"))
	_field(form, Labels.text("editor.clip_fps"), _fps)
	_loop = CheckBox.new()
	_loop.text = Labels.text("editor.loop")
	_loop.toggled.connect(_on_form_changed.bind(""))
	form.add_child(_loop)
	_menu_name = LineEdit.new()
	_menu_name.placeholder_text = Labels.text("editor.menu_name_hint")
	_menu_name.text_changed.connect(_on_form_changed.bind("menu_name"))
	_field(form, Labels.text("editor.menu_name"), _menu_name)
	_scale = _number(0.05, 20, 0.05, _on_form_changed.bind("scale"))
	_field(form, Labels.text("editor.scale"), _scale)

	form.add_child(_heading(Labels.text("editor.heading_feet")))
	_own_feet = CheckBox.new()
	_own_feet.text = Labels.text("editor.own_feet")
	_own_feet.toggled.connect(_on_form_changed.bind(""))
	form.add_child(_own_feet)
	_feet_x = _number(-4096, 8192, 0.1, _on_form_changed.bind("feet_x"))
	_field(form, Labels.text("editor.feet_x"), _feet_x)
	_feet_y = _number(-4096, 8192, 0.1, _on_form_changed.bind("feet_y"))
	_field(form, Labels.text("editor.feet_y"), _feet_y)

	form.add_child(_heading(Labels.text("editor.heading_timing")))
	_frame_ms = _number(1, 60000, 1, _on_frame_ms_changed)
	_frame_ms.get_line_edit().focus_entered.connect(_on_frame_ms_focused)
	_field(form, Labels.text("editor.frame_ms"), _frame_ms)
	_same_time = Button.new()
	_same_time.text = Labels.text("editor.same_time")
	_same_time.pressed.connect(_clear_durations)
	form.add_child(_same_time)


func _label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func _heading(text: String) -> Label:
	var label := _label(text)
	label.add_theme_color_override("font_color", USED_COLOR)
	return label


## A button added to [param parent] that calls [param pressed].
func _bar_button(parent: Container, text: String, pressed: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.pressed.connect(pressed)
	parent.add_child(button)
	return button


## Ctrl (Cmd on a Mac) and [param key], for a button's shortcut.
func _shortcut(key: Key) -> Shortcut:
	var press := InputEventKey.new()
	press.keycode = key
	press.command_or_control_autoremap = true
	var shortcut := Shortcut.new()
	shortcut.events = [press]
	return shortcut


## Adds a row to the form: a caption on the left and a control on the right.
func _field(form: VBoxContainer, caption: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := _label(caption)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(label)
	control.custom_minimum_size = Vector2(120, 0)
	row.add_child(control)
	form.add_child(row)


## A number box that calls [param changed] whenever its value changes.
func _number(lowest: float, highest: float, step: float, changed: Callable) -> SpinBox:
	var box := SpinBox.new()
	box.min_value = lowest
	box.max_value = highest
	box.step = step
	box.value_changed.connect(changed)
	return box


## Says [param message] on the line under the buttons (and, as it may be cut short there, in
## its tooltip too).
func _say(message: String) -> void:
	_status.text = message
	_status.tooltip_text = message


## Turns each control on or off for what can be done now: nothing without a character, only
## fixing character.json when it cannot be read, and the animation's settings only while one is
## picked (and of those, only the ones that mean something for it). While character.json on
## disk has a mistake in it that was made after the changes here began, those changes can go on
## being made, but nothing is written to the character's folder until it is fixed.
func _update_controls() -> void:
	var editable := _dir != "" and _options != null and not _unreadable
	var writable := editable and _disk_problem == ""
	var src := _src()
	var clip := editable and src != null
	_save_button.disabled = not writable
	_save_button.tooltip_text = _disk_problem_message() if editable and not writable else ""
	_undo_button.disabled = _undo.is_empty()
	_unsaved.visible = _dirty
	_add_pictures_button.disabled = not writable
	_replace_button.disabled = not clip or not writable
	for button: Button in [_export_button, _prompt_button, _rename_button, _remove_button]:
		if button != null:
			button.disabled = not clip
	_new_name.editable = editable
	_add_button.disabled = not editable
	_name_edit.editable = editable
	_height.editable = editable
	_facing.disabled = not editable
	_pixel_art.disabled = not editable
	_default_fps.editable = editable

	_picture.disabled = not clip
	# Only a picture cut into a grid has columns, rows and cells to choose.
	var on_grid := clip and src.folder == "" and src.rects.is_empty()
	for box: SpinBox in [_columns, _rows, _start, _count]:
		box.editable = on_grid
	# Frames with times of their own do not use frames per second.
	_fps.editable = clip and src.durations.is_empty()
	_fps.tooltip_text = Labels.text("editor.fps_per_frame") if clip and not src.durations.is_empty() else ""
	_loop.disabled = not clip
	_menu_name.editable = clip
	_scale.editable = clip
	_own_feet.disabled = not clip
	_feet_x.editable = clip and src.has_anchor
	_feet_y.editable = clip and src.has_anchor
	_frame_ms.editable = clip and not _frames.is_empty()
	_same_time.disabled = not clip or src.durations.is_empty()
	_play.disabled = _frames.size() < 2
	_frame_slider.editable = _frames.size() > 1
	# A folder of separate frames has no one picture to show whole.
	_show_sheet.disabled = not clip or src.file == "" or _sheet == null
	if _show_sheet.disabled:
		_show_sheet.set_pressed_no_signal(false)


# ---- Opening a character ------------------------------------------------------------------

## The user picked a character in the list at the top. Buddy Studio is told, so its other tabs
## show the same one. With changes not saved yet, the user is asked first.
func _on_character_picked(index: int) -> void:
	if index < 0 or index >= _folders.size() or _folders[index] == _dir:
		return
	var folder := _folders[index]
	# Until that is answered, the list goes on showing the character that is open.
	_character_list.select(_folders.find(_dir))
	if _dirty:
		_ask_to_save(_pick.bind(folder))
	else:
		_pick(folder)


## Opens [param folder] and tells Buddy Studio it was picked.
func _pick(folder: String) -> void:
	_switch_to(folder)
	character_picked.emit(folder)


## Opens [param folder] as it is on disk (anything not saved in the one open is let go).
func _switch_to(folder: String) -> void:
	var index := _folders.find(folder)
	if index < 0:
		return
	_character_list.select(index)
	_open_character(index)


## Asks what to do with the changes that are not saved yet: Save them, let them go ("Don't
## save"), or Cancel and carry on editing. [param then] is called after saving or letting go;
## [param stay] after Cancel, or when saving did not work. Only the latest question counts: one
## still waiting for an answer (the window was closed while another buddy was being picked, say)
## is put away first, as if it had been answered Cancel.
func _ask_to_save(then: Callable, stay: Callable = Callable()) -> void:
	_withdraw_question()
	var dialog := ConfirmationDialog.new()
	_question = dialog
	dialog.set_meta("stay", stay)
	dialog.title = Labels.text("editor.unsaved_title")
	dialog.dialog_text = Labels.text("editor.unsaved_question", {"name": _name_edit.text})
	dialog.dialog_autowrap = true
	dialog.ok_button_text = Labels.text("studio.save")
	dialog.cancel_button_text = Labels.text("studio.cancel")
	dialog.add_button(Labels.text("editor.discard"), true, "discard")
	dialog.confirmed.connect(_answer.bind(dialog, "save", then, stay))
	dialog.custom_action.connect(func(action: StringName) -> void: _answer(dialog, String(action), then, stay))
	dialog.canceled.connect(_answer.bind(dialog, "cancel", then, stay))
	add_child(dialog)
	StudioUI.popup_scaled(self, dialog, Vector2i(500, 0))


## Puts away the "save first?" question that is waiting for an answer, if there is one, as if
## it had been answered Cancel: whatever asked it goes back to how it was. (It is hidden at once,
## so a question asked straight after can take its place in front of the window.)
func _withdraw_question() -> void:
	if _question == null or not is_instance_valid(_question):
		_question = null
		return
	var earlier := _question
	_question = null
	earlier.hide()
	earlier.queue_free()
	var stay: Callable = earlier.get_meta("stay", Callable())
	if stay.is_valid():
		stay.call()


## What [method _ask_to_save] was answered with: "save", "discard" or "cancel".
func _answer(dialog: ConfirmationDialog, answer: String, then: Callable, stay: Callable) -> void:
	if _question != dialog:
		return  # a question asked again since; this one no longer counts
	_question = null
	dialog.hide()  # (an extra button does not close the dialog by itself)
	dialog.queue_free()
	match answer:
		"save":
			var leaving := _dir
			if _save():
				then.call()
				if _dir != leaving:
					# What saving said (a problem above all) still matters once another buddy is
					# open. (Buddy Studio may already have opened it while it looked at the files
					# again after the save.)
					_say(_saved_message)
			elif stay.is_valid():
				stay.call()
		"discard":
			_dirty = false
			then.call()
		_:
			if stay.is_valid():
				stay.call()


## Opens the character at [param index] in the list as its files are now, and picks the
## animation [param select] (or the first one). Changes not saved yet are let go: ask first.
func _open_character(index: int, select: String = "idle") -> void:
	if index < 0 or index >= _folders.size():
		return
	if _folders[index] != _dir:
		_contents.clear()  # (what is known about the last character's pictures)
	_dir = _folders[index]
	_read_from_disk()
	_undo.clear()
	_last_change = ""
	_dirty = false
	_fill_character_form()
	_fill_clip_list(select)
	if _unreadable:
		_say(_unreadable_message())


## Reads the open character's character.json and pictures into the editor.
func _read_from_disk() -> void:
	_manifest = _read_manifest_file()
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	_unreadable = described is String
	_problem = str(described) if _unreadable else ""
	_disk_problem = ""
	if _unreadable:
		_options = SpritePackLoader.PackOptions.new()
		_sources = {}
	else:
		_options = described["options"]
		_sources = described["sources"]
	_base = _snapshot()
	_fill_choices()


## The open character's character.json as a Dictionary (empty if there is none, or it cannot
## be read).
func _read_manifest_file() -> Dictionary:
	var manifest_path := _dir.path_join(SpritePackLoader.MANIFEST_NAME)
	if FileAccess.file_exists(manifest_path):
		var data: Variant = SpritePackLoader.parse_json(FileAccess.get_file_as_string(manifest_path))
		if data is Dictionary:
			return data
	return {}


## What to say when character.json cannot be read: what is wrong, and what to do about it.
func _unreadable_message() -> String:
	var again := "press \"%s\" in the %s tab" % [Labels.text("studio.reload"), Labels.text("studio.tab_buddies")] \
			if embedded else "open the editor again"
	return "%s. Fix it in a text editor first, then %s: saving it here would lose what is in it." % [
		_problem.trim_suffix("."), again]


## What to say when character.json was changed on disk and has a mistake in it now, while there
## are changes here that are not saved (see [method _merge_from_disk]).
func _disk_problem_message() -> String:
	var again := "press \"%s\" in the %s tab" % [Labels.text("studio.reload"), Labels.text("studio.tab_buddies")] \
			if embedded else "open the editor again"
	return "character.json was changed and has a mistake in it now (%s). Your changes are kept here, but cannot be saved until it is fixed: fix it in a text editor, then %s." % [
		_disk_problem.trim_suffix("."), again]


## What the "Picture" list offers: every picture in the folder, every folder of frames, and the
## picture or folder each animation uses wherever it is ("idle/f2.png", written into
## character.json by hand), so that the list always shows the animation's own.
func _fill_choices() -> void:
	_choices.clear()
	_picture.clear()
	if _dir == "":
		return
	for file in SpritePackLoader.list_files(_dir):
		if SpritePackLoader.is_image(file):
			_add_choice(file)
	for sub in SpritePackLoader.list_dirs(_dir):
		_add_choice(sub + "/")
	for src: SpritePackLoader.ClipSource in _sources.values():
		if not _choices.has(_choice_of(src)):
			_add_choice(_choice_of(src))


## Adds [param choice] (a picture, or a folder ending in "/") to the "Picture" list.
func _add_choice(choice: String) -> void:
	_choices.append(choice)
	if choice.ends_with("/"):
		_picture.add_item(Labels.text("editor.folder_of_frames", {"name": choice}))
	else:
		_picture.add_item(choice)


## Shows the character's own settings in the top half of the form.
func _fill_character_form() -> void:
	_loading = true
	_name_edit.text = _options.display_name if _options.display_name != "" else _dir.trim_suffix("/").get_file()
	_height.value = _options.height
	_facing.select(1 if _options.facing < 0 else 0)
	_pixel_art.button_pressed = _options.pixel_art
	_default_fps.value = _options.fps
	_loading = false


## Empties the window when there is no character to edit at all.
func _show_nothing() -> void:
	_dir = ""
	_options = null
	_sources = {}
	_unreadable = false
	_disk_problem = ""
	_undo.clear()
	_fill_choices()
	_loading = true
	_name_edit.text = ""
	_loading = false
	_fill_clip_list("")


## Lists the animations again and selects [param select] (or the first one).
func _fill_clip_list(select: String) -> void:
	_keys.clear()
	_clip_list.clear()
	for key: String in _sources.keys():
		_keys.append(key)
	_keys.sort()
	var chosen := 0
	for i in range(_keys.size()):
		_clip_list.add_item(_keys[i])
		if _keys[i] == select:
			chosen = i
	if _keys.is_empty():
		_key = ""
		_show_no_clip()
		return
	_clip_list.select(chosen)
	_clip_list.ensure_current_is_visible()
	_on_clip_selected(chosen)


## Empties the animation's half of the form when there is no animation to show, so nothing
## left over from the last one looks as if it could still be changed.
func _show_no_clip() -> void:
	_frames.clear()
	_sheet = null
	_frame = 0
	_playing = false
	_play.text = Labels.text("editor.play")
	_loading = true
	_picture.select(-1)
	_columns.value = 1
	_rows.value = 1
	_start.value = 0
	_count.value = 0
	_fps.value = 0
	_loop.button_pressed = true
	_menu_name.text = ""
	_scale.value = 1
	_own_feet.button_pressed = false
	_feet_x.value = 0
	_feet_y.value = 0
	_frame_slider.max_value = 0
	_frame_slider.value = 0
	_frame_label.text = Labels.text("editor.frame_of", {"frame": 0, "count": 0})
	_loading = false
	_update_controls()
	_canvas.queue_redraw()


## The animation being edited, or null if there is none.
func _src() -> SpritePackLoader.ClipSource:
	return _sources.get(_key)


## Shows the animation at [param index] in the list: its settings in the form, and its frames.
func _on_clip_selected(index: int) -> void:
	if index < 0 or index >= _keys.size():
		return
	_key = _keys[index]
	var src := _src()
	_loading = true
	_picture.select(_choices.find(_choice_of(src)))
	_columns.value = src.columns
	_rows.value = src.rows
	_start.value = src.start
	_count.value = src.count
	_fps.value = src.fps
	_loop.button_pressed = src.loop
	_menu_name.text = src.display_name
	_scale.value = src.scale
	_own_feet.button_pressed = src.has_anchor
	_loading = false
	_frame = 0
	_reload_frames()


## Picks the animation [param key] in the list, if there is one.
func _select_clip(key: String) -> void:
	var index := _keys.find(key)
	if index >= 0:
		_clip_list.select(index)
		_clip_list.ensure_current_is_visible()
		_on_clip_selected(index)


## Lists the pictures and folders in the "Picture" list again, as the files are now, and keeps
## the animation picked's own picture chosen in it. Nothing else changes.
func _refill_choices() -> void:
	_fill_choices()
	var src := _src()
	_loading = true
	_picture.select(_choices.find(_choice_of(src)) if src != null else -1)
	_loading = false


## Reads the frames of the animation picked again if what is in its pictures changed since they
## were read (a picture was touched up outside the app, say, or replaced by another of the same
## name, which character.json does not show). Otherwise it does nothing: reading a big picture
## takes a while.
func _reload_if_pictures_changed() -> void:
	var src := _src()
	if src != null and _pictures_of(src) != _frames_from:
		_reload_frames()


## Adds an animation called what was typed in the name box (Add, or Enter), and picks it. It
## starts with a picture from the character's folder (see [method _picture_for]) until another is
## chosen.
func _add_clip() -> void:
	if _dir == "" or _unreadable:
		return
	var typed := _new_name.text.strip_edges()
	if typed == "":
		_say("Type a name for the animation first, such as walk or dance_spin.")
		return
	if _choices.is_empty():
		_say("Put a picture in the character's folder first (\"Add pictures...\").")
		return
	var key: String = SpritePackLoader.normalise_key(typed)[0]
	if _sources.has(key):
		# Show the one there is, and leave the name in the box to be changed.
		_select_clip(key)
		_say("There is already an animation called %s%s. Type another name, or change this one." % [key, _read_as(typed, key)])
		return
	_remember("")
	var src := SpritePackLoader.ClipSource.new()
	src.key = key
	var picture := _picture_for(key)
	_set_picture(src, picture)
	_sources[key] = src
	_new_name.text = ""
	_fill_clip_list(key)
	_mark_dirty()
	_say("Added %s%s, showing %s for now. Choose its picture and how the frames are laid out, or use \"%s\"." % [
		key, _read_as(typed, key), picture, Labels.text("studio.anim_replace")])


## What to add to a message about the animation [param key] when the name typed for it,
## [param typed], is one the app reads as another (" (the app reads "rest" as idle)"), or "".
## A plain name only gains "dance_" in front ("spin" is dance_spin), which needs no saying.
static func _read_as(typed: String, key: String) -> String:
	var plain := typed.strip_edges().to_lower().replace(" ", "_").replace("-", "_")
	if key == plain or key == "dance_" + plain:
		return ""
	return " (the app reads \"%s\" as %s)" % [typed.strip_edges(), key]


## The picture a new animation called [param key] starts with: one named after it (sleep.png
## for "sleep", a dance_wave folder for "dance_wave"), else the first that no animation uses,
## else the first in the folder.
func _picture_for(key: String) -> String:
	var used := {}
	for src: SpritePackLoader.ClipSource in _sources.values():
		used[_choice_of(src)] = true
	var unused := ""
	for choice in _choices:
		if SpritePackLoader.normalise_key(choice.trim_suffix("/").get_basename())[0] == key:
			return choice
		if unused == "" and not used.has(choice):
			unused = choice
	return unused if unused != "" else _choices[0]


## Takes the animation picked out of the character (it is gone from the files once saved).
func _remove_clip() -> void:
	if _src() == null or _unreadable:
		return
	var removed := _key
	var index := _keys.find(removed)
	# The animation next to it in the list is picked instead.
	var next: String = _keys[index + 1] if index + 1 < _keys.size() else _keys[index - 1] if index > 0 else ""
	_remember("")
	_sources.erase(removed)
	_fill_clip_list(next)
	_mark_dirty()
	_say("Removed %s. Save to make it so (Undo brings it back)." % removed)


## Asks for a new name for the animation being edited.
func _ask_rename() -> void:
	if _src() == null or _unreadable:
		return
	StudioUI.ask_text(self, Labels.text("editor.rename"), Labels.text("editor.rename_caption"), _key, _rename_clip)


## Gives the animation being edited another name (walk, sit, dance_spin...). Its name says
## what the app uses it for; everything else about it stays as it is.
func _rename_clip(new_name: String) -> void:
	var src := _src()
	if src == null or _unreadable:
		return
	var key: String = SpritePackLoader.normalise_key(new_name)[0]
	if key == _key:
		if _read_as(new_name, key) != "":
			_say("It is called %s already%s." % [key, _read_as(new_name, key)])
		return
	if _sources.has(key):
		_say("There is already an animation called %s%s." % [key, _read_as(new_name, key)])
		return
	_remember("")
	var old := _key
	_sources.erase(old)
	src.key = key
	_sources[key] = src
	_fill_clip_list(key)
	_mark_dirty()
	_say("Renamed %s to %s." % [old, key])


## Points an animation at a choice from the "Picture" list: a file, or a folder ("name/").
func _set_picture(src: SpritePackLoader.ClipSource, choice: String) -> void:
	if choice.ends_with("/"):
		src.folder = choice.trim_suffix("/")
		src.file = ""
	else:
		src.file = choice
		src.folder = ""
	# A new picture starts with the grid its name gives, as the app reads it when it loads the
	# character: walk_8x1.png is 8 frames across and 1 down; a name without a grid is 1 x 1.
	var from_name := SpritePackLoader.normalise_key(choice.trim_suffix("/").get_basename())
	src.columns = from_name[1] if src.file != "" else 1
	src.rows = from_name[2] if src.file != "" else 1
	src.start = 0
	src.count = 0
	src.rects.clear()


## The "Picture" list's entry for [param src]: its file, or its folder followed by "/" (written
## the plain way, as character.json may say "./walk.png" or "frames/").
func _choice_of(src: SpritePackLoader.ClipSource) -> String:
	if src.folder != "":
		return src.folder.replace("\\", "/").simplify_path() + "/"
	return src.file.replace("\\", "/").simplify_path()


# ---- Editing --------------------------------------------------------------------------------

## Called whenever something in the form changes: copies the form into the character and
## the animation, and reads the frames again if their layout changed. [param what] names the
## box, so that Undo takes back a run of changes to one box together.
func _on_form_changed(_value: Variant = null, what: String = "") -> void:
	if _loading or _options == null or _unreadable:
		return
	_remember(what)
	_options.display_name = _typed_name()
	_options.height = _height.value
	_options.facing = -1 if _facing.selected == 1 else 1
	_options.pixel_art = _pixel_art.button_pressed
	_options.fps = _default_fps.value
	var src := _src()
	if src == null:
		_mark_dirty()
		return
	var layout_before := _layout_of(src)
	var new_picture := _picture.selected >= 0 and _picture.selected < _choices.size() \
			and _choices[_picture.selected] != _choice_of(src)
	if new_picture:
		# Another picture: its grid comes from its name, and the boxes below show it.
		_set_picture(src, _choices[_picture.selected])
		_loading = true
		_columns.value = src.columns
		_rows.value = src.rows
		_start.value = src.start
		_count.value = src.count
		_loading = false
	else:
		src.columns = int(_columns.value)
		src.rows = int(_rows.value)
		src.start = int(_start.value)
		src.count = int(_count.value)
	src.fps = _fps.value
	src.loop = _loop.button_pressed
	src.display_name = _menu_name.text.strip_edges()
	src.scale = _scale.value
	src.has_anchor = _own_feet.button_pressed
	if src.has_anchor:
		src.anchor = Vector2(_feet_x.value, _feet_y.value)
	if _layout_of(src) != layout_before:
		_reload_frames()
	else:
		_show_frame_details()
	_mark_dirty()
	_canvas.queue_redraw()


## The buddy's name as it is typed in its box. A buddy with no name of its own shows its folder's
## name there, as the menu does (see [method _fill_character_form]); left as it is, that is not
## taken as a name, so changing something else does not give the buddy one (which would also
## clash with the name adding pictures gives it, see [method _named_by_adding]).
func _typed_name() -> String:
	var typed := _name_edit.text
	if _options.display_name.strip_edges() == "" and typed == _dir.trim_suffix("/").get_file():
		return _options.display_name
	return typed


## Notes that something was changed: "Not saved yet" shows, and the controls follow.
func _mark_dirty() -> void:
	_dirty = true
	_update_controls()


## Everything that decides which pictures an animation is made of, as one piece of text,
## so that two layouts can be compared.
func _layout_of(src: SpritePackLoader.ClipSource) -> String:
	return "%s|%s|%d|%d|%d|%d" % [src.file, src.folder, src.columns, src.rows, src.start, src.count]


## Reads the frames of the animation being edited, for the preview. If they cannot be read,
## says why (and keeps it in [member _frames_problem]).
func _reload_frames() -> void:
	_frames.clear()
	_sheet = null
	_frame_size = Vector2.ONE
	_frames_problem = ""
	_frames_from = ""
	var src := _src()
	if src == null:
		_update_controls()
		_canvas.queue_redraw()
		return
	_frames_from = _pictures_of(src)
	var counted: Variant = SpritePackLoader.count_frames(_dir, src, _options)
	if counted is String:
		_frames_problem = "%s: %s" % [_key, counted]
		_say_about_frames(_frames_problem)
	else:
		var read: Variant = SpritePackLoader.read_frames(_dir, src, _options, counted)
		if read is String:
			_frames_problem = "%s: %s" % [_key, read]
			_say_about_frames(_frames_problem)
		else:
			var images: Array[Image] = read
			# The app guesses the feet are at the bottom middle of everything drawn in any frame.
			var used := Rect2i()
			for image in images:
				_frames.append(ImageTexture.create_from_image(image))
				_frame_size = Vector2(maxf(_frame_size.x, image.get_width()), maxf(_frame_size.y, image.get_height()))
				var rect := image.get_used_rect()
				if rect.size.x > 0 and rect.size.y > 0:
					used = rect if used.size.x == 0 else used.merge(rect)
			if used.size.x == 0:
				used = Rect2i(0, 0, int(_frame_size.x), int(_frame_size.y))
			_auto_feet = Vector2(used.position.x + used.size.x / 2.0, used.end.y)
			var said := "%s: %d %s of %d x %d pixels" % [_key, _frames.size(), "frame" if _frames.size() == 1 else "frames",
				int(_frame_size.x), int(_frame_size.y)]
			_say_about_frames(said + (". " + SHEET_HINT if _one_frame_of_a_sheet() else ""))
			# Any animation made from one file can show the whole of it (a 1 x 1 "sheet" too), so
			# "Show the whole picture" always shows the picture and its grid.
			if src.file != "":
				var whole: Variant = SpritePackLoader.read_image(_dir.path_join(src.file))
				if whole is Image:
					_sheet = ImageTexture.create_from_image(whole)

	# Frame timings listed one by one must match the number of frames.
	if not src.durations.is_empty() and not _frames.is_empty():
		var last := src.durations[src.durations.size() - 1]
		while src.durations.size() < _frames.size():
			src.durations.append(last)
		if src.durations.size() > _frames.size():
			src.durations.resize(_frames.size())
	_frame = clampi(_frame, 0, maxi(_frames.size() - 1, 0))
	_loading = true
	_frame_slider.max_value = maxi(_frames.size() - 1, 0)
	_loading = false
	_show_frame_details()
	_update_controls()
	_canvas.queue_redraw()


## True if the animation picked is one frame of a picture at least twice as wide as it is tall
## (or the other way round): most likely a sheet of frames whose columns and rows are not set yet,
## as its name (sheet.png, say) does not give them the way walk_8x1.png does.
func _one_frame_of_a_sheet() -> bool:
	var src := _src()
	if src == null or src.file == "" or src.columns * src.rows > 1 or not src.rects.is_empty() or _frames.size() != 1:
		return false
	return maxf(_frame_size.x, _frame_size.y) >= 2.0 * minf(_frame_size.x, _frame_size.y)


## Says [param message] about the frames just read, and keeps it in [member _frames_said]: once
## they are read again, it no longer holds (see [method refresh]).
func _say_about_frames(message: String) -> void:
	_frames_said = message
	_say(message)


## How long frame [param index] of the animation is shown, in seconds.
func _seconds_of(index: int) -> float:
	var src := _src()
	if src != null and index < src.durations.size():
		return src.durations[index]
	var fps := _options.fps
	if src != null and src.fps > 0.0:
		fps = src.fps
	return 1.0 / clampf(fps, 0.5, 120.0)


## Updates the parts of the window that describe the current frame. With [param leave_typing]
## (while it plays), a box being typed in is left as it is.
func _show_frame_details(leave_typing: bool = false) -> void:
	var src := _src()
	_loading = true
	_frame_label.text = Labels.text("editor.frame_of", {"frame": mini(_frame + 1, _frames.size()), "count": _frames.size()})
	_frame_slider.value = _frame
	var boxes: Array[SpinBox] = [_frame_ms, _feet_x, _feet_y]
	var feet := Vector2.ZERO
	if src != null:
		feet = src.anchor if src.has_anchor else _auto_feet
	var values := [roundf(_seconds_of(_frame) * 1000.0), feet.x, feet.y]
	for i in range(boxes.size()):
		if (i == 0 or src != null) and not (leave_typing and _typing_in(boxes[i])):
			boxes[i].value = values[i]
	_loading = false


## True while [param box] is being typed in.
static func _typing_in(box: SpinBox) -> bool:
	return box.get_line_edit().has_focus()


func _on_frame_slider(value: float) -> void:
	if _loading:
		return
	_frame = int(value)
	_show_frame_details()
	_canvas.queue_redraw()


## Changing one frame's time gives every frame a time of its own.
func _on_frame_ms_changed(value: float) -> void:
	var src := _src()
	if _loading or src == null or _frames.is_empty() or _unreadable:
		return
	_remember("frame_ms_%d" % _frame)
	if src.durations.is_empty():
		var usual := _seconds_of(0)
		for i in range(_frames.size()):
			src.durations.append(usual)
	src.durations[_frame] = maxf(value, 1.0) / 1000.0
	_mark_dirty()


## "Give every frame the same time again": frames per second decides how long each one lasts.
func _clear_durations() -> void:
	var src := _src()
	if src == null or src.durations.is_empty():
		return
	_remember("")
	src.durations = PackedFloat64Array()
	_show_frame_details()
	_mark_dirty()
	_say("Every frame of %s now lasts the same time, set by its frames per second." % _key)


func _toggle_play() -> void:
	_playing = not _playing
	_play.text = Labels.text("editor.pause") if _playing else Labels.text("editor.play")
	_clock = 0.0


## Clicking into "This frame lasts" stops the animation on the frame shown, so the time typed is
## that frame's, and the box is not changed under the typing.
func _on_frame_ms_focused() -> void:
	if _playing:
		_toggle_play()


func _redraw(_value: Variant = null) -> void:
	_canvas.queue_redraw()


## Plays the animation, while Play is on and the editor can be seen.
func _process(delta: float) -> void:
	if not _playing or _frames.size() < 2 or not is_visible_in_tree():
		return  # (a hidden Buddy Studio tab does no work)
	_clock += delta
	# Move on by as many frames as the time that has passed covers.
	while _clock >= _seconds_of(_frame):
		_clock -= _seconds_of(_frame)
		_frame = (_frame + 1) % _frames.size()
	_show_frame_details(true)
	_canvas.queue_redraw()


# ---- Undo ------------------------------------------------------------------------------------

## Keeps the state before a change, for Undo. Changes to the same box [param what] in quick
## succession (typing, or holding a number box's arrow) are one change; "" is always a change
## of its own.
func _remember(what: String) -> void:
	var now := Time.get_ticks_msec()
	var same_run := what != "" and what == _last_change and now - _last_change_at < UNDO_MERGE_MS
	_last_change = what
	_last_change_at = now
	if same_run:
		return
	_undo.append(_state())
	if _undo.size() > UNDO_LIMIT:
		_undo.pop_front()


## Takes back the last change.
func _undo_last() -> void:
	if _undo.is_empty():
		return
	var state: Dictionary = _undo.pop_back()
	_last_change = ""
	_apply_options(state["options"], _options)
	_sources = {}
	for key: String in (state["sources"] as Dictionary).keys():
		_sources[key] = _copy_source(state["sources"][key])
	_dirty = state["dirty"]
	_fill_character_form()
	_fill_clip_list(state["key"])
	_update_controls()
	_say("Undone.")


## Everything that can be changed here, copied, for Undo.
func _state() -> Dictionary:
	var sources := {}
	for key: String in _sources.keys():
		sources[key] = _copy_source(_sources[key])
	return {"options": _options_entry(_options), "sources": sources, "key": _key, "dirty": _dirty}


## A copy of [param src] that can be changed without changing it.
func _copy_source(src: SpritePackLoader.ClipSource) -> SpritePackLoader.ClipSource:
	var c := SpritePackLoader.ClipSource.new()
	c.key = src.key
	c.file = src.file
	c.folder = src.folder
	c.columns = src.columns
	c.rows = src.rows
	c.count = src.count
	c.start = src.start
	c.rects = src.rects.duplicate()
	c.fps = src.fps
	c.durations = src.durations.duplicate()
	c.loop = src.loop
	c.loop_given = src.loop_given
	c.display_name = src.display_name
	c.scale = src.scale
	c.has_anchor = src.has_anchor
	c.anchor = src.anchor
	c.has_grip = src.has_grip
	c.grip = src.grip
	c.travel = ClipTravel.from_pairs(src.travel.to_pairs()) if src.travel != null else null
	c.still = src.still
	return c


## The character's own settings that this editor changes, by their names in character.json.
func _options_entry(options: SpritePackLoader.PackOptions) -> Dictionary:
	return {"name": options.display_name, "height": options.height, "facing": options.facing,
		"pixelArt": options.pixel_art, "fps": options.fps}


## Puts [param entry] (see [method _options_entry]) into [param options].
func _apply_options(entry: Dictionary, options: SpritePackLoader.PackOptions) -> void:
	options.display_name = entry["name"]
	options.height = entry["height"]
	options.facing = entry["facing"]
	options.pixel_art = entry["pixelArt"]
	options.fps = entry["fps"]


# ---- Files that changed while editing ---------------------------------------------------------

## The character as the editor has it, the way character.json would say it: its settings and
## each animation's entry, what else character.json says (see [method _rest_of]), and the
## pictures each animation uses as they are on disk now (see [method _pictures_of]). Two of
## these can be compared.
func _snapshot() -> Dictionary:
	return _snapshot_of(_options, _sources, true, _manifest)


## Like [method _snapshot], for [param options], [param sources] (clip key -> ClipSource) and
## [param manifest] (character.json as a Dictionary). Without [param with_pictures], the
## pictures are left out (they are not read then).
func _snapshot_of(options: SpritePackLoader.PackOptions, sources: Dictionary, with_pictures: bool = true,
		manifest: Dictionary = {}) -> Dictionary:
	var clips := {}
	var pictures := {}
	for key: String in sources.keys():
		var src: SpritePackLoader.ClipSource = sources[key]
		clips[key] = src.to_manifest()
		if with_pictures:
			pictures[key] = _pictures_of(src)
	return {"options": _options_entry(options), "clips": clips, "pictures": pictures, "rest": _rest_of(manifest)}


## What [param manifest] (character.json as a Dictionary) says besides the settings and the
## animations edited here: how backgrounds are taken out, say, or anything else written in it by
## hand. Saving keeps it as it was read, so a change made to it on disk must be noticed.
static func _rest_of(manifest: Dictionary) -> Dictionary:
	var rest := manifest.duplicate(true)
	for edited: String in ["name", "height", "facing", "pixelArt", "fps", "clips"]:
		rest.erase(edited)
	return rest


## What is in the pictures [param src] uses, as one piece of text: a picture replaced by another
## of the same name (which character.json does not show) changes it.
func _pictures_of(src: SpritePackLoader.ClipSource) -> String:
	var sums := PackedStringArray()
	if src.folder != "":
		var folder := _dir.path_join(src.folder)
		for file in SpritePackLoader.list_files(folder):
			if SpritePackLoader.is_image(file):
				sums.append("%s:%s" % [file, _content_of(folder.path_join(file))])
	else:
		sums.append(_content_of(_dir.path_join(src.file)))
	return " ".join(sums)


## What is in the file at [param path], as a short text that changes whenever what is in it does
## ("-" if there is no such file). It is not enough to go by when the file was last changed:
## adding pictures copies every file of the character, changing none of them. So the file is
## read, but only again when its time or size changed since. What was read is only kept once
## the file's time is a few seconds old: the time is only kept to the second, so a file changed
## again within the second it was read in would look the same.
func _content_of(path: String) -> String:
	if not FileAccess.file_exists(path):
		return "-"
	var changed := FileAccess.get_modified_time(path)
	var stamp := "%d %d" % [changed, FileAccess.get_size(path)]
	var known: Array = _contents.get(path, [])
	if known.size() == 2 and known[0] == stamp:
		return known[1]
	var sum := FileAccess.get_md5(path)
	if changed < int(Time.get_unix_time_from_system()) - 2:
		_contents[path] = [stamp, sum]
	else:
		_contents.erase(path)
	return sum


## Like [method _snapshot], for the open character's files as they are on disk now; or a
## [String] saying what is wrong with its character.json.
func _disk_snapshot() -> Variant:
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	if described is String:
		return described
	return _snapshot_of(described["options"], described["sources"], true, _read_manifest_file())


## True if [param a] and [param b] are the same once written into character.json (null and a
## Dictionary are not). character.json keeps numbers to 15 figures and reads each back as a
## number with a point, so a size of 1.4 here (1.40000000000000013 to the computer) is the 1.4
## the file says, and 8 is 8.0: without this, what was just saved would look changed on disk.
static func _same(a: Variant, b: Variant) -> bool:
	var x: Variant = _as_written(a)
	var y: Variant = _as_written(b)
	return typeof(x) == typeof(y) and x == y


## [param value] as it reads back from character.json (see [method _same]).
static func _as_written(value: Variant) -> Variant:
	return JSON.parse_string(JSON.stringify(value))


## True if what can be edited here (the character's settings and its animations' entries)
## differs from the files as they were last read or saved.
func _differs_from_base() -> bool:
	var now := _snapshot_of(_options, _sources, false)
	return not _same(now["options"], _base.get("options")) or not _same(now["clips"], _base.get("clips"))


## True if the files as they are on disk now ([param now], see [method _snapshot]) differ from
## how they were last read or saved only in what is in some pictures, or not at all, and none of
## those pictures gives an animation removed here its pictures again (see
## [method _given_pictures_again]). Then the changes here all stay as they are, and only frames
## need reading again. (One that was given its pictures again comes back instead: see
## [method _merge_from_disk].)
func _only_pictures_changed(now: Dictionary) -> bool:
	for part: String in ["options", "clips", "rest"]:
		if not _same(now[part], _base.get(part)):
			return false
	for key: String in (now["pictures"] as Dictionary).keys():
		if _given_pictures_again(key, now, _sources):
			return false
	return true


## True if the animation [param key], which is not in [param sources] (clip key -> ClipSource:
## the animations here; it was removed or renamed here), was given pictures again on disk
## ([param now], see [method _snapshot]): what is in its pictures changed since they were last
## read, and no animation in [param sources] uses them (see [method _used_here]). It comes back
## then: Add sprites in the Buddies tab gave it a picture of its name, say. A picture an animation
## here still uses was only touched up for that one (walk was renamed to stroll here, or its
## picture was given to another animation), so the one removed stays removed.
func _given_pictures_again(key: String, now: Dictionary, sources: Dictionary) -> bool:
	if sources.has(key) or _same(now["pictures"].get(key), _base.get("pictures", {}).get(key)):
		return false
	var entry: Variant = now["clips"].get(key)
	return not (entry is Dictionary and _used_here(_place_of(entry), sources))


## True if an animation in [param sources] (clip key -> ClipSource) uses the picture or folder
## [param place] (as character.json names it), a picture inside that folder, or the folder that
## picture is in.
func _used_here(place: String, sources: Dictionary) -> bool:
	var it := SpritePackLoader.place_key(place)
	for src: SpritePackLoader.ClipSource in sources.values():
		var mine := SpritePackLoader.place_key(src.folder if src.folder != "" else src.file)
		if mine == it or mine.begins_with(it + "/") or it.begins_with(mine + "/"):
			return true
	return false


## Takes [param now] (see [method _only_pictures_changed]) as how the files are: the "Picture"
## list is filled in again, and the frames of the animation picked are read again if what is in
## its pictures changed. Everything else stays as it is: the changes not saved yet, "Not saved
## yet" and Undo. As character.json could be read to make [param now], a mistake it had is gone,
## and Save and Add pictures can be used again.
func _take_new_pictures(now: Dictionary) -> void:
	_base = now
	_disk_problem = ""
	_refill_choices()
	_reload_if_pictures_changed()
	_update_controls()


## Reads the open character's files again after something else changed them (pictures were
## added, it was renamed in the Buddies tab, character.json was changed by hand...) without
## losing the changes made here that are not saved yet: they are put together as
## [method _merged_state] says. Where both changed the same thing, Reload cannot ask, so it
## settles it: an animation's pictures, frames, frame times and feet come from the files; its
## speed, looping, name in the menu and size, and the character's own settings, stay as they
## were changed here; an animation removed here that changed on disk comes back; one changed here
## that is gone from the files stays; a speed changed on disk is not used while the frames have
## times of their own here. What it settled so is added to [param settled] (in words).
## What is in a picture changing (one touched up in a paint program, say) is not a change to its
## animation: the changes made here stay, and its frames are read again; but an animation
## removed here comes back if it was given pictures again (see [method _given_pictures_again]).
## [param touched] (clip key -> true) are animations that are to count as changed on disk
## whatever their files look like: the ones just given pictures here. Undo is cleared (unless
## only pictures changed). Returns false (and says so) if character.json cannot be read now; the
## changes here are kept then too, but cannot be saved until it is fixed.
func _merge_from_disk(touched: Dictionary = {}, settled: Array[String] = []) -> bool:
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	if described is String:
		_disk_problem = described
		_say(_disk_problem_message())
		_update_controls()
		return false
	var was_broken := _disk_problem != ""
	_disk_problem = ""
	var disk: Dictionary = described["sources"]
	var now := _snapshot_of(described["options"], disk, true, _read_manifest_file())
	if touched.is_empty() and _only_pictures_changed(now):
		# Nothing changed on disk but what is in some pictures (if that): everything stays as it
		# is, Undo included.
		_take_new_pictures(now)
		_say_fixed(was_broken)
		return true
	var merged := _merged_state(_state(), _base, now, disk, touched, settled, false)
	settled.append_array(_speeds_not_used(merged["sources"], _base, now))
	_take_in(merged, described["options"], now)
	_undo.clear()  # (what changed on disk cannot be taken back here)
	_last_change = ""
	_dirty = _differs_from_base()
	_fill_choices()
	_fill_character_form()
	_fill_clip_list(_key)
	_say_fixed(was_broken)
	return true


## Makes [param state] (see [method _state], put together by [method _merged_state]) the one
## being edited, with [param options] (the character's settings as read from disk, for those not
## edited here) and [param now] (see [method _snapshot]) as how the files are.
func _take_in(state: Dictionary, options: SpritePackLoader.PackOptions, now: Dictionary) -> void:
	_manifest = _read_manifest_file()
	_base = now  # (worked out before the merge, which changes some of the disk's animations)
	_options = options
	_apply_options(state["options"], _options)
	_sources = state["sources"]
	_unreadable = false


## The animations in [param sources] (clip key -> ClipSource, as merged) whose speed was changed
## on disk since the files were [param before] (they are [param now]; both see
## [method _snapshot]) while their frames have times of their own here: the times are used, and
## saved, instead of a speed, so the one from the files is not. Each is said in words.
func _speeds_not_used(sources: Dictionary, before: Dictionary, now: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for key: String in sources.keys():
		var there: Variant = now["clips"].get(key)
		if (sources[key] as SpritePackLoader.ClipSource).durations.is_empty() or not there is Dictionary \
				or not (there as Dictionary).has("fps"):
			continue
		var was: Variant = before["clips"].get(key)
		if not (was is Dictionary and _same((was as Dictionary).get("fps"), there["fps"])):
			out.append("%s's speed from the files (its frames have times of their own here, which are used instead)" % key)
	return out


## After character.json was fixed (see [method _merge_from_disk]), says so, unless there is a
## problem with the frames to show instead.
func _say_fixed(was_broken: bool) -> void:
	if not was_broken or _frames_problem != "":
		return
	if _dirty:
		_say("character.json can be read again. Your changes are still here, with what was changed in the file.")
	else:
		_say("character.json can be read again, and nothing here is waiting to be saved.")


## [param state] (see [method _state]: the character as edited here, now or at an earlier step)
## with what changed on disk taken in. [param before] is the character as it was last read or
## saved and [param now] as it is on disk now (both see [method _snapshot]); [param disk] holds
## the animations on disk now (clip key -> ClipSource). Each of the character's settings, each
## animation and each part of an animation's entry comes from the side that changed it: a part
## changed on disk only comes from disk, one changed here only stays as it is here (see
## [method _merge_clip]). Where both changed the same thing in different ways, it is added to
## [param clashes] (in words), and settled: with [param file_wins] the files win; otherwise as
## Reload list settles it (see [method _merge_from_disk]). [param touched] (clip key -> true) are
## animations that count as changed on disk whatever their files say (they were just given
## pictures here, so what they clash with is not noted); then the name adding them gives a buddy
## that had none (see [method _named_by_adding]) is no change on disk either, so a name typed
## here is no clash with it. Returns a new state;
## [param state] is not changed, but the new one may share its animations.
func _merged_state(state: Dictionary, before: Dictionary, now: Dictionary, disk: Dictionary, touched: Dictionary,
		clashes: Array[String], file_wins: bool) -> Dictionary:
	var named: Dictionary = _named_by_adding(before["options"]) if not touched.is_empty() else before["options"]
	var options := _merged_options(state["options"], before["options"], now["options"], clashes, file_wins, named)
	var sources: Dictionary = state["sources"]
	var merged := {}
	var keys := {}
	for key: String in (before["clips"] as Dictionary).keys() + sources.keys() + disk.keys():
		keys[key] = true
	for key: String in keys.keys():
		var changed_on_disk: bool = touched.has(key) or not _same(now["clips"].get(key), before["clips"].get(key)) \
				or _given_pictures_again(key, now, sources)
		var pick: SpritePackLoader.ClipSource = sources.get(key)
		if changed_on_disk:
			var theirs: SpritePackLoader.ClipSource = _copy_source(disk[key]) if disk.has(key) else null
			# (One just given pictures here takes them, whatever else was changed: that is no clash.)
			var noted: Array[String] = clashes
			if touched.has(key):
				noted = []
			pick = _merge_clip(key, before["clips"].get(key), pick, theirs, noted, file_wins)
		if pick != null:
			merged[key] = pick
	return {"options": options, "sources": merged, "key": state["key"], "dirty": state["dirty"]}


## The character's own settings (see [method _options_entry]) from how they are edited here
## ([param mine]), how they were last read or saved ([param was]) and how they are on disk now
## ([param disk]): each from the side that changed it. One changed in both, in different ways,
## is added to [param clashes]; it is kept as changed here, unless [param file_wins]. A setting
## on disk that is as [param also_was] has it (the settings as adding pictures leaves them, see
## [method _merged_state]) did not change there.
func _merged_options(mine: Dictionary, was: Dictionary, disk: Dictionary, clashes: Array[String],
		file_wins: bool, also_was: Dictionary = {}) -> Dictionary:
	var out := disk.duplicate()
	for field: String in mine.keys():
		if _same(mine[field], was[field]):
			continue  # (not changed here: as it is on disk)
		var changed_on_disk := not _same(disk[field], was[field]) and not (also_was.has(field) and _same(disk[field], also_was[field]))
		if changed_on_disk and not _same(disk[field], mine[field]):
			clashes.append("the buddy's %s changed both here and on disk" % OPTION_WORDS[field])
			if file_wins:
				continue
		out[field] = mine[field]
	return out


## One animation that changed on disk (its entry, or for one removed here, its pictures): from
## how it was ([param was], a character.json entry, or null if it was not there), how it is here
## ([param mine], null if it is not) and how it is on disk now ([param disk], null if it is gone).
## Returns the one to keep, or null if it is gone. One changed here and on disk is put together
## part by part (see [method _merge_parts]); [param clashes] and [param file_wins] are as in
## [method _merged_state].
func _merge_clip(key: String, was: Variant, mine: SpritePackLoader.ClipSource, disk: SpritePackLoader.ClipSource,
		clashes: Array[String], file_wins: bool) -> SpritePackLoader.ClipSource:
	var here: Variant = mine.to_manifest() if mine != null else null
	if _same(here, was):
		return disk  # only the files changed it (or gave it pictures again after it was removed here)
	if _same(here, disk.to_manifest() if disk != null else null):
		return mine  # (both changed it the same way)
	if mine == null:
		clashes.append("%s: removed here, but changed on disk" % key)
		return disk  # (it comes back)
	if disk == null:
		clashes.append("%s: changed here, but gone from the files" % key)
		return null if file_wins else mine
	return _merge_parts(key, was if was is Dictionary else {}, mine, disk, clashes, file_wins)


## One animation changed both here ([param mine]) and on disk ([param disk]) since it was
## [param was] (its character.json entry then): each part of its entry comes from the side that
## changed it. Its pictures, and what only fits them (how the frames are laid out, their times
## and where the feet are, [constant FRAME_PARTS]), go together: given a new picture on one side
## only, it takes all of those from that side. How the frames are laid out is one part, not five
## (see [method _take_layout]). Where both changed the same part in different ways, or one side
## gave it a new picture while the other changed what only fits the old one, or one side laid its
## frames out anew while the other changed what only fits them as they were laid out before
## (their times; their feet, when the cells are another size now: see [method _laid_out_anew]),
## that is added to [param clashes]; the pictures and what fits them then come from disk, and the
## rest ([constant OWN_PARTS]) stays as it is here, unless [param file_wins]. While its frames
## have times of their own here, its speed counts as not changed here: the times are used (and
## saved) instead of it.
func _merge_parts(key: String, was: Dictionary, mine: SpritePackLoader.ClipSource, disk: SpritePackLoader.ClipSource,
		clashes: Array[String], file_wins: bool) -> SpritePackLoader.ClipSource:
	var here := mine.to_manifest()
	var there := disk.to_manifest()
	var merged := _copy_source(mine)
	var parts: Array[String] = []  # the parts changed both here and on disk, in words
	var new_there := _differ(was, there, PICTURE_PARTS)
	var new_here := _differ(was, here, PICTURE_PARTS)
	var pictures_from_disk := false
	var anew := _laid_out_anew(key, was, here, there)
	if new_there and new_here and _differ(here, there, PICTURE_PARTS):
		parts.append(PART_WORDS["file"])
		pictures_from_disk = true
	elif new_there and not new_here:
		pictures_from_disk = true
		if _differ(was, here, FRAME_PARTS):
			clashes.append("%s: given another picture on disk, while its frames, frame times or feet changed here" % key)
	elif new_here and not new_there:
		if _differ(was, there, FRAME_PARTS):
			clashes.append("%s: given another picture here, while its frames, frame times or feet changed on disk" % key)
			pictures_from_disk = true
	elif anew != "":
		clashes.append(anew)
		pictures_from_disk = true
	else:  # the same picture on both sides (the one it had, or the same new one)
		_take_layout(was, here, there, merged, disk, parts)
		for part: String in FRAME_PARTS:
			if not LAYOUT_PARTS.has(part):
				_take_part(part, was, here, there, false, merged, disk, parts)
	if pictures_from_disk:
		for part: String in PICTURE_PARTS + FRAME_PARTS:
			_copy_part(part, disk, merged)
	if not mine.durations.is_empty():
		here["fps"] = was.get("fps")  # (not used, nor saved, while its frames have times of their own here)
	for part: String in OWN_PARTS:
		_take_part(part, was, here, there, not file_wins, merged, disk, parts)
	if not parts.is_empty():
		var words := PackedStringArray()
		for part in parts:
			if not words.has(part):
				words.append(part)
		clashes.append("%s: %s changed both here and on disk" % [key, " and ".join(words)])
	return merged


## Takes [param part] of an animation's entry from disk into [param merged] if it was changed on
## disk ([param there]) since it was [param was] and either not changed here ([param here]), or
## changed here in another way without [param mine_wins]. When it was changed in both, in
## different ways, says so in [param parts].
func _take_part(part: String, was: Dictionary, here: Dictionary, there: Dictionary, mine_wins: bool,
		merged: SpritePackLoader.ClipSource, disk: SpritePackLoader.ClipSource, parts: Array[String]) -> void:
	if _same(there.get(part), was.get(part)):
		return  # (not changed on disk: as it is here)
	if not _same(here.get(part), was.get(part)) and not _same(here.get(part), there.get(part)):
		parts.append(PART_WORDS[part])
		if mine_wins:
			return
	_copy_part(part, disk, merged)


## Takes how the frames are laid out on the picture ([constant LAYOUT_PARTS]) from disk into
## [param merged], all of it, if any of it was changed on disk ([param there]) since it was
## [param was]: one side's columns are never put with the other's first cell, as two layouts
## that each load could make one that does not. When it was changed here ([param here]) too, in
## another way, that is noted in [param parts] (and the files' layout is taken).
func _take_layout(was: Dictionary, here: Dictionary, there: Dictionary, merged: SpritePackLoader.ClipSource,
		disk: SpritePackLoader.ClipSource, parts: Array[String]) -> void:
	if not _differ(was, there, LAYOUT_PARTS):
		return  # (not changed on disk: as it is here)
	if _differ(was, here, LAYOUT_PARTS) and _differ(here, there, LAYOUT_PARTS):
		parts.append(PART_WORDS["frames"])
	for part: String in LAYOUT_PARTS:
		_copy_part(part, disk, merged)


## The clash, in words, if the frames of the animation [param key] (which keeps its picture; its
## character.json entry was [param was]) were laid out anew ([constant LAYOUT_PARTS]: columns,
## rows, first frame, frames used) on one side only ([param here] or [param there]) while what
## only fits the frames as they were laid out before changed on the other (see
## [method _no_longer_fits]); else "". That cannot be put with the other side's layout (see
## [method _merge_parts]).
static func _laid_out_anew(key: String, was: Dictionary, here: Dictionary, there: Dictionary) -> String:
	var layout_here := _differ(was, here, LAYOUT_PARTS)
	var layout_there := _differ(was, there, LAYOUT_PARTS)
	if layout_there and not layout_here:
		var lost := _no_longer_fits(was, there, here)
		if lost != "":
			return "%s: its frames were laid out anew on disk, while %s changed here" % [key, lost]
	if layout_here and not layout_there:
		var lost := _no_longer_fits(was, here, there)
		if lost != "":
			return "%s: its frames were laid out anew here, while %s changed on disk" % [key, lost]
	return ""


## What of an animation's frames that changed on one side ([param changed], its character.json
## entry; it was [param was]) no longer fits them, now that the other side laid them out anew
## ([param laid_out]), in words ("their times", "their feet", where the hand holds the rod, or
## more than one); "" if nothing. Frame times fit only the frames used as they were (a pause for
## the third cell, which may not be used now, or be another frame). The feet, and a hand on a
## fishing rod, are each one point in a frame's own pixels, so they still fit another first frame
## or other frames used, but not cells of another size (other columns or rows, or listed frames of
## other sizes: see [method _cell_size]).
static func _no_longer_fits(was: Dictionary, laid_out: Dictionary, changed: Dictionary) -> String:
	var lost := PackedStringArray()
	if _differ(was, changed, ["durations"]):
		lost.append("their times")
	if _differ(was, changed, ["anchor"]) and not _same(_cell_size(was), _cell_size(laid_out)):
		lost.append("their feet")
	if _differ(was, changed, ["grip"]) and not _same(_cell_size(was), _cell_size(laid_out)):
		lost.append("where the hand holds the rod")
	return " and ".join(lost)


## How big the cells an animation's frames are cut from are, by its character.json [param entry]:
## the sheet's columns and rows (its picture is the same on both sides here), or the width and
## height of each frame it lists ("frames").
static func _cell_size(entry: Dictionary) -> Array:
	if entry.get("frames") is Array:
		var sizes := []
		for frame: Variant in entry["frames"]:
			sizes.append((frame as Array).slice(2, 4) if frame is Array else frame)
		return sizes
	return [entry.get("columns", 1), entry.get("rows", 1)]


## True if [param a] and [param b] (character.json entries) say something different about any of
## [param parts].
static func _differ(a: Dictionary, b: Dictionary, parts: Array) -> bool:
	for part: String in parts:
		if not _same(a.get(part), b.get(part)):
			return true
	return false


## Copies what [param part] of an animation's character.json entry (see
## [method SpritePackLoader.ClipSource.to_manifest]) says from [param from] to [param to].
func _copy_part(part: String, from: SpritePackLoader.ClipSource, to: SpritePackLoader.ClipSource) -> void:
	match part:
		"file":
			to.file = from.file
		"folder":
			to.folder = from.folder
		"frames":
			to.rects = from.rects.duplicate()
		"columns":
			to.columns = from.columns
		"rows":
			to.rows = from.rows
		"start":
			to.start = from.start
		"count":
			to.count = from.count
		"durations":
			to.durations = from.durations.duplicate()
		"anchor":
			to.has_anchor = from.has_anchor
			to.anchor = from.anchor
		"grip":
			to.has_grip = from.has_grip
			to.grip = from.grip
		"fps":
			to.fps = from.fps
		"loop":
			to.loop = from.loop
		"name":
			to.display_name = from.display_name
		"scale":
			to.scale = from.scale


# ---- The picture ------------------------------------------------------------------------------

func _draw_canvas() -> void:
	var area := _canvas.size
	_canvas.draw_rect(Rect2(Vector2.ZERO, area), BACKGROUND.darkened(0.25))
	var src := _src()
	if src == null and _keys.is_empty() and _options != null and not _unreadable:
		_draw_hint(Labels.text("editor.no_animations"), area)
	if src == null or _frames.is_empty():
		return
	if _show_sheet.button_pressed and _sheet != null:
		_draw_whole_picture(src, area)
		return

	# One frame, as large as fits, with the floor line and the feet marked.
	var texture := _frames[clampi(_frame, 0, _frames.size() - 1)]
	_view_scale = minf(area.x * 0.9 / _frame_size.x, area.y * 0.9 / _frame_size.y)
	_view_offset = (area - _frame_size * _view_scale) / 2.0
	_canvas.draw_rect(Rect2(_view_offset, _frame_size * _view_scale), GRID_COLOR, false, 1.0)
	_canvas.draw_texture_rect(texture, Rect2(_view_offset, texture.get_size() * _view_scale), false)
	var feet := src.anchor if src.has_anchor else _auto_feet
	var at := _view_offset + feet * _view_scale
	_canvas.draw_line(Vector2(0.0, at.y), Vector2(area.x, at.y), GRID_COLOR, 1.0)
	_canvas.draw_line(at + Vector2(-12, 0), at + Vector2(12, 0), FEET_COLOR, 2.0)
	_canvas.draw_line(at + Vector2(0, -12), at + Vector2(0, 12), FEET_COLOR, 2.0)


## Writes [param text] across the middle of the picture's empty space (in an [param area] of
## that size).
func _draw_hint(text: String, area: Vector2) -> void:
	var font := _canvas.get_theme_default_font()
	var font_size := _canvas.get_theme_default_font_size()
	var width := area.x * 0.8
	var height := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_CENTER, width, font_size).y
	var top := (area.y - height) / 2.0 + font.get_ascent(font_size)
	_canvas.draw_multiline_string(font, Vector2(area.x * 0.1, top), text, HORIZONTAL_ALIGNMENT_CENTER, width,
		font_size, -1, Color(1.0, 1.0, 1.0, 0.7))


## The whole sheet with its grid, and the cells this animation uses picked out.
func _draw_whole_picture(src: SpritePackLoader.ClipSource, area: Vector2) -> void:
	var sheet_size := _sheet.get_size()
	var zoom := minf(area.x * 0.95 / sheet_size.x, area.y * 0.95 / sheet_size.y)
	var corner := (area - sheet_size * zoom) / 2.0
	_canvas.draw_texture_rect(_sheet, Rect2(corner, sheet_size * zoom), false)
	if not src.rects.is_empty():
		for i in range(src.rects.size()):
			var rect := Rect2(src.rects[i])
			var color := FEET_COLOR if i == _frame else USED_COLOR
			_canvas.draw_rect(Rect2(corner + rect.position * zoom, rect.size * zoom), color, false, 2.0)
		return
	var cell := Vector2(floorf(sheet_size.x / src.columns), floorf(sheet_size.y / src.rows)) * zoom
	for c in range(src.columns + 1):
		_canvas.draw_line(corner + Vector2(c * cell.x, 0.0), corner + Vector2(c * cell.x, src.rows * cell.y), GRID_COLOR, 1.0)
	for r in range(src.rows + 1):
		_canvas.draw_line(corner + Vector2(0.0, r * cell.y), corner + Vector2(src.columns * cell.x, r * cell.y), GRID_COLOR, 1.0)
	for i in range(_frames.size()):
		var index := src.start + i
		@warning_ignore("integer_division")
		var where := corner + Vector2((index % src.columns) * cell.x, (index / src.columns) * cell.y)
		var color := FEET_COLOR if i == _frame else USED_COLOR
		_canvas.draw_rect(Rect2(where + Vector2.ONE, cell - Vector2.ONE * 2.0), color, false, 2.0)


## A click on the picture puts the feet there (when "Set the feet myself" is ticked).
func _on_canvas_input(event: InputEvent) -> void:
	var button := event as InputEventMouseButton
	if button == null or not button.pressed or button.button_index != MOUSE_BUTTON_LEFT:
		return
	var src := _src()
	if src == null or _frames.is_empty() or _show_sheet.button_pressed or _unreadable:
		return
	if not src.has_anchor:
		_say("Tick \"Set the feet myself\" first, then click where the point between the feet is.")
		return
	_remember("")
	var pixel := (button.position - _view_offset) / _view_scale
	src.anchor = Vector2(roundf(pixel.x), roundf(pixel.y))
	_show_frame_details()
	_mark_dirty()
	_say("Feet of %s set to (%d, %d)." % [_key, int(src.anchor.x), int(src.anchor.y)])
	_canvas.queue_redraw()


# ---- Saving -------------------------------------------------------------------------------------

## Writes character.json, and puts aside the pictures of animations that were removed (see
## [method _left_behind]). What was changed in character.json since it was last read (written
## into it by hand, say) is taken in first, so it is not written over: see
## [method _take_in_first]. If some of it clashes with the changes here, nothing is
## saved. Returns false, and says why, if it was not saved.
func _save() -> bool:
	if _dir == "" or _options == null:
		return false
	if _unreadable:
		_say(_unreadable_message())
		return false
	if _disk_problem != "":
		_say(_disk_problem_message())
		return false
	var taken_in := _manifest_changed_on_disk()
	var unused: Array[String] = []
	if taken_in and not _take_in_first("Not saved", unused):
		return false  # (it has a mistake in it now, or clashes with the changes here, and says so)
	if _sources.is_empty():
		_say("A character needs at least one animation. Add one before saving.")
		return false
	# Start from the file as it was, so settings this tool does not show are kept.
	var data := _manifest.duplicate(true)
	if _options.display_name.strip_edges() != "":
		data["name"] = _options.display_name
	else:
		data.erase("name")  # (the menu then shows the folder's name, as the box did)
	data["height"] = _options.height
	data["facing"] = "left" if _options.facing < 0 else "right"
	data["pixelArt"] = _options.pixel_art
	data["fps"] = _options.fps
	var clips := {}
	for key: String in _sources.keys():
		clips[key] = (_sources[key] as SpritePackLoader.ClipSource).to_manifest()
	data["clips"] = clips

	var path := _dir.path_join(SpritePackLoader.MANIFEST_NAME)
	var problem := UserFiles.write_text(path, JSON.stringify(data, "  ") + "\n")
	if problem != "":
		_say(problem)
		return false
	_manifest = data
	var put_aside := _put_aside(_left_behind(clips))
	_base = _snapshot()
	_dirty = false
	if not put_aside.is_empty():
		_undo.clear()  # (going back would bring back animations whose pictures were moved)
	for state in _undo:
		state["dirty"] = true  # (going back to any of them is a change from what is saved now)
	_update_controls()

	# Load the character the way the app will, to catch any mistake straight away.
	var message := ""
	var check: Variant = SpritePackLoader.load_pack("check", _dir)
	if check is String:
		message = "Saved %s, but the app cannot load it yet: %s" % [_name_edit.text, check]
	else:
		(check as SpriteCharacter).close()
		message = "Saved %s. In the app: right-click a mate, Character > Reload characters." % path
	if not put_aside.is_empty():
		message += " Moved %s into %s, so the animations removed do not come back by their file names." % [
			", ".join(put_aside), SET_ASIDE]
	if taken_in:
		message += " What was changed on disk meanwhile is kept too%s." % _except(unused)
	_say(message)
	_saved_message = message
	saved.emit(_dir)
	return true


## True if what character.json says now (the settings, the animations, and everything else in
## it) differs from what it said when it was last read or saved, or it cannot be read now.
## What is in the pictures is not looked at: it changes nothing that is saved.
func _manifest_changed_on_disk() -> bool:
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	if described is String:
		return true
	var now := _snapshot_of(described["options"], described["sources"], false, _read_manifest_file())
	for part: String in ["options", "clips", "rest"]:
		if not _same(now[part], _base.get(part)):
			return true
	return false


## Before saving or adding pictures, takes in what was changed on disk since the files were last
## read or saved (character.json changed by hand, a picture dropped into the folder...), so it is
## not written over: each setting, each animation and each part of one comes from the side that
## changed it (see [method _merged_state]). That only goes ahead when nothing clashes: when both
## changed the same thing in different ways (or an animation removed here was changed on disk,
## one changed here is gone from the files, or one side gave an animation a new picture while the
## other changed what only fits its old one), nothing is taken in, and it says what clashes,
## starting with [param refused] ("Not saved", "Nothing added"). Undo is kept: each earlier step
## takes in what changed on disk too, so going back takes back only changes made here. What was
## taken in but is not used here (see [method _speeds_not_used]) is added to [param unused].
## Returns false, and says why, if it does not go ahead (character.json has a mistake in it now,
## or something clashes).
func _take_in_first(refused: String, unused: Array[String]) -> bool:
	var described: Variant = SpritePackLoader.describe_pack(_dir)
	if described is String:
		_disk_problem = described
		_say(_disk_problem_message())
		_update_controls()
		return false
	var disk: Dictionary = described["sources"]
	var now := _snapshot_of(described["options"], disk, true, _read_manifest_file())
	var clashes: Array[String] = []
	var merged := _merged_state(_state(), _base, now, disk, {}, clashes, false)
	if not clashes.is_empty():
		_say(_clash_message(refused, clashes))
		return false
	unused.append_array(_speeds_not_used(merged["sources"], _base, now))
	var history: Array[Dictionary] = []
	for state in _undo:
		var ignored: Array[String] = []  # (an earlier step may clash: the files win then)
		history.append(_merged_state(state, _base, now, disk, {}, ignored, true))
	_take_in(merged, described["options"], now)
	_undo = history
	_fill_choices()
	_fill_character_form()
	_fill_clip_list(_key)
	return true


## What to say when Save or Add pictures does not go ahead ([param refused] says which: "Not
## saved", "Nothing added") because what changed on disk [param clashes] (in words) with the
## changes here (see [method _take_in_first]). What to do comes first, so it shows on the one
## line the message has, and the clashes after it.
func _clash_message(refused: String, clashes: Array[String]) -> String:
	var reload := "press \"%s\" (%s tab) to take the files in first" % [Labels.text("studio.reload"), Labels.text("studio.tab_buddies")] \
			if embedded else "open the editor again to take the files in (that lets your changes go)"
	var what := ("Undo yours and save again, or %s." % reload) if refused == "Not saved" \
			else (reload.substr(0, 1).to_upper() + reload.substr(1) + ", or Undo yours.")
	return "%s: changes on disk clash with yours. %s Clashes: %s. Your changes and the files are as they were." % [
		refused, what, "; ".join(clashes)]


## The pictures and folders of frames in the character's folder that the app would turn back
## into animations that are not being saved: the app makes an animation of every picture
## character.json does not name (sleep.png is "sleep"), so without this a removed animation
## would come back, and a picture an animation stopped using would become a new one. They are
## put aside when the character is saved. [param clips] are the animations being saved; a
## picture one of them uses is never put aside, and nor is one that has nothing to do with
## what was changed here (a picture added from outside since, say). Of a folder that also holds
## a picture one of them uses, only its other pictures are put aside (see
## [method _unused_part]). Places are compared the way the system finds files: "frames/" is the
## folder "frames" (see [method SpritePackLoader.place_key]).
func _left_behind(clips: Dictionary) -> PackedStringArray:
	var used := _places_used(clips.values())
	var before: Dictionary = _base["clips"]
	var was_used := _places_used(before.values())  # what the animations used before
	var out := PackedStringArray()
	var seen := {}
	# (Only what is really in the folder, by its own name: entries in character.json can be
	# written in other ways.)
	for place in SpritePackLoader.list_files(_dir) + SpritePackLoader.list_dirs(_dir):
		var same := SpritePackLoader.place_key(place)
		if used.has(same) or seen.has(same):
			continue
		seen[same] = true
		var key := _found_as(place)
		if key == "" or clips.has(key):
			continue
		# One an animation used before, or named after an animation that was removed.
		if was_used.has(same) or before.has(key):
			out.append_array(_unused_part(place, used))
	return out


## The files and folders the character.json clip [param entries] use, as Dictionary keys in the
## form [method SpritePackLoader.place_key] gives. A folder whose every picture they use
## ("sheets/" holding only "sheets/walk.png") counts as used too, as the app does not find it as
## an animation of its own then; one with a picture more ("idle/" with f1, f2 and f3, when only
## "idle/f2.png" is used) does not (see [method SpritePackLoader.has_unclaimed_pictures]).
func _places_used(entries: Array) -> Dictionary:
	var used := {}
	for entry: Dictionary in entries:
		used[SpritePackLoader.place_key(_place_of(entry))] = true
	for place: String in used.keys():
		var folder := place.get_slice("/", 0)
		if place.contains("/") and not SpritePackLoader.has_unclaimed_pictures(_dir, folder, used):
			used[folder] = true
	return used


## What to put aside of [param place], a file or folder at the top of the character's folder:
## all of it, unless it is a folder that also holds a picture an animation being saved uses
## ([param used], see [method _places_used]). Then only the other pictures directly in it are
## put aside: the one used stays where its animation finds it, and the app no longer finds the
## folder as an animation of its own.
func _unused_part(place: String, used: Dictionary) -> PackedStringArray:
	var inside := SpritePackLoader.place_key(place) + "/"
	if not DirAccess.dir_exists_absolute(_dir.path_join(place)) \
			or not used.keys().any(func(other: String) -> bool: return other.begins_with(inside)):
		return PackedStringArray([place])
	var out := PackedStringArray()
	for file in SpritePackLoader.list_files(_dir.path_join(place)):
		if SpritePackLoader.is_image(file) and not used.has(SpritePackLoader.place_key(place.path_join(file))):
			out.append(place.path_join(file))
	return out


## The animation the app would make of [param place] (a file or folder at the top of the
## character's folder) if character.json did not name it, or "" if it would not make one.
func _found_as(place: String) -> String:
	if place == "" or place.contains("/") or place.contains("\\") or place.begins_with("."):
		return ""
	var path := _dir.path_join(place)
	if DirAccess.dir_exists_absolute(path):
		if place.begins_with("_"):
			return ""  # (the character's own working folders, such as _removed)
		for file in SpritePackLoader.list_files(path):
			if SpritePackLoader.is_image(file):
				return SpritePackLoader.normalise_key(place)[0]
		return ""
	if SpritePackLoader.is_image(place) and FileAccess.file_exists(path):
		return SpritePackLoader.normalise_key(place.get_basename())[0]
	return ""


## The file or folder a character.json clip entry uses.
static func _place_of(entry: Dictionary) -> String:
	return str(entry.get("folder", entry.get("file", "")))


## Moves [param places] (files and folders in the character's folder) into its
## [constant SET_ASIDE] folder, which the app does not look in. Nothing is deleted. Returns what
## was moved.
func _put_aside(places: PackedStringArray) -> PackedStringArray:
	var moved := PackedStringArray()
	if places.is_empty():
		return moved
	var aside := _dir.path_join(SET_ASIDE)
	for place in places:
		# (A picture from a folder, "idle/f1.png", goes into a folder of that name in there.)
		DirAccess.make_dir_recursive_absolute(aside.path_join(place).get_base_dir())
		var target := BuddyImporter._free_name(aside, place)
		if DirAccess.rename_absolute(_dir.path_join(place), target) != OK:
			continue
		moved.append(place)
		# Inside the project, Godot's note about the picture goes with it.
		var note := _dir.path_join(place + ".import")
		if FileAccess.file_exists(note):
			DirAccess.rename_absolute(note, target + ".import")
	return moved


## Asks Buddy Studio to show the export settings for this animation. The Export tab works from
## the saved files, so unsaved changes must be saved first.
func _request_export() -> void:
	if _dirty:
		_say("Save first: the Export tab works from the saved character, so it would not show your changes.")
		return
	export_requested.emit(_dir, _key)


# ---- Adding pictures ------------------------------------------------------------------------------

## Asks for pictures or GIFs to add to the character. With [param replace_selected], they become
## the pictures of the animation picked: one picture or GIF, or several pictures as its frames.
func _choose_pictures(replace_selected: bool) -> void:
	if _dir == "" or _unreadable or _disk_problem != "":
		return
	if replace_selected and _key == "":
		_say("Pick the animation to replace first.")
		return
	var title := Labels.text("studio.anim_replace") if replace_selected else Labels.text("studio.anim_add_pictures")
	StudioUI.pick(self, title, FileDialog.FILE_MODE_OPEN_FILES, StudioUI.buddy_file_filters(), func(paths: PackedStringArray) -> void:
		_add_pictures(paths, _key if replace_selected else ""))


## Copies [param paths] into the character's folder (GIFs become sprite sheets; with
## [param clip_key], they become that animation's pictures) and reads it again, keeping the
## changes not saved yet. Then picks what was added, and shows its new frames (even when the
## new picture has the name of the one it replaced). What was changed on disk meanwhile is taken
## in first, as Save takes it in (see [method _take_in_first]): if it clashes with the changes
## here, nothing is added, and it says to press Reload list first. Undo can take back adding
## them, and what was done before, unless that cannot be done safely (see
## [method _pictures_replaced]); then Undo starts again from here, and it says why. An old
## picture that a new one of another name takes the place of is moved into [constant SET_ASIDE],
## unless an animation here still uses it (renamed here, say, or borrowing it): it then stays (see
## [method _places_still_used]). One of the same name is moved there whatever uses it, and the new
## one takes its name; the other animations here that show the new one so are named (see
## [method _showing_new]). Only with [param clip_key] (Replace) does one of the same name that
## another animation uses only in the changes not saved yet stay theirs: the new picture then
## gets a name of its own (see [method BuddyImporter.add_files]). If an animation here has no
## picture all the same, that is said (see [method _lost_pictures]).
func _add_pictures(paths: PackedStringArray, clip_key: String) -> void:
	if _dir == "" or _unreadable or _disk_problem != "" or paths.is_empty():
		return
	var was := _base  # (to tell what lost its picture since, see _lost_pictures)
	var unused: Array[String] = []
	var outside := _manifest_changed_on_disk()
	if outside and not _take_in_first("Nothing added", unused):
		return  # (it has a mistake in it now, or clashes with the changes here, and says so)
	var before := _sources.keys()
	# Undo can take back adding them, and what was done before.
	var history: Array[Dictionary] = []
	history.assign(_undo)
	history.append(_state())
	var used := _pictures_used_by(history)
	var touched := _given_pictures(paths, clip_key)
	var result := BuddyImporter.add_files(_dir, paths, clip_key, _places_still_used(touched))
	if not result.ok:
		_say(result.error)
		return
	var replaced := _pictures_replaced(used, history)
	if not replaced.is_empty():
		history.clear()
	var settled: Array[String] = []
	if _dirty:
		# The animations given pictures count as changed on disk, whatever their files' names.
		_merge_from_disk(touched, settled)
	else:
		_open_character(_folders.find(_dir), _key)
	_keep_history(history)
	# Show the animation that was given new pictures, or the first one that is new.
	var added := clip_key
	if added == "":
		for key in _keys:
			if not before.has(key):
				added = key
				break
	if added != "" and added != _key:
		_select_clip(added)
	_say(_added_message(paths, clip_key, result, settled, replaced, outside, unused, _showing_new(result.set_aside, touched)))
	var lost := _lost_pictures(was)
	if not lost.is_empty():
		_say_lost(lost, _status.text)
	saved.emit(_dir)


## What to say once [param paths] were added (see [method _add_pictures]): what was added, the
## animations here [param showing] a new picture of the same name too (see
## [method _showing_new]; first, as the message has one line), what the importer noted
## ([param result]), what was [param settled] taking it in, the pictures [param replaced] that
## Undo cannot go back to, and, if the buddy's files were changed [param outside] Buddy Studio
## before, that this was taken in too, but not what is [param unused].
func _added_message(paths: PackedStringArray, clip_key: String, result: BuddyImporter.Result, settled: Array[String],
		replaced: PackedStringArray, outside: bool, unused: Array[String],
		showing: PackedStringArray = PackedStringArray()) -> String:
	var names := PackedStringArray()
	for path in paths:
		names.append(path.get_file())
	var message := "Added %s%s." % [", ".join(names), " to " + clip_key if clip_key != "" else ""]
	if not showing.is_empty():
		message += " " + _showing_note(showing)
	if not result.notes.is_empty():
		message += " " + " ".join(result.notes)
	if _one_frame_of_a_sheet():
		message += " It is shown as one frame. " + SHEET_HINT
	if outside:
		message += " The buddy's files were changed outside Buddy Studio meanwhile: that is taken in too%s, and Undo does not take it back." % _except(unused)
	if not settled.is_empty():
		message += " Some of what changed on disk clashed with your changes here, and was settled as the help page says: %s." % "; ".join(settled)
	if not replaced.is_empty():
		message += " Undo cannot go back before this, as adding %s replaced %s." % [
			"it" if paths.size() == 1 else "them", ", ".join(replaced)]
	return message


## What to add to a message saying what was taken in from disk when some of it, [param unused]
## (in words, see [method _speeds_not_used]), is not used: ", except ..." or "".
static func _except(unused: Array[String]) -> String:
	return "" if unused.is_empty() else ", except " + "; ".join(unused)


## The animations that adding [param paths] gives pictures to (clip key -> true):
## [param clip_key], or else the one each file is named after (as [method BuddyImporter.add_files]
## reads its name).
static func _given_pictures(paths: PackedStringArray, clip_key: String) -> Dictionary:
	var touched := {}
	if clip_key != "":
		touched[clip_key] = true
	else:
		for path in paths:
			touched[SpritePackLoader.normalise_key(path.get_file().get_basename())[0]] = true
	return touched


## The pictures and folders of frames the animations here use, as character.json names them,
## leaving out those of [param touched] (clip key -> true: the animations about to be given new
## pictures). Adding pictures leaves these where they are (see [method BuddyImporter.add_files]),
## so an animation renamed here, or one borrowing another's picture, keeps its picture even
## though the files do not say so yet: sleep renamed doze here keeps sleep.png when
## sleep_4x1.png is added for a new sleep.
func _places_still_used(touched: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	for key: String in _sources.keys():
		if not touched.has(key):
			var src: SpritePackLoader.ClipSource = _sources[key]
			out.append(src.folder if src.folder != "" else src.file)
	return out


## The animations here whose picture, or folder of frames, has gone from the character's folder
## since the files were [param was] (see [method _snapshot]), each with that picture: moved into
## [constant SET_ASIDE] by pictures added in another way (the Buddies tab, the inbox), say, or
## deleted outside the app. Saved as it is, such an animation would make a buddy the app cannot
## load, so it is said (see [method _say_lost]).
func _lost_pictures(was: Dictionary) -> PackedStringArray:
	var there := {}  # the places the animations then used whose pictures were there
	var clips: Dictionary = was.get("clips", {})
	var pictures: Dictionary = was.get("pictures", {})
	for key: String in clips.keys():
		var what: String = pictures.get(key, "-")
		if what != "-" and what != "":
			there[SpritePackLoader.place_key(_place_of(clips[key]))] = true
	var out := PackedStringArray()
	for key in _keys:
		var src: SpritePackLoader.ClipSource = _sources[key]
		var place := src.folder if src.folder != "" else src.file
		var path := _dir.path_join(place)
		if there.has(SpritePackLoader.place_key(place)) and not SpritePackLoader.file_exists(path) \
				and not DirAccess.dir_exists_absolute(path):
			out.append("%s (%s)" % [key, place])
	return out


## The animations here, other than those [param given] pictures (clip key -> true), that show a
## new picture now because one of the same name took the place of theirs: their picture, or one
## in their folder of frames, is among [param moved] (what adding moved into
## [constant SET_ASIDE], see [member BuddyImporter.Result.set_aside]) and is there again. (Replace
## gives the animation picked a new picture of a name of its own instead, when only changes not
## saved yet use the old one for another animation: see [method BuddyImporter.add_files].) Each
## with that picture, in words: "dance_perch (sit.png)".
func _showing_new(moved: PackedStringArray, given: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	for key in _keys:
		if given.has(key):
			continue
		var src: SpritePackLoader.ClipSource = _sources[key]
		var it := SpritePackLoader.place_key((src.folder if src.folder != "" else src.file).trim_suffix("/"))
		for place in moved:
			var other := SpritePackLoader.place_key(place)
			if (other == it or other.begins_with(it + "/")) and SpritePackLoader.file_exists(_dir.path_join(place)):
				out.append("%s (%s)" % [key, place])
				break
	return out


## What to say about the animations [param showing] (see [method _showing_new]): "" if none.
static func _showing_note(showing: PackedStringArray) -> String:
	if showing.is_empty():
		return ""
	return "Also showing the new picture now: %s." % ", ".join(showing)


## Says that the animations [param lost] (see [method _lost_pictures]) have no picture now, and
## what to do, before [param also] (another message that still matters, or "").
func _say_lost(lost: PackedStringArray, also: String) -> void:
	var message := "No picture now for %s: choose another before saving. %s not in the buddy's folder any more (a picture that gives way to a new one is moved into %s)." % [
		", ".join(lost), "It is" if lost.size() == 1 else "They are", SET_ASIDE]
	if also != "":
		message += " " + also
	_say(message)
	_lost_said = message


## What is in each picture and folder of frames that the states [param states] (see
## [method _state]) use, by its place in the "Picture" list (see [method _choice_of]), as the
## files are now (see [method _pictures_of]).
func _pictures_used_by(states: Array[Dictionary]) -> Dictionary:
	var out := {}
	for state in states:
		for src: SpritePackLoader.ClipSource in (state["sources"] as Dictionary).values():
			var place := _choice_of(src)
			if not out.has(place):
				out[place] = _pictures_of(src)
	return out


## The pictures and folders of frames that [param states] (see [method _state]) use, of
## [param used] (what was in them, see [method _pictures_used_by]), that have lost a picture or
## had another put in its place since. Adding pictures does that ([method BuddyImporter.add_files]
## moves the old ones into [constant SET_ASIDE]): a new picture of the same name takes the old
## one's place, and the old picture of an animation found by its file name, which character.json
## does not list, is moved aside (sleep.png, once sleep_4x1.png is added for sleep, as the app
## would otherwise go on finding the old one; unless the state being edited uses it, see
## [method _places_still_used]). Going back to one of those states would then show other pixels
## than it had, or name a picture that is not there, and saving it would make a buddy the app
## cannot load.
func _pictures_replaced(used: Dictionary, states: Array[Dictionary]) -> PackedStringArray:
	var now := _pictures_used_by(states)
	var out := PackedStringArray()
	for place: String in used.keys():
		var still := (now.get(place, "") as String).split(" ")
		for picture in (used[place] as String).split(" ", false):
			if picture != "-" and not still.has(picture):  # ("-": it was not there before either)
				out.append(place)
				break
	return out


## Once pictures added in another of Buddy Studio's tabs were taken in (see [method refresh]),
## gives Undo [param history] back (its earlier steps, and the state before the pictures were
## added) as [method _add_pictures] does, so it can take back adding them and what was done
## before; but only if [method _undo_survives] says that is safe. Otherwise Undo starts again
## from here. Returns what to say about that ("" if nothing).
func _keep_history_if_safe(history: Array[Dictionary], given: Dictionary, was: Dictionary,
		moved: PackedStringArray) -> String:
	var gone := _moved_from(history, moved)
	if _undo_survives(given, was, gone):
		_keep_history(history)
		return ""
	_keep_history([])
	if not gone.is_empty():
		return "Undo cannot go back before this, as adding pictures replaced %s (the old ones are in %s)." % [
			", ".join(gone), SET_ASIDE]
	if history.size() > 1 or (history.back() as Dictionary).get("dirty", false):
		return "Undo starts again from here, as the buddy's files were changed in other ways too."
	return ""


## True if Undo can be kept once pictures added in another tab were taken in (see
## [method _keep_history_if_safe]): the files, which were [param was] before (see
## [method _snapshot]) and are [member _base] now, changed only in the animations [param given]
## pictures (clip key -> true), and in the name adding pictures gives a buddy that had none (see
## [method _named_by_adding]), so going back to an earlier step takes back only changes made
## here and adding them; and none of the pictures the earlier steps use is [param gone] (see
## [method _moved_from]).
func _undo_survives(given: Dictionary, was: Dictionary, gone: PackedStringArray) -> bool:
	if not gone.is_empty() or was.is_empty():
		return false
	if not _same(_base.get("options"), _named_by_adding(was.get("options", {}))):
		return false
	if not _same(_base.get("rest"), was.get("rest")):
		return false
	var before: Dictionary = was.get("clips", {})
	var now: Dictionary = _base.get("clips", {})
	for key: String in before.keys() + now.keys():
		if not given.has(key) and not _same(now.get(key), before.get(key)):
			return false
	return true


## The character's own settings [param options] (see [method _options_entry]: as they were
## before pictures were added to it), with the name adding pictures writes into character.json
## when it names none ([method BuddyImporter.add_files] names the buddy after its folder then:
## "tab-doze" is "Tab Doze"). Adding pictures here keeps Undo across that too.
func _named_by_adding(options: Dictionary) -> Dictionary:
	var named := options.duplicate()
	if str(named.get("name", "")).strip_edges() == "":
		named["name"] = BuddyImporter.pretty(_dir.trim_suffix("/").get_file())
	return named


## The pictures and folders of frames that [param states] (see [method _state]) use, by their
## place in the "Picture" list (see [method _choice_of]), that are among [param moved] (places
## in the character's folder that adding pictures moved into [constant SET_ASIDE], see
## [member BuddyImporter.Result.set_aside]), are inside a folder among them, or are a folder
## that one of them was in: going back to such a state would show other pixels than it had, or
## name a picture that is not there.
func _moved_from(states: Array[Dictionary], moved: PackedStringArray) -> PackedStringArray:
	var out := PackedStringArray()
	for state in states:
		for src: SpritePackLoader.ClipSource in (state["sources"] as Dictionary).values():
			var place := _choice_of(src)
			var it := SpritePackLoader.place_key(place.trim_suffix("/"))
			for gone in moved:
				var key := SpritePackLoader.place_key(gone)
				if (key == it or it.begins_with(key + "/") or key.begins_with(it + "/")) and not out.has(place):
					out.append(place)
	return out


## Gives Undo [param history] back (earlier states, see [method _state]) once pictures were added
## here without replacing any those states use (see [method _pictures_replaced]), so it can take
## back adding them, and what was done before. The files have the new pictures now, so going
## back to any of those states is a change not saved yet. An empty [param history] clears Undo.
func _keep_history(history: Array[Dictionary]) -> void:
	for state in history:
		state["dirty"] = true
	_undo = history
	while _undo.size() > UNDO_LIMIT:
		_undo.pop_front()
	_last_change = ""
	_update_controls()
