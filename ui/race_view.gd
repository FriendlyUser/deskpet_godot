class_name RaceView
extends Control
## The mates' race: a window (inside a room, a layer over it) with an oval track seen from above,
## zoomed right out, and the mates running round it. Opened from a mate's menu ("Race the
## mates..."); shows a [MateRace].
##
## [b]Picking the racers.[/b] A card over the track lists every mate on the desktop, each with a
## tick (all ticked to begin with, up to [constant MateRace.MOST]), and how many laps. "Start the
## race" starts it; at the end, "Race again" brings the card back.
##
## [b]Drawing, lightly.[/b] Three layers. The track (grass, asphalt, red and white kerbs, lane lines
## and a chequered start line, all drawn in code; nothing else, and no cars, as the mates run on
## foot) is drawn once, and again only when the window changes size. The racers are drawn small, each
## with its own walking clip (or, for a buddy drawn in code, its walking pose), and only while
## the race runs; once it is over nothing moves and nothing is drawn. Each wears its mate's hat
## ([HatArt]), and has its name tag a little above its head, drawn over all the racers (see
## [method draw_racers]); a colour variant is shown on the desktop only. The standings and the lap
## are labels, changed only when they change. While a race runs (and nothing else moves) the app
## draws [constant RACE_FPS] frames a second: a picture buddy's own walking clip runs at about 10.
## (The track is a picture drawn once: see [TrackLayer].)

## The player closed the race.
signal close_requested

const GRASS := Color("#5fa55a")
const GRASS_DARK := Color("#4c9150")
const ASPHALT := Color("#4b4f55")
const ASPHALT_EDGE := Color("#3c4046")
const KERB_RED := Color("#e8574a")
const KERB_WHITE := Color("#f4efe4")
const LINE := Color(1, 1, 1, 0.3)
## How wide the asphalt is, each side of the middle of the lanes, in the track's box.
const TRACK_HALF := 0.12
const KERB := 0.022
## How many points go round the oval (its outline, and twice the lane lines' dashes).
const DASHES := 120
## How tall a racer is drawn, in the track's box.
const RACER_HEIGHT := 0.2
## How far a racer's name tag's dark box reaches below its line of text, in pixels.
const TAG_BELOW := 4.0
## The track's box: x from -BOX_X to BOX_X, y from BOX_TOP to BOX_BOTTOM.
const BOX_X := 1.12
const BOX_TOP := -0.56
const BOX_BOTTOM := 0.56
## How many frames a second the app draws while only the race moves.
const RACE_FPS := 15
## The laps a race can be.
const LAP_CHOICES := [1, 3, 5]

## The app (its mates, their characters and settings).
var app: BuddyDesktopApp
## The race on now, or the one just run, or null before the first.
var race: MateRace
## Times the racers were drawn (for tests).
var racer_draws := 0

var _track: TrackLayer
var _racers: RacerLayer
var _picker: PanelContainer
var _ticks: Array[CheckBox] = []
var _tick_stages: Array[MateStage] = []
var _laps: OptionButton
var _start: Button
var _need: Label
var _hud: VBoxContainer
var _lap_label: Label
var _standing_labels: Array[Label] = []
var _shown_standings := ""
var _countdown: Label
var _results: PanelContainer
var _results_text: Label
var _characters := {}  # character id -> CharacterBase
var _hats := {}  # the brain of a mate that races -> the hat it wears ("" for none: see MateView.set_look)
var _kept_hats := {}  # the brain of a mate that races -> its hat as last worked out (HatArt.Kept)
var _frame := CharacterFrame.new()
var _shapes := ShapeBatch.new()


## The track, drawn once.
## It is drawn once into a picture of its own (a [SubViewport] drawn only when asked), and the
## window shows that picture: on each frame of the race the window then has one picture to put on
## the screen for the track, not its hundreds of kerb blocks and lane dashes.
class TrackLayer:
	extends Control
	var view: RaceView
	var bake: SubViewport
	var painter: TrackPainter
	## Times the track was drawn (for tests).
	var bakes := 0

	class TrackPainter:
		extends Control
		var view: RaceView

		func _draw() -> void:
			view.draw_track(self)

	func _ready() -> void:
		bake = SubViewport.new()
		bake.transparent_bg = false
		bake.render_target_update_mode = SubViewport.UPDATE_DISABLED
		painter = TrackPainter.new()
		painter.view = view
		bake.add_child(painter)
		add_child(bake)

	## Draws the track into its picture again, at the window's size now.
	func rebake() -> void:
		var wanted := Vector2i(maxi(1, ceili(view.size.x)), maxi(1, ceili(view.size.y)))
		bake.size = wanted
		painter.size = Vector2(wanted)
		painter.queue_redraw()
		bake.render_target_update_mode = SubViewport.UPDATE_ONCE
		bakes += 1
		queue_redraw()

	func _draw() -> void:
		draw_texture(bake.get_texture(), Vector2.ZERO)


## The racers, drawn each frame while the race runs.
class RacerLayer:
	extends Control
	var view: RaceView

	func _draw() -> void:
		view.draw_racers(self)


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = StudioUI.make_theme(Platform.is_mobile())
	_track = TrackLayer.new()
	_track.view = self
	_racers = RacerLayer.new()
	_racers.view = self
	for layer: Control in [_track, _racers]:
		layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(layer)
	_build_hud()
	_build_picker()
	_build_results()
	resized.connect(func() -> void:
		_track.rebake()
		_racers.queue_redraw())
	set_process(false)


## Sets the view up for [param owner_app]'s mates. Call before adding it to the tree.
func setup(owner_app: BuddyDesktopApp) -> void:
	app = owner_app


# ---- The parts of the window ----------------------------------------------------------

func _build_hud() -> void:
	_hud = VBoxContainer.new()
	_hud.position = Vector2(12, 10)
	_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hud)
	_lap_label = StudioUI.heading("")
	_hud.add_child(_lap_label)
	for i in range(MateRace.MOST):
		var l := StudioUI.label("")
		_standing_labels.append(l)
		_hud.add_child(l)
	_countdown = Label.new()
	_countdown.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_countdown.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_countdown.grow_vertical = Control.GROW_DIRECTION_BOTH
	_countdown.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_countdown.add_theme_font_size_override("font_size", 72)
	_countdown.add_theme_color_override("font_color", Color.WHITE)
	_countdown.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
	_countdown.add_theme_constant_override("outline_size", 10)
	_countdown.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_countdown)
	_hud.visible = false
	_countdown.visible = false


## The card for picking the racers: a tick for every mate on the desktop, the laps, Start.
func _build_picker() -> void:
	_picker = _centred_card()
	var box: VBoxContainer = _picker.get_child(0)
	box.add_child(StudioUI.heading(Labels.text("race.pick")))
	var picked := 0
	for stage in app.stages if app != null else []:
		if stage.brain == null or stage.character == null:
			continue
		var tick := StudioUI.check(stage.character.display_name, picked < MateRace.MOST)
		tick.toggled.connect(func(_on: bool) -> void: _check_ticks())
		picked += 1
		_ticks.append(tick)
		_tick_stages.append(stage)
		box.add_child(tick)
	var laps_row := HBoxContainer.new()
	laps_row.add_child(StudioUI.label(Labels.text("race.laps")))
	_laps = StudioUI.options(LAP_CHOICES.map(func(n: int) -> String: return str(n)))
	_laps.select(LAP_CHOICES.find(3))
	laps_row.add_child(_laps)
	box.add_child(laps_row)
	_need = StudioUI.note("")
	box.add_child(_need)
	var buttons := StudioUI.button_row(box)
	_start = StudioUI.button(Labels.text("race.start"), start_race)
	buttons.add_child(_start)
	buttons.add_child(StudioUI.button(Labels.text("race.close"), func() -> void: close_requested.emit()))
	_check_ticks()


func _build_results() -> void:
	_results = _centred_card()
	# At the top, in the middle: the finishers stand just past the line, at the bottom.
	_results.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_results.grow_vertical = Control.GROW_DIRECTION_END
	_results.offset_top = 10
	_results.offset_bottom = 10
	var box: VBoxContainer = _results.get_child(0)
	_results_text = StudioUI.heading("")
	_results_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_results_text)
	var buttons := StudioUI.button_row(box)
	buttons.add_child(StudioUI.button(Labels.text("race.again"), show_picker))
	buttons.add_child(StudioUI.button(Labels.text("race.close"), func() -> void: close_requested.emit()))
	_results.visible = false


func _centred_card() -> PanelContainer:
	var panel := PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(StudioUI.PANEL, 0.94)
	style.set_corner_radius_all(10)
	style.set_content_margin_all(14)
	style.border_color = Color(1.0, 0.82, 0.4)
	style.set_border_width_all(2)
	panel.add_theme_stylebox_override("panel", style)
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	var box := VBoxContainer.new()
	panel.add_child(box)
	add_child(panel)
	return panel


func _check_ticks() -> void:
	var n := picked_stages().size()
	_start.disabled = n == 0 or n > MateRace.MOST
	_need.text = Labels.text("race.need") if n == 0 else Labels.text("race.too_many", {"most": MateRace.MOST}) if n > MateRace.MOST else ""
	_need.visible = _need.text != ""


## The mates ticked on the card.
func picked_stages() -> Array[MateStage]:
	var out: Array[MateStage] = []
	for i in range(_ticks.size()):
		if _ticks[i].button_pressed and is_instance_valid(_tick_stages[i]) and _tick_stages[i].brain != null:
			out.append(_tick_stages[i])
	return out


## Ticks only the mates in [param stages] (for tests and the command line).
func pick(stages: Array[MateStage]) -> void:
	for i in range(_ticks.size()):
		_ticks[i].button_pressed = stages.has(_tick_stages[i])
	_check_ticks()


# ---- The race ---------------------------------------------------------------------------

## Starts a race with the mates ticked on the card. Returns false (and does nothing) if none is.
func start_race() -> bool:
	var stages := picked_stages()
	if stages.is_empty() or stages.size() > MateRace.MOST:
		return false
	stop_race()
	var entries: Array = []
	_characters.clear()
	_hats.clear()
	_kept_hats.clear()
	for stage in stages:
		entries.append([stage.character.id, stage.character.display_name, stage.brain])
		_characters[stage.character.id] = stage.character
		_hats[stage.brain] = stage.view.hat
		_kept_hats[stage.brain] = HatArt.Kept.new()
		# The walking clip is read now, in the background, while the countdown runs.
		stage.character.prepare("walk")
	race = MateRace.new(entries, LAP_CHOICES[maxi(0, _laps.selected)])
	race.finished.connect(_on_finished)
	_picker.visible = false
	_results.visible = false
	_hud.visible = true
	_shown_standings = ""
	set_process(true)
	_update_hud()
	_racers.queue_redraw()
	Log.info("Race: %d mates, %d laps" % [entries.size(), race.laps])
	return true


## Stops the race on now, if there is one (the window is closing).
func stop_race() -> void:
	if race != null and race.running():
		race.stop()
	set_process(false)


## Brings back the card for picking the racers.
func show_picker() -> void:
	stop_race()
	_results.visible = false
	_hud.visible = false
	_countdown.visible = false
	_picker.visible = true
	_racers.queue_redraw()


## True while a race runs (the app then draws at the racers' pace).
func racing() -> bool:
	return race != null and race.running()


func _process(delta: float) -> void:
	if race == null or not race.running():
		set_process(false)
		return
	race.update(delta)
	_update_hud()
	_racers.queue_redraw()


func _update_hud() -> void:
	var count := race.countdown()
	_countdown.visible = race.phase == MateRace.Phase.COUNTDOWN or (race.race_time() < 0.8 and race.running())
	_countdown.text = str(count) if count > 0 else Labels.text("race.go")
	_lap_label.text = Labels.text("race.lap", {"lap": race.lap(), "laps": race.laps})
	var order := race.standings()
	var names := PackedStringArray()
	for racer in order:
		names.append(racer.name)
	var key := "|".join(names)
	if key == _shown_standings:
		return
	_shown_standings = key
	for i in range(_standing_labels.size()):
		_standing_labels[i].visible = i < order.size()
		if i < order.size():
			_standing_labels[i].text = Labels.text("race.place", {"place": i + 1, "name": order[i].name})


func _on_finished() -> void:
	_update_hud()
	_countdown.visible = false
	# (The standings, top left, show where every racer came; the card says who won.)
	var winner: MateRace.Racer = race.results[0] if not race.results.is_empty() else null
	if winner != null:
		_results_text.text = Labels.text("race.winner", {"name": winner.name})
		var stage := app.stage_of(winner.brain) if app != null and winner.brain != null else null
		if stage != null:
			stage.view.announce(Labels.text("race.title"), Labels.text("race.winner", {"name": winner.name}))
	_results.visible = true
	_racers.queue_redraw()
	set_process(false)
	Log.info("Race over: %s won" % (winner.name if winner != null else "nobody"))


# ---- Drawing ------------------------------------------------------------------------------

## How the track's box fits the window: the scale (pixels per unit) and where its middle is.
func _fit() -> Array:
	var room := size
	var scale := minf(room.x / (2.0 * BOX_X), room.y / (BOX_BOTTOM - BOX_TOP))
	var middle := Vector2(room.x / 2.0, room.y / 2.0 - (BOX_BOTTOM + BOX_TOP) / 2.0 * scale)
	return [scale, middle]


## Where [param point] in the track's box is in the window.
func to_window(point: Vector2) -> Vector2:
	var fit := _fit()
	return fit[1] + point * float(fit[0])


## Draws the grass, the track, its kerbs, lane lines and start line.
func draw_track(canvas: CanvasItem) -> void:
	var fit := _fit()
	var s: float = fit[0]
	var mid: Vector2 = fit[1]
	canvas.draw_rect(Rect2(Vector2.ZERO, size), GRASS)
	# The asphalt with a kerb along each edge, and the infield a shade darker inside it.
	var outer := MateRace.RADIUS + TRACK_HALF
	var inner := MateRace.RADIUS - TRACK_HALF
	canvas.draw_colored_polygon(_oval(mid, s, outer + KERB), ASPHALT_EDGE)
	_kerb(canvas, mid, s, outer, KERB)
	canvas.draw_colored_polygon(_oval(mid, s, outer), ASPHALT)
	_kerb(canvas, mid, s, inner - KERB, KERB)
	canvas.draw_colored_polygon(_oval(mid, s, inner - KERB), GRASS_DARK)
	# Lane lines, dashed.
	for lane in range(1, MateRace.MOST):
		var radius := MateRace.RADIUS + (lane - MateRace.MOST * 0.5) * MateRace.LANE_GAP
		for i in range(0, DASHES, 2):
			canvas.draw_line(mid + MateRace.path_point(float(i) / DASHES, radius) * s,
				mid + MateRace.path_point(float(i + 1) / DASHES, radius) * s, LINE, maxf(1.0, s * 0.004))
	# The start line: a chequered band across the bottom straight, in its middle.
	var squares := 8
	var across := TRACK_HALF * 2.0 / squares
	for i in range(squares):
		for j in range(2):
			var y := MateRace.RADIUS - TRACK_HALF + i * across
			var x := (j - 1) * across
			var colour := Color.WHITE if (i + j) % 2 == 0 else Color(0.12, 0.12, 0.14)
			canvas.draw_rect(Rect2(mid + Vector2(x, y) * s, Vector2(across, across) * s), colour)


## Draws every racer, back to front (the ones higher on the screen first), and then, over them
## all, each one's small name tag and its place.
func draw_racers(canvas: CanvasItem) -> void:
	if race == null or _picker.visible:
		return
	racer_draws += 1
	var fit := _fit()
	var s: float = fit[0]
	var mid: Vector2 = fit[1]
	var h := RACER_HEIGHT * s
	var order := race.racers.duplicate()
	order.sort_custom(func(a: MateRace.Racer, b: MateRace.Racer) -> bool:
		return MateRace.point_at(a.distance, a.lane).y < MateRace.point_at(b.distance, b.lane).y)
	var font := ThemeDB.fallback_font
	var tag_size := clampi(roundi(h * 0.22), 9, 16)
	for racer: MateRace.Racer in order:
		var character: CharacterBase = _characters.get(racer.character_id)
		if character == null:
			continue
		var feet := mid + MateRace.point_at(racer.distance, racer.lane) * s
		var moving := race.phase == MateRace.Phase.RACING and not racer.done()
		var body := BodyPose.identity()
		_fill_frame(character, racer, moving, body, h)
		var heading := MateRace.heading_at(racer.distance)
		MateRenderer.draw_character(canvas, character, h, feet, body, heading, _frame, _shapes)
		var hat: String = _hats.get(racer.brain, "")
		var spot := character.hat_spot(_frame) if hat != "" else Vector4(NAN, NAN, NAN, NAN)
		if spot.is_finite():
			HatArt.add_kept(_shapes, hat, spot.z * h, MateRenderer.character_transform(character, h, feet, body, heading)
				* HatArt.place(spot, h, character.natural_facing, character.hat_turn(_frame)), _kept_hats[racer.brain])
		_shapes.draw_on(canvas)
	# Then the name tags, over all the racers and their hats, so that no racer or hat in front of
	# another (a witch's hat a lane away, say) hides its name. Each goes a little above its racer's
	# head, wherever its hat reaches: a tall hat of its own reaches up through it, so the tag is written
	# across the middle of a witch's hat, which shows through its dark box. (Lifted above the hat, a tag
	# in an inner lane went up into the line of the tag of a racer beside it, in an outer lane with no
	# room above; pressed against the top of the window, the tags of racers side by side on the far
	# straight were all written on one line. A lane apart on a straight, as the racers are, they never
	# meet; side by side on a bend, they overlap.)
	for racer: MateRace.Racer in order:
		if _characters.get(racer.character_id) == null:
			continue
		var feet := mid + MateRace.point_at(racer.distance, racer.lane) * s
		var tag := ("%d. " % racer.place if racer.done() else "") + racer.name
		var width := font.get_string_size(tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tag_size).x
		_draw_tag(canvas, Vector2(feet.x - width / 2.0, feet.y - h * 1.08), tag, width, tag_size, font)


# Writes a racer's name tag, [param tag] ([param width] pixels long in [param font] at
# [param tag_size]), on a dark box, with its line of text starting [param at].
func _draw_tag(canvas: CanvasItem, at: Vector2, tag: String, width: float, tag_size: int, font: Font) -> void:
	# (The same as canvas.draw_rect and canvas.draw_string, without their check that this is inside
	# _draw(), so a test can draw the racers without a screen, as it can each racer and its hat.)
	RenderingServer.canvas_item_add_rect(canvas.get_canvas_item(), Rect2(at + Vector2(-3, -tag_size),
		Vector2(width + 6, tag_size + TAG_BELOW)), Color(0, 0, 0, 0.45))
	font.draw_string(canvas.get_canvas_item(), at, tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tag_size, Color.WHITE)


## The pose of a racer now: its walking clip while it runs (a buddy drawn in code swings its
## arms and legs as it does walking on the desktop), standing once it has finished.
func _fill_frame(character: CharacterBase, racer: MateRace.Racer, moving: bool, body: BodyPose, h: float) -> void:
	var t := race.clock + racer.lane * 0.37
	_frame.clip = "walk" if moving else "idle"
	_frame.clip_time = t * 1.6  # (they run: their walking clip goes faster)
	_frame.time = t
	_frame.height = h
	_frame.limbs = LimbPose.rest()
	if not moving:
		return
	var s := sin(t * 1.9 * 1.6 * TAU)
	if character.is_rigged:
		body.y = 0.03 * absf(s)
		_frame.limbs.leg_l = 3.0 + 14.0 * maxf(0.0, s)
		_frame.limbs.lift_l = 0.6 * maxf(0.0, s)
		_frame.limbs.leg_r = 3.0 + 14.0 * maxf(0.0, -s)
		_frame.limbs.lift_r = 0.6 * maxf(0.0, -s)
		_frame.limbs.arm_l = 18.0 + 20.0 * s
		_frame.limbs.arm_r = 18.0 - 20.0 * s
		_frame.limbs.elbow_l = 40.0
		_frame.limbs.elbow_r = 40.0
	elif not character.has_clip("walk"):
		# No walking clip: the still picture waddles, as it does walking on the desktop.
		body.lean = 7.0 * s
		body.y = 0.04 * absf(s)


## The points round the oval whose ends have radius [param radius] (see [method MateRace.path_point]).
static func _oval(mid: Vector2, s: float, radius: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in range(DASHES):
		points.append(mid + MateRace.path_point(float(i) / DASHES, radius) * s)
	return points


## Red and white blocks round the oval whose ends have radius [param radius], [param width] wide,
## outwards.
static func _kerb(canvas: CanvasItem, mid: Vector2, s: float, radius: float, width: float) -> void:
	var blocks := 80
	for i in range(blocks):
		var f0 := float(i) / blocks
		var f1 := float(i + 1) / blocks
		var quad := PackedVector2Array([
			mid + MateRace.path_point(f0, radius) * s,
			mid + MateRace.path_point(f1, radius) * s,
			mid + MateRace.path_point(f1, radius + width) * s,
			mid + MateRace.path_point(f0, radius + width) * s,
		])
		canvas.draw_colored_polygon(quad, KERB_RED if i % 2 == 0 else KERB_WHITE)
