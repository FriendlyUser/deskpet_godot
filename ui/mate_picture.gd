class_name MatePicture
## What a mate's window shows in one frame, boiled down to the things that can change from one
## frame to the next. The [MateStage] keeps the picture it last drew and compares each new
## frame with it ([method looks_different]): a mate that is standing about is then only drawn
## again when it would look different, and between times the window keeps showing what it
## showed while the computer rests. (A buddy is on screen all day, so this is most of its life.)
##
## Three kinds of thing are compared:
## [br]- [b]Things that move all the time[/b] ([member lively]): dancing, being carried or falling,
##   climbing up onto a window,
##   particles in the air, the dance floor's lights, a note above the mate. These are drawn on
##   every frame, exactly as smoothly as ever. (A walking mate's window moves along with it on
##   every frame, but inside the window only its walking clip changes: see
##   [member MateView.whole_pixels].)
## [br]- [b]Things that change in steps[/b] ([member key]): the character and its size, which picture
##   of a picture character's clip is showing, which way it faces, the face it pulls, the
##   tick of a drawn character's own little animations ([method CharacterBase.picture_key]), and
##   its hat and colours ([method MateView.set_look], added by [method MateView.picture]).
##   Any change is drawn straight away. (A hat moves with what it sits on: with the pictures of a
##   picture character, and with the head of a drawn one, which drifts as below; the tip of a tall
##   hat may then lag a pixel or so behind a slowly tilting head, so a mate at rest in a hat is never
##   drawn more often than without. While the mate moves its hat sways, [HatSway]: that drifts too,
##   added by [method MateView.picture], and is nothing once the hat has settled.)
## [br]- [b]Things that drift[/b]: where the feet are in the window, breathing, a head tilt, the arms.
##   Each is kept as the number of pixels it moves the drawing by, and the mate is drawn again
##   once some part of it would be [constant TOLERANCE] pixels or more from where it is on screen.
##   Breathing then takes a few frames a second instead of every one, and nobody can tell.
## [br]Besides, [b]things that can wait[/b] ([member soon]): a timer's chip above the mate, which
## says something new once a second. A change there is drawn along with the next picture drawn
## for anything else (a breath, a picture of the buddy's own clip), so it costs nothing more; only
## once [member late] says it has waited long enough is it drawn for itself.

## How far (in pixels) any part of a resting mate may drift from where it was last drawn before
## it is drawn again. Half a pixel is less than the eye can see.
const TOLERANCE := 0.5

## True when something in the picture moves all the time, so every frame is drawn.
var lively := false
## The things that change in steps; any difference means a new picture.
var key := PackedInt64Array()
## Measures that move the whole drawing, in pixels (where the feet are, the squash of a
## breath, a lean...). Their changes add up.
var whole := PackedFloat32Array()
## Measures that move one part only, in pixels (an arm, the head, the eyes). The part that
## moved most is what counts.
var parts := PackedFloat32Array()
## The things that change in steps but can wait to be drawn (see above); and true once a change
## there has waited long enough, or must not wait (something there comes or goes).
var soon := PackedInt64Array()
var late := false


## The picture of [param brain]'s mate drawn as [param character], [param height] pixels tall,
## with its feet at [param feet] in the window, at the moment [param frame] describes (see
## [method MateView.current_frame]). [param note] is true while a note shows above the mate.
static func take(brain: MateBrain, character: CharacterBase, height: float, feet: Vector2,
		frame: CharacterFrame, note: bool) -> MatePicture:
	var picture := MatePicture.new()
	var state := brain.state
	picture.lively = note or state == MateBrain.State.DANCE or state == MateBrain.State.DRAG \
			or state == MateBrain.State.FALL or state == MateBrain.State.CLIMB or not brain.particles.items.is_empty() \
			or brain.energy > 0.02
	var flip := brain.facing * character.natural_facing < 0
	picture.key = PackedInt64Array([character.get_instance_id(), roundi(height * 100.0),
		character.picture_key(frame), 1 if flip else 0, brain.limbs.face if character.is_rigged else 0])

	var h := height
	var b := brain.body
	var half_width := 0.5 * character.aspect_ratio * h
	picture.whole = PackedFloat32Array([
		feet.x, feet.y,
		b.y * h,
		b.scale_x * cos(b.turn * Ease.DEG) * half_width, b.scale_y * h,
		b.skew * h, b.lean * Ease.DEG * h, b.spin * Ease.DEG * 0.6 * h,
	])
	if character.is_rigged:
		# Roughly how far each part's furthest point moves, per unit of its setting.
		var l := brain.limbs
		var arm := Ease.DEG * 0.35 * h
		var leg := Ease.DEG * 0.3 * h
		picture.parts = PackedFloat32Array([
			l.arm_l * arm, l.arm_r * arm, l.elbow_l * arm * 0.5, l.elbow_r * arm * 0.5,
			l.leg_l * leg, l.leg_r * leg, l.lift_l * 0.15 * h, l.lift_r * 0.15 * h,
			l.crouch * 0.15 * h, l.head_tilt * Ease.DEG * 0.35 * h, l.head_bob * h,
			l.look_x * 0.03 * h, l.look_y * 0.03 * h, l.eye_open * 0.06 * h,
			brain.trail * Ease.DEG * 0.3 * h,
		])
	return picture


## True if [param next] would look different on screen from this picture (the one showing).
func looks_different(next: MatePicture) -> bool:
	if lively or next.lively or key != next.key:
		return true
	if next.late and soon != next.soon:
		return true
	return drift_to(next) >= TOLERANCE


## Roughly how many pixels the part of the mate that moved most has moved between this picture
## and [param next]: everything that moves the whole drawing, plus the one part that moved most.
func drift_to(next: MatePicture) -> float:
	if whole.size() != next.whole.size() or parts.size() != next.parts.size():
		return INF
	var total := 0.0
	for i in range(whole.size()):
		total += absf(whole[i] - next.whole[i])
	var most := 0.0
	for i in range(parts.size()):
		most = maxf(most, absf(parts[i] - next.parts[i]))
	return total + most
