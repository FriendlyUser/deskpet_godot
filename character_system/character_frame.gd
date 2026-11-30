class_name CharacterFrame
## Everything a character needs to know to draw one frame. The stage fills one of these
## in from the [MateBrain] every frame and hands it to [method CharacterBase.draw_character].

## The animation clip the brain asks for: "idle", "walk", "sit", "sleep", "drag", "fall",
## "dance" or a character's own dance such as "dance_ice_skate".
var clip := "idle"
## Seconds since that clip started.
var clip_time := 0.0
## Arm, leg and face pose (only rigged characters use it).
var limbs := LimbPose.rest()
## Seconds since the mate was created; drives breathing and other ambient animation.
var time := 0.0
## The current beat of the music.
var beat := 0.0
## 0 at rest, 1 while dancing.
var energy := 0.0
## Degrees that loose parts (cables, drawstrings, tails) trail behind the body.
var trail := 0.0
## How tall the character is drawn, in pixels (the same as the height it is given to draw at).
var height := 150.0
## The colour variant it is drawn in ([ColourVariants]): "" for its own colours.
var colour := ""
