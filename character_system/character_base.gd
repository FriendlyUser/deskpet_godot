class_name CharacterBase
## The base class every character extends. It describes what a character looks like and
## how it is drawn; the [MateBrain] decides what it does.
##
## There are two kinds of character, and you never need to extend this class directly:
## [br]- [SpriteCharacter]: made from image files in a folder (Kori). No code needed;
##   see [code]docs/MAKING_CHARACTERS.md[/code].
## [br]- [DrawnCharacter]: drawn with code, so every limb can be posed (Remix the DJ).
##
## [b]Coordinates.[/b] A character draws itself in a space whose origin is the point
## between its feet, with y pointing [i]down[/i] the screen. The renderer has already
## moved, turned and squashed that space for the current [BodyPose], so a character only
## has to draw itself standing upright.

## The id: the name of the character's folder, e.g. [code]"kori"[/code].
var id := ""
## The name shown in the menu.
var display_name := ""
## Resting width divided by height. Used for the shadow and the clickable area.
var aspect_ratio := 0.66
## Height in pixels at 100% size (before the user's Size setting and screen scaling).
var preferred_height := 150.0
## True when the character has limbs driven by [LimbPose] (code-drawn characters).
## Picture characters set this to false, and get some extra motion from the brain instead.
var is_rigged := false
## True for pixel art, which should be scaled up without smoothing.
var pixel_art := false
## +1 when the art faces right, -1 when it faces left. Decides when to mirror it.
var natural_facing := 1
## Where its mouth is, in character heights: x forward of the middle (the way it faces), y up
## from the feet. A treat it is given is held there while it eats ([method MateBrain.feed]).
## "mouth" in a picture character's character.json; [constant DEFAULT_MOUTH] when it has none.
var mouth := DEFAULT_MOUTH
## Where most buddies' mouths are, near enough, for one that does not say.
const DEFAULT_MOUTH := Vector2(0.0, 0.5)
## The character's own dances, listed first in the "Dance move" menu.
var dance_clips: Array[DanceClip] = []
## The character's own actions (clips whose names start with "action"), listed in the
## "Actions" menu: things it does, played once through at their own speed (see [ActionClip]).
var action_clips: Array[ActionClip] = []

## Whether a clip's pictures can be shown this instant (see [method readiness]).
enum Readiness {
	## They are being read, and something else stands in for them meanwhile.
	COMING,
	## They are in memory (or the character draws itself and has nothing to read).
	READY,
	## They could not be read, and never will be.
	LOST,
}


## True if the character has its own animation for [param clip] ("walk", "sit"...).
## When it does not, the brain fakes one by moving the idle picture about.
func has_clip(_clip: String) -> bool:
	return false


## A number that changes whenever what [method draw_character] draws for [param frame] changes
## for reasons the pose does not show: the next picture of a clip, or the tick of a drawn
## character's own little animations. The same number means the same picture, so a mate that
## is standing still need not be drawn again (see [MatePicture]). Characters that draw the
## same thing for the same pose return 0.
func picture_key(_frame: CharacterFrame) -> int:
	return 0


## Says [param clip] is about to be shown, so a character that loads its pictures
## lazily can start on them now. Drawn characters have nothing to load.
func prepare(_clip: String) -> void:
	pass


## Whether [param clip]'s pictures can be shown now (a [enum Readiness]). Asking starts them
## loading, as [method prepare] does. An action waits for this before it starts, so that none of
## it is missed. Drawn characters are always ready.
func readiness(_clip: String) -> Readiness:
	return Readiness.READY


## Draws the character onto [param canvas] (call only from a [code]_draw()[/code]).
## [param xform] places the point between the feet on screen and applies the body pose;
## [param height] is the body height in pixels.
func draw_character(_canvas: CanvasItem, _xform: Transform2D, _height: float, _frame: CharacterFrame) -> void:
	pass


## Where the hand is that holds a fishing rod in [param frame] (its clip and pose), in character
## heights from the point between the feet, as the character is drawn before it is turned to face
## the other way: x to the right, y down (a hand above the feet has a y below 0). NAN for a
## character that does not say: it props its rod on a forked stick instead (see [FishingRod]).
## A picture character says so with "grip" in its fish_hold and fish_reel clips.
func grip(_frame: CharacterFrame) -> Vector2:
	return Vector2(NAN, NAN)


## The colour of the hand at [method grip], for the fist drawn round the rod's handle there;
## transparent for no fist.
func grip_colour(_frame: CharacterFrame) -> Color:
	return Color.TRANSPARENT


## Lets go of pictures that have not been shown for [param unused_for] seconds, and returns
## how many bytes that freed. Only picture characters have anything to let go of.
func release_unused(_unused_for: float) -> int:
	return 0


## What is wrong with the character, if anything (an empty string when all is well).
func problem() -> String:
	return ""


## Finishes any background work and lets go of everything loaded, for good: a closed character
## is not drawn again. Called before the character is thrown away (for example when the
## characters are reloaded, or the app quits).
func close() -> void:
	pass


## The first half of [method close], which does not wait: calls off any background work, queued
## or under way, and starts no more. [method close] then waits for what is still running.
## Closing several characters, call this on each of them before closing any, so that none of
## their queued work runs while the first is waited for (see [method CharacterLibrary.close_all]).
## Characters drawn in code have no background work.
func call_off() -> void:
	pass
