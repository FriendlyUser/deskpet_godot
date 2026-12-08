class_name MateBrain
## Decides what one mate is doing and where it is.
##
## The brain knows nothing about windows or drawing. Every frame the stage tells it how
## big the usable screen area is (in screen pixels) and calls [method update]; the brain
## then works out where the feet are ([member foot_x], [member foot_y]), the pose
## ([member body], [member limbs]), which animation clip to show and which particles to throw.
##
## It is a small "state machine": the mate is always in exactly one [enum State], and each
## state has its own function below ([method _idle_frame], [method _walk_frame], ...)
## that produces the pose for that state.
##
## Each brain moves as if it were alone; bumping into the other mates is worked out by
## [MateCrowd] once every brain has moved, through the methods under "Other mates" below.
##
## [b]Meeting up.[/b] A brain in a [MeetUps] (every mate on the desktop is in the app's) also takes
## notice of the others itself: a mate that sees another a little way off walks over to it, says
## hello, and dances with it ([method _mingle], [Gathering]). [member AppSettings.mingle] switches
## that off.
##
## [b]Petting, treats and moods.[/b] [method pet] and [method feed] make the mate stop what it is
## doing and enjoy it ([constant State.PET], [constant State.EAT]), with hearts, a treat and crumbs
## drawn in code, so they work for every buddy. A buddy may have its own clips for them
## ("react_pet", "react_eat"); otherwise it stands as it does when idle, and the brain adds the
## motion. With moods on ([method Features.on] "moods") a mate is full up for a while after a few
## treats, and gets dizzy when poked again and again; a pat puts that right. None of it does
## anything from frame to frame while nothing is happening: moods are worked out from the time
## when they are asked about.
##
## [b]Toys.[/b] [method go_to_bed] puts a bed under the mate, which climbs in and sleeps there
## ([constant State.SLEEP], sitting up under the blanket) until it is woken; [method bounce] puts a
## trampoline under it, which it bounces on a few times ([constant State.BOUNCE]); and
## [method poke_with_stick] has a stick come in from one side and poke it a few times (each one a
## [method poke]). The toys are drawn by [ToyArt] in the mate's own window, under and around it, so
## they need no window of their own and work inside a room too. Whatever takes the mate off its bed
## or its trampoline (a click, a drag, a dance...) folds the toy away ([member toy_shown]). Each toy
## is a feature a build can leave out ([Features] "stick", "bed" and "trampoline").
##
## [b]Fishing.[/b] [method fish] has the mate stand at a pond, rod in hand ([constant State.FISH]),
## showing its own "fish_hold" and "fish_reel" clips if it has them; [Fishing] does the rest. A
## buddy with a prop in its hands (a sword, a lute) can put it away first and take it out again
## after, with its own "fish_stow" and "fish_unstow" clips ([member fish_step]); while it is away
## ([member prop_away]) it walks in its "fish_walk" clip and stands in "fish_hold".
##
## [b]Games.[/b] In a game of [HideAndSeek] the game sets [member playing]: the mate then makes no
## plans of its own, and the game walks it about. Behind a bush it is [member hidden]. Fishing
## ([Fishing]) sets it too, and puts the mate in [constant FISH] ([method fish]).
##
## [b]The floor.[/b] [member floor_y] is the level the mate stands on. With
## [member AppSettings.keep_on_floor] on, nothing takes it below: carried down past the floor it
## slides along it, and no dance or action puts its feet under it.
##
## [b]Perching.[/b] Where the app can see the other programs' windows, the stage hands the brain
## their top edges as [member ledges] ([Perches]; the brain still knows nothing about windows, only
## those lines). A mate that comes down on one, or is let go of with its feet just inside a title
## bar, stands on it ([method perched]) and walks, sits, dances and naps there, kept to the part of
## it that can be seen ([method walk_span]); it rides along when the window moves, and falls off
## when the window goes, is covered where it stands, or jumps away. Now and then it climbs up onto
## one by itself, up its side or with a leap ([constant State.CLIMB], [method climb_onto]), and
## after a while it gets down again, hopping off an end ([method get_down]). With no ledges it
## does exactly what it did before, drawing no random numbers for any of it.

## What the mate is doing. [constant ACT] is one of the character's own actions (see
## [ActionClip]): played once through, off the beat, with no notes and no dance floor.
## [constant PET] is being petted ([method pet]) and [constant EAT] eating a treat ([method feed]).
## [constant FISH] is fishing at a pond, rod in hand ([method fish]; [Fishing] does the rest).
## [constant BOUNCE] is bouncing on a trampoline ([method bounce]).
## [constant CLIMB] is getting up onto another program's window ([method climb_onto]): crouching to
## leap, or climbing up its side.
enum State { IDLE, WALK, SIT, SLEEP, DANCE, ACT, DRAG, FALL, PET, EAT, FISH, BOUNCE, CLIMB }

## The toys that can be put under a mate: none, a bed ([method go_to_bed]) or a trampoline
## ([method bounce]).
enum Toy { NONE, BED, TRAMPOLINE }

## Something worth knowing about happened, for achievements and the like ([Achievements]):
## "poke" (a click), "wake_up" (a click woke it), "dance" (a dance began), "move" (a move began;
## [param detail] is its settings key, see [method key_of]), "action" (an action began;
## [param detail] is its settings key, see [method action_key]), "throw" (let go while moving
## fast), "nap", "pet" (a petting began), "treat" (a treat was eaten; [param detail] is which, one
## of [constant TREATS]), "full" (a treat was turned down, full up), "dizzy" (poked until dizzy),
## "stick" (a stick came to poke it), "bed" (it went to bed) and "bounce" (it got on a trampoline).
signal happened(what: String, detail: String)

## How fast the mouse must be moving when it lets go for that to count as a throw, in character
## heights per second.
const THROW_SPEED := 8.0

const WALK_SPEED := 0.55     ## Walking speed in character heights per second.
const GRAVITY_ACCEL := 15.0  ## Falling acceleration in character heights per second squared.
## How quickly a mate in the air slows down sideways: each second, its sideways speed falls to
## e^-AIR_DRAG of what it was.
const AIR_DRAG := 0.4
const EDGE_MARGIN := 0.42    ## How close the feet may get to a screen edge, in character heights.
## The fastest a mate knocked by another slides along the floor, in character heights per second
## (see [method slide]).
const MAX_SLIDE := 4.0
## How quickly a slide along the floor slows down (per second; higher stops sooner).
const SLIDE_FRICTION := 7.0
## Bumps from other mates closer together than this (seconds) count as one (see [method bump]).
const BUMP_REST := 0.6
## How long (seconds) what [MateCrowd] last said about the floor free for this mate is believed
## (see [method set_free_span]). The crowd says it on every frame; once it stops (the switch
## turned off, or the other mates gone), the mate soon has the whole screen to itself again.
const FREE_SPAN_LIFE := 0.25
## The shortest walk a mate sets off on by itself, in character heights.
const SHORTEST_WALK := 0.8
## How much room (in character heights) a mate needs along its free stretch of floor, on one
## side, to pick dance moves that travel across the floor by itself (the longest built-in one
## goes about 1.5): hemmed in by the others, it picks moves that stay on the spot.
const TRAVEL_ROOM := 1.6
## How far off (in heights) a mate sees another and goes over to it, to meet up.
const NOTICE_FROM := 4.5
## How long an action waits for its pictures before it is given up on, in seconds.
const LONGEST_ACTION_WAIT := 10.0
## What [method remind] does to catch the eye: a happy hop and hearts...
const ACT_HOP := "*hop"
## ...or a short dance of the built-in moves that stay on the spot. (Neither can be the key of a
## clip, which never has a "*" in it, so a buddy's own "dance" can be picked too.)
const ACT_DANCE := "*dance"

## The treats a mate can be given, drawn in code (see [method MateRenderer.draw_particle]).
const TREATS := ["biscuit", "apple", "cupcake", "carrot"]
## The colour of each treat's crumbs.
const CRUMBS := [Color("#d9a35b"), Color("#e8433f"), Color("#fff2f6"), Color("#f28c28")]
## A buddy's own clips for petting and eating, if it has them (see docs/MAKING_CHARACTERS.md).
const PET_CLIP := "react_pet"
const EAT_CLIP := "react_eat"
## A buddy's own clips for fishing, if it has them: holding the rod while it waits for a bite,
## and reeling in (see docs/MAKING_CHARACTERS.md). Each says where its hands hold the rod.
const FISH_HOLD_CLIP := "fish_hold"
const FISH_REEL_CLIP := "fish_reel"
## A buddy's own clips for putting away what it holds, to fish, if it has them: putting it away
## and taking it out again (each played once), and walking with it away (to fetch a catch).
const FISH_STOW_CLIP := "fish_stow"
const FISH_UNSTOW_CLIP := "fish_unstow"
const FISH_WALK_CLIP := "fish_walk"
## How long (seconds) a mate stays petted after the last stroke of the pointer...
const PET_LINGER := 1.2
## ...and after Pet in its menu.
const PET_FROM_MENU := 2.6
## How often (seconds) hearts come out while it is petted.
const PET_HEARTS_EVERY := 0.7
## Eating a treat: how long it all takes, when the treat has dropped to the mouth, and the bites.
const EAT_SECONDS := 2.5
const EAT_DROP := 0.45
const EAT_BITES := [0.8, 1.2, 1.6]
## Moods: after this many treats close together a mate is full up, and each treat is digested
## in this many seconds.
const FULL_AFTER := 3
const DIGEST_SECONDS := 180.0
## Moods: this many pokes, each within [constant DIZZY_WINDOW] seconds of the first, make a mate
## dizzy for [constant DIZZY_SECONDS]. (Two clicks in quick succession are a double-click, which
## dances instead, so pokes come a little apart: five at an easy pace fit in the window.)
const DIZZY_POKES := 5
const DIZZY_WINDOW := 5.0
const DIZZY_SECONDS := 3.5
## How long (seconds) the dizzy sway takes to come and to go.
const DIZZY_EASE := 0.3

## Toys: how long (seconds) a bed or a trampoline takes to spring up, and to fold away again.
const TOY_POP := 0.35
## How far the mate's feet may be pushed from its toy (in heights) before it gets off it.
const TOY_SLIP := 0.25
## How long (seconds) climbing into bed, or onto a trampoline, takes, and how high the little jump
## up goes above the bed or the mat (in heights).
const CLIMB_SECONDS := 0.45
const CLIMB_HOP := 0.22
## The bed: how wide it is, and how high the mattress is (where the mate sits, under the
## blanket), in heights; and how long (seconds) a sleep in it lasts, at least and at most.
const BED_WIDTH := 1.25
const BED_LIFT := 0.14
const BED_SECONDS := Vector2(80.0, 140.0)
## The trampoline: how wide it is, and how high its mat is, in heights.
const TRAMPOLINE_WIDTH := 1.15
const TRAMPOLINE_LIFT := 0.18
## How many bounces a turn on the trampoline has, at least and at most, and how high each goes
## above the mat (in heights; the first ones are lower). A poke in the middle of it makes the next
## bounce the highest, with a somersault.
const BOUNCES := Vector2i(7, 10)
const BOUNCE_HEIGHT := Vector2(0.28, 0.42)
## On the trampoline it falls this fast (heights per second squared): floatier than a real fall.
const BOUNCE_GRAVITY := 10.0
## How long (seconds) each landing on the mat lasts, and how far down the mat gives (in heights).
const MAT_SECONDS := 0.17
const MAT_GIVE := 0.07
## The stick: how long (seconds) it is about, and when it pokes (seconds after it comes).
const STICK_SECONDS := 2.6
const STICK_JABS := [0.8, 1.3, 1.8]
## How long (seconds) one jab of the stick takes, in and out again.
const STICK_JAB := 0.26

## PERCHING on other programs' windows (see [member ledges] and [Perches]). Sizes are in the mate's
## heights. A window's top edge is a ledge this mate can use when it is at least
## [constant LEDGE_LEAST_RISE] above the floor, leaves [constant LEDGE_HEADROOM] of room below the
## top of the screen (more for a tall hat: see [member headroom]), and is at least
## [constant LEDGE_LEAST_WIDTH] wide on this screen.
const LEDGE_LEAST_RISE := 1.0
const LEDGE_HEADROOM := 1.3
const LEDGE_LEAST_WIDTH := 1.0
## How far from the ends of a ledge the feet stay while it walks about on it.
const LEDGE_INSET := 0.15
## How far past the end of a ledge the feet go before a mate walking off it hops down.
const LEDGE_GRIP := 0.08
## Let go by the mouse with its feet this far down into a title bar, a mate stands on it.
const LEDGE_CATCH := 0.25
## A window that moves further than this between two looks is let go of (it falls).
const LEDGE_JUMP := 1.5
## How long (seconds) a window in front may cover the spot under the feet before it falls.
const COVER_GRACE := 0.4
## How far up a mate leaps onto a window, at most; how far above the higher end the leap goes.
const LEAP_MOST := 3.0
const LEAP_CLEAR := 0.35
## How long (seconds) it crouches before it leaps.
const CROUCH_SECONDS := 0.3
## How fast it climbs up a window's side (heights per second), and how close to the floor the
## side must come down for it to climb it.
const CLIMB_SPEED := 0.75
const CLIMB_REACH := 0.6
## How long (seconds) the hop over the top of a window's side takes.
const CLIMB_OVER_SECONDS := 0.35
## How hard it hops off the end of a ledge, upwards (heights per second).
const STEP_OFF_HOP := 1.6
## How long (seconds) it stays on a window at most, and the least and most it waits after getting
## down before it climbs up again by itself.
const PERCH_SECONDS := Vector2(40.0, 240.0)
const CLIMB_REST := Vector2(60.0, 180.0)
## The share of its choices, when it would go for a walk, that it climbs onto a window instead.
const CLIMB_SHARE := 0.07

# ---- The world, in screen pixels. The stage refreshes these before every update. ----

## Character height in pixels.
var height := 150.0
## Left edge of the usable screen area.
var left_x := 0.0
## Right edge of the usable screen area.
var right_x := 1920.0
## Top edge of the usable screen area.
var top_y := 0.0
## The floor the mate stands on (usually just above the taskbar). With
## [member AppSettings.keep_on_floor] on, nothing takes the mate below it.
var floor_y := 1080.0

# ---- Output, read by the stage and the renderer. ----

## Where the point between the feet is, in screen pixels.
var foot_x := 0.0
var foot_y := 0.0
## What the mate is doing.
var state: State = State.IDLE
## How many times the mate has dropped off ([method sleep], [method go_to_bed]): one nap is told
## from the next by it (a power nap's timer wakes the mate only from its own, see [Timers]).
var nap_count := 0
## The whole-body pose for this frame.
var body := BodyPose.identity()
## The limb pose for this frame (only rigged characters use it).
var limbs := LimbPose.rest()
## Which way the mate faces: +1 right, -1 left.
var facing := 1
## Seconds since the current clip started.
var clip_time := 0.0
## Seconds since the mate was created; drives breathing and other ambient motion.
var time := 0.0
## The beat this frame, from the shared [BeatClock].
var beat := 0.0
## Eases between 0 (resting) and 1 (dancing). Used for the floor lights.
var energy := 0.0
## Angle in degrees that loose parts (cables, drawstrings) trail behind the body.
var trail := 0.0
## This mate's particles.
var particles := ParticleSystem.new()

## True while a game ([HideAndSeek]) or fishing ([Fishing]) has the mate: it does not wander, meet
## up, join a party or choose anything else to do by itself, and the others do not come over to it.
var playing := false
## True while the mate is behind a bush in a game: it is not drawn, and the others do not bump
## into it.
var hidden := false
## True while it counts in a game, eyes shut (a drawn character shuts them; a picture sits).
var eyes_shut := false
## How fast it walks, in its usual walking speeds (a game has it hurry).
var walk_speed := 1.0
## While fishing: true while it reels in (it shows its fish_reel clip), and true while something
## quick happens at the pond rather than a wait for a bite (the app then draws every frame). Set by
## [Fishing].
var reeling := false
var fishing_busy := false
## While reeling in: how hard it tugs now, from 0 to 1, in step with its reeling clip (set by
## [Fishing]; a drawn buddy's arms pull to it).
var reel_tug := 0.0
## While fishing (set by [Fishing]): "idle" while it waits to put away what it holds (it carries on
## with its idle clip, till fish_stow can be shown and, if that is soon, till idle comes round to
## its first frame, which fish_stow starts from), "stow" while it puts it away (its fish_stow clip),
## "unstow" while it takes it out again (fish_unstow), "stand" while it packs up as itself, with no
## rod (its idle clip: see [method Fishing.stop]), and "" the rest of the time.
var fish_step := ""
## True while what it holds is put away to fish (from the end of fish_stow to fish_unstow): it then
## walks in its fish_walk clip and stands in fish_hold, so that the thing stays out of sight.
var prop_away := false
## How far it bends to pick something up, from 0 to 1 (set by [Fishing]): it leans the way it
## faces, a little lower.
var stoop := 0.0
## True from when it takes up its rod ([method fish]) until it is done fishing ([method
## stop_fishing]), the walks to its catch and back included: a pat, a treat or a break reminder
## then find it fishing (see [method is_fishing]), even as it walks.
var fishing_trip := false
## While it has gone to fetch its catch (set by [Fishing]): where it fishes from, in screen pixels,
## which the other mates then leave free as they would the end of its walk (see [method reach]);
## NAN the rest of the time.
var keep_free_to := NAN
## How fast its feet went sideways in the last frame, in pixels a second, however they were moved
## (a walk, a slide, or a dance move or action that travels: [method velocity] leaves those out).
var foot_speed := 0.0

## The toy under the mate ([enum Toy]): out while it is used, and while it folds away afterwards.
var toy: Toy = Toy.NONE
## Where the toy stands: the middle of it, on the floor under the mate's feet (screen pixels).
var toy_x := 0.0
var toy_y := 0.0
## How much of the toy there is, from 0 (none: springing up, or folded away) to 1.
var toy_shown := 0.0
## How far a trampoline's mat is pressed down by a landing, from 0 to 1 (of [constant MAT_GIVE]).
var toy_sag := 0.0
## The stick ([method poke_with_stick]): seconds since it came, or a negative number while there is
## none; and which side of the mate it pokes from (-1 its left, 1 its right).
var stick_t := -1.0
var stick_side := 1
## The other programs' windows this mate can perch on ([Perches]): handed over by the stage every
## frame, like the screen edges; null where perching is off or cannot be (inside a room).
var ledges: Perches = null
## How much room (in its heights) a window's top edge must leave below the top of the screen for this
## mate to perch on it: [constant LEDGE_HEADROOM], and more for a tall hat (the stage sets it, see
## [method MateStage._apply_layout]), so that the hat is not cut off at the top of the screen.
var headroom := LEDGE_HEADROOM
## How far its window reaches out on each side of its feet, in its heights, while it wears a hat,
## which most hats make wider: more so a hat with a brim or a tall one (the stage sets it, see
## [method MateStage._apply_layout]). A pond it fishes at keeps clear of it (see [method
## Fishing.pond_gap]). 0 with no hat, or with no stage to set it (a brain on its own, as in the
## checks): the pond then keeps clear of a window of the usual width.
var side_room := 0.0

var _clock: BeatClock
var _conductor: Conductor
var _settings: AppSettings
var _rng: RandomNumberGenerator
var _character: CharacterBase

var _base_x := 0.0
var _base_y := 0.0
var _state_time := 0.0
var _state_duration := 2.0
var _awake := 0.0
var _clip := "idle"

var _last := MoveFrame.neutral()
var _blend_from := MoveFrame.neutral()
var _blend_t := 1.0
var _blend_dur := 0.0

var _session: DanceSession = null
var _seen_serial := -1
var _move_dir := 1
var _prev_move_t := 0.0
var _last_note_beat := -9223372036854775807

var _walk_target := 0.0
var _walk_phase := 0.0
var _drag_x := 0.0
var _drag_y := 0.0
var _swing := 0.0
var _swing_v := 0.0
var _vx := 0.0
var _vy := 0.0
# In this flight (since drop()): how much of the sideways speed is its own, from the throw or a
# knock, rather than lent it by a mate's head it slides over (see own_speed()), in pixels per
# second; and how long it has ridden along over heads so far, thrown along, in seconds (see skim()).
var _own_vx := 0.0
var _skim_t := 0.0
# Recent drag positions (time, x, y), used to work out the throwing speed. Kept in
# 64-bit float arrays so they stay precise even after the app has run for days.
var _sample_t := PackedFloat64Array()
var _sample_x := PackedFloat64Array()
var _sample_y := PackedFloat64Array()

var _land_t := 10.0
var _impact := 0.0
var _poke_t := 10.0
# Which side the last poke came from, -1 (left) to 1 (right) of the middle of the mate.
var _poke_side := 0.0
# Petting: until when (in [member time]) this petting goes on counting as one, and when the
# hearts last came out.
var _petted_until := -INF
var _pet_hearts_at := -INF
# The treat being eaten (EAT), and the particle that draws it.
var _treat := ""
var _treat_p: Particle = null
# Moods: how full (treats, at time _fed_at), the recent pokes, until when it is dizzy, the stars
# that go round its head while it is, and the head shake when a treat is turned down.
var _fullness := 0.0
var _fed_at := 0.0
var _poke_times := PackedFloat64Array()
var _dizzy_until := -INF
var _dizzy_stars: Array[Particle] = []
# How much of the dizzy sway shows, from 0 to 1: it eases in and out over DIZZY_EASE seconds.
var _sway := 0.0
var _refuse_t := 10.0
# Toys: whether the toy is still wanted (false once the mate is off it: it folds away); on the
# trampoline, the part of the turn it is in (see _bounce_frame), how long it has been in it, how
# many landings are left, how fast it left the mat, how long it is in the air, which way it
# somersaults (0: it does not), and whether a poke asked for a big one.
var _toy_wanted := false
var _bounce_part := 0
var _bounce_t := 0.0
var _bounces_left := 0
var _bounce_v := 0.0
var _bounce_air := 0.0
var _flip := 0
var _boost := false
var _bounces_done := 0
# A bump from another mate (see bump()): how long ago, which way it was pushed, and how hard.
var _bump_t := 10.0
var _bump_side := 0
var _bump_strength := 0.0
# Sliding along the floor after being knocked by a thrown mate, in pixels per second.
var _slide_v := 0.0
# The stretch of floor this mate can walk along without bumping into another (see
# set_free_span), and how long ago the crowd said so.
var _free_from := -INF
var _free_to := INF
var _free_age := INF
# True while the walk is one the mate chose itself (wandering), which is ended early when another
# mate is in the way; false for a walk it was sent on (walk_to).
var _wandering := false
var _blink_in := 2.0
var _blink_t := 0.0
var _zzz_in := 0.0
var _hover := false
var _look_x := 0.0
var _look_y := 0.0
var _prev_foot_x := 0.0
var _trail_v := 0.0

# The character's action being done (State.ACT). It waits for its pictures before it starts,
# and is played as drawn (side 1) or the other way round (-1), whichever leaves it room to go
# where it goes.
var _action: ActionClip = null
var _action_waiting := false
var _action_wait := 0.0
var _action_side := 1

# Meeting the other mates (see MeetUps): who they are, the get-together this mate is at, and the
# mate it is walking over to.
var _meet_ups: WeakRef = null
var _mingle_rest := 0.0  # seconds before it wants company again
var _greet_in := -1.0    # seconds until it says hello at a get-together
var _gathering: Gathering = null
var _visiting: WeakRef = null
var _visit_side := 1

# Perching (see ledges): the window it stands on (0 on the floor), where that window was when last
# looked at, and the height of its ledge; how long it has been up there, how long it means to stay,
# and how long before it climbs up again by itself; how long a window in front has covered its feet.
var _ledge_id := 0
var _ledge_at := Rect2i()
var _ledge_y := 0.0
var _perched_t := 0.0
var _perch_for := INF
var _perch_rest := 0.0
var _covered_t := 0.0
# Walking off the end of its ledge (the side, +1 or -1), to hop down; 0 otherwise.
var _step_off := 0
# Falling through the windows to the floor (a new mate dropping in), not onto them.
var _through := false
# Getting up onto a window (State.CLIMB): which one, how ("wall" up its side, "leap"), the part of it
# (0 crouch or walk to the wall, 1 up the side, 2 over the top), the side of the window it is on
# (+1: on its left, facing right), where its feet go up, and where they come out on top.
var _climb_to := 0
var _climb_how := ""
var _climb_part := 0
var _climb_side := 1
var _climb_x := 0.0
var _climb_over := Vector2.ZERO
# In the air on a leap up onto a window, from the floor (see leaping()), and the height of the top
# edge it leapt for.
var _leaping := false
var _leap_y := 0.0


func _init(clock: BeatClock, conductor: Conductor, settings: AppSettings, character: CharacterBase,
		rng: RandomNumberGenerator = null) -> void:
	_clock = clock
	_conductor = conductor
	_settings = settings
	_character = character
	if rng == null:
		rng = RandomNumberGenerator.new()
		rng.randomize()
	_rng = rng


# ---- Character ------------------------------------------------------------------

## The character this brain drives.
func get_character() -> CharacterBase:
	return _character


## Swaps the character. A dance made of the old character's own clips is stopped, because
## those clips mean nothing to the new one, and so is an action, unless the new character has
## an action by that name too.
func set_character(value: CharacterBase) -> void:
	_character = value
	if _session != null and _session != _conductor.session and (_gathering == null or _session != _gathering.session):
		_stop_own_session()
	if state == State.ACT and (_action == null or _find_action(_action.id) == null):
		_set_state(State.IDLE, _random_idle(), 0.3)


## The animation clip to show this frame ("idle", "walk", "dance_ice_skate"...).
func clip() -> String:
	return _clip


## True while dancing.
func is_dancing() -> bool:
	return state == State.DANCE


## The menu name of the move being danced, or an empty string.
func current_move_name() -> String:
	if state == State.DANCE and _session != null:
		return _session.current.display_name
	return ""


## True while the mate is doing one of its character's actions.
func is_acting() -> bool:
	return state == State.ACT


## The menu name of the action being done, or an empty string.
func current_action_name() -> String:
	return _action.display_name if state == State.ACT and _action != null else ""


## The other mates on the desktop, for meeting up, if this one is among them (see [MeetUps]).
func meet_ups() -> MeetUps:
	return _meet_ups.get_ref() if _meet_ups != null else null


## Called by [MeetUps] as this mate joins it ([param joined] null as it leaves).
func join_meet_ups(joined: MeetUps) -> void:
	_meet_ups = weakref(joined) if joined != null else null


## The get-together this mate is at (saying hello, or dancing), or null.
func gathering() -> Gathering:
	return _gathering


## Puts the feet at this screen position, without any animation. (Off any window it stood on: if
## that is in mid-air, it falls from there.)
func place(x: float, y: float) -> void:
	_ledge_id = 0
	_base_x = x
	foot_x = x
	_prev_foot_x = x
	_base_y = y
	foot_y = y


## Lets go of the mate in mid-air so it falls, with an optional push (pixels per second; a push
## that is not a number is left out). It comes down on the floor, or on the top edge of another
## program's window that it meets on the way down (see [member ledges]); with [param through] true,
## it falls past the windows to the floor.
func drop(vx: float = 0.0, vy: float = 0.0, through: bool = false) -> void:
	_vx = vx if is_finite(vx) else 0.0
	_vy = vy if is_finite(vy) else 0.0
	_own_vx = _vx
	_skim_t = 0.0
	_ledge_id = 0
	_through = through
	# A new mate drops in before its first frame is drawn, so this is early notice.
	_character.prepare("fall")
	_set_state(State.FALL, 0.0, 0.1)


# ---- Commands (called from the menu and the mouse) --------------------------------

## Every dance this mate knows, switched on or not: the character's own clips first, then
## the built-in moves.
func all_moves() -> Array[DanceMove]:
	var list: Array[DanceMove] = []
	for dance_clip in _character.dance_clips:
		# Repeat a short clip until the move lasts at least four beats.
		var length := maxf(0.25, dance_clip.seconds * _clock.get_bpm() / 60.0)
		var total := length
		while total < 4.0:
			total += length
		list.append(Moves.from_clip(dance_clip.id, dance_clip.display_name, total))
	list.append_array(Moves.all())
	return list


## The dances this mate does: its own and the built-in ones, less any the user switched off
## (in the "Moves to use" menu). Never empty, because some built-in move is always on.
func available_moves() -> Array[DanceMove]:
	var built_in := _settings.built_in_moves()
	var list: Array[DanceMove] = []
	for move in all_moves():
		var on := built_in.has(move) if move.clip == "" else _settings.move_enabled(key_of(move))
		if on:
			list.append(move)
	return list


## How a move is named in the settings: a built-in move by its id ("backflip"), and a
## character's own dance by the character and its clip ("kori/dance_meltdown"), because
## its clips belong to that character alone.
func key_of(move: DanceMove) -> String:
	if move.clip == "":
		return move.id
	return "%s/%s" % [_character.id, move.id]


## Every action this mate's character has, switched on or not.
func all_actions() -> Array[ActionClip]:
	return _character.action_clips


## The character's actions, less any the user switched off (in "Moves to use"). Often empty.
func available_actions() -> Array[ActionClip]:
	var list: Array[ActionClip] = []
	for action in all_actions():
		if _settings.move_enabled(action_key(action)):
			list.append(action)
	return list


## How an action is named in the settings: by the character and its clip
## ("kori/action_skate_off"), as its clips are no one else's.
func action_key(action: ActionClip) -> String:
	return "%s/%s" % [_character.id, action.id]


func _find_action(id: String) -> ActionClip:
	for action in all_actions():
		if action.id == id:
			return action
	return null


## Does one of the character's actions: plays its clip once from the start, at its own speed,
## and then goes back to standing about. It keeps no beat, so there are no notes and no dance
## floor, and a dance party leaves the mate be until it is done. Being picked up, or told to sit,
## nap or dance, cuts it short. An action that goes somewhere takes the mate there, and is played
## the other way round if that is the way with room for it. It starts once its pictures have been
## read, so that none of it is missed; until then the mate stands as it was. Returns false if the
## character has no action [param id].
func do_action(id: String) -> bool:
	var action := _find_action(id)
	if action == null:
		return false
	_stop_own_session()
	_character.prepare(action.id)
	_action = action
	_awake = 0.0
	_action_waiting = true
	_action_wait = 0.0
	_action_side = _side_with_room(action.travel) if action.travel != null else 1
	_set_state(State.ACT, action.seconds, 0.25)
	return true


## Does one of the actions that are switched on, picked at random, as a mate does now and then by
## itself. An action that goes somewhere is only picked when its journey fits the mate's free
## stretch of floor one way or the other ([method free_span]), so that it does not run into the
## other mates. False if there is none to do.
func start_random_action() -> bool:
	var pool: Array[ActionClip] = []
	for action in available_actions():
		if action.travel == null or minf(_travel_overflow(action.travel, 1), _travel_overflow(action.travel, -1)) <= 0.0:
			pool.append(action)
	if pool.is_empty():
		return false
	return do_action(pool[_rng.randi_range(0, pool.size() - 1)].id)


## Which way round to play an action that travels: as it is showing now (1 as drawn, -1
## mirrored) if that keeps it on its free stretch of floor ([method free_span]: up to the screen
## edges, and up to the other mates when they bump into each other), and if not, whichever way
## goes less far past it.
func _side_with_room(travel: ClipTravel) -> int:
	var now := -1 if facing * _character.natural_facing < 0 else 1
	return -now if _travel_overflow(travel, -now) < _travel_overflow(travel, now) - 1.0 else now


## How far (pixels) an action's journey played on [param side] (1 as drawn, -1 mirrored) would go
## past the mate's free stretch of floor, from where it stands now: 0 when it fits. (Where it
## stands counts as free, as it may stand a hair inside the gap kept to a neighbour.)
func _travel_overflow(travel: ClipTravel, side: int) -> float:
	var free := free_span()
	var a := foot_x + side * travel.min_heights * height
	var b := foot_x + side * travel.max_heights * height
	return maxf(0.0, minf(free.x, foot_x) - minf(a, b)) + maxf(0.0, maxf(a, b) - maxf(free.y, foot_x))


## Dances these moves in order, then goes back to idling.
func start_dance(moves: Array[DanceMove]) -> void:
	# The later moves are still beats away: time for their pictures to be loaded.
	for move in moves:
		_character.prepare(move.clip if move.clip != "" else "dance")
	var session := DanceSession.from_list(_clock.beat(), moves)
	if session != null:
		_begin_session(session)


## Dances [param count] different moves picked at random.
## With [param allow_travel] false, moves that walk across the floor are left out.
func start_random_dance(count: int = 4, allow_travel: bool = true) -> void:
	var pool: Array[DanceMove] = []
	for move in available_moves():
		if allow_travel or not move.travels:
			pool.append(move)
	var picks: Array[DanceMove] = []
	while picks.size() < count and not pool.is_empty():
		var index := _rng.randi_range(0, pool.size() - 1)
		picks.append(pool[index])
		pool.remove_at(index)
	start_dance(picks)


## Stops dancing and goes back to idling.
func stop_dance() -> void:
	if state != State.DANCE:
		return
	leave_gathering(true)
	_stop_own_session()
	_set_state(State.IDLE, _random_idle(), 0.3)


## Sits down for a while.
func sit() -> void:
	_stop_own_session()
	_set_state(State.SIT, 6.0 + _rng.randf() * 8.0, 0.35)


## Takes a nap of [param seconds], or of 25 to 55 seconds picked at random when that is 0.
## (A click wakes the mate either way.) In bed, it sleeps on there, at least that long.
func sleep(seconds: float = 0.0) -> void:
	if in_bed():
		_state_duration = maxf(_state_duration, _state_time + (seconds if seconds > 0.0 else 25.0))
		return
	_stop_own_session()
	_zzz_in = 0.8
	_set_state(State.SLEEP, seconds if seconds > 0.0 else 25.0 + _rng.randf() * 30.0, 0.5)
	nap_count += 1
	happened.emit("nap", "")


## Lets the mate sleep on in the nap it is taking, for at least [param seconds] more: the same nap
## (unlike [method sleep], which starts another and emits "nap" again). Nothing if it is not asleep.
func sleep_on(seconds: float) -> void:
	if state == State.SLEEP:
		_state_duration = maxf(_state_duration, _state_time + seconds)


## Walks over to [param x] (screen pixels), kept inside the screen edges (and on the window it is
## on: see [method walk_span]).
func walk_to(x: float) -> void:
	_stop_own_session()
	_walk_target = _clamp_walk(x)
	_wandering = false
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)


## Wakes up from a nap.
func wake() -> void:
	_awake = 0.0
	_set_state(State.IDLE, _random_idle(), 0.3)


## The mouse has picked the mate up.
func begin_drag() -> void:
	_stop_own_session()
	_drag_x = foot_x
	_drag_y = foot_y
	_swing = 0.0
	_swing_v = 0.0
	_sample_t.clear()
	_sample_x.clear()
	_sample_y.clear()
	# What is carried is dropped sooner or later.
	_character.prepare("fall")
	_set_state(State.DRAG, 0.0, 0.12)


## The mouse is carrying the mate: put the feet here.
func drag_to(x: float, y: float) -> void:
	_drag_x = x
	_drag_y = y


## The mouse has let go. The mate is thrown with the speed the mouse was moving at.
func end_drag() -> void:
	if state != State.DRAG:
		return
	var moving := _drag_velocity()
	var vx := moving.x
	var vy := moving.y
	var limit := 26.0 * height
	vx = clampf(vx, -limit, limit)
	vy = clampf(vy, -limit, limit)
	_awake = 0.0
	if Vector2(vx, vy).length() >= THROW_SPEED * height:
		happened.emit("throw", "")

	# Let go of gently with its feet just inside another program's title bar, it stands on top of it.
	var caught := _ledge_caught() if Vector2(vx, vy).length() < THROW_SPEED * height else null
	if caught != null:
		_base_y = caught.y
		foot_y = caught.y
		_impact = 0.35
		_land_t = 0.0
		_set_state(State.IDLE, _random_idle(), 0.2)
		_perch_on(caught)
	elif not _settings.gravity or _base_y >= floor_y - 1.0:
		if _base_y > floor_y:
			_base_y = floor_y
		_impact = 0.35
		_land_t = 0.0
		_set_state(State.IDLE, _random_idle(), 0.2)
	else:
		drop(vx, vy)


## A burst of confetti, for good news (an achievement). Nothing when effects are switched off.
func celebrate() -> void:
	if _settings.effects:
		_emit(DanceMove.Fx.CONFETTI)
		_emit(DanceMove.Fx.SPARKLE)


## A single click: a happy little hop and some hearts, leaning away from [param side], where it
## was poked (-1 its left edge, 1 its right, 0 the middle). With moods on, a mate poked
## [constant DIZZY_POKES] times in a few seconds gets dizzy, and further pokes only make it
## dizzier until it gets over it (or is petted).
func poke(side: float = 0.0) -> void:
	_hop(side)
	happened.emit("poke", "")
	if Features.on("moods", _settings):
		while not _poke_times.is_empty() and time - _poke_times[0] > DIZZY_WINDOW:
			_poke_times.remove_at(0)
		_poke_times.append(time)
		if _poke_times.size() >= DIZZY_POKES and not is_dizzy():
			_poke_times.clear()
			_dizzy_until = time + DIZZY_SECONDS
			happened.emit("dizzy", "")
		elif is_dizzy():
			_dizzy_until = maxf(_dizzy_until, time + 1.0)
	if not is_dizzy():
		_emit(DanceMove.Fx.HEARTS)
	if state == State.BOUNCE:
		_boost = true  # (the next bounce is the big one)
	elif state == State.SLEEP:
		happened.emit("wake_up", "")
		wake()
	elif state == State.SIT:
		_set_state(State.IDLE, _random_idle(), 0.3)


## A stroke of the hand: the pointer moving to and fro over the mate (see [StrokeDetector]), or,
## with [param from_menu] true, Pet in its menu. The mate stops what it is doing, leans into it
## and throws out hearts, for a little while after the last stroke. A sleeping mate sleeps on,
## contented, a little longer; one eating a treat finishes it; one fishing fishes on; a dizzy one
## gets over it. Nothing
## happens while it is carried, in the air, climbing up a window or behind a bush in hide and seek
## (false). Emits "pet" when a petting begins, not at every stroke.
func pet(from_menu: bool = false) -> bool:
	if state == State.DRAG or state == State.FALL or hidden or climbing_up():
		return false
	_dizzy_until = -INF
	_poke_times.clear()
	if time > _petted_until:
		happened.emit("pet", "")
	var linger := PET_FROM_MENU if from_menu else PET_LINGER
	_petted_until = time + linger
	if state == State.SLEEP or state == State.EAT or is_fishing():
		# Asleep, it sleeps on a little longer; eating, it finishes its treat; fishing (walking to
		# its catch too), it fishes on. Hearts either way.
		if state == State.SLEEP:
			_state_duration = maxf(_state_duration, _state_time + 8.0)
		if time - _pet_hearts_at >= PET_HEARTS_EVERY:
			_pet_hearts_at = time
			_emit(DanceMove.Fx.HEARTS)
		return true
	if state != State.PET:
		_stop_own_session()
		_character.prepare(PET_CLIP)
		_set_state(State.PET, linger, 0.25)
	else:
		_state_duration = maxf(_state_duration, _state_time + linger)
	return true


## True while the mate is being petted.
func is_petted() -> bool:
	return state == State.PET


## Gives the mate a treat, one of [constant TREATS] ("" picks one at random). It stops what it is
## doing (waking up if asleep), watches the treat drop in, eats it in three bites with crumbs
## flying, and hops for joy. Returns false, doing nothing, while it is carried, in the air,
## climbing up a window, behind a bush in hide and seek, eating already or fishing (its hands are
## full); and, with moods on,
## when it is full up ([method is_full]): then it shakes its head instead, and emits "full".
func feed(treat: String = "") -> bool:
	if state == State.DRAG or state == State.FALL or state == State.EAT or is_fishing() or hidden or climbing_up():
		return false
	if not TREATS.has(treat):
		treat = TREATS[_rng.randi_range(0, TREATS.size() - 1)]
	var moods := Features.on("moods", _settings)
	if moods and is_full():
		_refuse_t = 0.0
		happened.emit("full", treat)
		return false
	if moods:
		_fullness = fullness() + 1.0
		_fed_at = time
	if state == State.SLEEP:
		_awake = 0.0  # (woken up by it, as by a click: it stays up a while before it naps again)
	_stop_own_session()
	_character.prepare(EAT_CLIP)
	_set_state(State.EAT, EAT_SECONDS, 0.25)
	_treat = treat
	var p := Particle.new()
	p.kind = Particle.Kind.TREAT
	p.variant = TREATS.find(treat)
	p.size = 0.2
	p.life = EAT_SECONDS
	p.max_life = EAT_SECONDS
	p.rot = (_rng.randf() - 0.5) * 0.4
	_treat_p = p
	_place_treat(0.0)
	# (The treat is what is being eaten, not a decoration: it is drawn with effects off too.)
	particles.add(p)
	happened.emit("treat", treat)
	return true


## The treat being eaten (one of [constant TREATS]), or "" when not eating.
func eating() -> String:
	return _treat if state == State.EAT else ""


## How many treats the mate is still full of (it digests one every [constant DIGEST_SECONDS]).
## Always 0 with moods off.
func fullness() -> float:
	if not Features.on("moods", _settings):
		return 0.0
	return maxf(0.0, _fullness - (time - _fed_at) / DIGEST_SECONDS)


## True when the mate is too full for another treat (with moods on).
func is_full() -> bool:
	return fullness() > FULL_AFTER - 0.5


## True while the mate is dizzy from too many pokes (with moods on).
func is_dizzy() -> bool:
	return time < _dizzy_until


# ---- Toys -----------------------------------------------------------------------------------

## Puts a bed under the mate: it springs up where the mate stands, the mate hops in and goes to
## sleep sitting up under the blanket, for a good long while ([constant BED_SECONDS]) unless it is
## woken (a click, a treat, a dance...), when it hops out and the bed folds away. In bed already,
## it sleeps on longer. Returns false, doing nothing, while it is carried, in the air, in a game or
## fishing. Emits "bed".
func go_to_bed() -> bool:
	if not _can_have_toy():
		return false
	if in_bed():
		_state_duration = maxf(_state_duration, _state_time + BED_SECONDS.x)
		return true
	_stop_own_session()
	# (Off the trampoline first, if it is on one: that folds away.)
	_set_state(State.SLEEP, _rng.randf_range(BED_SECONDS.x, BED_SECONDS.y), 0.2)
	_take_out(Toy.BED)
	_zzz_in = CLIMB_SECONDS + 0.6
	nap_count += 1
	happened.emit("bed", "")
	return true


## Puts a trampoline under the mate: it springs up where the mate stands, the mate hops on and
## bounces a few times ([constant BOUNCES]), higher and higher, with a somersault now and then,
## then hops off, and the trampoline folds away. A poke while it bounces makes the next bounce the
## highest, with a somersault. Returns false, doing nothing, while it is carried, in the air, in a
## game or fishing. Emits "bounce".
func bounce() -> bool:
	if not _can_have_toy():
		return false
	if state == State.BOUNCE:
		_bounces_left = maxi(_bounces_left, BOUNCES.x)
		return true
	if state == State.SLEEP:
		_awake = 0.0  # (up and about, as when woken by a click)
	_stop_own_session()
	# (Out of bed first, if it is in one: that folds away.)
	_set_state(State.BOUNCE, 0.0, 0.15)
	_take_out(Toy.TRAMPOLINE)
	_bounce_part = 0
	_bounce_t = 0.0
	_bounces_left = _rng.randi_range(BOUNCES.x, BOUNCES.y)
	_bounces_done = 0
	_bounce_v = 0.0
	_flip = 0
	_boost = false
	happened.emit("bounce", "")
	return true


## A stick comes in from one side of the mate (from [param side], -1 its left or 1 its right; 0
## picks one) and pokes it in the side, once at each of [constant STICK_JABS], each a [method poke],
## then goes. Asleep, the first poke wakes it; on a trampoline, it bounces higher. Returns false,
## doing nothing, while a stick is already about, or while the mate is carried, in the air or
## behind a bush in hide and seek. Emits "stick".
func poke_with_stick(side: int = 0) -> bool:
	if stick_t >= 0.0 or state == State.DRAG or state == State.FALL or hidden:
		return false
	stick_side = signi(side) if side != 0 else (1 if _rng.randf() < 0.5 else -1)
	stick_t = 0.0
	happened.emit("stick", "")
	return true


## True while the mate is in bed ([method go_to_bed]).
func in_bed() -> bool:
	return toy == Toy.BED and _toy_wanted and state == State.SLEEP


## True while the mate has a toy out and is using it (not while it folds away).
func toy_out() -> bool:
	return toy != Toy.NONE and _toy_wanted


## True while a toy moves: springing up or folding away, the mate climbing in or bouncing, or the
## stick about. (The app then draws every frame: see [method MateStage.activity].)
func toy_busy() -> bool:
	if stick_t >= 0.0 or state == State.BOUNCE:
		return true
	if toy == Toy.NONE:
		return false
	return toy_shown < 1.0 or not _toy_wanted or (state == State.SLEEP and _state_time < CLIMB_SECONDS)


## How high the top of the toy is where the mate stands on it (the mattress, or the mat as it gives
## under it), in heights above the floor; 0 with no toy.
func toy_top() -> float:
	match toy:
		Toy.BED:
			return BED_LIFT * toy_shown
		Toy.TRAMPOLINE:
			return TRAMPOLINE_LIFT * toy_shown - MAT_GIVE * toy_sag
	return 0.0


## How wide the toy out is, in heights (0 with none).
func toy_width() -> float:
	match toy:
		Toy.BED:
			return BED_WIDTH
		Toy.TRAMPOLINE:
			return TRAMPOLINE_WIDTH
	return 0.0


## Folds the toy away now, if there is one (the mate gets off it first, if it is on it); and takes
## the stick away. Used when a toy is switched off.
func put_toys_away() -> void:
	stick_t = -1.0
	if not toy_out():
		return
	if state == State.SLEEP or state == State.BOUNCE:
		_set_state(State.IDLE, _random_idle(), 0.3)
		_hop()
	_toy_wanted = false


func _can_have_toy() -> bool:
	if state == State.DRAG or state == State.FALL or state == State.FISH or state == State.CLIMB or hidden or playing:
		return false
	if _ledge_id == 0:
		return true
	# (Up on a window, only where the toy fits on its title bar.)
	var ledge: Perches.Ledge = ledges.ledge_of(_ledge_id, foot_x) if ledges != null else null
	return ledge != null and ledge.holds(foot_x, 0.5 * maxf(BED_WIDTH, TRAMPOLINE_WIDTH) * height)


# Puts [param kind] under the mate's feet, springing up from nothing (unless the same toy is still
# folding away there, which then springs back).
func _take_out(kind: Toy) -> void:
	if toy != kind or absf(toy_x - foot_x) > 1.0:
		toy_shown = 0.0
	toy = kind
	toy_x = foot_x
	toy_y = foot_y
	toy_sag = 0.0
	_toy_wanted = true


# Once a frame: the toy springs up or folds away, the stick comes, pokes and goes, and a mate
# pushed off its toy (by another, or the screen getting smaller) gets off it.
func _update_toys(dt: float) -> void:
	if toy != Toy.NONE:
		if _toy_wanted and absf(foot_x - toy_x) > TOY_SLIP * height and (state == State.SLEEP or state == State.BOUNCE):
			_set_state(State.IDLE, _random_idle(), 0.3)
		toy_shown = move_toward(toy_shown, 1.0 if _toy_wanted else 0.0, dt / TOY_POP)
		if not _toy_wanted:
			toy_sag = move_toward(toy_sag, 0.0, dt * 6.0)
			if toy_shown <= 0.0:
				toy = Toy.NONE
	if stick_t >= 0.0:
		var before := stick_t
		stick_t += dt
		for jab: float in STICK_JABS:
			if before < jab + STICK_JAB * 0.35 and stick_t >= jab + STICK_JAB * 0.35:
				# (The moment the stick is in furthest.)
				poke(stick_side)
		if stick_t >= STICK_SECONDS or state == State.DRAG or state == State.FALL or hidden:
			stick_t = -1.0


## How far in the stick is [param t] seconds after it came: 0 out at the side, 1 touching the mate,
## more while it jabs; and how much of it shows (0 to 1).
static func stick_reach(t: float) -> Vector2:
	if t < 0.0:
		return Vector2.ZERO
	var come := Ease.out_cubic(Ease.clamp01(t / 0.45))
	var go := Ease.clamp01((t - (STICK_SECONDS - 0.5)) / 0.5)
	var reach := come * (1.0 - Ease.in_out(go))
	for jab: float in STICK_JABS:
		var u := (t - jab) / STICK_JAB
		if u > 0.0 and u < 1.0:
			# Quick in, slower out.
			reach += 0.45 * (Ease.out_cubic(u / 0.35) if u < 0.35 else 1.0 - Ease.in_out((u - 0.35) / 0.65))
	return Vector2(reach, Ease.clamp01(minf(t / 0.3, (STICK_SECONDS - t) / 0.35)))


## Catches the user's eye for a break reminder ([BreakReminders]): [param act] is [constant ACT_HOP]
## (a happy hop and hearts), [constant ACT_DANCE] (a short dance on the spot), or the id of one of
## the character's own dances or actions. A mate that is sitting or napping gets up first; one that
## is carried, falling or at a dance party only throws out hearts, and one fishing hops.
func remind(act: String) -> void:
	_emit(DanceMove.Fx.HEARTS)
	if state == State.DRAG or state == State.FALL or _conductor.party_on:
		return
	if is_fishing() or climbing_up():
		_hop()  # (it keeps fishing, fetching its catch or climbing: a hop catches the eye well enough)
		return
	if state == State.SLEEP or state == State.SIT:
		wake()
	if act == ACT_DANCE:
		start_random_dance(1, false)
		return
	if do_action(act):
		return
	for move in all_moves():
		if move.clip != "" and move.clip == act:
			var twice: Array[DanceMove] = [move, move]
			start_dance(twice)
			return
	_hop()  # the hop it does when it is clicked


## True if [method remind] with [param act] would have the mate dance or do one of its actions,
## were it free to: [constant ACT_DANCE] with a dance on the spot switched on, or the id of a
## dance or an action its character has. False for a hop, and for what it would only hop for.
func has_reminder_move(act: String) -> bool:
	if act == ACT_HOP or act == "":
		return false
	if act == ACT_DANCE:
		for move in available_moves():
			if not move.travels:
				return true
		return false
	if _find_action(act) != null:
		return true
	for move in all_moves():
		if move.clip != "" and move.clip == act:
			return true
	return false


## True while the mate could start a reminder's dance or action now and is not at one: standing,
## walking or sitting on the floor, with no dance party on. (Not dancing or in the middle of an
## action already; not carried, falling, fishing, climbing or hiding; and not napping, in bed, on
## the trampoline, being petted or eating, which it is left to.) [Reminders] then has it do the
## move again while its note is unanswered.
func free_for_reminder_move() -> bool:
	return (state == State.IDLE or state == State.WALK or state == State.SIT) and not _conductor.party_on \
			and not hidden and not climbing_up() and not is_fishing()


# ---- Games (called by [HideAndSeek]) ------------------------------------------------------

## Sits down to count, eyes shut, for [param seconds] at most (the game stands it up when it is
## done: see [method stand_up]).
func count(seconds: float) -> void:
	_stop_own_session()
	eyes_shut = true
	_set_state(State.SIT, seconds, 0.35)


## Gets up, if it is sitting, and opens its eyes.
func stand_up() -> void:
	eyes_shut = false
	if state == State.SIT:
		_set_state(State.IDLE, _random_idle(), 0.3)


## Turns to look left (-1) or right (1).
func face(side: int) -> void:
	if side != 0:
		facing = side


## Ducks down behind a bush: no longer drawn, with a few leaves flying up. It stands still there.
func hide_away() -> void:
	_stop_own_session()
	hidden = true
	_set_state(State.IDLE, INF, 0.0)
	_emit_leaves()


## Pops out from behind its bush, to [param x] beside it, with a few leaves flying up.
func come_out(x: float) -> void:
	if not hidden:
		return
	_emit_leaves()
	hidden = false
	place(_clamp_x(x), foot_y)
	_set_state(State.IDLE, _random_idle(), 0.0)


## Good news in a game: a happy hop with hearts, and confetti.
func cheer() -> void:
	_hop()
	_emit(DanceMove.Fx.HEARTS)
	celebrate()


## Not what it hoped for (an old boot on its line): it shakes its head.
func shrug() -> void:
	_refuse_t = 0.0


# ---- Fishing (called by [Fishing]) --------------------------------------------------------------

## Takes up its rod, facing [param side] (where the pond is: 1 right, -1 left), and stays there,
## fishing, until [method stop_fishing] or until anything else (a drag, a dance, a nap) takes it
## away. Returns false, doing nothing, while it is carried, in the air or hidden in a game.
func fish(side: int) -> bool:
	if state == State.DRAG or state == State.FALL or hidden:
		return false
	_stop_own_session()
	if state == State.SLEEP:
		_awake = 0.0
	face(side)
	_character.prepare(FISH_HOLD_CLIP)
	_character.prepare(FISH_REEL_CLIP)
	if _character.has_clip(FISH_STOW_CLIP) and not prop_away:
		_character.prepare(FISH_STOW_CLIP)
	playing = true
	fishing_trip = true
	reeling = false
	_set_state(State.FISH, INF, 0.3)
	show_fish_clip()  # (the rod is drawn at its grip from this frame: see show_fish_clip)
	return true


## Puts the rod down: back to standing about, if it was still fishing, and making its own plans again.
func stop_fishing() -> void:
	reeling = false
	fishing_busy = false
	fish_step = ""
	prop_away = false
	stoop = 0.0
	fishing_trip = false
	keep_free_to = NAN
	playing = false
	if state == State.FISH:
		_set_state(State.IDLE, _random_idle(), 0.3)


## True while it fishes ([method fish]), on its way to its catch and back too.
func is_fishing() -> bool:
	return state == State.FISH or fishing_trip


## Shows at once the clip its fishing now calls for ([member fish_step], [member reeling]), rather
## than from its next frame. [Fishing] moves on after the brain's own frame (taking up its rod
## again, putting away or taking out what it holds), and calls this then: the rod is drawn at the
## grip of the clip shown, and the clip shown before (a walk, say) may have none.
func show_fish_clip() -> void:
	if state != State.FISH:
		return
	var next := _fish_clip()
	if next != _clip:
		_clip = next
		clip_time = 0.0


## Starts the happy little hop a click gives, leaning away from [param side] (where it was poked:
## -1 its left edge, 1 its right, 0 straight up). Every hop goes through here, so that one never
## takes over the lean of an earlier poke.
func _hop(side: float = 0.0) -> void:
	_poke_t = 0.0
	_poke_side = clampf(side, -1.0, 1.0) if is_finite(side) else 0.0


## The mouse is over the mate ([param hover] true) and where it is, from -1 to 1 each
## way, so the eyes can follow it.
func set_hover(hover: bool, look_x: float = 0.0, look_y: float = 0.0) -> void:
	_hover = hover
	_look_x = clampf(look_x, -1.0, 1.0)
	_look_y = clampf(look_y, -1.0, 1.0)


# ---- Other mates (called by [MateCrowd], once every brain has moved) ---------------------------

## True when this mate bumps into the others (the "Mates bump into each other" switch).
func bumps_into_others() -> bool:
	return _settings.collide and not hidden


## True while the mate is on the floor (or, with gravity off, standing in mid-air): standing,
## walking, sitting, asleep, dancing, doing an action, being petted, eating, fishing or bouncing on
## a trampoline (which stands on the floor). False while it is carried or falling.
func on_floor() -> bool:
	return state == State.IDLE or state == State.WALK or state == State.SIT \
			or state == State.SLEEP or state == State.DANCE or state == State.ACT \
			or state == State.PET or state == State.EAT or state == State.FISH or state == State.BOUNCE \
			or (state == State.CLIMB and _climb_part == 0)


## True while dancing in the dance party, in step with every other mate.
func in_party() -> bool:
	return state == State.DANCE and _session != null and _session == _conductor.session


# ---- Perching on other programs' windows (see ledges and Perches) -------------------------

## True while the mate is up on another program's window (standing, walking, sitting... on its
## title bar). Its floor there is that window's top edge; [member floor_y] is still the screen's.
func perched() -> bool:
	return _ledge_id != 0


## The window the mate stands on ([method Perches.ledge_of]), or 0 on the floor.
func ledge_id() -> int:
	return _ledge_id


## The window the mate is on its way up onto ([method climb_onto]): walking to it, crouching to leap
## or climbing up it; 0 when it is not.
func climb_target() -> int:
	return _climb_to


## True while the mate is climbing up the side of a window or hopping over its top (not standing:
## treated like being in the air).
func climbing_up() -> bool:
	return state == State.CLIMB and _climb_part > 0


## True while the mate is in the air on a leap up onto a window ([method climb_onto]), which always
## starts from the screen's floor: from the moment it leaps until it lands on the window or is caught.
## It leaps past the mates on that floor rather than bumping into them (see
## [method MateCrowd.passing]). One that misses (the window went or moved, or a mate knocked it back)
## is no longer leaping once it falls past the height of the window's top edge: it falls as any mate
## does, bumping into the mates on the floor rather than coming down inside them.
func leaping() -> bool:
	return _leaping


## Where the feet may go along the floor it stands on, as x (leftmost) and y (rightmost), in screen
## pixels: the screen, clear of its edges, on the floor; on a window, the part of its top edge
## under the feet that can be seen, clear of its ends by [constant LEDGE_INSET].
func walk_span() -> Vector2:
	var lo := min_x()
	var hi := max_x()
	if _ledge_id == 0 or ledges == null:
		return Vector2(lo, hi)
	var ledge := ledges.ledge_of(_ledge_id, foot_x)
	if ledge == null or not ledge.holds(foot_x, -LEDGE_GRIP * height):
		return Vector2(lo, hi)  # (about to fall: see _ride_ledge)
	var from := maxf(ledge.from_x + LEDGE_INSET * height, lo)
	var to := minf(ledge.to_x - LEDGE_INSET * height, hi)
	# (Walking off an end to hop down, it may go past that end.)
	if _step_off < 0:
		from = lo
	elif _step_off > 0:
		to = hi
	if to < from:
		var middle := clampf((from + to) / 2.0, lo, hi)
		return Vector2(middle, middle)
	return Vector2(from, to)


## Where the mate would come down if it fell now, in screen pixels: the top edge of the window
## under its feet, or the floor. (Its shadow is drawn there while it is in the air.)
func ground_below() -> float:
	if _ledge_id != 0:
		return _ledge_y
	if state == State.DRAG:
		var caught := _ledge_caught()  # (let go of now, it would stand on that one)
		if caught != null:
			return caught.y
	if ledges != null and not _through:
		for ledge in ledges.ledges:  # (highest first)
			if ledge.y >= foot_y - 0.5 and ledge.holds(foot_x) and _usable(ledge):
				return ledge.y
	return floor_y


## True while this mate can stand on other programs' windows at all: it has [member ledges], gravity
## is on, and it is not in a game or behind a bush.
func uses_ledges() -> bool:
	return ledges != null and _settings.gravity and not playing and not hidden


## True if [method climb_onto] would get it up onto a window now.
func can_climb() -> bool:
	return _may_climb() and not _climb_plan(0).is_empty()


## Gets up onto another program's window by itself: walks over to it and climbs up its side or,
## where its side does not come down to the floor, leaps up onto it (from at most
## [constant LEAP_MOST] below). [param id] picks the window (0: the nearest it can get onto). Returns
## false, doing nothing, when there is none, or while it cannot (carried, in the air, playing,
## behind a bush, fishing, with a toy out, on a window already, or with gravity off). Emits "climb".
func climb_onto(id: int = 0) -> bool:
	if not _may_climb():
		return false
	var plan := _climb_plan(id)
	if plan.is_empty():
		return false
	_stop_own_session()
	_climb_how = plan["how"]
	_climb_side = plan["side"]
	_climb_x = plan["x"]
	_climb_over = plan["over"]
	var target: int = plan["id"]
	if absf(_climb_x - foot_x) < 0.05 * height:
		_climb_to = target
		_begin_climb()
	else:
		_walk_target = _climb_x
		_wandering = false
		_walk_phase = 0.0
		_set_state(State.WALK, 0.0, 0.2)
		_climb_to = target  # (after the walk has begun: any other state forgets it)
	happened.emit("climb", "")
	return true


## Gets down off the window it is on: walks to the nearer end of its ledge with the screen's floor
## beyond it and hops off; with no such end (a ledge as wide as the screen), it hops down in front of
## the window. False if it is not on a window, or busy. Emits "get_down".
func get_down() -> bool:
	if _ledge_id == 0 or not on_floor() or state == State.CLIMB:
		return false
	_perch_rest = CLIMB_REST.x + _rng.randf() * (CLIMB_REST.y - CLIMB_REST.x)
	var ledge: Perches.Ledge = ledges.ledge_of(_ledge_id, foot_x) if ledges != null else null
	happened.emit("get_down", "")
	if ledge == null:
		_let_go()
		return true
	_stop_own_session()
	var left_ok := ledge.from_x - 0.5 * height >= min_x()
	var right_ok := ledge.to_x + 0.5 * height <= max_x()
	var side := 0
	if left_ok and right_ok:
		side = -1 if foot_x - ledge.from_x <= ledge.to_x - foot_x else 1
	elif left_ok:
		side = -1
	elif right_ok:
		side = 1
	if side == 0:
		_let_go(facing * 0.5 * height, -STEP_OFF_HOP * height, true)
		return true
	_walk_target = (ledge.from_x if side < 0 else ledge.to_x) + side * 0.5 * height
	_wandering = false
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	_step_off = side  # (after the walk has begun: any other state forgets it)
	return true


## The speed (pixels per second) a leap from [param from] sets off with to come down at [param to]
## (screen pixels), rising [constant LEAP_CLEAR] heights above the higher of the two (but staying a
## height below [param top], the top of the screen), as [method _fall_frame] moves a mate: gravity of
## [constant GRAVITY_ACCEL] heights per second squared, and the air slowing it sideways
## ([constant AIR_DRAG]). [param h] is its height in pixels.
static func leap_speed(from: Vector2, to: Vector2, h: float, top: float) -> Vector2:
	var g := GRAVITY_ACCEL * h
	var apex := maxf(minf(from.y, to.y) - LEAP_CLEAR * h, top + h)
	var up := maxf(from.y - apex, 0.0)
	var down := maxf(to.y - apex, 0.0)
	var vy := -sqrt(2.0 * g * up)
	var t := sqrt(2.0 * up / g) + sqrt(2.0 * down / g)
	var vx := (to.x - from.x) * AIR_DRAG / (1.0 - exp(-AIR_DRAG * t)) if t > 0.0 else 0.0
	return Vector2(vx, vy)


# True if it is free to set off for a window now (see climb_onto).
func _may_climb() -> bool:
	return uses_ledges() and _ledge_id == 0 and on_floor() and state != State.FISH and state != State.CLIMB \
			and not toy_out()


# True if this mate can use [param ledge] now: with gravity on, not playing or hidden, high enough
# above the floor, with room above it, and wide enough on this screen.
func _usable(ledge: Perches.Ledge) -> bool:
	if ledge == null or not uses_ledges():
		return false
	if ledge.y < top_y + headroom * height or ledge.y > floor_y - LEDGE_LEAST_RISE * height:
		return false
	return minf(ledge.to_x, max_x()) - maxf(ledge.from_x, min_x()) >= LEDGE_LEAST_WIDTH * height


# [param x] kept inside walk_span().
func _clamp_walk(x: float) -> float:
	if _ledge_id == 0:
		return _clamp_x(x)
	var span := walk_span()
	return clampf(x, span.x, span.y)


# Starts standing on [param ledge] (landed on it, or got up onto it).
func _perch_on(ledge: Perches.Ledge) -> void:
	_ledge_id = ledge.id
	var rect: Variant = ledges.rect_of(ledge.id) if ledges != null else null
	_ledge_at = (rect as Rect2i) if rect is Rect2i else Rect2i()
	_ledge_y = ledge.y
	_perched_t = 0.0
	_covered_t = 0.0
	_step_off = 0
	_perch_for = PERCH_SECONDS.x + _rng.randf() * (PERCH_SECONDS.y - PERCH_SECONDS.x)
	happened.emit("perch", "")


# Lets go of the window it stands on: it falls (with a push of [param vx], [param vy] pixels per
# second, through the windows below to the floor when [param through] is true), or, with gravity
# off, stays where it is.
func _let_go(vx: float = 0.0, vy: float = 0.0, through: bool = false) -> void:
	_ledge_id = 0
	_step_off = 0
	_covered_t = 0.0
	if _settings.gravity:
		drop(vx, vy, through)


# Once a frame while it stands on a window: it rides along when the window moves (not sideways when
# the window is resized by its left or right side), lets go when the window has gone, can no longer
# be used, jumped further than LEDGE_JUMP, or a window in front has covered the spot under its feet
# for COVER_GRACE; and, walking off an end, hops down.
func _ride_ledge(dt: float) -> void:
	var ledge: Perches.Ledge = ledges.ledge_of(_ledge_id, foot_x) if ledges != null else null
	var rect: Variant = ledges.rect_of(_ledge_id) if ledge != null else null
	if ledge == null or not rect is Rect2i or not _usable(ledge):
		_let_go()
		return
	var now: Rect2i = rect
	var moved := Vector2(now.position - _ledge_at.position)
	if now.end.x == _ledge_at.end.x:
		moved.x = 0.0  # (resized by its left side: the title bar under its feet stays where it was)
	if moved.length() > LEDGE_JUMP * height:
		_let_go()
		return
	if moved != Vector2.ZERO:
		# Carried along with the window. (A window that keeps still changes nothing, so a mate
		# resting on it is not drawn again.)
		_base_x += moved.x
		foot_x += moved.x
		_prev_foot_x += moved.x
		_walk_target += moved.x
		if toy != Toy.NONE:
			toy_x += moved.x
			toy_y += moved.y
	_ledge_at = now
	_ledge_y = ledge.y
	_base_y = ledge.y
	foot_y = ledge.y
	if _step_off != 0:
		var past := (foot_x - ledge.to_x) if _step_off > 0 else (ledge.from_x - foot_x)
		if past >= LEDGE_GRIP * height:
			var side := _step_off
			_let_go(side * WALK_SPEED * walk_speed * height, -STEP_OFF_HOP * height)
		return
	if not ledge.holds(foot_x, -LEDGE_GRIP * height):
		_covered_t += dt
		if _covered_t > COVER_GRACE:
			_let_go()
			return
	else:
		_covered_t = 0.0
	_perched_t += dt


# The highest window top edge this mate could stand on that the path from [param from] to
# [param to] (its feet, this frame) crosses on the way down, and where: [ledge, x]; or [] if none.
func _ledge_crossed(from: Vector2, to: Vector2) -> Array:
	if ledges == null or to.y <= from.y:
		return []
	for ledge in ledges.ledges:  # (highest first)
		if from.y > ledge.y + 1.0 or to.y < ledge.y or not _usable(ledge):
			continue
		var t := clampf((ledge.y - from.y) / (to.y - from.y), 0.0, 1.0)
		var x := lerpf(from.x, to.x, t)
		if ledge.holds(x, 0.1 * height):
			return [ledge, x]
	return []


# A window's top edge that a mate let go of by the mouse at its feet now would stand on: within
# LEDGE_CATCH below its feet (they are just inside the title bar) and holding them. Null if none.
func _ledge_caught() -> Perches.Ledge:
	if ledges == null or _through:
		return null
	for ledge in ledges.ledges:
		if _base_y >= ledge.y - 1.0 and _base_y <= ledge.y + LEDGE_CATCH * height and ledge.holds(_base_x, 0.1 * height) \
				and _usable(ledge):
			return ledge
	return null


# Whether it climbs onto a window by itself now (from _choose_next): never when there are none, or
# so soon after getting down. Takes nothing from the random numbers unless there are windows.
func _try_climb() -> bool:
	if ledges == null or ledges.ledges.is_empty() or _perch_rest > 0.0:
		return false
	return climb_onto()


# What a mate on a window does next: wanders along it, dances on the spot, sits, naps or stands;
# and after a while it gets down again (see PERCH_SECONDS).
func _choose_on_ledge(r: float) -> void:
	if (_perched_t >= _perch_for or (r < 0.1 and _perched_t > PERCH_SECONDS.x)) and get_down():
		return
	if _settings.wander and r < 0.3 and _try_start_walk():
		return
	if _settings.auto_dance and r < 0.4:
		start_random_dance(1, false)
		return
	if r < 0.75:
		sit()
	elif r < 0.85 and _awake > 120.0:
		sleep()
	else:
		_set_state(State.IDLE, _random_idle(), 0.0)


# How to get up onto a window: {"id", "how": "wall" (up its side, which comes down to the floor) or
# "leap", "side" (+1: from the window's left, facing right), "x" (where it sets off from, on the
# floor), "over" (where its feet come out on top)}, for the nearest window it can get onto (or the
# window [param id]); {} if there is none.
func _climb_plan(id: int) -> Dictionary:
	if ledges == null:
		return {}  # (perching switched off, perhaps while it walked over to the window)
	var best := {}
	var best_far := INF
	for ledge in ledges.ledges:
		if (id != 0 and ledge.id != id) or not _usable(ledge):
			continue
		var rect: Variant = ledges.rect_of(ledge.id)
		if not rect is Rect2i:
			continue
		var r: Rect2i = rect
		for side: int in [1, -1]:
			var end := ledge.from_x if side > 0 else ledge.to_x
			var over := Vector2(end + side * 0.5 * height, ledge.y)
			if not ledge.holds(over.x, 0.1 * height) or over.x < min_x() or over.x > max_x():
				continue
			var plan := {}
			# (Only up a side that is the window's own: not where a window in front cuts its edge.)
			var own_side := absf(end - float(r.position.x if side > 0 else r.end.x)) < 1.0
			var wall_x := end - side * 0.5 * height  # (turned on its side, the feet are drawn half a height out)
			if own_side and float(r.end.y) >= floor_y - CLIMB_REACH * height and wall_x >= min_x() and wall_x <= max_x():
				plan = {"id": ledge.id, "how": "wall", "side": side, "x": wall_x, "over": over}
			elif floor_y - ledge.y <= LEAP_MOST * height:
				plan = {"id": ledge.id, "how": "leap", "side": side, "x": clampf(over.x - side * height, min_x(), max_x()),
					"over": over}
			else:
				continue
			var far := absf(float(plan["x"]) - foot_x)
			if far < best_far:
				best_far = far
				best = plan
	return best


# At the foot of a window (where its climb plan said to go): starts up it, crouching to leap or
# starting up its side. Should the window have moved meanwhile, it walks to where it is now first
# (or gives up, if it can no longer get onto it).
func _begin_climb() -> void:
	var to := _climb_to
	var plan := _climb_plan(to)
	if plan.is_empty():
		_give_up_climb()
		return
	_climb_how = plan["how"]
	_climb_side = plan["side"]
	_climb_x = plan["x"]
	_climb_over = plan["over"]
	if absf(_climb_x - foot_x) > 0.25 * height:
		_walk_target = _climb_x
		_walk_phase = 0.0
		_set_state(State.WALK, 0.0, 0.2)
		_climb_to = to
		return
	facing = _climb_side
	if _climb_how == "wall":
		_climb_part = 1
		_set_state(State.CLIMB, 0.0, 0.25)
	else:
		_climb_part = 0
		_set_state(State.CLIMB, CROUCH_SECONDS, 0.12)
	_climb_to = to


# Gives up getting onto the window (it has gone, or can no longer be used): on the floor it just
# stands there; on the window's side it falls, or, with gravity off, stands upright where it is.
func _give_up_climb() -> void:
	_climb_to = 0
	if _climb_part > 0 and _settings.gravity:
		drop()
	else:
		_set_state(State.IDLE, _random_idle(), 0.2)


# The pose (and the clip to show) while getting onto a window: crouching and leaping (part 0), up
# its side turned on its side and walking up it (part 1), and over the top onto the ledge (part 2).
func _climb_frame(dt: float) -> Array:
	var ledge: Perches.Ledge = ledges.ledge_of(_climb_to, _climb_over.x) if ledges != null and _climb_to != 0 else null
	var rect: Variant = ledges.rect_of(_climb_to) if ledge != null else null
	if ledge == null or not rect is Rect2i or not _usable(ledge):
		_give_up_climb()
		return [MoveFrame.neutral(), "idle"]
	var r: Rect2i = rect
	var side_x := float(r.position.x if _climb_side > 0 else r.end.x)
	# (Where its feet come out on top, half a height in from the end it climbs at, as the window is
	# now: it may have moved since the climb was planned.)
	var end := ledge.from_x if _climb_side > 0 else ledge.to_x
	var over := Vector2(clampf(end + _climb_side * 0.5 * height, ledge.from_x + 0.1 * height, ledge.to_x - 0.1 * height), ledge.y)
	match _climb_part:
		0:
			var u := Ease.clamp01(_state_time / CROUCH_SECONDS)
			var f := _idle_frame()
			f.body.facing = _climb_side
			f.body.squash(0.16 * u)
			f.limbs.crouch = 0.6 * u
			if _state_time >= CROUCH_SECONDS:
				var speed := leap_speed(Vector2(foot_x, foot_y), over, height, top_y)
				_climb_to = 0
				drop(speed.x, speed.y)
				_leaping = true  # (after the fall has begun: whatever comes next ends it)
				_leap_y = over.y
			return [f, "idle"]
		1:
			# Up the side of the window (which may move meanwhile), turned on its side.
			_climb_x = side_x - _climb_side * 0.5 * height
			_base_x = _climb_x
			_base_y -= CLIMB_SPEED * walk_speed * height * dt
			_walk_phase += dt * 1.9
			var f := MoveFrame.neutral()
			f.body.facing = _climb_side
			f.body.spin = -90.0 * _climb_side
			if _character.is_rigged:
				var s := sin(_walk_phase * TAU)
				f.limbs.leg_l = 3.0 + 10.0 * maxf(0.0, s)
				f.limbs.lift_l = 0.5 * maxf(0.0, s)
				f.limbs.leg_r = 3.0 + 10.0 * maxf(0.0, -s)
				f.limbs.lift_r = 0.5 * maxf(0.0, -s)
				f.limbs.arm_l = 120.0 + 30.0 * s
				f.limbs.arm_r = 120.0 - 30.0 * s
			if _base_y - 0.5 * height <= ledge.y:
				# The middle of it is up at the top: over it goes.
				_base_y = ledge.y + 0.5 * height
				_climb_part = 2
				_set_state(State.CLIMB, CLIMB_OVER_SECONDS, 0.25)
			return [f, "walk"]
		_:
			# Over the top, landing on its feet on the ledge.
			var t := Ease.clamp01(_state_time / CLIMB_OVER_SECONDS)
			var from := Vector2(side_x - _climb_side * 0.5 * height, ledge.y + 0.5 * height)
			_base_x = lerpf(from.x, over.x, Ease.in_out(t))
			_base_y = lerpf(from.y, over.y, t) - 0.25 * height * Ease.arc(t)
			var f := _idle_frame()
			f.body.facing = _climb_side
			if t >= 1.0:
				var id := _climb_to
				_base_x = over.x
				_base_y = over.y
				foot_x = over.x
				foot_y = over.y
				_climb_to = 0
				_set_state(State.IDLE, _random_idle(), 0.15)
				_impact = 0.3
				_land_t = 0.0
				var landed := ledges.ledge_of(id, over.x)
				if landed != null:
					_perch_on(landed)
			return [f, "idle"]


## The furthest left the feet may go, in screen pixels (clear of the screen edge).
func min_x() -> float:
	return left_x + EDGE_MARGIN * height


## The furthest right the feet may go, in screen pixels (clear of the screen edge).
func max_x() -> float:
	return right_x - EDGE_MARGIN * height


## Which way the mate is walking: +1 right, -1 left, or 0 when it is not walking.
func walking_direction() -> int:
	if state != State.WALK:
		return 0
	return 1 if _walk_target - _base_x >= 0.0 else -1


## Where the feet are heading, in screen pixels: the end of the walk while walking, otherwise
## where they are. (The other mates leave room for a walk that has begun: see [method set_free_span].)
func heading_for() -> float:
	return _walk_target if state == State.WALK else foot_x


## The stretch of floor the feet are about to cover, as x (leftmost) and y (rightmost), in screen
## pixels: from where they are to the end of a walk, or the whole of the journey an action is
## taking the mate on (see [ActionClip]), or just where they are; and, for a buddy gone to fetch
## its catch, as far as where it fishes ([member keep_free_to]). [MateCrowd] keeps the others out
## of it, as it does for a walk that has begun.
func reach() -> Vector2:
	var from := minf(foot_x, heading_for())
	var to := maxf(foot_x, heading_for())
	if state == State.ACT and _action != null and _action.travel != null:
		var a := _base_x + _action_side * _action.travel.min_heights * height
		var b := _base_x + _action_side * _action.travel.max_heights * height
		from = minf(from, minf(a, b))
		to = maxf(to, maxf(a, b))
	if is_finite(keep_free_to):
		from = minf(from, keep_free_to)
		to = maxf(to, keep_free_to)
	return Vector2(from, to)


## [MateCrowd] tells the mate, on every frame, the stretch of floor it can walk along without
## bumping into another mate: from [param from_x] to [param to_x] (screen pixels, for its feet;
## -INF and INF where nobody is in the way). Wandering then only picks somewhere in that stretch,
## so a walk is not begun only to be cut short (see [method free_span]), and a walk the mate
## chose itself that now heads past it, because another mate came into the way, ends at its edge
## instead of bumping into the other. (A walk it was sent on with [method walk_to] is left as it is.)
func set_free_span(from_x: float, to_x: float) -> void:
	if is_nan(from_x) or is_nan(to_x):
		return
	_free_from = from_x
	_free_to = to_x
	_free_age = 0.0
	if state == State.WALK and _wandering:
		if _walk_target >= _base_x:
			_walk_target = maxf(_base_x, minf(_walk_target, to_x))
		else:
			_walk_target = minf(_base_x, maxf(_walk_target, from_x))


## The stretch of floor this mate can walk along without bumping into another, as x (from) and
## y (to), in screen pixels for its feet, inside the screen edges: what [MateCrowd] last said (see
## [method set_free_span]), or the whole screen when the mate is on its own or the mates do not
## bump into each other. With mates on both sides close by, x can be more than y.
func free_span() -> Vector2:
	var span := walk_span()
	var lo := span.x
	var hi := span.y
	if _free_age < FREE_SPAN_LIFE and _settings.collide:
		return Vector2(maxf(lo, _free_from), minf(hi, _free_to))
	return Vector2(lo, hi)


## How fast the mate is moving, in screen pixels per second: thrown or falling, carried by the
## mouse, walking, or sliding along the floor after a knock. Zero when it stays where it is.
func velocity() -> Vector2:
	match state:
		State.FALL:
			return Vector2(_vx, _vy)
		State.DRAG:
			return _drag_velocity()
		State.WALK:
			return Vector2(walking_direction() * WALK_SPEED * height + _slide_v, 0.0)
	return Vector2(_slide_v, 0.0)


## Moves a mate that is on the floor sideways by up to [param dx] pixels, never past the screen
## edges, and returns how far it really went. Used to ease mates apart; a mate in the air or
## carried by the mouse is not moved (0 is returned).
func shove(dx: float) -> float:
	if dx == 0.0 or not on_floor() or is_nan(dx):
		return 0.0
	var to := foot_x + dx
	# (A mate already past an edge, because the screen shrank, is not pushed further out; the
	# next update brings it back in. Up on a window, the ends of its title bar are the edges.)
	var span := walk_span()
	if dx > 0.0:
		to = minf(to, maxf(span.y, foot_x))
	else:
		to = maxf(to, minf(span.x, foot_x))
	var moved := to - foot_x
	_base_x += moved
	foot_x = to
	return moved


## Gives a mate on the floor a push of [param vx] pixels per second that slides it along for a
## moment, slowing as it goes: how it feels being hit by a thrown mate.
func slide(vx: float) -> void:
	if not on_floor() or is_nan(vx):
		return
	var limit := MAX_SLIDE * height
	_slide_v = clampf(_slide_v + vx, -limit, limit)


## Another mate bumped into this one, pushing it towards [param side] (+1 right, -1 left, 0 from
## above): a little wobble and a surprised face. [param strength] goes from 0 (a brush) to 1 (a
## hard knock); a hard one wakes it from a nap. Bumps closer together than [constant BUMP_REST]
## seconds count as one, and a mate in the air or carried by the mouse does not wobble.
func bump(side: int, strength: float) -> void:
	if not on_floor() or _bump_t < BUMP_REST or is_nan(strength):
		return
	_bump_t = 0.0
	_bump_side = signi(side)
	_bump_strength = clampf(strength, 0.0, 1.0)
	if state == State.SLEEP and strength >= 0.75:
		wake()


## The mate walked into another one on [param side] (+1: it is to the right): it turns round
## and walks back the way it came, or, with no room behind it, stops. Either way it gives up
## where it was going: over to another mate, or up onto a window or down off one. Nothing happens
## unless it is walking that way; nor to one walking off the end of its window that is all but off
## it already: it goes on and hops down, rather than jumping back onto the window.
func walk_blocked(side: int) -> void:
	if walking_direction() == 0 or walking_direction() != side or _all_but_off(side):
		return
	_visiting = null  # (a mate going over to another gives up: otherwise it heads straight back)
	_step_off = 0  # (and one walking off the end of its window stays up on it)
	var span := walk_span()
	var room := (_base_x - span.x) if side > 0 else (span.y - _base_x)
	if room >= height and _rng.randf() < 0.75:
		_walk_target = _base_x - side * minf(room, (0.8 + _rng.randf() * 1.6) * height)
		_walk_phase = 0.0
		_set_state(State.WALK, 0.0, 0.2)
	else:
		_set_state(State.IDLE, _random_idle(), 0.25)


# True if it is walking off the end of its window on [param side] (+1: the right) and is past the
# part of the window it walks about on (see walk_span): all but off it. Kept to that part again, its
# feet would jump back onto it in one frame.
func _all_but_off(side: int) -> bool:
	var ledge: Perches.Ledge = ledges.ledge_of(_ledge_id, foot_x) if ledges != null and _step_off == side else null
	if ledge == null:
		return false
	var end := ledge.to_x if side > 0 else ledge.from_x
	return (end - foot_x) * side < LEDGE_INSET * height


## While falling or thrown: puts the feet at [param at] and sets the speed to [param speed]
## (screen pixels, and pixels per second), as when it bounces off another mate. The feet stay
## inside the screen edges and never go below the floor. [param own_vx] is how much of the
## sideways speed is its own ([method own_speed]); left out, all of it is. (A mate's head it slides
## over lends it more, or turns it round.) Does nothing unless falling.
func fly(at: Vector2, speed: Vector2, own_vx: float = NAN) -> void:
	if state != State.FALL or not at.is_finite() or not speed.is_finite():
		return
	var limit := 26.0 * height
	_vx = clampf(speed.x, -limit, limit)
	_vy = clampf(speed.y, -limit, limit)
	_own_vx = _vx if not is_finite(own_vx) else clampf(own_vx, -limit, limit)
	_base_x = _clamp_x(at.x)
	_base_y = minf(at.y, floor_y)
	foot_x = _base_x
	foot_y = _base_y


## While falling or thrown: how much of its sideways speed (pixels per second) is its own, from
## the throw or from a knock, rather than lent it for sliding off another mate's head (see
## [method fly]). 0 unless falling.
func own_speed() -> float:
	return _own_vx if state == State.FALL else 0.0


## Thrown along over another mate's head: puts the feet at [param at], on top of it, going
## sideways at [param vx] pixels a second and no longer falling (its own speed stays as it was:
## the head may lend it more, see [method fly]), and counts these [param dt] seconds towards
## [method skim_time]. Does nothing unless falling.
func skim(at: Vector2, vx: float, dt: float) -> void:
	if state != State.FALL or not is_finite(dt):
		return
	fly(at, Vector2(vx, 0.0), _own_vx)
	_skim_t += maxf(dt, 0.0)


## How long, in this flight, it has ridden along over other mates' heads, thrown along (seconds;
## see [method skim]). 0 unless falling.
func skim_time() -> float:
	return _skim_t if state == State.FALL else 0.0


## How far a mate in the air, [param h] pixels tall, goes down in a frame [param dt] seconds long
## at the end of which it is falling at [param vy] pixels a second (both below 0: going up).
## Gravity speeds it up evenly through the frame, so it moves at its average speed in that time:
## a throw follows the same arc whatever the frame rate, rather than one a little lower the
## longer the frames are.
static func fall_in_frame(vy: float, h: float, dt: float) -> float:
	return (vy - 0.5 * GRAVITY_ACCEL * h * dt) * dt


# ---- Simulation -------------------------------------------------------------------

## Moves the simulation on by [param dt] seconds. Call once per frame.
func update(dt: float) -> void:
	dt = clampf(dt, 0.0, 0.1)  # a long pause (window dragged, laptop asleep) is not one giant step
	time += dt
	_state_time += dt
	clip_time += dt
	_awake += dt
	_free_age += dt
	beat = _clock.beat()
	if _perch_rest > 0.0:
		_perch_rest -= dt

	if _mingle_rest > 0.0:
		_mingle_rest -= dt
	var others := meet_ups()
	if others != null and others.mates.size() > 1 and not playing:
		_mingle(others)
	elif _gathering != null:
		leave_gathering(false)

	if on_floor():
		# The floor can move: gravity toggled, taskbar resized, or dropped on another monitor. Up
		# on another program's window, the window can move, or go.
		if _ledge_id != 0:
			_ride_ledge(dt)
		elif _base_y > floor_y:
			_base_y = floor_y
		elif _settings.gravity and _base_y < floor_y - 1.0:
			drop()

		# A mate in the middle of an action, a pat, a treat or a turn on the trampoline finishes it
		# before it joins in.
		var party := _conductor.session
		if _conductor.party_on and party != null and _session != party and state != State.FALL and state != State.ACT \
				and state != State.PET and state != State.EAT and state != State.BOUNCE and not playing:
			_begin_session(party)
	# Knocked by a thrown mate: sliding along the floor for a moment.
	if _slide_v != 0.0:
		_slide_along(dt)

	var target: MoveFrame = null  # (every state makes its own)
	var next_clip := "idle"
	match state:
		State.IDLE:
			target = _idle_frame()
			if _gathering != null:
				_greet(_gathering, target, dt)
			elif _state_time >= _state_duration and not playing:
				_choose_next()
		State.WALK:
			target = _walk_frame(dt)
			next_clip = "walk"
		State.SIT:
			target = _sit_frame()
			next_clip = "sit"
			if _state_time >= _state_duration:
				eyes_shut = false
				_set_state(State.IDLE, _random_idle(), 0.35)
		State.SLEEP:
			target = _sleep_frame(dt)
			# (Climbing into bed, it is not asleep yet.)
			next_clip = "idle" if _climbing_in() else "sleep"
			if _state_time >= _state_duration:
				wake()
		State.DANCE:
			# _dance_frame returns the pose and the clip to show, packed in an Array.
			var result := _dance_frame()
			target = result[0]
			next_clip = result[1]
		State.ACT:
			var acted := _act_frame(dt)
			target = acted[0]
			next_clip = acted[1]
		State.DRAG:
			target = _drag_frame(dt)
			next_clip = "drag"
		State.FALL:
			target = _fall_frame(dt)
			next_clip = "fall"
		State.PET:
			target = _pet_frame()
			next_clip = PET_CLIP if _character.has_clip(PET_CLIP) else "idle"
			if _state_time >= _state_duration:
				_set_state(State.IDLE, _random_idle(), 0.3)
		State.EAT:
			target = _eat_frame(dt)
			next_clip = EAT_CLIP if _character.has_clip(EAT_CLIP) else "idle"
			if _state_time >= _state_duration:
				_set_state(State.IDLE, _random_idle(), 0.3)
		State.FISH:
			next_clip = _fish_clip()
			target = _fish_frame(next_clip)
		State.BOUNCE:
			target = _bounce_frame(dt)
		State.CLIMB:
			var climbed := _climb_frame(dt)
			target = climbed[0]
			next_clip = climbed[1]
	if target == null:
		target = MoveFrame.neutral()
	if prop_away:
		# (What it holds is put away to fish: it walks and stands without it, in its own clips.)
		if next_clip == "walk" and _character.has_clip(FISH_WALK_CLIP):
			next_clip = FISH_WALK_CLIP
		elif next_clip == "idle" and state == State.IDLE and _character.has_clip(FISH_HOLD_CLIP):
			next_clip = FISH_HOLD_CLIP

	if next_clip != _clip:
		_clip = next_clip
		clip_time = 0.0

	var frame: MoveFrame
	if _blend_t < _blend_dur:
		# Cross-fade from the pose we were in towards the new one.
		_blend_t += dt
		frame = MoveFrame.blend(_blend_from, target, Ease.in_out(_blend_t / _blend_dur))
	else:
		frame = target.copy()
	# Remember the pose before the short reactions below are layered on top.
	_last = frame.copy()

	# A squash when landing from a fall.
	if _land_t < 1.2:
		_land_t += dt
		frame.body.squash(0.24 * _impact * Ease.decay(_land_t, 7.0) * cos(_land_t * 13.0))
	# A happy hop after a click.
	if _poke_t < 0.9:
		_poke_t += dt
		var hop := Ease.arc(_poke_t / 0.38)
		frame.body.y += 0.14 * hop
		var landing := 0.10 * Ease.decay(_poke_t - 0.38, 9.0) if _poke_t > 0.38 else 0.0
		frame.body.squash(-0.05 * hop + landing)
		# It leans away from the side it was poked on.
		frame.body.lean -= _poke_side * 9.0 * Ease.decay(_poke_t, 5.0)
		if state != State.SLEEP:
			frame.limbs.face = LimbPose.Face.LOVE
	# A wobble after another mate bumped into this one.
	if _bump_t < 1.0:
		_bump_t += dt
		_add_bump_wobble(frame)
	# A shake of the head: full up, no more treats.
	if _refuse_t < 0.8:
		_refuse_t += dt
		var shake := sin(_refuse_t * 24.0) * Ease.decay(_refuse_t, 3.5)
		frame.body.lean += 7.0 * shake
		frame.limbs.head_tilt += 16.0 * shake
		if state != State.SLEEP:
			frame.limbs.face = LimbPose.Face.NORMAL
	# Dizzy from too many pokes: it sways (easing in and out), and stars go round its head (placed
	# below, once the feet are where they are this frame).
	var dizzy := is_dizzy() and state != State.SLEEP and state != State.DRAG
	if dizzy or _sway > 0.0:
		_sway = move_toward(_sway, 1.0 if dizzy else 0.0, dt / DIZZY_EASE)
		frame.body.lean += 8.0 * _sway * sin(time * 5.5)
	if dizzy:
		frame.limbs.face = LimbPose.Face.DIZZY

	# Blink every few seconds.
	_blink_in -= dt
	if _blink_in <= 0.0:
		_blink_t = 0.13
		_blink_in = 2.4 + _rng.randf() * 3.2
	if _blink_t > 0.0:
		_blink_t -= dt
		frame.limbs.eye_open = minf(frame.limbs.eye_open, 0.08)
	if eyes_shut:
		frame.limbs.eye_open = 0.0

	# Nothing takes a mate below the floor: not where it is, and not what it is doing there.
	if _settings.keep_on_floor:
		if _base_y > floor_y:
			_base_y = floor_y
		if frame.body.y < 0.0:
			frame.body.y = 0.0

	if frame.body.facing != 0:
		facing = frame.body.facing
	body = frame.body
	limbs = frame.limbs

	var x := _base_x + frame.body.x * height
	if state != State.DRAG:
		x = _clamp_walk(x)
	foot_x = x
	foot_y = _base_y
	if dizzy:
		_circle_stars(frame.body.y)
	elif not _dizzy_stars.is_empty():
		for star in _dizzy_stars:
			star.life = 0.0
		_dizzy_stars.clear()

	# Loose parts lag behind sideways movement, on a soft spring.
	foot_speed = (foot_x - _prev_foot_x) / dt if dt > 0.0 else 0.0
	var speed := foot_speed / height
	_prev_foot_x = foot_x
	var trail_target := clampf(-speed * 16.0 - frame.body.lean * 0.6, -55.0, 55.0)
	_trail_v += ((trail_target - trail) * 70.0 - _trail_v * 9.0) * dt
	trail = clampf(trail + _trail_v * dt, -70.0, 70.0)

	var wanted_energy := 1.0 if state == State.DANCE else 0.0
	energy = lerpf(energy, wanted_energy, 1.0 - exp(-dt * 5.0))

	# A music note on every beat while dancing, alternating sides.
	if state == State.DANCE and _settings.effects:
		var whole := int(floorf(beat))
		if whole != _last_note_beat:
			_last_note_beat = whole
			_emit_note(1 if whole % 2 == 0 else -1)

	_update_toys(dt)
	particles.update(dt)


func _clamp_x(x: float) -> float:
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi > lo:
		return clampf(x, lo, hi)
	return (left_x + right_x) / 2.0


## Moves the mate on along the floor while it slides from a knock (see [method slide]), slowing
## all the time, and stopping at a screen edge.
func _slide_along(dt: float) -> void:
	if not on_floor():
		_slide_v = 0.0
		return
	var step := _slide_v * dt
	if absf(shove(step)) < absf(step) * 0.5:
		_slide_v = 0.0  # up against an edge
		return
	_slide_v *= exp(-SLIDE_FRICTION * dt)
	if absf(_slide_v) < 0.05 * height:
		_slide_v = 0.0


## Layers the wobble from a bump (see [method bump]) on top of this frame's pose: the body rocks
## the way it was pushed (or squashes, when bumped from above), and the eyes go wide.
func _add_bump_wobble(frame: MoveFrame) -> void:
	var fade := _bump_strength * Ease.decay(_bump_t, 5.0)
	var rock := cos(_bump_t * 17.0)
	if _bump_side != 0:
		frame.body.lean += _bump_side * 9.0 * fade * rock
		frame.body.squash(0.03 * fade * absf(rock))
	else:
		frame.body.squash(0.12 * fade * rock)
	if state != State.SLEEP and _bump_t < 0.45:
		frame.limbs.face = LimbPose.Face.WIDE


func _random_idle() -> float:
	return 2.5 + _rng.randf() * 5.0


func _set_state(new_state: State, duration: float, blend: float) -> void:
	_start_blend(blend)
	# Off the bed or the trampoline: the toy folds away. (A nap in bed is still in bed.)
	if _toy_wanted and new_state != state and (state == State.SLEEP or state == State.BOUNCE):
		_toy_wanted = false
		if new_state != State.DRAG and new_state != State.FALL:
			_hop()  # (a little jump down off it)
	if state == State.EAT and _treat_p != null:
		_treat_p.life = 0.0  # (interrupted, or eaten up: the treat goes)
		_treat_p = null
	# Leaving the dance floor always drops the session, so a party can pull the mate back in later.
	if new_state != State.DANCE:
		_session = null
	# Standing and dancing are what is done at a get-together; anything else is leaving it.
	if new_state != State.IDLE and new_state != State.DANCE:
		leave_gathering(true)
	if new_state != State.WALK:
		_visiting = null
		_step_off = 0
	# Carried or falling, it is off the window it stood on; doing anything but climbing, it gives up
	# getting onto one; and once down, it falls onto the windows again. A leap ends with whatever it
	# does next: coming down, being caught, or a fall of another kind.
	if new_state == State.DRAG or new_state == State.FALL:
		_ledge_id = 0
	if new_state != State.CLIMB:
		_climb_to = 0
		_climb_part = 0
	if new_state != State.FALL:
		_through = false
	_leaping = false
	state = new_state
	_state_time = 0.0
	_state_duration = duration


## Freezes the current pose as the start of a cross-fade and makes "here" the new origin.
func _start_blend(seconds: float) -> void:
	_base_x = foot_x
	_blend_from = _last.copy()
	_blend_from.body = _last.body.settled()
	_blend_t = 0.0
	_blend_dur = seconds


func _stop_own_session() -> void:
	# A routine it shares with others, the party's or a get-together's, goes on without it;
	# leaving it is enough.
	if _session != null and _session != _conductor.session and (_gathering == null or _session != _gathering.session):
		_session.stop()
	_session = null


func _begin_session(session: DanceSession) -> void:
	# Any dance but the get-together's own is a reason to leave it.
	if _gathering != null and session != _gathering.session:
		leave_gathering(true)
	_session = session
	_seen_serial = -1
	_awake = 0.0
	if state != State.DANCE:
		_set_state(State.DANCE, 0.0, 0.2)
		happened.emit("dance", "")


## Picks what to do next once idling has gone on long enough.
func _choose_next() -> void:
	var r := _rng.randf()
	if _ledge_id != 0:
		_choose_on_ledge(r)
		return
	# Now and then it climbs up onto another program's window, where there are any (see ledges).
	if _settings.wander and r >= 0.86 and r < 0.86 + CLIMB_SHARE and _try_climb():
		return
	# Sometimes the walk it would have gone on is over to another mate.
	if _settings.wander and r < 0.16 and _try_visit():
		return
	if _settings.wander and r < 0.45 and _try_start_walk():
		return
	if _settings.auto_dance and r < 0.63:
		start_random_dance(1 + _rng.randi_range(0, 1), _room_to_travel())
		return
	# A character with no actions sits down instead, as it always has.
	if _settings.auto_actions and r >= 0.63 and r < 0.68 and start_random_action():
		return
	if r < 0.78:
		sit()
	elif r < 0.86 and _awake > 120.0:
		sleep()
	else:
		_set_state(State.IDLE, _random_idle(), 0.0)


## Picks somewhere to wander to and sets off, returning true; or returns false to do something
## else. On its own a mate may pick anywhere on the screen (and does something else when that is
## too close by). Next to other mates it only picks a spot along its free stretch of floor
## ([method free_span]) at least [constant SHORTEST_WALK] of its height away, so the others never
## cut its walk short; and when the others leave it no such spot (see [method _look_round]), it
## turns round instead, which counts as its move (true).
func _try_start_walk() -> bool:
	var span := walk_span()
	var lo := span.x
	var hi := span.y
	if hi - lo < height:
		return false
	var free := free_span()
	var shortest := SHORTEST_WALK * height
	var target: float
	if free == Vector2(lo, hi):
		target = lo + _rng.randf() * (hi - lo)
		if absf(target - _base_x) < shortest:
			return false
	else:
		# The parts of the free stretch far enough away, to the left and to the right.
		var left := maxf(0.0, _base_x - shortest - free.x)
		var right := maxf(0.0, free.y - _base_x - shortest)
		if left + right < 1.0:
			_look_round()
			return true
		var pick := _rng.randf() * (left + right)
		target = free.x + pick if pick < left else _base_x + shortest + (pick - left)
	_walk_target = target
	_wandering = true
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	return true


## True if a mate choosing a dance by itself may pick moves that travel across the floor: always
## when it has the screen to itself (or the mates do not bump into each other), otherwise only
## with room for them ([constant TRAVEL_ROOM]) on one side of its free stretch of floor
## ([method free_span]), so that it does not dance into the others and shove them along.
func _room_to_travel() -> bool:
	var free := free_span()
	if free == walk_span() and _ledge_id == 0:
		return true
	return maxf(free.y - foot_x, foot_x - free.x) >= TRAVEL_ROOM * height


## Hemmed in by the other mates (or by them and a screen edge), with nowhere to wander to: the
## mate turns round to look the other way, and stands a little while before choosing again.
func _look_round() -> void:
	facing = -facing
	_set_state(State.IDLE, 1.5 + _rng.randf() * 2.5, 0.0)


## While the mouse is over the mate, it smiles and looks at the pointer.
func _apply_hover(f: MoveFrame) -> void:
	if not _hover:
		return
	f.limbs.face = LimbPose.Face.HAPPY
	f.limbs.look_x = _look_x
	f.limbs.look_y = _look_y


func _idle_frame() -> MoveFrame:
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.9)
	f.body.squash(0.012 * breath)
	f.limbs.arm_l = 12.0 + 2.5 * breath
	f.limbs.arm_r = f.limbs.arm_l
	f.limbs.head_tilt = 5.0 * sin(time * 0.43) * sin(time * 0.17)
	f.limbs.head_bob = 0.004 * breath
	f.limbs.look_x = 0.6 * sin(time * 0.31) * sin(time * 0.11)
	_apply_hover(f)
	return f


func _walk_frame(dt: float) -> MoveFrame:
	# Walking over to another mate, it heads for wherever that one is now.
	var friend: MateBrain = _visiting.get_ref() if _visiting != null else null
	if friend != null and friend.open_to(self):
		_walk_target = _clamp_walk(friend.foot_x + _visit_side * _meeting_gap(friend))
	else:
		_visiting = null
	var dx := _walk_target - _base_x
	var d := 1 if dx >= 0.0 else -1
	var step := WALK_SPEED * walk_speed * height * dt
	if absf(dx) <= step:
		# Arrived.
		_base_x = _walk_target
		foot_x = _clamp_walk(_base_x)
		if _climb_to != 0:
			_begin_climb()  # (at the foot of the window it is getting onto)
			return _idle_frame()
		_set_state(State.IDLE, _random_idle(), 0.25)
		return _idle_frame()

	_base_x += d * step
	_walk_phase += dt * 1.9
	var s := sin(_walk_phase * TAU)

	var f := MoveFrame.neutral()
	f.body.facing = d
	if _character.is_rigged:
		f.body.y = 0.025 * absf(s)
		f.body.lean = d * 3.0
		f.limbs.leg_l = 3.0 + 10.0 * maxf(0.0, s)
		f.limbs.lift_l = 0.5 * maxf(0.0, s)
		f.limbs.leg_r = 3.0 + 10.0 * maxf(0.0, -s)
		f.limbs.lift_r = 0.5 * maxf(0.0, -s)
		f.limbs.arm_l = 16.0 + 14.0 * s
		f.limbs.arm_r = 16.0 - 14.0 * s
		f.limbs.elbow_l = 28.0
		f.limbs.elbow_r = 28.0
		f.limbs.head_tilt = 3.0 * s
		f.limbs.look_x = d * 0.7
	elif not _character.has_clip("walk"):
		# No walk animation supplied: waddle the still picture instead.
		f.body.lean = 6.0 * s
		f.body.y = 0.035 * absf(s)
		f.body.squash(0.03 * cos(_walk_phase * 2.0 * TAU))
	return f


func _sit_frame() -> MoveFrame:
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.7)
	f.limbs.crouch = 1.0
	f.limbs.leg_l = 68.0
	f.limbs.leg_r = 68.0
	f.limbs.arm_l = 28.0
	f.limbs.arm_r = 28.0
	f.limbs.elbow_l = -40.0
	f.limbs.elbow_r = -40.0
	f.limbs.head_tilt = 4.0 * sin(time * 0.6)
	# A picture with no sitting clip pretends by squashing down a little.
	var fake := not _character.is_rigged and not _character.has_clip("sit")
	f.body.squash(0.012 * breath + (0.10 if fake else 0.0))
	_apply_hover(f)
	return f


func _sleep_frame(dt: float) -> MoveFrame:
	if _climbing_in():
		# Hopping into bed, wide awake and pleased.
		var climb := _idle_frame()
		climb.body.y = _climb(BED_LIFT, _state_time)
		climb.limbs.face = LimbPose.Face.HAPPY
		climb.limbs.arm_l = 40.0
		climb.limbs.arm_r = 40.0
		return climb
	if toy == Toy.BED and _toy_wanted and _state_time - dt < CLIMB_SECONDS:
		_start_blend(0.5)  # (in: it settles down to sleep)
	var f := MoveFrame.neutral()
	var breath := sin(time * 1.1)
	var fake := not _character.is_rigged and not _character.has_clip("sleep")
	f.limbs.crouch = 1.0
	f.limbs.leg_l = 68.0
	f.limbs.leg_r = 68.0
	f.limbs.arm_l = 20.0
	f.limbs.arm_r = 20.0
	f.limbs.elbow_l = -20.0
	f.limbs.elbow_r = -20.0
	f.limbs.head_tilt = 13.0 + 2.0 * breath
	f.limbs.head_bob = -0.02
	f.limbs.eye_open = 0.0
	f.limbs.face = LimbPose.Face.SLEEPY
	f.body.squash(0.02 * breath + (0.14 if fake else 0.0))
	if fake:
		f.body.lean = 7.0
	var lift := 0.0
	if toy == Toy.BED and _toy_wanted:
		lift = BED_LIFT
		f.body.y = lift

	# A floating "Z" every second and a half.
	_zzz_in -= dt
	if _zzz_in <= 0.0 and _settings.effects:
		_zzz_in = 1.5
		var p := Particle.new()
		p.kind = Particle.Kind.ZZZ
		p.x = foot_x + 0.22 * height
		p.y = foot_y - (0.75 + lift) * height
		p.vx = 0.10 * height
		p.vy = -0.22 * height
		p.life = 2.4
		p.max_life = 2.4
		p.size = 0.07
		p.color = Color("#b9c4ff")
		p.wobble = _rng.randf() * TAU
		particles.add(p)
	return f


## True while it hops into bed ([method go_to_bed]), before it settles down to sleep.
func _climbing_in() -> bool:
	return state == State.SLEEP and toy == Toy.BED and _toy_wanted and _state_time < CLIMB_SECONDS


## How high the feet are [param t] seconds into a hop up onto a toy [param lift] high (in heights):
## up over it, and down onto it.
static func _climb(lift: float, t: float) -> float:
	var u := Ease.clamp01(t / CLIMB_SECONDS)
	return lift * u + CLIMB_HOP * 4.0 * u * (1.0 - u)


## The pose on the trampoline ([method bounce]). A turn on it goes in parts: hopping on (0), on the
## mat as it gives and throws the mate back up (1), in the air (2), and at the end hopping off (3).
## Each landing presses the mat down ([member toy_sag]) as far as the mate fell from.
func _bounce_frame(dt: float) -> MoveFrame:
	var f := _idle_frame()
	_bounce_t += dt
	var lift := TRAMPOLINE_LIFT
	match _bounce_part:
		0:
			f.body.y = _climb(lift, _bounce_t)
			f.limbs.face = LimbPose.Face.HAPPY
			if _bounce_t >= CLIMB_SECONDS:
				_next_bounce_part(1)
		1:
			var u := Ease.clamp01(_bounce_t / MAT_SECONDS)
			var fell := sqrt(2.0 * BOUNCE_GRAVITY * BOUNCE_HEIGHT.y)
			toy_sag = sin(u * PI) * clampf(_bounce_v / fell, 0.45, 1.0)
			f.body.y = lift - MAT_GIVE * toy_sag
			f.body.squash(0.16 * toy_sag)
			f.limbs.crouch = 0.6 * toy_sag
			f.limbs.arm_l = 30.0
			f.limbs.arm_r = 30.0
			f.limbs.face = LimbPose.Face.HAPPY
			if u >= 1.0:
				toy_sag = 0.0
				if _bounces_left <= 0:
					_next_bounce_part(3)
				else:
					_take_off()
		2:
			var t := minf(_bounce_t, _bounce_air)
			var v := _bounce_v - BOUNCE_GRAVITY * t
			f.body.y = lift + maxf(0.0, _bounce_v * t - 0.5 * BOUNCE_GRAVITY * t * t)
			var speed := absf(v) / maxf(_bounce_v, 0.001)
			f.body.squash(-0.08 * speed)  # (stretched while it goes fast)
			f.limbs.arm_l = 150.0 - 40.0 * (1.0 - speed)
			f.limbs.arm_r = f.limbs.arm_l
			f.limbs.leg_l = 10.0 * (1.0 - speed)
			f.limbs.leg_r = f.limbs.leg_l
			f.limbs.face = LimbPose.Face.WIDE if _flip != 0 and speed < 0.5 else LimbPose.Face.HAPPY
			if _flip != 0:
				f.body.spin = _flip * 360.0 * Ease.in_out(t / _bounce_air)
			if _bounce_t >= _bounce_air:
				_bounces_left -= 1
				_bounces_done += 1
				_flip = 0
				_next_bounce_part(1)
		3:
			f.body.y = _climb(lift, CLIMB_SECONDS - _bounce_t)
			if _bounce_t >= CLIMB_SECONDS:
				_emit(DanceMove.Fx.HEARTS)
				_toy_wanted = false  # (it has hopped off already: no second hop)
				_set_state(State.IDLE, _random_idle(), 0.2)
	return f


func _next_bounce_part(part: int) -> void:
	_bounce_part = part
	_bounce_t = 0.0


# Leaves the mat: picks how high this bounce goes (the first few lower, a poke's the highest), and
# whether it somersaults.
func _take_off() -> void:
	var high := _rng.randf_range(BOUNCE_HEIGHT.x, BOUNCE_HEIGHT.y) * clampf((_bounces_done + 1) / 3.0, 0.45, 1.0)
	_flip = 0
	if _boost:
		_boost = false
		high = BOUNCE_HEIGHT.y
		_flip = facing
	elif _bounces_done >= 2 and high > 0.36 and _rng.randf() < 0.35:
		_flip = facing
	if _flip != 0:
		_emit(DanceMove.Fx.SPARKLE)
	_bounce_v = sqrt(2.0 * BOUNCE_GRAVITY * high)
	_bounce_air = 2.0 * _bounce_v / BOUNCE_GRAVITY
	_next_bounce_part(2)


## Returns [pose, clip name] for the move being danced right now. Once the dance is over, the
## pose is the idle one (as [method _walk_frame] gives on arriving): going back to idling has
## already made where the last pose left the feet the new spot to stand on, so the last pose
## itself would move them on by its sway for one frame and then straight back.
func _dance_frame() -> Array:
	var s := _session
	if s == null:
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	s.update(beat)
	if s.finished:
		if _gathering != null and s == _gathering.session:
			leave_gathering(true)
		_session = null
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	var t := beat - s.start_beat
	if s.serial != _seen_serial:
		# A new move has started: blend into it and choose which way it goes.
		_seen_serial = s.serial
		_start_blend(minf(0.3, 0.35 * 60.0 / _clock.get_bpm()))
		_move_dir = _pick_direction(s)
		_prev_move_t = t - 0.000001
		happened.emit("move", key_of(s.current))

	var f := s.current.evaluate(t, _move_dir)
	if _settings.effects:
		for effect in s.current.effects:
			var at: float = effect["beat"]
			if at > _prev_move_t and at <= t:
				_emit(effect["fx"])
	_prev_move_t = t
	var move_clip := s.current.clip if s.current.clip != "" else "dance"
	return [f, move_clip]


## Travelling moves head towards whichever side has room for them: up to the screen edge, and, for
## a mate dancing on its own, up to the other mates as well ([method free_span]), so that it does
## not dance straight into one and shove it along the floor. (In the dance party every dancer goes
## the shared way, unless a screen edge is in the way.)
func _pick_direction(s: DanceSession) -> int:
	var shared := s == _conductor.session or (_gathering != null and s == _gathering.session)
	var free := walk_span() if shared else free_span()
	var room_right := free.y - foot_x
	var room_left := foot_x - free.x
	var preferred: int
	if shared:
		preferred = s.dir
	else:
		preferred = 1 if room_right >= room_left else -1
	if not s.current.travels:
		return preferred

	var need := absf(s.current.net_travel(1)) * height
	var room_preferred := room_right if preferred > 0 else room_left
	var room_other := room_left if preferred > 0 else room_right
	if room_preferred >= need:
		return preferred
	if room_other >= need:
		return -preferred
	return 1 if room_right >= room_left else -1


## How fast the mouse has been carrying the mate lately (pixels per second): the throwing speed.
func _drag_velocity() -> Vector2:
	var n := _sample_t.size()
	if n >= 2:
		var duration := _sample_t[n - 1] - _sample_t[0]
		if duration > 0.015:
			return Vector2((_sample_x[n - 1] - _sample_x[0]) / duration, (_sample_y[n - 1] - _sample_y[0]) / duration)
	return Vector2.ZERO


## Returns [pose, clip name] for the action being done right now.
func _act_frame(dt: float) -> Array:
	if _action == null:
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]
	if _action_waiting:
		# Its pictures are still being read: stand as before until they are there. If they cannot
		# be read, or are taking for ever, there is nothing to act out.
		_action_wait += dt
		var pictures := _character.readiness(_action.id)
		if pictures != CharacterBase.Readiness.READY:
			if pictures == CharacterBase.Readiness.COMING and _action_wait < LONGEST_ACTION_WAIT:
				_state_time = 0.0
			else:
				_set_state(State.IDLE, _random_idle(), 0.0)
			return [_idle_frame(), "idle"]
		_action_waiting = false
		_start_blend(0.2)
		# Straight from the first frame, even when it is the same action again.
		_state_time = 0.0
		_clip = _action.id
		clip_time = 0.0
		happened.emit("action", action_key(_action))

	if _state_time >= _state_duration:
		# Where it has got to is where it now stands.
		_set_state(State.IDLE, _random_idle(), 0.3)
		return [_idle_frame(), "idle"]

	# The clip has all the motion in it, so the brain adds none of its own, bar taking the mate
	# where the action goes.
	var f := MoveFrame.neutral()
	if _action.travel != null:
		f.body.x = _action_side * _action.travel.at(_state_time)
		f.body.facing = _action_side * _character.natural_facing
	return [f, _action.id]


## The pose while being petted: it rocks gently into the hand with its eyes half shut, and hearts
## come out every so often.
func _pet_frame() -> MoveFrame:
	# A buddy with its own react_pet clip moves as drawn: the brain adds only the hearts.
	var f := MoveFrame.neutral() if _character.has_clip(PET_CLIP) else _idle_frame()
	if not _character.has_clip(PET_CLIP):
		var rock := sin(_state_time * 6.5)
		f.body.lean += 4.5 * rock
		f.body.squash(0.03 + 0.02 * absf(rock))
		f.limbs.head_tilt = 12.0 * rock
		f.limbs.face = LimbPose.Face.HAPPY
		f.limbs.eye_open = minf(f.limbs.eye_open, 0.35)
		f.limbs.arm_l = 22.0 + 6.0 * absf(rock)
		f.limbs.arm_r = f.limbs.arm_l
	if time - _pet_hearts_at >= PET_HEARTS_EVERY:
		_pet_hearts_at = time
		_emit(DanceMove.Fx.HEARTS)
	return f


## The pose while eating a treat: it looks up as the treat drops in, takes three bites (each a
## squash, with crumbs), and hops for joy once it is gone.
func _eat_frame(dt: float) -> MoveFrame:
	# A buddy with its own react_eat clip moves as drawn: the brain adds only the treat, its
	# bites (at EAT_BITES), the crumbs and the hearts.
	var own_clip := _character.has_clip(EAT_CLIP)
	var f := MoveFrame.neutral() if own_clip else _idle_frame()
	var t := _state_time
	var before := t - dt
	if own_clip:
		pass
	elif t < EAT_DROP:
		# Looking up at the treat as it comes.
		var up := Ease.clamp01(t / EAT_DROP)
		f.limbs.look_y = 0.8 * up
		f.limbs.head_tilt = -8.0 * up
		f.body.lean -= 3.0 * up * facing
		f.limbs.face = LimbPose.Face.WIDE
	else:
		f.limbs.face = LimbPose.Face.HAPPY
	for bite: float in EAT_BITES:
		var since := t - bite
		if since >= 0.0 and since < 0.25 and not own_clip:
			f.body.squash(0.07 * sin(since / 0.25 * PI))
			f.limbs.eye_open = minf(f.limbs.eye_open, 0.3)
		if before < bite and t >= bite:
			_take_bite()
	var last: float = EAT_BITES[EAT_BITES.size() - 1]
	if before < last + 0.2 and t >= last + 0.2:
		if not own_clip:
			_hop()  # the hop it does when it is clicked, for joy
		_emit(DanceMove.Fx.HEARTS)
	if _treat_p != null:
		_place_treat(t)
	return f


## The clip to show while fishing: fish_stow or fish_unstow while it puts away or takes out what
## it holds ([member fish_step]), fish_reel while reeling in and fish_hold otherwise, for a buddy
## that has them, or its idle clip.
func _fish_clip() -> String:
	if fish_step == "idle" or fish_step == "stand":
		return "idle"
	if fish_step == "stow" and _character.has_clip(FISH_STOW_CLIP):
		return FISH_STOW_CLIP
	if fish_step == "unstow" and _character.has_clip(FISH_UNSTOW_CLIP):
		return FISH_UNSTOW_CLIP
	if reeling and _character.has_clip(FISH_REEL_CLIP):
		return FISH_REEL_CLIP
	if _character.has_clip(FISH_HOLD_CLIP):
		return FISH_HOLD_CLIP
	return "idle"


## The pose while fishing. A buddy's own fishing clip moves as drawn (the rod is drawn at its
## clip's grip: see [FishingRod]). A drawn buddy that can be posed holds the rod out in its front
## hand, leaning back and pulling while it reels in; any other stands as usual, its rod propped.
## Any of them bends to pick up a catch ([member stoop]).
func _fish_frame(clip: String) -> MoveFrame:
	if clip != "idle":
		var own := MoveFrame.neutral()
		_fishing_body(own)
		return own
	var f := _idle_frame()
	# (A drawn buddy that says where its hand is holds the rod in it; one that does not stands as
	# usual, its rod propped on a stick: see FishingRod. Packing up as itself, it has no rod.)
	if _character.is_rigged and fish_step != "stand" and _character.grip(FishingRod.frame_of(self, height)).is_finite():
		var tug := reel_tug * 2.0 - 1.0
		if reeling:
			f.limbs.arm_r = 84.0 + 4.0 * tug
			f.limbs.elbow_r = 14.0
			f.limbs.arm_l = 42.0 + 6.0 * tug
			f.limbs.elbow_l = 20.0
			f.body.lean -= (6.0 + 1.5 * tug) * facing  # (back, away from the pond)
			f.limbs.face = LimbPose.Face.WIDE
		else:
			f.limbs.arm_r = 64.0
			f.limbs.elbow_r = 26.0
			f.limbs.look_y = -0.35
			f.limbs.face = LimbPose.Face.NORMAL
	_fishing_body(f)
	return f


# The body while fishing: facing the way [method fish] turned it (a walk it was on as it began
# would turn it back meanwhile), and bending to pick something up ([member stoop]): leaning the way
# it faces, and a little lower.
func _fishing_body(f: MoveFrame) -> void:
	f.body.facing = facing
	if stoop > 0.0:
		f.body.lean += 22.0 * stoop * facing
		f.body.squash(0.05 * stoop)


## Puts the treat where it is [param t] seconds into eating: dropping in from above the head, then
## at the mouth ([member CharacterBase.mouth]), going up and down with the mate as it bites.
func _place_treat(t: float) -> void:
	var at := _character.mouth
	var mouth := Vector2(foot_x + facing * at.x * height, foot_y - (body.y + at.y * body.scale_y) * height)
	var drop := Ease.clamp01(t / EAT_DROP)
	_treat_p.x = mouth.x
	_treat_p.y = mouth.y - (1.0 - drop * drop) * 0.75 * height


## A bite out of the treat: it gets smaller, crumbs fly (with effects on), and after the last
## bite it is gone.
func _take_bite() -> void:
	if _treat_p == null:
		return
	_treat_p.bites += 1
	if _settings.effects:
		for _i in range(5):
			var life := 0.5 + _rng.randf() * 0.3
			var p := Particle.new()
			p.kind = Particle.Kind.CRUMB
			p.x = _treat_p.x + (_rng.randf() - 0.5) * 0.1 * height
			p.y = _treat_p.y + 0.04 * height
			p.vx = (_rng.randf() - 0.5) * 1.2 * height
			p.vy = -(0.3 + _rng.randf() * 0.5) * height
			p.gravity = 4.5 * height
			p.life = life
			p.max_life = life
			p.size = 0.02 + _rng.randf() * 0.012
			p.color = CRUMBS[clampi(_treat_p.variant, 0, CRUMBS.size() - 1)]
			particles.add(p)
	if _treat_p.bites >= EAT_BITES.size():
		_treat_p.life = 0.0
		_treat_p = null


func _drag_frame(dt: float) -> MoveFrame:
	var vx := (_drag_x - _base_x) / dt if dt > 0.0 else 0.0
	_base_x = _drag_x
	# Carried down past the floor, it stays on the floor and is slid along it.
	_base_y = minf(_drag_y, floor_y) if _settings.keep_on_floor else _drag_y
	_sample_t.append(time)
	_sample_x.append(_base_x)
	_sample_y.append(_base_y)
	while _sample_t.size() > 2 and time - _sample_t[0] > 0.12:
		_sample_t.remove_at(0)
		_sample_x.remove_at(0)
		_sample_y.remove_at(0)

	# Held by the scruff, the feet swing out behind the direction of travel.
	var target := clampf(vx / height * 9.0, -40.0, 40.0)
	_swing_v += ((target - _swing) * 90.0 - _swing_v * 9.0) * dt
	_swing = clampf(_swing + _swing_v * dt, -60.0, 60.0)

	var f := MoveFrame.neutral()
	f.body.spin = _swing
	f.body.squash(-0.04)
	f.limbs.arm_l = 26.0 + absf(_swing) * 0.4
	f.limbs.arm_r = f.limbs.arm_l
	f.limbs.leg_l = 6.0 - _swing * 0.3
	f.limbs.leg_r = 6.0 + _swing * 0.3
	f.limbs.lift_l = 0.15
	f.limbs.lift_r = 0.15
	f.limbs.head_tilt = -_swing * 0.3
	f.limbs.face = LimbPose.Face.WIDE
	return f


## Moves a falling or thrown mate on by [param dt] seconds: gravity, the air slowing it sideways,
## bouncing off the screen edges and landing on the floor. Returns its pose.
func _fall_frame(dt: float) -> MoveFrame:
	var was := Vector2(_base_x, _base_y)
	_vy += GRAVITY_ACCEL * height * dt
	var slowing := exp(-AIR_DRAG * dt)
	_vx *= slowing
	_own_vx *= slowing
	_base_x += _vx * dt
	_base_y += fall_in_frame(_vy, height, dt)

	# Bounce off the sides and the top of the screen. (What it bounces off with is all its own.)
	var lo := left_x + EDGE_MARGIN * height
	var hi := right_x - EDGE_MARGIN * height
	if hi > lo:
		if _base_x < lo:
			_base_x = lo
			_vx = absf(_vx) * 0.55
			_own_vx = _vx
		elif _base_x > hi:
			_base_x = hi
			_vx = -absf(_vx) * 0.55
			_own_vx = _vx
	if _base_y < top_y + height and _vy < 0.0:
		_base_y = top_y + height
		_vy = absf(_vy) * 0.3
	# Falling past the height of the top edge it leapt for, the leap is over (see leaping()): it lands
	# on that edge below, in this frame, or, having missed it, falls on as any mate does.
	if _leaping and _vy > 0.0 and _base_y > _leap_y:
		_leaping = false

	var spin_target := clampf(_vx / height * 6.0, -35.0, 35.0)
	_swing_v += ((spin_target - _swing) * 60.0 - _swing_v * 8.0) * dt
	_swing += _swing_v * dt

	var f := MoveFrame.neutral()
	f.body.spin = _swing
	f.body.squash(-0.05)
	f.limbs.arm_l = 150.0 + 20.0 * sin(time * 18.0)
	f.limbs.arm_r = 150.0 + 20.0 * sin(time * 18.0 + 2.0)
	f.limbs.leg_l = 10.0 + 10.0 * sin(time * 14.0)
	f.limbs.leg_r = 10.0 + 10.0 * sin(time * 14.0 + 3.0)
	f.limbs.face = LimbPose.Face.WIDE

	# Coming down on the top edge of another program's window, it lands on it, as on the floor.
	var on: Perches.Ledge = null
	if _vy > 0.0 and not _through and ledges != null and not ledges.ledges.is_empty():
		var crossed := _ledge_crossed(was, Vector2(_base_x, _base_y))
		if not crossed.is_empty():
			on = crossed[0]
			_base_x = crossed[1]
	var ground := on.y if on != null else floor_y
	if _base_y >= ground:
		_base_y = ground
		if _vy > 5.5 * height:
			# A hard landing gets one bounce.
			_vy = -_vy * 0.36
			_vx *= 0.7
			_own_vx *= 0.7
			_emit(DanceMove.Fx.STOMP)
		else:
			_impact = clampf(_vy / (6.0 * height), 0.3, 1.0)
			_land_t = 0.0
			_vx = 0.0
			_vy = 0.0
			_emit(DanceMove.Fx.STOMP)
			_set_state(State.IDLE, 1.2 + _rng.randf() * 2.0, 0.18)
			if on != null:
				_perch_on(on)
	return f


# ---- Meeting up (see MeetUps and Gathering) -----------------------------------------

## How far apart two mates stand when they get together, feet to feet, in pixels.
func _meeting_gap(other: MateBrain) -> float:
	return MateCrowd.half_width(self) + MateCrowd.half_width(other) + 0.2 * maxf(height, other.height)


## Whether [param asker] could get together with this mate now: in the same place (the same
## screen, or the room) and on the same floor, and not busy (on its way up onto a window or down off
## one, it is).
func open_to(asker: MateBrain) -> bool:
	if playing or on_its_way() or not MateCrowd.same_place(self, asker) \
			or absf(foot_y - asker.foot_y) > 0.4 * minf(height, asker.height) or _ledge_id != asker.ledge_id():
		return false
	if _gathering != null:
		return not _gathering.over(beat) and (state == State.IDLE or state == State.DANCE)
	return _mingle_rest <= 0.0 and (state == State.IDLE or state == State.WALK or state == State.SIT)


## True while the mate is on its way up onto a window ([method climb_onto]) or down off one
## ([method get_down]): it goes all the way, as it was sent (from its menu, say). It does not stop on
## the way to get together with another mate, and it walks past the mates on its floor rather than
## bumping into them (see [method MateCrowd.passing]).
func on_its_way() -> bool:
	return _climb_to != 0 or _step_off != 0


## Has this mate take notice of the others. One that is right beside it, it gets together with:
## they say hello and dance (see [Gathering]). One that is a little way off, it walks over to.
## After a get-together it has had enough company for a while. On its way up onto a window or down
## off one, it takes no notice of them.
func _mingle(others: MeetUps) -> void:
	if not _settings.mingle or _conductor.party_on:
		# Not wanted; or the party is on, and everyone is dancing already.
		leave_gathering(false)
		return
	if _gathering != null or _mingle_rest > 0.0 or (state != State.IDLE and state != State.WALK) or on_its_way():
		return

	var nearest: MateBrain = null
	var best := INF
	for other in others.mates:
		if other == self or not other.open_to(self):
			continue
		var far := absf(other.foot_x - foot_x) - _meeting_gap(other)  # further apart than they would stand, by this much
		if far < best:
			best = far
			nearest = other
	if nearest == null:
		return

	if best <= 0.25 * height:
		if state == State.WALK:
			_set_state(State.IDLE, _random_idle(), 0.25)
		others.gather(self, nearest)
	elif state == State.IDLE and _settings.wander and _state_time > 0.8 and best <= NOTICE_FROM * height:
		_visit(nearest)


## Sets off to see one of the other mates, wherever on the floor it is. False if there is none to see.
func _try_visit() -> bool:
	var others := meet_ups()
	if not _settings.mingle or _mingle_rest > 0.0 or _conductor.party_on or others == null or others.mates.size() < 2:
		return false
	var open: Array[MateBrain] = []
	for other in others.mates:
		if other != self and other.open_to(self):
			open.append(other)
	if open.is_empty():
		return false
	_visit(open[_rng.randi_range(0, open.size() - 1)])
	return state == State.WALK


## Walks over to stand beside [param other], on the side of it this one is on already. (A walk it
## was sent on, not one it chose: the other mates do not cut it short, see [method set_free_span].)
func _visit(other: MateBrain) -> void:
	var side := 1 if foot_x >= other.foot_x else -1
	var target := _clamp_walk(other.foot_x + side * _meeting_gap(other))
	if absf(target - _base_x) < 0.1 * height:
		return  # as near as it can get
	_walk_target = target
	_wandering = false
	_walk_phase = 0.0
	_set_state(State.WALK, 0.0, 0.2)
	_visiting = weakref(other)
	_visit_side = side


## Called by a [Gathering] as this mate joins it; [param place] is how many were there first.
func join_gathering(joined: Gathering, place: int) -> void:
	if _gathering != joined:
		leave_gathering(false)
	if state == State.WALK or state == State.SIT:
		_set_state(State.IDLE, _random_idle(), 0.3)
	_gathering = joined
	_visiting = null
	_awake = 0.0
	# They say hello one after another, not all at once.
	_greet_in = 0.1 + 0.3 * mini(place, 3)


## Leaves the get-together, if it is at one. With [param rest], it wants no more company for a while.
func leave_gathering(rest: bool) -> void:
	if _gathering == null:
		return
	var leaving := _gathering
	_gathering = null
	leaving.remove(self)
	if rest:
		_mingle_rest = 35.0 + _rng.randf() * 25.0


## At a get-together, before the dancing: turns to the others, says hello with a happy hop, and
## starts dancing on the beat the get-together starts on.
func _greet(at: Gathering, f: MoveFrame, dt: float) -> void:
	var friend: MateBrain = null
	var members := at.members()
	for member in members:
		if member != self:
			friend = member
			break
	if friend == null or at.over(beat):
		# Left on its own there, or it is all over.
		leave_gathering(friend != null)
		return

	f.body.facing = 1 if friend.foot_x >= foot_x else -1
	f.limbs.look_x = 0.8 * f.body.facing
	f.limbs.face = LimbPose.Face.HAPPY
	if _greet_in >= 0.0:
		_greet_in -= dt
		if _greet_in < 0.0:
			_hop()  # the hop it does when it is clicked
			_emit(DanceMove.Fx.HEARTS)
	if beat >= at.start_beat:
		if not members.is_empty() and members[0] == self:
			_emit(DanceMove.Fx.CONFETTI)
		_begin_session(at.session)


# ---- Effects --------------------------------------------------------------------

func _random_neon() -> Color:
	return ParticleSystem.neon(_rng.randi_range(0, ParticleSystem.NEON.size() - 1))


func _emit_note(side: int) -> void:
	var p := Particle.new()
	p.kind = Particle.Kind.NOTE
	p.x = foot_x + side * (0.30 + _rng.randf() * 0.12) * height
	p.y = foot_y - (0.72 + body.y + _rng.randf() * 0.15) * height
	p.vx = side * (0.10 + _rng.randf() * 0.18) * height
	p.vy = -(0.42 + _rng.randf() * 0.2) * height
	p.life = 1.5
	p.max_life = 1.5
	p.size = 0.075 + _rng.randf() * 0.03
	p.rot = (_rng.randf() - 0.5) * 0.5
	p.color = _random_neon()
	p.wobble = _rng.randf() * TAU
	particles.add(p)


## Moves the three stars that go round a dizzy mate's head on round it (making them first, with
## effects on). [param lift] is how far its body is off the floor, in heights. They stay half-way
## through their lives, so they are drawn whole, until the dizziness passes.
func _circle_stars(lift: float) -> void:
	if not _settings.effects:
		return
	if _dizzy_stars.is_empty() or not particles.items.has(_dizzy_stars[0]):
		_dizzy_stars.clear()
		for i in range(3):
			var p := Particle.new()
			p.kind = Particle.Kind.STAR
			p.max_life = 2.0
			p.size = 0.06
			p.vrot = 5.0
			p.color = Color("#ffe45c")
			_dizzy_stars.append(p)
			particles.add(p)
	for i in range(_dizzy_stars.size()):
		var star := _dizzy_stars[i]
		var a := time * 6.0 + i * TAU / 3.0
		star.life = star.max_life * 0.5
		star.x = foot_x + cos(a) * 0.32 * height
		star.y = foot_y - (lift + 1.0) * height + sin(a) * 0.07 * height


## A few leaves flying up from where the mate stands, as it ducks behind a bush or comes out.
## Nothing when effects are switched off.
func _emit_leaves() -> void:
	if not _settings.effects:
		return
	for _i in range(7):
		var life := 0.7 + _rng.randf() * 0.5
		var p := Particle.new()
		p.kind = Particle.Kind.LEAF
		p.x = foot_x + (_rng.randf() - 0.5) * 0.6 * height
		p.y = foot_y - (0.45 + _rng.randf() * 0.35) * height
		p.vx = (_rng.randf() - 0.5) * 1.4 * height
		p.vy = -(0.9 + _rng.randf() * 0.9) * height
		p.gravity = 3.0 * height
		p.life = life
		p.max_life = life
		p.size = 0.06 + _rng.randf() * 0.035
		p.rot = _rng.randf() * TAU
		p.vrot = (_rng.randf() - 0.5) * 9.0
		p.color = Color.from_hsv(0.24 + _rng.randf() * 0.1, 0.75, 0.55 + _rng.randf() * 0.3)
		particles.add(p)


func _emit(kind: DanceMove.Fx) -> void:
	if not _settings.effects:
		return
	var cx := foot_x
	var cy := foot_y - (body.y + 0.5) * height
	match kind:
		DanceMove.Fx.SPARKLE:
			for _i in range(8):
				var a := _rng.randf() * TAU
				var v := (0.5 + _rng.randf() * 0.8) * height
				var life := 0.5 + _rng.randf() * 0.35
				var p := Particle.new()
				p.kind = Particle.Kind.STAR
				p.x = cx + cos(a) * 0.28 * height
				p.y = cy + sin(a) * 0.34 * height
				p.vx = cos(a) * v
				p.vy = sin(a) * v
				p.life = life
				p.max_life = life
				p.size = 0.045 + _rng.randf() * 0.05
				p.vrot = (_rng.randf() - 0.5) * 6.0
				p.color = _random_neon()
				particles.add(p)

		DanceMove.Fx.CONFETTI:
			for _i in range(28):
				var life := 1.2 + _rng.randf() * 0.8
				var p := Particle.new()
				p.kind = Particle.Kind.CONFETTI
				p.x = cx + (_rng.randf() - 0.5) * 0.4 * height
				p.y = foot_y - 0.15 * height
				p.vx = (_rng.randf() - 0.5) * 2.6 * height
				p.vy = -(1.8 + _rng.randf() * 1.9) * height
				p.gravity = 4.2 * height
				p.life = life
				p.max_life = life
				p.size = 0.035 + _rng.randf() * 0.03
				p.rot = _rng.randf() * TAU
				p.vrot = (_rng.randf() - 0.5) * 22.0
				p.color = _random_neon()
				particles.add(p)

		DanceMove.Fx.STOMP:
			var p := Particle.new()
			p.kind = Particle.Kind.RING
			p.x = cx
			p.y = foot_y
			p.life = 0.45
			p.max_life = 0.45
			p.size = 0.22
			p.color = Color.WHITE
			particles.add(p)

		DanceMove.Fx.HEARTS:
			for _i in range(3):
				var life := 1.0 + _rng.randf() * 0.5
				var p := Particle.new()
				p.kind = Particle.Kind.HEART
				p.x = cx + (_rng.randf() - 0.5) * 0.5 * height
				p.y = foot_y - (0.85 + _rng.randf() * 0.1) * height
				p.vx = (_rng.randf() - 0.5) * 0.25 * height
				p.vy = -(0.35 + _rng.randf() * 0.25) * height
				p.life = life
				p.max_life = life
				p.size = 0.06 + _rng.randf() * 0.03
				p.color = Color("#ff6b9d")
				p.wobble = _rng.randf() * TAU
				particles.add(p)
