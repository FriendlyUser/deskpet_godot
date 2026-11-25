class_name DanceMove
## A dance move: a recipe that turns "how many beats since the move started" into a pose.
##
## Moves are written against the [b]beat[/b], not against seconds, so they automatically
## follow whatever tempo is set. Every built-in move lives in its own file in
## [code]res://engine/moves/[/code]; open [code]bounce.gd[/code] there for the simplest one.
##
## [b]Making your own move[/b]
## [codeblock]
## extends DanceMove
##
## func _init() -> void:
##     id = "my_move"          # unique, lower case, no spaces
##     display_name = "My Move" # what the menu shows
##     beats = 4               # how long it lasts
##
## func evaluate(t: float, dir: int) -> MoveFrame:
##     var f := happy()                       # start from a smiling neutral pose
##     f.body.y = 0.1 * Ease.arc(Ease.frac(t)) # a little hop on every beat
##     return f
## [/codeblock]
## Then add it to the list in [code]res://engine/moves.gd[/code].

## The visual effects a move can trigger at a chosen beat.
enum Fx { SPARKLE, CONFETTI, STOMP, HEARTS }

## Unique identifier, lower case, e.g. [code]"bounce"[/code].
var id := ""
## The name shown in the menu, e.g. [code]"Bounce"[/code].
var display_name := ""
## How many beats the move lasts.
var beats := 4.0
## True when the move ends somewhere other than where it started (it walks across the floor).
var travels := false
## Animation clip a picture-based character shows during this move.
## Empty means the character's general [code]"dance"[/code] clip.
var clip := ""
## Effects fired during the move. Each entry is a Dictionary:
## [code]{"beat": 1.0, "fx": Fx.SPARKLE}[/code]. Use [method add_effect] to add one.
var effects: Array[Dictionary] = []


## Adds a visual effect that fires when the move reaches [param beat].
func add_effect(beat: float, fx: Fx) -> void:
	effects.append({"beat": beat, "fx": fx})


## The heart of every move: returns the pose at [param t] beats since the move started.
## [param dir] is the direction to travel in: +1 right or -1 left.
## Override this in your own move.
func evaluate(_t: float, _dir: int) -> MoveFrame:
	return MoveFrame.neutral()


## How far sideways the whole move travels, in character heights.
func net_travel(dir: int) -> float:
	return evaluate(beats, dir).body.x


# ---- Helpers shared by the moves -------------------------------------------------

## A neutral pose with a happy face: the usual starting point for a move.
static func happy() -> MoveFrame:
	var f := MoveFrame.neutral()
	f.limbs.face = LimbPose.Face.HAPPY
	return f


## Sets both arms at once: shoulder and elbow angles for the left, then for the right.
static func set_arms(f: MoveFrame, arm_l: float, elbow_l: float, arm_r: float, elbow_r: float) -> void:
	f.limbs.arm_l = arm_l
	f.limbs.elbow_l = elbow_l
	f.limbs.arm_r = arm_r
	f.limbs.elbow_r = elbow_r


## Builds a "key pose": a held pose that moves like Pop & Lock snap between.
static func key(lean: float, squash_amount: float, arm_l: float, elbow_l: float, arm_r: float, elbow_r: float,
		head: float, face: LimbPose.Face = LimbPose.Face.COOL, skew: float = 0.0, crouch: float = 0.0) -> MoveFrame:
	var f := MoveFrame.neutral()
	f.body.lean = lean
	f.body.skew = skew
	f.body.squash(squash_amount)
	set_arms(f, arm_l, elbow_l, arm_r, elbow_r)
	f.limbs.head_tilt = head
	f.limbs.crouch = crouch
	f.limbs.face = face
	return f
