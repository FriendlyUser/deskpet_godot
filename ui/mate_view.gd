class_name MateView
extends Node2D
## The drawing surface inside a mate's window. [method _draw] paints the shadow, the character
## and the particles from what the [MateBrain] worked out. The [MateStage] asks for that
## ([method CanvasItem.queue_redraw]) only when the mate would look different from what is on
## screen: see [method picture] and [MatePicture].
##
## [b]Its look.[/b] A mate can wear a hat ([HatArt]) and be shown in a colour variant
## ([ColourVariants]): see [method set_look]. The hat is shapes like the shadow's, put on the head
## where it is in each frame ([method CharacterBase.hat_spot]) with the body's own transform. A buddy
## drawn in code is recoloured as it is painted; a picture buddy's picture is drawn through the
## variant's shader on a canvas item of its own, with the shadow and the toys behind it on another,
## both drawn before this node's own drawing (see [method _draw]): the hat, sparkles and everything
## else in front are never recoloured.

## The brain whose mate is drawn.
var brain: MateBrain
## The character to draw.
var character: CharacterBase
## Character height in pixels.
var character_height := 150.0
## Where the window's top-left corner is on the screen, in pixels. The brain works in screen
## pixels, so this is subtracted to get positions inside the window.
var origin := Vector2.ZERO
## True when the window follows the mate about (on the desktop). The feet are then drawn on a
## whole pixel of the window, which moves by whole pixels too: a mate walking along looks the
## same inside its window from one frame to the next, and need not be drawn again for that.
var whole_pixels := false

## A game of hide and seek going on, or null. Its bushes are always in front of the mates: the
## ones that cover this mate are drawn over it here too (see [HideAndSeekView]).
var game: HideAndSeek
## This mate's fishing, or null. The rod in its hand, and the parts of the line and the float that
## are inside this window, are drawn here (the pond's own window draws the rest: see [FishingView]).
var fishing: Fishing
## The catch it held up in its hands when it was last drawn (see [member Fishing.carrying]), or
## null: what the desktop tour checks.
var drawn_catch: FishingCatch
## This mate's timer or focus session, or null ([Timers] sets it): its chip ([TimerChip]) is drawn
## above the mate's head while no note shows there.
var timer: Timers.Countdown

## How long (milliseconds) the timer's chip may go on showing a time gone by, waiting for the mate
## to be drawn anyway, before it is drawn for itself (see [member MatePicture.soon]).
const CHIP_WAIT_MS := 900

## The most lines a note's text is broken into (see [method announce]).
const NOTE_LINES := 3
## How much further (in character heights) a hat may reach from the middle of the body than from
## where it usually sits (see [method hat_reach]): in some of a buddy's pictures its head is higher
## than it usually is (Twiga's, up on her hind legs to walk, by 0.15; Biscuit's bobs up by 0.1 as he
## stands about), a wide hat (the bow) reaches further out at its sides than at its top, and the body
## stretches as it flips and leans when it is poked. (More than 0.24: with any hat, the window then
## reaches below the shadow, as [method MateStage._apply_layout] takes it to. At 0.24, a hat that
## reaches no higher than the head would leave the window ending at the shadow.)
const HAT_SLACK := 0.25
## About how far the top of a swaying hat moves for each height its middle is behind its place by
## ([member HatSway.lag]): its base moves by [constant HatSway.SLIDES] of that and its top by as
## much more than its middle.
const HAT_TOP_SWAYS := 2.0 - HatSway.SLIDES
## How high above the feet (in character heights) the middle of the body is while a hat turned with
## it can still point straight up: in a somersault off the trampoline with a hop on top, up to 1.2
## heights while the mate is turned less than a sixth of the way over. (Further over, the middle goes
## a little higher, but the hat, whose far points are within an eighth of a turn of the way its head
## points, no longer points straight up.) The hat then reaches [method hat_reach] above it: room the
## window leaves (see [method MateStage._apply_layout]).
const TURNED_MIDDLE := 1.2

## The hat the mate wears ([constant HatArt.HATS]; "" for none) and the colour variant it is shown
## in ([constant ColourVariants.VARIANTS]; "" for its own colours): see [method set_look].
var hat := ""
var colour := ""
## The part of the window (in its pixels) that a swaying hat stays inside ([HatSway]): the window
## itself for a mate with a window of its own, which the [MateStage] says; no area for anywhere (a
## mate in a room).
var hat_limits := Rect2()

var _frame := CharacterFrame.new()
# The shapes of one drawing, collected so they are drawn together (see _draw).
var _shapes := ShapeBatch.new()
# The hat, as it was last worked out (see _add_hat).
var _kept_hat := HatArt.Kept.new()
# How the hat is moving on the head (see HatSway and _move_hat), and what that was last worked out
# from: whose head (the brain's id; a view can be given another mate), when by its clock, where the
# hat's place on the head was on the screen then, in pixels (NAN for nowhere), and its spot.
var _sway := HatSway.new()
var _sway_of := 0
var _sway_time := 0.0
var _sway_head := Vector2(NAN, NAN)
var _sway_spot := Vector4(NAN, NAN, NAN, NAN)

# A note shown above the mate for a few seconds (see announce()).
var _note_title := ""
var _note_text := ""
var _note_left := 0.0
var _note_age := 0.0
var _note_box: StyleBoxFlat
# The timer's chip last drawn ([member Timers.Countdown.serial]; -1 for none), and since when
# (milliseconds) the chip has said something newer (-1 while it has not).
var _chip_drawn := -1
var _chip_behind_since := -1

# The look (hat and colour) as one number, for the picture's key (see picture()).
var _look_key := 0
# The colour variant as it applies to the character, or null for its own colours.
var _look: ColourVariants.Look = null
# A picture buddy in a colour variant is drawn on two canvas items of its own, children of this
# node's, drawn before it (see _draw): the toys behind it and its shadow, then the picture through
# the variant's shader. Invalid when not needed (see _update_layers).
var _back_item := RID()
var _picture_item := RID()


## Shows a little note above the mate for [param seconds]: [param title] small and gold (such
## as "Achievement unlocked"), [param text] below it. A new note replaces the last.
func announce(title: String, text: String, seconds: float = 5.0) -> void:
	_note_title = title
	_note_text = text
	_note_left = seconds
	_note_age = 0.0
	queue_redraw()


## True while a note is showing.
func announcing() -> bool:
	return _note_left > 0.0


## Fades out the note that is showing, if there is one.
func dismiss_note() -> void:
	if _note_left > 0.5:
		_note_left = 0.5


## Shows the note [param other] shows, as far on as it is there, or none if it shows none: for a
## mate that moves into this view's window (see [method MateStage.take_over_from]).
func copy_note_from(other: MateView) -> void:
	_note_title = other._note_title
	_note_text = other._note_text
	_note_left = maxf(0.0, other._note_left)
	_note_age = other._note_age
	queue_redraw()


func _process(delta: float) -> void:
	if _note_left > 0.0:
		_note_left -= delta
		_note_age += delta


## Picks smooth or pixel-sharp scaling to suit the character's artwork.
func use_character(new_character: CharacterBase) -> void:
	character = new_character
	if character.pixel_art:
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	else:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_settle_hat()
	_update_layers()
	queue_redraw()


## Puts [param new_hat] on the mate ([constant HatArt.HATS], "" for none) and shows it in the colour
## variant [param new_colour] ([constant ColourVariants.VARIANTS], "" for its own colours). One it
## does not know counts as none. Drawn again straight away (the look is in [method picture]'s key).
func set_look(new_hat: String, new_colour: String) -> void:
	hat = new_hat if HatArt.is_known(new_hat) else ""
	colour = new_colour if ColourVariants.is_known(new_colour) else ""
	_look_key = (HatArt.HATS.find(hat) + 1) * 256 + ColourVariants.VARIANTS.find(colour) + 1
	_settle_hat()
	_update_layers()
	queue_redraw()


## How far the mate's hat reaches above the mate's own height, in character heights (0 with none,
## or with a hat that stays lower than that, on a head below the top of the character, say): the
## room its window leaves above it (see [method MateStage._apply_layout]).
func hat_room() -> float:
	if hat == "" or character == null:
		return 0.0
	return maxf(0.0, character.hat_height + HatArt.reach_of(hat, character.hat_width) - 1.0)


## How far the mate's hat may reach from the middle of its body, in character heights (0 with none):
## half a height up to the top of the mate, [method hat_room] above that, and [constant HAT_SLACK]
## more. The body turns round its middle ([method MateRenderer.body_transform]), so on its side
## (climbing up a window) the hat points that far out to the side, upside down (a cartwheel) that far
## down, and part way over (a somersault) that far up: the room its window leaves round it (see
## [method MateStage._apply_layout]).
func hat_reach() -> float:
	if hat == "" or character == null:
		return 0.0
	return 0.5 + hat_room() + HAT_SLACK


## How far the mate's hat sticks out past the sides of its head, in character heights (0 with none,
## or with a hat no wider than the head): a brim, or a bow's loop. The window leaves that much more
## room at each side than it does without a hat, for a head that comes near its side (Biscuit's, as
## he dashes about in his zoomies, leaning out further when he is poked): see
## [method MateStage._apply_layout].
func hat_overhang() -> float:
	if hat == "" or character == null:
		return 0.0
	return maxf(0.0, HatArt.side_of(hat) - 0.5) * character.hat_width


## The colour variant as it applies to the character now, or null for its own colours.
func look() -> ColourVariants.Look:
	return _look


# Works out the colour variant for the character, and makes the canvas items a picture in a colour
# variant is drawn on, or lets go of them when they are not needed (its own colours, or a character
# drawn in code, which is recoloured as it is painted).
func _update_layers() -> void:
	_look = ColourVariants.look(colour, character) if character != null and colour != "" else null
	var wanted := _look != null and character is SpriteCharacter
	if not wanted:
		_free_layers()
		return
	if not _picture_item.is_valid():
		_back_item = _new_layer(0)
		_picture_item = _new_layer(1)
	RenderingServer.canvas_item_set_material(_picture_item, _look.material().get_rid())
	# (An item of the RenderingServer's own does not take its parent's filter: a pixel-art buddy
	# would come out blurred, and a smooth one without its smaller copies.)
	var filter := RenderingServer.CANVAS_ITEM_TEXTURE_FILTER_NEAREST if character.pixel_art \
			else RenderingServer.CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	RenderingServer.canvas_item_set_default_texture_filter(_back_item, filter)
	RenderingServer.canvas_item_set_default_texture_filter(_picture_item, filter)


# A canvas item of the RenderingServer's, a child of this node's, drawn before this node's own
# drawing, [param index]th of those.
func _new_layer(index: int) -> RID:
	var item := RenderingServer.canvas_item_create()
	RenderingServer.canvas_item_set_parent(item, get_canvas_item())
	RenderingServer.canvas_item_set_draw_behind_parent(item, true)
	RenderingServer.canvas_item_set_draw_index(item, index)
	return item


# Lets go of the canvas items of _update_layers, if there are any.
func _free_layers() -> void:
	if _picture_item.is_valid():
		RenderingServer.free_rid(_picture_item)
		RenderingServer.free_rid(_back_item)
	_picture_item = RID()
	_back_item = RID()


## True while a picture in a colour variant is drawn on canvas items of the view's own (see
## [method set_look]).
func has_layers() -> bool:
	return _picture_item.is_valid()


## The canvas items a picture in a colour variant is drawn on: the one behind it (its shadow and the
## toys behind it) and the picture's own; invalid ones when there are none.
func layers() -> Array[RID]:
	return [_back_item, _picture_item]


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		_free_layers()  # (the RenderingServer's own items do not go with the node)


## Draws the shadow, the character, its hat and the particles, back to front. Everything made of
## shapes is collected in one [ShapeBatch] and drawn in one go: the shadow, a character drawn in
## code, its hat and the particles are then one draw call, however many shapes they have. (A
## picture character's picture goes between the shadow and the particles, so for it they are two.)
## Fewer draw calls matter most where pictures are drawn in software, without a graphics card.
## [br]A picture in a colour variant is drawn on canvas items of the view's own instead (see
## [method set_look]): the toys behind it and its shadow on one, the picture on the other, both
## drawn before what is drawn here; the hat and everything in front are drawn here as ever.
func _draw() -> void:
	if _picture_item.is_valid():
		# (Emptied first, whatever is drawn this time: a mate hidden behind a bush shows nothing.)
		RenderingServer.canvas_item_clear(_back_item)
		RenderingServer.canvas_item_clear(_picture_item)
	if brain == null or character == null:
		return
	var h := character_height
	var feet := feet_in_window()
	_shapes.clear()
	_chip_drawn = -1  # (none, unless the timer's chip is drawn below)
	if brain.hidden:
		# Behind a bush in hide and seek: only the leaves it throws up are seen.
		_draw_particles(h)
		return

	# A bed or a trampoline under the mate: the parts behind it first (see ToyArt).
	var toy := brain.toy
	var toy_at := toy_point()
	if toy != MateBrain.Toy.NONE:
		ToyArt.add_behind(_shapes, brain, toy_at, h)

	# In the air (or climbing up a window) the shadow stays on the floor, or on the window's top edge
	# it would come down on, and shrinks the higher the mate is. On a trampoline it is on the mat; in
	# bed there is none (the quilt is over it).
	var airborne := brain.state == MateBrain.State.DRAG or brain.state == MateBrain.State.FALL or brain.climbing_up()
	var ground := brain.ground_below() if airborne else 0.0
	var floor_y := ground - origin.y if airborne else feet.y
	var lift := maxf(0.0, (ground - brain.foot_y) / brain.height) if airborne else brain.body.y
	if toy == MateBrain.Toy.TRAMPOLINE and brain.state == MateBrain.State.BOUNCE:
		floor_y = toy_at.y - brain.toy_top() * h
		lift = maxf(0.0, brain.body.y - brain.toy_top())
	if not (toy == MateBrain.Toy.BED and brain.in_bed()):
		MateRenderer.draw_floor(self, Vector2(feet.x, floor_y), h, character.aspect_ratio, lift, brain.energy, brain.beat, _shapes)

	var frame := current_frame()
	if _picture_item.is_valid():
		_shapes.draw_on_item(_back_item)
		(character as SpriteCharacter).draw_picture(_picture_item,
			MateRenderer.character_transform(character, h, feet, brain.body, brain.facing), h, frame)
	else:
		MateRenderer.draw_character(self, character, h, feet, brain.body, brain.facing, frame, _shapes)
	_add_hat(h, feet, frame)
	if toy != MateBrain.Toy.NONE:
		ToyArt.add_in_front(_shapes, brain, toy_at, h)
	if brain.stick_t >= 0.0:
		ToyArt.add_stick(_shapes, brain, feet, h, MateCrowd.half_width(brain) * 1.05)

	var covers := covering_bushes()
	if not covers.is_empty():
		_shapes.draw_on(self)
		for bush in covers:
			BushArt.draw(self, bush, bush.rect(game.floor_y), origin)
	if fishing != null and fishing.holding():
		_shapes.draw_on(self)
		var rod := FishingRod.pose(brain, character, feet, h, fishing.rod_angle, fishing.rod_bend, colour)
		FishingArt.draw_gear(self, fishing, rod, origin)
		if fishing.alert > 0.0:
			FishingArt.draw_alert(self, alert_point(), h, clampf(fishing.alert * 3.0, 0.0, 1.0))
	drawn_catch = null
	if fishing != null and fishing.carrying != null:
		# Its catch in its hands, as it fetches it: in front of it.
		_shapes.draw_on(self)
		FishingArt.draw_catch(self, fishing.carrying, origin)
		drawn_catch = fishing.carrying
	_draw_particles(h)

	if shows_timer():
		TimerChip.draw(self, timer, chip_point(), h)
		_chip_drawn = timer.serial
	if _note_left > 0.0:
		_draw_note(feet, h)


# Adds the hat to the shapes, on the head where it is in [param frame], with the body's own
# transform (so it leans, spins, squashes and turns round with the mate), and swaying as the mate
# moves ([HatSway]).
func _add_hat(h: float, feet: Vector2, frame: CharacterFrame) -> void:
	if hat == "":
		return
	var spot := character.hat_spot(frame)
	if not spot.is_finite() or spot.z <= 0.0:
		return
	_move_hat(frame)
	var body := MateRenderer.character_transform(character, h, feet, brain.body, brain.facing)
	HatArt.add_kept(_shapes, hat, spot.z * h, _hat_placed(body, spot, character.hat_turn(frame), h), _kept_hat)


# The transform that puts the hat on the head at spot of a character h pixels tall drawn with body
# (see MateRenderer.character_transform), its hat turn of its width across: where the head has it,
# for a hat that is settled; and with its sway for one that is not: all of the sway where that keeps
# the hat inside hat_limits, or else half or a quarter of it, or none. (The box round the hat is
# what is kept inside: a little more than the hat. Without the sway a hat is always inside: see
# MateStage._apply_layout.)
func _hat_placed(body: Transform2D, spot: Vector4, turn: float, h: float) -> Transform2D:
	var settled := body * HatArt.place(spot, h, character.natural_facing, turn)
	if not _sway.swaying():
		return settled
	var tall := HatArt.height_of(hat) * spot.z
	var box := HatArt.box_of(hat)
	var pixels := spot.z * h
	var corners := PackedVector2Array([box.position * pixels, Vector2(box.end.x, box.position.y) * pixels,
		box.end * pixels, Vector2(box.position.x, box.end.y) * pixels])
	for share: float in [1.0, 0.5, 0.25]:
		var swayed := _sway.placed(body * HatArt.place(_slipped(spot, share), h, character.natural_facing, turn), h, tall, share)
		var inside := true
		if hat_limits.has_area():
			for corner in corners:
				if not hat_limits.has_point(swayed * corner):
					inside = false
					break
		if inside:
			return swayed
	return settled


## True while the mate's hat is still catching up with its head ([HatSway]): the mate is then on
## the move as far as the frame rate goes ([method MateStage.activity]), so the hat settles smoothly.
func hat_swaying() -> bool:
	return hat != "" and _sway.swaying()


## How the mate's hat is moving on its head (see [HatSway]): settled for a mate with none.
func hat_sway() -> HatSway:
	return _sway


# Puts the hat where the head has it, to start afresh from the next frame.
func _settle_hat() -> void:
	_sway.settle()
	_sway_of = 0
	_sway_head = Vector2(NAN, NAN)
	_sway_spot = Vector4(NAN, NAN, NAN, NAN)


# The hat's spot with share of its slip: where the hat is as it glides from where the last picture
# had the head to where this one has it.
func _slipped(spot: Vector4, share: float = 1.0) -> Vector4:
	return Vector4(spot.x + _sway.slip.x * share, spot.y + _sway.slip.y * share, spot.z, spot.w)


# Brings the hat's sway up to the brain's time, once for each moment of it (so it may be asked for
# both the picture and the drawing). The hat glides to where this frame's picture has the head, and
# its spring is moved on by how far that place has moved on the screen since the last time. A mate
# on the move gives it all of that; a mate at rest (standing, sitting, asleep, waiting for a bite)
# only what its body did, as if its head were still where its last picture had it, so that the
# pictures it breathes in never stir a settled hat.
func _move_hat(frame: CharacterFrame) -> void:
	if hat == "" or brain == null or character == null:
		return
	var of := brain.get_instance_id()
	var delta := brain.time - _sway_time
	if of == _sway_of and delta == 0.0:
		return
	var h := character_height
	var spot := character.hat_spot(frame)
	var known := of == _sway_of and delta > 0.0 and h > 0.0 and spot.is_finite() and spot.z > 0.0 and _sway_spot.is_finite() \
			and _sway_head.is_finite()
	_sway_of = of
	_sway_time = brain.time
	if not spot.is_finite() or spot.z <= 0.0 or h <= 0.0:
		_sway.settle()
		_sway_head = Vector2(NAN, NAN)
		_sway_spot = spot
		return
	var body := MateRenderer.character_transform(character, h, Vector2(brain.foot_x, brain.foot_y), brain.body, brain.facing)
	var turn := character.hat_turn(frame)
	if not known:
		_sway.settle()
	else:
		var rests := _hat_rests()
		# (What the hat glided from: where it was on the head last time, slip and all.)
		var was := _slipped(_sway_spot)
		_sway.slip_by(delta, Vector2.ZERO if rests else Vector2(spot.x - _sway_spot.x, spot.y - _sway_spot.y))
		var felt := body * HatArt.place(was if rests else _slipped(spot), h, character.natural_facing, turn)
		_sway.step(delta, (felt.origin - _sway_head) / h)
	_sway_head = (body * HatArt.place(_slipped(spot), h, character.natural_facing, turn)).origin
	_sway_spot = spot


# True while the mate is at rest, as [method MateStage.activity] has it: its hat then feels only
# what its body does (see _move_hat).
func _hat_rests() -> bool:
	match brain.state:
		MateBrain.State.IDLE, MateBrain.State.SIT, MateBrain.State.SLEEP:
			return true
		MateBrain.State.FISH:
			return not brain.fishing_busy
	return false


func _draw_particles(h: float) -> void:
	for p in brain.particles.items:
		MateRenderer.draw_particle(self, p, Vector2(p.x, p.y) - origin, h, _shapes)
	_shapes.draw_on(self)


## Where the mate's toy stands (the middle of it, on the floor), in the window's pixels: on whole
## pixels as the feet are (see [member whole_pixels]).
func toy_point() -> Vector2:
	var at := Vector2(brain.toy_x, brain.toy_y) - origin
	return at.round() if whole_pixels else at


## The bushes of [member game] in front of the mate where it is now, left to right (none when
## there is no game, or the mate is hidden).
func covering_bushes() -> Array[HideAndSeek.Bush]:
	var found: Array[HideAndSeek.Bush] = []
	if game == null or not game.running() or brain.hidden:
		return found
	var h := brain.height
	var reach := maxf(0.6, 0.6 * character.aspect_ratio + 0.2) * h
	var body := Rect2(brain.foot_x - reach, brain.foot_y - (brain.body.y + 1.5) * h, 2.0 * reach, (brain.body.y + 1.6) * h)
	for bush in game.bushes:
		if BushArt.frame_for(bush.rect(game.floor_y)).intersects(body):
			found.append(bush)
	return found


## What the character needs to know to draw the brain's pose now. (The same object every time,
## filled in afresh.)
func current_frame() -> CharacterFrame:
	_frame.clip = brain.clip()
	_frame.clip_time = brain.clip_time
	_frame.limbs = brain.limbs
	_frame.time = brain.time
	_frame.beat = brain.beat
	_frame.energy = brain.energy
	_frame.trail = brain.trail
	_frame.height = character_height
	_frame.colour = colour
	return _frame


## Where the feet are drawn, in the window's pixels (see [member whole_pixels]).
func feet_in_window() -> Vector2:
	var feet := Vector2(brain.foot_x, brain.foot_y) - origin
	return feet.round() if whole_pixels else feet


## What this view would draw now, to compare with what it drew last (see [MatePicture]).
## Null until it has a brain and a character.
func picture() -> MatePicture:
	if brain == null or character == null:
		return null
	var frame := current_frame()
	var picture := MatePicture.take(brain, character, character_height, feet_in_window(), frame, announcing())
	# Its hat and its colours: a change is drawn straight away. (Always there, so the key keeps its
	# length. A hat on a picture buddy moves with its pictures, which are in the key already, and one
	# on a buddy drawn in code with its head, which is in its drifting parts: see MatePicture.)
	picture.key.append(_look_key)
	# The hat's sway ([HatSway]), as about how many pixels it moves the hat by: drawn again as that
	# changes. (Always there, like the look; zero for a hat that is settled, or none, so a mate
	# at rest is drawn no more often for its hat.)
	_move_hat(frame)
	var swaying := hat != ""
	var lag := _sway.lag * (HAT_TOP_SWAYS * character_height) if swaying else Vector2.ZERO
	var slip := _sway.slip * character_height if swaying else Vector2.ZERO
	picture.parts.append_array(PackedFloat32Array([lag.x, lag.y, slip.x, slip.y]))
	if fishing != null and fishing.holding():
		# The rod, the line and the float: drawn again whenever they change (see Fishing.rod_serial;
		# the pond's ripples are drawn in its own window).
		picture.key.append(fishing.rod_serial)
		picture.lively = picture.lively or fishing.lively()
	if fishing != null and fishing.carrying != null:
		picture.key.append(fishing.carrying.serial)
		picture.lively = true
	if brain.toy != MateBrain.Toy.NONE or brain.stick_t >= 0.0:
		# A toy: drawn again whenever it changes (it springs up, folds away, its mat gives, or the
		# stick moves: then every frame).
		picture.key.append(brain.toy)
		picture.lively = picture.lively or brain.toy_busy()
	if shows_timer():
		# A timer's chip says something new once a second at most. That is drawn along with the mate
		# when it is drawn anyway (a breath, its own clip), or by itself once it has waited
		# CHIP_WAIT_MS: never on every frame, so a mate that only counts down still rests. A chip
		# that comes, or goes, is drawn at once.
		picture.soon.append(timer.serial)
		var now := Time.get_ticks_msec()
		if timer.serial == _chip_drawn:
			_chip_behind_since = -1
		elif _chip_behind_since < 0:
			_chip_behind_since = now
		picture.late = _chip_drawn < 0 or (_chip_behind_since >= 0 and now - _chip_behind_since >= CHIP_WAIT_MS)
	else:
		picture.late = true
	if brain.hidden:
		picture.key.append(1)
	elif game != null:
		# Behind bushes: drawn again whenever one of them moves, or the game changes.
		for bush in covering_bushes():
			picture.key.append(game.serial)
			picture.lively = picture.lively or bush.moving()
	return picture


## True while this mate's timer chip is drawn: it has a timer ([member timer]), no note shows (a
## note says more, where the chip would be), it is not hiding behind a bush, and no bite's alert
## shows where the chip would be (see [method FishingArt.draw_alert]).
func shows_timer() -> bool:
	return timer != null and timer.brain == brain and _note_left <= 0.0 and not brain.hidden \
			and (fishing == null or fishing.alert <= 0.0)


## Where the bottom middle of the timer's chip is drawn, in the window's pixels: [constant
## TimerChip.LIFT] heights above the feet, and above the mate's hat ([method hat_room]); higher
## while the mate is up in the air. ([method TimerChip.draw] keeps the chip inside the window.)
func chip_point() -> Vector2:
	return feet_in_window() - Vector2(0.0, (maxf(0.0, brain.body.y) + TimerChip.LIFT + hat_room()) * character_height)


## Where the bottom middle of the "!" over the mate's head at a bite is drawn ([method
## FishingArt.draw_alert]), in the window's pixels: 1.2 heights above the feet, and above the mate's
## hat ([method hat_room]), going up and down with its body.
func alert_point() -> Vector2:
	return feet_in_window() - Vector2(0.0, (brain.body.y + 1.2 + hat_room()) * character_height)


## The box round what shows above the mate's head, in the window's pixels, in a window
## [param room] in size: its note while one shows, or else its timer's chip ([method
## shows_timer]). It has no size while there is neither. ([Reminders] holds its own note up clear
## of it: see [method MateStage.body_and_above_on_screen].)
func above_head(room: Vector2) -> Rect2:
	if brain == null or character == null:
		return Rect2()
	if _note_left > 0.0:
		return _lay_out_note(feet_in_window(), character_height, room)[0]
	if shows_timer():
		return TimerChip.box(timer, chip_point(), character_height, room)
	return Rect2()


## Draws the note from announce() above the mate's head, inside the window, fading in and out.
func _draw_note(feet: Vector2, h: float) -> void:
	var font := ThemeDB.fallback_font
	var laid_out := _lay_out_note(feet, h, get_viewport_rect().size)
	var box: Rect2 = laid_out[0]
	var title_size: int = laid_out[1]
	var text_size: int = laid_out[2]
	var lines: int = laid_out[3]
	var alpha := clampf(minf(_note_age * 4.0, _note_left * 2.0), 0.0, 1.0)
	if _note_box == null:
		_note_box = StyleBoxFlat.new()
		_note_box.set_corner_radius_all(8)
		_note_box.set_border_width_all(2)
	_note_box.bg_color = Color(0.106, 0.114, 0.227, 0.94 * alpha)
	_note_box.border_color = Color(1.0, 0.82, 0.4, alpha)
	draw_style_box(_note_box, box)
	var x := box.position.x + 9.0
	var inner := box.size.x - 18.0
	draw_string(font, Vector2(x, box.position.y + 6.0 + title_size), _note_title, HORIZONTAL_ALIGNMENT_CENTER,
			inner, title_size, Color(1.0, 0.82, 0.4, alpha))
	if lines == 1:
		draw_string(font, Vector2(x, box.position.y + 8.0 + title_size + text_size), _note_text, HORIZONTAL_ALIGNMENT_CENTER,
				inner, text_size, Color(1, 1, 1, alpha))
	else:
		draw_multiline_string(font, Vector2(x, box.position.y + 8.0 + title_size + font.get_ascent(text_size)), _note_text,
				HORIZONTAL_ALIGNMENT_CENTER, inner, text_size, NOTE_LINES, Color(1, 1, 1, alpha))


# Where the note goes and how big it is written, for a mate [param h] pixels tall with its feet at
# [param feet], in a window [param room] in size: [its box, the size of its title, the size of its
# text, how many lines the text takes]. (Worked out apart from the drawing, so that what is held up
# beside the mate can keep clear of it: see above_head.)
func _lay_out_note(feet: Vector2, h: float, room: Vector2) -> Array:
	var font := ThemeDB.fallback_font
	var widest := minf(room.x - 8.0, maxf(3.0 * h, 220.0))
	var title_size := clampi(roundi(h * 0.075), 10, 16)
	var text_size := clampi(roundi(h * 0.1), 12, 20)
	# Shrink a long name until it fits the window. A text too long for one line even then (a break
	# reminder's message) goes onto more lines instead, at most NOTE_LINES of them.
	while text_size > 11 and font.get_string_size(_note_text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x > widest - 16.0:
		text_size -= 1
	var lines := 1
	var text_w := font.get_string_size(_note_text, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var text_h := float(text_size)
	if text_w > widest - 16.0:
		text_size = clampi(roundi(h * 0.08), 11, 16)
		var wrapped := font.get_multiline_string_size(_note_text, HORIZONTAL_ALIGNMENT_CENTER, widest - 18.0, text_size, NOTE_LINES)
		text_w = wrapped.x
		text_h = wrapped.y
		lines = NOTE_LINES
	var title_w := font.get_string_size(_note_title, HORIZONTAL_ALIGNMENT_LEFT, -1, title_size).x
	var size := Vector2(minf(maxf(title_w, text_w) + 18.0, widest), title_size + text_h + 16.0)
	var top := feet.y - (brain.body.y + 1.3 + hat_room()) * h - size.y
	var box := Rect2(Vector2(clampf(feet.x - size.x / 2.0, 4.0, maxf(4.0, room.x - size.x - 4.0)), maxf(4.0, top)), size)
	return [box, title_size, text_size, lines]
