# Buddy Studio Desktop for Godot

![All eighteen buddies dancing](docs/buddies.gif)

**New here?** Watch [the 81-second tour](docs/tutorial.mp4), then follow
[docs/TUTORIALS.md](docs/TUTORIALS.md). Programmers: [docs/EXTENDING.md](docs/EXTENDING.md).

Make your own desktop buddy. A buddy lives on the desktop: it stands on the taskbar, wanders
about, sits, naps, can be picked up and thrown, and breaks into dance moves on its own or
whenever it is asked. With more than one on the desktop they bump into each other and meet up
to dance together, and each can remind you, now and then, to take a break. This toolkit is the whole thing, in plain GDScript for Godot 4.8, plus
everything needed to make, change, brand and ship buddies of your own:

- **A clean Settings page**: the switches, where your characters are saved (with a button that
  opens the folder), and how settings are saved, on one page.
- **Buddies that notice each other**: they bump into each other instead of walking through one
  another, and one that sees another a little way off walks over, says hello and dances in step
  with it. A buddy can have **actions** of its own besides dances (Kori skates off across the screen
  and back), and the floor they stand on can be raised above the taskbar.
- **Petting, treats and pokes**: stroke a buddy to and fro with the pointer to pet it, give it a
  biscuit, an apple, a cupcake or a carrot to eat, or poke it and watch it lean away. Light moods
  (full up after three treats, dizzy after too many pokes) can be switched off. It all works for
  every buddy with no extra art: the treats, crumbs and hearts are drawn in code.
- **Toys**: *Poke with a stick* (a stick comes in from the side and gives it a few pokes), *Go to
  bed* (a bed springs up and the buddy sleeps in it, tucked in, until clicked) and *Bounce on the
  trampoline* (it bounces higher and higher, with somersaults). Drawn in code too, in the buddy's
  own window, so every buddy can use them, on the desktop and on a phone alike; each one can be
  left out of a build or switched off.
- **Hats**: give each mate a hat to wear (a party hat, a crown, a top hat, a cowboy hat, a witch's
  hat, a bobble hat, a chef's hat, a Santa hat, a flower crown or a bow). It sits on the top of its
  head in every picture of every animation, found in the pictures as they are loaded (a juggled
  ball, a moon rising behind it or a sword held up do not fool it), and it leans, spins, squashes
  and turns round with it. It has a little weight: it is left behind a moment as the mate sets
  off, rocks as it walks, lifts as it falls and squashes as it lands, then settles. Drawn in code,
  so it needs no art.
- **Colour variants**: show each mate in another colour: rose, gold, mint, sky, lilac, midnight or
  snow. All of its colours turn together, like a palette swap, so it still looks like itself, and
  people keep their own skin. A picture buddy is recoloured on the graphics card; nothing else in
  its window is.
- **Hide and seek**: 3 to 6 bushes spring up along the floor, and your buddy hides behind one,
  then sneaks from bush to bush while they all rustle. Keep track of it and click the right bush.
  Two buddies on one screen can play together too: one counts while the other hides. Every
  buddy can play, and each of the two games can be left out of a build or switched off.
- **A race**: *Race the mates...* opens a window with an oval race track, seen from above. Tick
  which buddies race and how many laps, and watch them run round it, each with its own walking
  animation, until one crosses the line first. Light on the computer: the track is drawn once,
  and only the runners are drawn again, 30 times a second, while the race is on.
- **Fishing**: a pond appears on the floor beside your buddy, and it casts its line and waits, a
  good while, while the float bobs and something nibbles. At last a bite: it leans back and reels
  in, and lands an old boot or a coin on the bank, where it tumbles and bounces off whatever it
  hits, buddies too. Then it puts its rod down and goes to get its catch: it holds it up, with a
  cheer for a coin or a shake of the head at a boot, and the catch vanishes. Click a boot first
  to kick it about, or a coin to pick it up yourself. Every buddy that comes with the app fishes
  rod in hand, with animations of its own for it (Twiga, Lark and Rowan put away the twig, the
  lute and the sword first); one you make yourself props its rod on a forked stick, unless you
  give it fishing clips too.
- **Up on your windows**: now and then a buddy walks over to one of your other windows and climbs
  up its side, or takes a run and a leap, and stands on its title bar. Up there it wanders along,
  sits, dances and naps, rides along when you move the window, and hops down again after a while;
  drop or throw a buddy onto a title bar and it lands there. Windows in front are respected, a
  window that closes or is minimised leaves it to fall, and the menu has **Climb onto a window**
  and **Get down**. The windows are only ever asked about (where they are, never what is in
  them), about once a second. Windows, and Linux under X11.
- **Break reminders**: each buddy can remind you to get up and stretch, every so often, in its own
  words and with its own dance or action; time away from the computer counts as a break.
- **Timers and focus sessions**: *Timer* in a buddy's menu counts 1 to 60 minutes down on a little
  chip above its head, or the time for a pot of tea, a pan of pasta or a power nap (which it naps
  through with you). When the time is up it dances, with confetti, and tells you, until you click
  it. A *Focus session* works in stretches: 25 minutes of focus, say, then the buddy calls a
  5-minute break in its own words, and after the break it calls you back for the next stretch,
  which starts when you are ready (the lengths are on the Settings page). While it only counts
  down, the buddy rests: its chip is drawn along with the buddy's own frames, never on every frame.
- **Reminders and a calendar**: have a buddy remind you of anything, in so many minutes, on a
  day at a time, or before each event of your own calendar (a calendar file, `.ics`, or the web
  address your calendar gives for subscribing to it). When something is due a buddy hops and
  holds up a note saying what it is, until you answer it: **Done**, **In 10 min**, **Open the
  link** or **Turn reminders off**. Right-click a buddy > **Reminders and calendar...** shows the
  month, what is coming up, your reminders and your calendars. Its **Who tells you** card picks
  the buddy that says them (whichever is free, until you choose one) and what it does to catch
  your eye (a happy hop, until you choose a little dance or one of the buddy's own dances and
  actions, which it then does over and over until you answer the note), with **Try it now**. One
  switch (on the note, in the
  menu, in Settings) turns every reminder off. The month is laid out by
  [calendar-library](https://github.com/peterhoglund/calendar-library).
- **Sounds and colours**: a buddy plays a short sound when it has something to tell you: a
  reminder, a timer that is up, a break. Four come with the app (**Chime**, **Alarm**, **Eating**
  and **Sleeping**), you can add sound files of your own (WAV, OGG or MP3), and a reminder or a
  calendar can have a sound of its own, or none. Your own sounds are kept in a folder beside the
  settings, or read from any folder you choose (**Choose a folder...** on a computer): what is
  in it is listed, **Scan again** reads it again, and the app never removes or replaces a file
  in a folder you chose. **Play sounds** (on the Settings page, and
  **Sounds** under Options in a buddy's menu) turns them all off, and there is a volume. A
  reminder or a calendar also has a colour, one of eight or any colour of your own (**Custom
  colour...** opens a colour picker): its note is drawn in it, with a dot of
  it in the lists. Each sound is played by a copy of the app that starts for it and quits again,
  so the app itself still keeps no sound output open. On computers and Android.
- **Eight languages**: English, Simplified and Traditional Chinese, Japanese, Korean, German,
  Spanish and French, for every menu, button, setting and note: following the computer's (or
  Steam's) language, or the one chosen on the Settings page. The help pages stay in English.
- **Buddy Studio**: one window to make buddies, import art, set up every animation by pointing
  and clicking, preview them, export GIFs and PNGs, write AI prompts, and rename every label.
- **Drop-in art**: drag pictures, **animated GIFs**, folders or .zip files onto a mate and it
  becomes a new buddy. GIFs are converted for you, in pure GDScript.
- **Automation**: a watched **inbox** folder and a **command line** for scripts, installers and
  build pipelines (`--add-character`, `--export`, `--import-inbox`...).
- **GIF and PNG export**: any animation as an animated GIF, a sprite sheet or single frames, or a
  recorded **performance** of any buddy doing any move.
- **Phones and tablets too**: an Android build in which the mates live inside the app, a finger
  does what the mouse does, and the Settings page fills the screen (a smaller feature set; see
  "On a phone or tablet" below). There is an iOS build as well, which has so far only been
  started on a simulated iPhone, never on a real one.
- **In a browser too**: the web build is a page with the same room in it, where the mouse does
  what it does on a computer. The automatic build can publish it on GitHub Pages (see "In a
  browser" below).
- **AI-ready, AI-free**: Buddy Studio writes prompts for whatever AI image tool you already use.
  Out of the box nothing calls an AI, sends anything anywhere, or costs anything, and no API key
  is included.
- **Bring your own key (optional)**: users can paste their own Google Gemini or Anthropic key in
  Buddy Studio > **AI keys** to have descriptions written and (Gemini) sprite sheets drawn and
  added for them. Keys stay encrypted on the user's own computer, every request asks first, and
  game makers can switch the feature off.
- **Customise every build**: every text is renamable (or translatable), and each build decides
  where its buddies live (user folder, next to the program, Documents, anywhere), all in
  commented JSON files, without touching code.
- **Feature switches**: one list of features (`app/features.gd`) that a build can leave out
  completely (no menu item, gesture, setting, help text or achievement left behind), from
  `config/buddy_config.json` or from CI for a store build, and that players can switch off on the
  Settings page. A feature can also wait for a Steam DLC.
- **Ready for Steam**: achievements (which work without Steam too), Steam stats, rich presence,
  the **Steam Workshop** for sharing buddies, Steam Cloud, SteamPipe upload scripts and a Steam
  Deck mode, through GodotSteam (in `addons/godotsteam`). All optional: until a Steam App ID is
  set, Steam is simply off. See [docs/STEAM.md](docs/STEAM.md) for the whole road to a Steam
  release.
- **A good desktop citizen**: a tray icon, no buttons in the taskbar, "Start when I log in" (off
  until switched on), a frame-rate limit so a pet that is on screen all day stays light, the screen
  and the computer left to sleep as usual, and the open-source licenses in the help.
- **Out of the way when it should be**: buddies step aside while a full-screen game or video is
  in front, let clicks through their empty space, stay sharp on every screen of a mixed-DPI
  desktop, and draw only as often as they need to (less when resting, asleep or on battery). The desktop is only ever asked, never hooked: no DLL
  injection, no global hooks, nothing an anti-cheat would mind. See
  [native/desktop_watch](native/desktop_watch/README.md).
- **Safe by design**: every import is built and checked in a staging folder before it replaces
  anything, and downloads (Workshop buddies included) are never run as code.
- **A template to learn from**: every script starts with what it is for, and every function and
  setting is commented. More than 900 automatic checks cover the engine and the toolkit, and a
  tour of the real app and a run of every command-line option check it from the outside.

![The Settings page, the first tab of Buddy Studio](docs/studio.png)

It comes with eighteen buddies:

![Panda in eight poses](docs/panda.png)

**Panda** is a round cartoon panda, and the buddy a new mate starts as: a big white head, wide
at the cheeks, with round black ears, a black patch round each eye, big dark eyes with a pale
ring and a glint, and a short muzzle with a small black nose and a "w" of a mouth; a white pear
of a body with a black band over its shoulders and chest that runs into its black arms; short
black legs and feet; and a stub of a black tail. It stands turned a little to one side. It
breathes and blinks; something to one side catches its eye; its tummy rumbles and it gives it a
pat; and it has a great yawn, smacks its lips and shifts from one foot to the other. It waddles
about, rocking over each foot in turn; sits down with its feet out in front of it, the pads of
its soles towards you, and wiggles its toes; and sleeps sitting up, slumped, with a bubble at
its mouth that grows as it breathes out. It dips and flaps its arms through every built-in
dance move (**Panda Bop**) and has three dances of its own, four seconds each: **Belly Drum**,
drumming on its belly with one paw and then the other, then a roll, and a jump for joy in a
burst of stars; **Tick Tock**, both arms up and the whole of it rocking from side to side while
a light gathers at each paw, then a spin right round with a hop; and **Bamboo Snack**, when it
brings a stick of bamboo out from behind its back, tosses it from paw to paw, throws it high,
catches it and eats it in three bites. It has an action, **Nod Off**: a yawn, its head nodding
lower each time until it is asleep on its feet with a bubble at its mouth, which bursts and
wakes it with a start. It is the first buddy with clips of its own for being petted (it shuts
its eyes in a smile and leans into your hand) and for a treat (it holds both paws up under its
chin and takes three bites), and it fishes with both paws on the rod. Unlike the other buddies
it is not drawn flat: its script describes it as a model in three dimensions and draws every
frame from that, which is how it can turn right round in Tick Tock and show you the soles of
its feet when it sits. Its ears, arms and tail swing on springs. It is made by the script in
`characters/panda/_source`, and its shape follows a picture of four views that the author
supplied. Pick it under **Character**, or start with `-- --character panda`.

![Hana in seven poses](docs/hana.png)

**Hana** is a cheerful chibi anime girl: dark brown hair
pulled up into a big messy bun with long locks hanging by her face, big glossy brown eyes with
winged lashes, rosy cheeks, gold hoop earrings and a wide open smile, in a dark teal sundress with
a lace bodice and a tiered skirt that flares out. She stands on one foot with the other kicked up
behind her, making a peace sign beside her face. She breathes, blinks, swings her kicked-up foot,
wags her peace sign with a wink and tips her head with a happy squint. She skips about on both
feet with her skirt swinging; sits on the floor with her skirt spread round her to sway and hum a
tune, music notes floating up; and naps there with her head tipped over on to her hand. She
bounces and pumps her peace sign through every built-in dance move (**Peace Sign**) and has three
dances of her own: **Twirl**, two spins on the spot with her skirt flaring out and sparkles all
round, and a curtsy; **Blown Kiss**, a sway and a kiss blown to you with a wink, hearts floating
up from her hand; and **Happy Hop**, four hops from foot to foot. Her picture looks to the left,
so the app turns her round when she walks to the right. She is made from her picture by the
script in `characters/hana/_source`. Pick her under **Character**, or start with
`-- --character hana`.

![Remix in five poses](docs/remix.png)

**Remix the DJ** is a robot in a hoodie drawn entirely in code, with arms, legs, headphones and
an LED face. Every limb follows the choreography, so Remix does all 15 dance moves with the
whole body. It is also the buddy every other one falls back to if it cannot be loaded.

![Kori in six poses](docs/kori.png)

**Kori the ice cube** is a picture buddy: its animations are sprite sheets drawn by a script (in
`characters/kori/_source`). It blinks, shivers, drips, waddles and sits on a little puddle, and
has three dances of its own: **Ice Skate**, **Meltdown** and **Brr!**, and an action, **Skate
Off**, in which it skates away across the screen on one foot at a time, spins round at the far
end and skates back.

![Ember in six poses](docs/ember.png)

**Ember** is a ball of fire with a flame on its head, another picture buddy drawn by a script
(in `characters/ember/_source`). Its flame
flickers all the time, leans back when Ember moves and stays upright when it leans, and burns
down to a little flicker with a wisp of smoke when it naps. It glows, lets embers drift up,
waddles about on stubby legs and has three dances of its own: **Flare Up**, when its flame
roars up into a column in a burst of sparks; **Hot Potato**, hopping from foot to foot on a
floor too hot to stand on; and **Fireworks**, when it sends a spark up out of its flame to
burst in the sky. Pick it under **Character**, or start with `-- --character ember`.

![Lightbulb in six poses](docs/lightbulb.png)

**Lightbulb** is a little glass bulb on a silver screw base, with a coiled filament glowing inside
it, drawn by a script like Ember (in `characters/lightbulb/_source`). It glows warm and steady
with a faint hum, blinks, and now and then flickers off and on with a little zap and looks up at
itself in surprise; it waddles about on stubby legs and naps dimmed down to a faint orange glow.
Its glow pulses brighter on every beat of the built-in dance moves (**Glow Bop**), and it has three
dances of its own: **Bright Idea**, thinking with its light turned low until a "!" pops up and it
flares into a burst of rays; **Flicker**, a jerky robot dance with its light stuttering off and on
in time and little sparks of electricity; and **Disco Glow**, spinning round while its light runs
through the rainbow and throws spots of coloured light all round it. It fishes with the rod held
out beside its base, its light flaring with each tug as it reels in. It is an original character.
Pick it under **Character**, or start with `-- --character lightbulb`.

![Sherlock in eight poses](docs/sherlock.png)

**Sherlock** is a pocket-sized detective in a checked deerstalker and a tan trench coat, with
tousled brown hair, big blue eyes and a red tie, never without his magnifying glass. He stands
with it at his chest, and every so often raises it to his eye (which swims up large behind the
lens) and looks about through it, or gives a wave. When he sits he turns the glass on his own
boots and taps his toes; he dozes with his hat slipped down over his brow. He waves his glass
beside his head on every beat of the built-in dance moves, and has three dances of his own:
**Violin Solo**, playing with his eyes closed as the notes float up; **Elementary!**, puzzling
with a hand at his hat under a "?" until it comes to him in a burst of sparkles and a hop; and
**On the Case**, a ten-second mystery in which paw prints appear, he follows them through his
glass and finds the kitten that made them, which rides home on his hat. Pick him under
**Character**, or start with `-- --character sherlock`.

![Dracula in eight poses](docs/dracula.png)

**Dracula** is a little vampire count with slicked-back hair and a widow's peak, pointed ears,
big ruby eyes and one small fang, in a tall collar and a black cape lined with crimson, with a
lace jabot, an embroidered waistcoat and white gloves. He stands with his cape held out on one
arm, and every so often raises his hand and waves, or sweeps the cape out with a glint on his
fang. When he sits, his little bat flutters down onto his glove and he laughs; he naps with his
head on one side. He flings his cape wide on every beat of the built-in dance moves, and has two
dances of his own: **Bat Swarm**, vanishing in a burst of smoke while a swarm of bats circles
where he stood; and **Night Flight**, ten seconds as a bat looping under a crescent moon with
his little bat close behind, before he lands as himself with a bow. Pick him under
**Character**, or start with `-- --character dracula`.

Sherlock Holmes (from Arthur Conan Doyle's stories) and Count Dracula (from Bram Stoker's novel)
are public-domain characters. **Each of these two buddies is made from one picture**, which the
app's author made with an AI image generator. (The two pictures are not kept in the repository:
to rebuild either buddy, put its picture in its `_source` folder as `reference.jpg`.) A
script lifts the figure off the paper, cuts it into parts along the drawn lines, paints in what
the parts hid, and moves the parts like a paper puppet, with the tools in
`tools/paper_puppet.py`: every frame is that picture, moved, at 30 frames a second, so the buddy
looks exactly like its picture whatever it is doing. Each buddy's `_source/README.md` tells how,
and [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md) says what that means for the app.

![Pebble in seven poses](docs/pebble.png)

**Pebble** is a plump little penguin in slate blue-grey, with a tuft of three feathers on top,
very large glossy eyes with lashes in a white heart-shaped face, pink cheeks, a small orange
beak and clawed orange feet. Round its neck is a chunky brick-red knitted scarf, fastened at the
front with a big button and ending in tassels, and it treasures a smooth stone (penguins give
each other pebbles as presents). It waddles from foot to foot, bounces for joy, tilts its head
when something is curious, sits admiring and polishing its pebble, and naps hugging it, a
sleepy bubble swelling at its beak. It flaps its flippers on every beat of the built-in dance
moves (**Flipper Flap**) and has three dances of its own: **Belly Slide**, a flop and a long
slide across the snow, a spin, and back; **Fish Snack**, catching a fish thrown to it and
gulping it down, hearts and all; and **Snow Day**, ten seconds of falling snow in which it
catches flakes, sneezes one off its beak, pats together a little snow penguin with a scarf of
its own, gives it a cuddle and waves it goodbye. It is made from its picture by the script in
`characters/pebble/_source`. Pick it under **Character**, or start with `-- --character pebble`.

![Scarecrow in seven poses](docs/scarecrow.png)

**Scarecrow** is a friendly scarecrow, more than half of him head and hat: a big round burlap
sack with seams sewn down its sides, two brown buttons for eyes with crossed thread, an orange
patch of a nose and a long stitched smile, under a huge battered straw hat with a frayed brim, a
blue patch, a green band and a sunflower. He wears an orange plaid flannel shirt with blue
patches, a rope belt, short blue jeans and chunky brown boots, straw poking out at every cuff.
His best friend is a little crow who rides about on his hat. He sways with a hand on his hip
while the crow flutters up to caw at him, catches a straw that slips out of his sleeve and tucks
it back in, sits on a hay bale while the crow comes down to his hand, and naps with his hat over
his eyes and the crow asleep on the brim. He does a floppy hop on every beat of the built-in
dance moves (**Hay Shake**) and has three dances of his own: **Hoedown**, heel kicks, knee slaps
and a heel click, and a "yee-haw!" that pops his hat off his head; **Straw Storm**, windmill
arms until his stuffing bursts out and leaves him dizzy, and he stuffs it all back in; and
**Harvest Moon**, ten seconds under a big orange moon in which a pumpkin pops into his hands,
lights up with a friendly face, and waltzes with him while leaves swirl and his crow flies loops
round them. He is drawn by the script in `characters/scarecrow/_source`. Pick him under
**Character**, or start with `-- --character scarecrow`.

![Jester in eight poses](docs/jester.png)

**Jester** is a cheeky court jester with a big head on a short body. His snug hood is red on
one side and sunflower yellow on the other, with three floppy points (a tall purple one curling
over on top), each ending in a golden bell, and a purple band with gold studs round his face:
brown hair, big green eyes, a smirk, and a purple diamond painted under one eye. He wears a
white petal ruff with a gold bead on every tip, a tunic of red and yellow diamonds with a purple
belt, purple gloves, one purple leg and one yellow, and purple shoes whose toes curl up into a
bell. He skips about with his knees up high, shakes his head to ring his bells, tosses his
marotte (a stick topped with a striped ball) spinning from hand to hand, winks, bows, puts on a
puppet show with it when he sits, and naps with a point of his hood flopped over his brow. He
jigs with his arms flung up on every beat of the built-in dance moves (**Jingle Jig**) and has
three dances of his own: **Juggling Act**, three balls in a cascade until one comes down and
sits on top of his hood; **Cartwheels** through the air, one way and back; and **Banana Slip**,
ten seconds in which he struts off with his nose in the air, steps on a banana peel, sees stars,
is bonked and jingled at by his own marotte, laughs and dances a jig with it. He is drawn by the
script in `characters/jester/_source`. Pick him under **Character**, or start with
`-- --character jester`.

![Frankie in eight poses](docs/frankie.png)

**Frankie** is a little monster made of spare parts, and very pleased about it: a big square
head with a flat top, pale green skin, a mop of black hair cut in a jagged fringe, a scar
stapled right across his forehead and another sewn up one cheek, thick eyebrows, big green eyes,
a pink button nose and rosy cheeks, and four steel bolts, one at each temple and one each side
of his neck. He wears a ragged olive-green coat with patches and a torn hem over a brown
waistcoat and a striped shirt, baggy charcoal trousers that end in rags, and big scuffed boots,
and his hands are sewn on at the wrists. He stands with one hand up and waves, with a laugh;
a spark goes off at one of his bolts now and then and gives him a start. He lumbers about
rocking from boot to boot, sits on the floor with the soles of his boots towards you and
wiggles them, and naps sitting up with his chin on his chest. He bops through every built-in
dance move (**Monster Bop**) and has three dances of his own: **Monster Mash**, four great
stomps with his arms held out stiff and four hops with them thrown up; **It's Alive!**, when
lightning comes down into his bolts, stands his hair on end, lights him up and leaves him
smoking and delighted; and **Lose His Head**, when it pops clean off, turns right over in the
air, and he catches it on his neck and waves to show that all is well. He is drawn by the script
in `characters/frankie/_source`. Pick him under **Character**, or start with
`-- --character frankie`.

![Lark in six poses](docs/lark.png)

**Lark the bard** plays a honey-gold lute with a carved rosette and a long dark neck. Lark has
deep brown skin, sharp amber eyes under bold brows and a wide grin, a mass of thick black locs
(a few with gold cuffs) under an engraved silver headband, gold earrings, a teal scarf and cape
trimmed with gold, with tassels along the hem, a black sleeveless top, silver bracers and
fingerless gloves, a sash hung with a blue gem and little bells, and loose dark patterned
trousers. Lark shifts from foot to foot and now and then plays a riff with eyes shut, nodding
along; sits on the floor to play slowly and sing a line; and naps there with the lute in both
arms and the head sunk to one side. The locs, the ends of the cape, the tassels, the earrings
and the charms swing and settle with every move. Four dances: **Strum Along**, **Ballad**
(slow, eyes closed, singing), **Jig** (a hop and a kick on every beat) and **Grand Finale**
(quick strums sinking lower, a leap with one great strum in a burst of notes and sparks, and a
bow).

![Rowan in six poses](docs/rowan.png)

**Rowan the swordsman** wears a wine-red hood with a point at the back over dark navy hair, and
has very large amber eyes and a wide grin. He has a wine-red tunic under a dark jerkin, small
steel shoulder plates, leather straps crossed on his chest, a belt with a pouch, grey trousers,
cuffed boots and a long black cape, and he holds up a broad straight sword with a black-and-gold
cross-guard, his other fist on his hip. Now and then he cuts the sword down to level ahead with
a glint along the blade, and brings it back up with a wink. He sits with the sword across his
lap and polishes the blade, and dozes there with his head sunk in his hood and a bubble at his
nose. The cape, the hood's point and a lock of his hair swing as he moves. His dances: **Sword
Swing** (a thrust up with a hop, a cut down with a crescent of light and sparks, and back),
**Whirlwind** (a crouch while the wind gathers, two turns with the cape thrown wide in rings of
wind, and the sword held high in a burst of sparks) and **Knight's Salute** (the sword upright
before his face, then a bow with his hand on his heart, and a wink).

![Biscuit in eight poses](docs/biscuit.png)

**Biscuit** is a corgi puppy: a round ginger head with a white blaze down the middle, huge
glossy brown eyes, a black button nose and its tongue hanging out, two enormous ears with pink
insides, a lick of hair on top, a white ruff of fur on its chest, white socks with pink pads,
and a bushy tail with a white tip. It sits and pants with its tail wagging, cocks an ear, tips
its head to one side and then the other, and drums its front paws on the floor when it is
pleased. It gets up on all four legs to trot about with its tail up; lies down to look about,
yawn hugely and rest its chin on its paws; and sleeps there with its ears gone soft, a paw
twitching as it dreams. Its ears, the lick of hair and its tail flop and swing with every move.
It drums its paws through every built-in dance move (**Tippy Taps**) and has three dances of
its own: **Zoomies**, a play bow and off it tears to one side, right across to the other and
back, to skid to a stop in a puff of dust; **Biscuit Time**, when a biscuit is thrown to it and
it jumps to snap it out of the air, munches it up with crumbs flying and is delighted; and
**Good Dog!**, eight seconds of its tricks: paw, spin, down, speak, and a jump as high as it
can go. Its picture looks to the left, so it is the first buddy whose `character.json` says
`"facing": "left"`: the app turns it round when it walks to the right. It is made from its
picture by the script in `characters/biscuit/_source`. Pick it under **Character**, or start
with `-- --character biscuit`.

![Mochi in eight poses](docs/mochi.png)

**Mochi** is a calico cat: a big round cream head with a brown patch over one ear and a tan
patch over the other, pointed ears with pink insides, huge glossy brown eyes, a little pink nose
and a "w" of a mouth, pink blushes, a lavender knitted scarf with its end hanging from a knot,
front paws resting on a round tummy, and hind paws held out in front of it with pink toe beans.
It sits and breathes, flicks an ear, kneads with its front paws, tips its head with an ear
cocked, and gives you a slow blink, which is how a cat says it likes you; now and then its tail,
which is behind it in its picture, swings out and swishes. It waddles about with its tail up;
washes when it rests, licking a paw and wiping its face with it; and naps sunk into its scarf.
Its ears, the end of its scarf and its tail swing with every move. It holds both paws up
through every built-in dance move (**Paws Up**) and has three dances of its own: **Lucky Cat**,
beckoning on every beat like the lucky cats in shop windows, a gold coin in its other paw and
more tumbling round it; **Yarn Ball**, when a ball of the yarn its scarf was knitted from rolls
in and it wiggles its bottom, pounces, bats the ball about and swats it away; and **Meow Song**,
swaying and singing "me-ow!", with a big finish. It is made from its picture by the script in
`characters/mochi/_source`. Pick it under **Character**, or start with `-- --character mochi`.

![Twiga in eight poses](docs/twiga.png)

**Twiga** is a baby giraffe ("twiga" is the Swahili word for giraffe): yellow with brown
patches, two little ossicones topped with brown knobs, a fluffy orange-brown mane and forelock,
pink-lined ears and a small pink flower by her left ossicone, big glossy dark eyes, rosy
cheeks, a cream muzzle with a small smile, a cream belly, and a thin tail with a brown tuft. She
sits upright like a toddler, her hind legs stretched out in front of her, holding a leafy green
twig in both front hooves. She breathes, blinks and swishes her tail, flicks an ear, tips her
head to sniff a leaf of her twig, wriggles her hind hooves and looks about with an ear cocked.
She gets up on her hind legs to toddle about with her twig held to her chest; rests with her
legs folded under her, holds the twig up to her mouth and nibbles its top leaf, munching
happily, then yawns hugely; and sleeps there sitting up, her head bowed low, an ear twitching
as she dreams. She waves her twig and kicks her hooves through every built-in dance move
(**Happy Hooves**) and has three dances of her own, four seconds each: **Leaf Twirl**, up on her
hind legs, she twirls round twice with her twig held high while leaves fly off it, and plops
down again in a puff of dust; **Neck Sway**, her long neck swaying from side to side like a
reed, her eyes shut happily and music notes floating up; and **Treetop Snack**, when a leaf
drifts down past her face and she stretches her neck up to snap it out of the air, munches it
and is delighted. She is made from her picture by the script in `characters/twiga/_source`.
Pick her under **Character**, or start with `-- --character twiga`.

![Kibo in eight poses](docs/kibo.png)

**Kibo** is a baby gorilla: soft charcoal fur, a lighter grey face, chest, hands and feet, big
round ears, big glossy brown eyes and a wide smile, and a green vine with little leaves tied
round his left wrist like a bracelet. He sits facing you, his hands together in his lap and his
feet together in front of him. He breathes, blinks and twitches an ear, looks to one side, pats
his tummy, pleased, and tips his head the other way, curious, wriggling his toes. He gets up on
his feet to toddle about sideways (he faces you, as Pebble does), his arms out for balance;
lies on his tummy with his chin on his hands to look about, yawn hugely and rest his cheek; and
naps curled up on his side with a little smile, an ear and a foot twitching as he dreams. He is
picked up under his arms like a toddler, his legs dangling and kicking. He claps twice a beat
through every built-in dance move (**Happy Claps**) and has three dances of his own: **Chest
Drum** and **Jungle Shuffle**, four seconds each, and the eight-second **Vine Swing**. In Chest
Drum he gets up to drum on his chest with his fists, hooting, then flings his arms up high with
a hop, stars about him; in Jungle Shuffle he shuffles two steps to the left and two back,
bounces at the knees, spins round and goes "ta-da!"; and in Vine Swing a vine comes down beside
him, he takes hold with the hand that has the bracelet and swings out and back on it with
leaves flying, then drops to sit in a puff of dust and claps. He is made from his picture by
the script in `characters/kibo/_source`. Pick him under **Character**, or start with
`-- --character kibo`.

Twiga and Kibo come from one picture of the two of them side by side, which the app's author
supplied: Twiga is its left half and Kibo its right. Hana comes from a picture of her the author
supplied. Panda follows a picture the author supplied too, of four views of it, but is not made
of that picture: see below.

Hana, Pebble, Lark, Rowan, Biscuit, Mochi, Twiga and Kibo are **picture puppets** too. Each is
made from one picture of the character (`reference.*` in its `_source` folder): the script
beside it cuts the picture into parts (a head, arms, a cape, a sword, a lute, ears, a tail, a
twig, a skirt...), paints in what each part covered, and moves, turns and bends the parts frame
by frame, with `tools/puppet_art.py` (a kit written at the same time as Sherlock and Dracula's,
for the same job). At rest, each of them is its picture. Lark and Rowan fill the roles
DeskDancer's Lyra and Sprig have there (neither can come over: Lyra is an artist's drawing, and
Sprig is fan art), and share nothing with them but being a bard and a swordsman.

**Where the looks come from.** The pictures Pebble, Lark, Rowan, Biscuit, Mochi, Sherlock and
Dracula are made from were made by the app's author with an AI image generator, and the pictures
of Twiga and Kibo and of Hana that the author supplied are AI-generated too, so AI-generated art
is in the app as those ten buddies. Scarecrow, Jester and Frankie each follow a reference
picture made with an AI image generator, but are drawn from shapes by their scripts: no pixel of
those three pictures is in the app or in this repository. Panda follows a reference picture
too: four views of it, which the author supplied and which is counted as AI-generated, as
Hana's is. Its script draws it from a model in three dimensions whose shape was fitted to those
views. That picture is in the repository, beside the script, but no pixel of it is in the app.
Outside the buddies, the bushes of hide
and seek, and the pond, the old boot and the coin of fishing, are cut out of AI-generated pictures
too. See [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md).

A build does not have to ship every buddy: `python3 tools/choose_characters.py kori lark`
ships just those two, and every buddy is also made as a zip of its own that adds it to a build
made without it. See "Which buddies a build ships with" in
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md).

## The guides

| Guide | For |
| --- | --- |
| [docs/tutorial.mp4](docs/tutorial.mp4) | An 81-second video tour of the buddies and every tab of Buddy Studio |
| [docs/TUTORIALS.md](docs/TUTORIALS.md) | Step-by-step: your first buddy, real animations, changing a bundled buddy, AI pictures, sharing, your own branded app |
| [docs/EXTENDING.md](docs/EXTENDING.md) | For programmers: how the code fits together, the house rules, and tutorials for adding a dance move, a setting, a menu item, a Studio tab, a command-line job and a help page |
| [docs/MAKING_CHARACTERS.md](docs/MAKING_CHARACTERS.md) | Making buddies from pictures or code; every file name and setting |
| [docs/AI_PROMPTS.md](docs/AI_PROMPTS.md) | Making a buddy's pictures with an AI tool, with sample prompts |
| [docs/AUTOMATION.md](docs/AUTOMATION.md) | The inbox, drag and drop, and the command line |
| [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md) | Renaming everything, where buddies live, branding and builds |
| [docs/STEAM.md](docs/STEAM.md) | Selling it on Steam: GodotSteam, achievements, the Workshop, Steam Cloud, the store page, uploading builds |
| [docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md) | How AI (Anthropic's Claude) was used to make the app, and the answers for Steam's content survey |
| [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt) | The open-source licenses of everything in the app (also Help > Open-source licenses) |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

## Running it

1. Install [Godot 4.8](https://godotengine.org/download) (the standard version; the .NET
   version is not needed). The project is written for Godot 4.8, for now its release candidate
   (4.8 RC 2, from [godot-builds](https://github.com/godotengine/godot-builds/releases/tag/4.8-rc2)).
2. In Godot's Project Manager choose **Import**, pick the `project.godot` file in this folder,
   and open the project. The first time, Godot spends a few seconds importing it.
3. **Let the game out of the editor (once).** Godot normally shows a running game inside the
   editor, where a see-through window that walks about the desktop cannot work. Click **Game**
   at the top of the editor, open the menu at the right-hand end of its bar (three dots) and
   untick **Embed Game on Next Play**. If you forget, the project shows these steps instead
   of a mate.
4. Press **F5** (Run Project). Panda drops in at the bottom of your screen.

To open Buddy Studio without the mates, open `tools/buddy_studio.tscn` and press **F6** (Run
Current Scene). The animation editor (`tools/animation_editor.tscn`) and the character preview
(`tools/character_preview.tscn`) also run on their own. (These tools are happy inside the
editor's game view.)

## Using it

| Do this | And the mate |
| --- | --- |
| Click it | hops and throws out hearts, leaning away from where you clicked |
| Double-click it | dances (double-click again to stop) |
| Drag it | is carried; let go in mid-air and it falls, or throw it |
| Stroke it to and fro with the pointer, no button held (or roll the wheel over it) | is petted: it leans into your hand, with hearts |
| Middle-click it | gets a treat, and eats it |
| Drop pictures, GIFs, a folder or a .zip on it | turns into a new buddy made from them |
| Right-click it | opens the menu |

Petting needs no button, and turns back and forth: a click, a drag or the pointer passing by
never does that, so none of the gestures can be taken for another. On a phone, **Pet** and
**Give a treat** are in the menu (hold a finger on the buddy).

The menu has everything else, and is kept short: about a dozen items, the rest in submenus.
What the mate does for you comes first: what is next in your reminders, **New reminder...**,
**Reminders and calendar...** and a **Timer** (or a focus session). Then playing: **Dance!**,
**Dance** (a move, a routine, the **Moves to use**, a **Dance party** that every mate joins, the
tempo), **Play** (**Pet** it or **Give a treat**, the toys, sit or nap, its **Actions**, **Climb onto a
window** or **Get down**) and **Games** (the race, hide and seek, **Go fishing**). Then the mate
itself: **Character** (and **Buddy Studio**), **Look** (size, a **Hat**, a **Colour**), **Mates** (add
more, bumping into each other, meeting up to dance) and **Options** (wandering, dancing and doing
actions on its own, gravity, effects, reminders, break reminders, always-on-top and click-through,
in groups). Last, **Settings**, **Help** and **Quit**. Everything is remembered between runs.

### Help inside the app

Right-click a mate and choose **Help > Help...** (or open Buddy Studio's **Help** tab) for a full guide
inside the app: getting started, the menu, Settings, adding and making buddies, Buddy Studio,
exporting, AI prompts and keys, renaming, where every file is on *this* computer, the command
line, and troubleshooting. It has a search box, and on a phone it is behind the Settings page's
**Help** button. **About Buddy Studio Desktop...**, next to it under **Help**, goes straight to the
credits.

The pages are plain text files in `config/help/`, so a build can rewrite or translate them
(see [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)).

### Settings

Right-click a mate and choose **Settings...** It is one page:

| Card | What is on it |
| --- | --- |
| **This mate** | Its character, its size, its **Hat** and its **Colour**, and **Edit this character...**, which opens it in Buddy Studio's Animations tab. |
| **What the mates do** | Wander around, dance and do actions on its own, fall when dropped, notes and sparkles, **Mates bump into each other**, meet up and dance together, the tempo. |
| **Petting and treats** | **Petting**, **Treats** and **Moods** on or off, and how to use each. |
| **Toys** | **Poke with a stick**, **Bed** and **Trampoline** on or off, and how to use each. |
| **Games** | **Hide and seek**, **Hide and seek for two mates**, the **Mate race** and **Fishing** on or off, and how to play each. |
| **Break reminders** | Each buddy's own: whether it reminds you to take a break, how often, its message and what it does, and **Try it now**. |
| **Timers** | How long a focus session's stretches of focus and its breaks last (**Focus for** and **Then a break of**). |
| **Reminders and calendar** | The switch for every reminder (your own, and the events of your calendars), and **Reminders and calendar...**, which opens the window they are made in. |
| **Sounds** | **Play sounds**, the **Volume**, the usual sound for reminders, for timers and for breaks (each with **Play**), and **Your own sounds**: the folder they are read from, with **Choose a folder...** (on a computer), **Use the usual folder** (while another is chosen), **Scan again** and **Open folder**; and the sounds in it, with **Add a sound...**, **Play** and **Remove**. In a folder you chose there is no **Remove**, and **Add a sound...** never replaces a different file of the same name. |
| **On the desktop** | Always on top, click through empty space, keep the mates out of the taskbar (Windows), the floor's height above the taskbar, **Perch on other windows** (Windows and Linux under X11). |
| **Language** | English, Deutsch, Español, Français, 日本語, 한국어, 简体中文, 繁體中文, or like the computer. |
| **Your characters** | The folder your characters are saved in, with **Open folder**, **Copy path**, **Change...** (pick another folder; the characters that come with the app stay) and **Use the usual folder**. Also **Add a character from a file...** and **Reload characters**. |
| **Saving** | **Save changes as I make them** (on to begin with; off, changes last until you quit unless you press **Save now**), **Reset to defaults**, and where the settings file is, with **Open folder**. |

Every change takes effect straight away. Settings is the first tab of Buddy Studio, so the
tools for editing characters are one click away; in a build that hides the Studio (see
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)), and on a phone, it is the whole window.

### Adding buddies

- Drag files onto a mate, or choose **Character > Add a buddy from a file...**
- Put them in the **inbox** folder (**Character > Open inbox folder**): they are added by
  themselves within a few seconds.
- Use Buddy Studio's **Buddies** tab: new buddies from the example pictures or your own files,
  imports, editable copies of the bundled buddies, renaming, deleting, **Add sprites**, and
  **Open its folder**. Its **Animations** tab edits a character by pointing and clicking.
- Or **Settings > Add a character from a file...**
- From a script: `BuddyStudioDesktop --add-character my-buddy.zip`.

See [docs/AUTOMATION.md](docs/AUTOMATION.md) for the details.

### Buddy Studio in the finished program

Buddy Studio is part of every desktop build (Windows, Linux and macOS), so buddies can be made
and edited without Godot. There are two ways to open it:

- **From a mate:** right-click it and choose **Character > Buddy Studio...** (or **Settings...**,
  which opens the same window on its Settings tab). Whatever is made or changed in it shows up
  on the desktop straight away.
- **On its own, without a mate:** start the program with `--studio`. It opens on the Settings
  tab, with every other tab one click away.

| System | To open Buddy Studio on its own |
| --- | --- |
| Windows | Double-click `Open Buddy Studio.cmd` (next to `BuddyStudioDesktop.exe` in the build), or run `BuddyStudioDesktop.exe --studio` |
| Linux | Run `./open-buddy-studio.sh` (next to `BuddyStudioDesktop.x86_64`), or `./BuddyStudioDesktop.x86_64 --studio` |
| macOS | In Terminal: `open BuddyStudioDesktop.app --args --studio` |

(The `.cmd` and `.sh` launchers are included by the automatic GitHub builds. A build made with
Project > Export has the program only; `--studio` works the same.)

With several monitors, the Studio opens on the screen the mouse pointer is on. Choosing Buddy
Studio again while it is open brings the same window back to the front.

In a finished build, the buddies that ship with it live inside the program's package and are
read-only. For a picture buddy such as Kori, the Studio says so and offers **Make an editable
copy...**: the copy goes in the user's own characters folder, where it can be renamed, given new
sprites, updated and deleted like any other buddy. Buddies drawn in code (Remix) can only be
made or copied in the Godot editor, and so can labels saved into the project; everything else
works the same in the finished program.

### Command line

Put Buddy Studio Desktop's options after a lone `--` when starting it with the `godot` command
(an exported game takes them directly):

```
godot --path . -- --character remix      start as Remix (does not change the saved settings)
godot --path . -- --hat crown            every mate in a crown, this time (none: no hat)
godot --path . -- --colour mint          every mate in mint, this time (own: its own colours)
godot --path . -- --fresh                ignore the saved settings this time
godot --path . -- --characters <folder>  also look for characters in <folder>
godot --path . -- --config <file>        also read toolkit settings from <file>
godot --path . -- --studio               open Buddy Studio instead of the mates
godot --path . -- --inside               keep the mates inside the app's window, as on a phone
godot --path . -- --verbose              print details while running
godot --headless --path . -- --help      every option, including the automation ones:
    --add-character, --new-character, --import-inbox, --check-character, --list-characters,
    --export, --ai-prompt, --list-labels, --write-labels
```

### Where things are saved

Settings (`settings.json`), the log (`buddy-studio-desktop.log`), the user's own characters (the
`characters` folder), the inbox and exports are in the app's user folder, unless the build's
settings say otherwise (see [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md)). The **Settings** page
shows both folders and opens them, and lets the user keep their characters somewhere else
(that choice is saved in `buddy_config.json`, in the same user folder). **Character > Open
characters folder** in the menu opens the characters folder too.

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\Buddy Studio Desktop` |
| macOS | `~/Library/Application Support/Buddy Studio Desktop` |
| Linux | `~/.local/share/Buddy Studio Desktop` |
| Android | the app's own private storage (shown on the Settings page; other apps cannot open it) |

## How the project is laid out

```
project.godot          the project settings (see-through, frameless, always-on-top window)
boot.tscn              the scene Godot starts with (app/boot.gd): it starts the app, main.tscn, or,
                       in a copy of the app started to play a sound, plays it and quits
main.tscn              the app; its script is app/main.gd
sounds/                the four sounds that come with the app (chime, alarm, eating, sleeping),
                       and the script that makes them (_source/make_sounds.py)
config/                the build's settings: edit these to customise a build
  buddy_config.json    where buddies live, the inbox, exports, which menu items show
  labels.json          every text the app shows, ready to rename or translate
  translations/        every text in another language: zh_CN.json, zh_TW.json, ja.json, ko.json,
                       de.json, es.json and fr.json
  help/                the pages of the help inside the app (one .txt file per page)
  ai_prompts.json      changes to how AI prompts are worded
  achievements.json    the achievements, and what unlocks each
app/                   the app: settings, logging, command line, and BuddyDesktopApp itself
  app_settings.gd      what is remembered between runs, and how it is saved
  buddy_config.gd      reads config/ (and the user's own settings)
  labels.gd            every text the app shows, by key
  batch_commands.gd    the command line's automation jobs
  platform.gd          what this device can do (a computer, or a phone with fewer features)
  achievements.gd      the achievements: counts what happens, unlocks, saves
  break_reminders.gd   each buddy's break reminder: the timing, and having its mate remind
  timers.gd            each mate's timer or focus session: the counting, and having it ring
  perches.gd           the other programs' windows, as ledges for the mates to perch on
  reminders.gd         reminders: a mate holds up a note when a timer, a date or a calendar
                       event is due, and waits for an answer
  reminder_book.gd     what there is to be reminded of (timers, dates, calendars), what is due
                       and what is coming up; saved in reminders.json
  sounds.gd            the sounds of reminders, timers and breaks: which one, how loud, the
                       user's own sound files and the folder they are read from, and starting
                       the copy of the app that plays one
  sound_helper.gd, boot.gd
                       that copy: it plays one sound and quits (--play-sound)
  ics_reader.gd        reads calendar files (.ics): events, how they repeat, time zones
  reminder_text.gd     dates and times in words, in the app's language
  steam.gd             Steam (optional): achievements, rich presence, the Workshop
  tray_icon.gd, autostart.gd
                       the icon by the clock, and "Start when I log in"
  background_jobs.gd   runs slow work on a background thread
engine/                what the mates do, with no drawing in it
  ease.gd              maths helpers for smooth motion
  body_pose.gd, limb_pose.gd, move_frame.gd
                       a pose: where the body is, and where the arms, legs and face are
  dance_move.gd        the base class of every dance move
  moves/               the 15 built-in moves, one per file (bounce.gd is the simplest)
  moves.gd, routine.gd the list of moves, and named sequences of them
  beat_clock.gd, dance_session.gd, conductor.gd
                       the beat, a queue of moves, and the dance party
  meet_ups.gd, gathering.gd
                       the mates meeting up, and two or more of them dancing together
  particle.gd, particle_system.gd
                       notes, sparkles, hearts, confetti
  mate_brain.gd        the brain: walking, sitting, dancing, being carried, falling
  hide_and_seek.gd     a game of hide and seek among the bushes
  fishing.gd, fishing_catch.gd, fishing_rod.gd
                       fishing at a pond, the boots and coins it lands (and their physics),
                       and where the rod is
character_system/      how characters are found, loaded and drawn
  character_base.gd    the base class of every character
  drawn_character.gd, painter.gd
                       characters drawn in code, and the shapes they draw with
  sprite_pack_loader.gd, sprite_character.gd, lazy_clip.gd, sprite_clip.gd
                       characters made of pictures
  hat_spots.gd         where a hat sits on a picture buddy's head, found in each picture as
                       it is loaded
  action_clip.gd, clip_travel.gd
                       a character's own actions, and where one takes the mate
  character_library.gd finds every character; falls back to Remix if one is broken
  pack_checker.gd      writes a plain-language report on a character folder
toolkit/               making and changing buddies, with no windows in it
  buddy_importer.gd    adds, updates, copies, renames and deletes buddies (safely)
  gif_decoder.gd, gif_encoder.gd
                       reads and writes animated GIFs, in plain GDScript
  frame_exporter.gd    saves animations as GIF, PNG sprite sheets or PNG frames
  ai_prompt.gd         writes prompts for AI image tools (calls no AI)
  ai_keys.gd, ai_client.gd
                       the user's own Gemini / Anthropic key, and the requests that use it
ui/                    the windows: one MateStage per mate, its MateView, the menu, drawing
  mate_room.gd         the room the mates share on a phone (and with --inside)
  toy_art.gd           the toys: the stick, the bed and the trampoline, drawn in code
  hat_art.gd           the hats a mate can wear, drawn in code
  colour_variants.gd   the colour variants: how each colour turns, and the shader that turns a
                       picture buddy's
  hide_and_seek_view.gd, bush_art.gd
                       the bushes, each in a window of its own, and how they are drawn
  reminder_prompt.gd, reminders_view.gd
                       the note a mate holds up, and the Reminders window (the month, what is
                       coming up, the user's reminders and calendars)
  reminder_colours.gd  the colours a reminder or a calendar can have: eight, and any colour
                       of the user's own
  fishing_view.gd, fishing_art.gd
                       the pond and the catches, each in a window of its own, and how they,
                       the rod, the line and the float are drawn
  timer_chip.gd        the chip above a mate that counts its timer down
addons/calendar_library/
                       lays out the month of the Reminders window (MIT, by peterhoglund; see
                       its README for the one change made to it)
art/                   pictures the app draws that are not a buddy's: the bushes, the pond, the
                       boot and the coin, each folder with the script that made them in _source
characters/            the characters that come with the app
  panda/               Panda, the buddy a new mate starts as: a model in three dimensions,
                       drawn frame by frame by the script in its _source folder
  hana/                Hana the anime girl: a picture puppet made from the picture in its
                       _source folder by the script beside it
  remix/character.gd   Remix the DJ
  kori/                Kori the ice cube (pictures, character.json and _source)
  ember/               Ember the fireball (the same, with WebP sprite sheets)
  lightbulb/           the Lightbulb (the same)
  scarecrow/, jester/  Scarecrow and his crow, and Jester the court jester (drawn by _source scripts)
  frankie/             Frankie the little monster (the same)
  pebble/, lark/, rowan/, biscuit/, mochi/, twiga/, kibo/, sherlock/, dracula/
                       Pebble the penguin, Lark the bard, Rowan the swordsman, Biscuit the corgi
                       puppy, Mochi the calico cat, Twiga the baby giraffe, Kibo the baby gorilla,
                       Sherlock the detective and Dracula the vampire: picture puppets, each made
                       from the picture in its _source folder by the script beside it
  _templates/          starting points for your own characters (not shown in the menu)
tools/                 for people making characters
  buddy_studio.tscn    Buddy Studio; its tabs are in tools/studio/
  studio/settings_tab.gd
                       the Settings page (the Studio's first tab; all of it on a phone)
  studio/ai_tab.gd, studio/keys_tab.gd
                       the AI prompts tab, and the tab for the user's own AI key
  animation_editor.tscn, character_preview.tscn
                       the animation editor and the preview (also tabs of the Studio)
  new_character.gd     makes a character folder from a template (File > Run)
  convert_animation.py turns animated WebP or APNG files into sheets (GIFs need nothing)
  chibi_art.py         drawing tools for buddies drawn by a script (Scarecrow, Jester, Frankie),
                       and the builder of their packs, of the packs of puppet_art.py's buddies,
                       and of Panda's
  puppet_art.py        cuts one picture into parts and animates them (Pebble, Lark, Rowan, Biscuit,
                       Mochi, Twiga, Kibo, Hana)
  paper_puppet.py      the same, with a pack builder of its own, at 30 frames a second (Sherlock, Dracula)
  choose_characters.py which buddies a build ships with
  showcase.gd          draws any buddy in a row of poses with the app's own renderer (under xvfb-run on a server)
tests/run_tests.gd     automatic checks (tests/fixtures holds a GIF made by another program)
tests/desktop/         the app in a real window, driven with a real mouse; every command-line option
tests/web/             the web build in a real browser, served the way GitHub Pages serves it
tools/benchmark.gd     measures loading, drawing, GIFs and the whole app (frame time, CPU, memory)
tools/tutorial/        the tutorial video: a scripted tour scene, and render_video.sh to record it
.github/               automatic builds: workflows/build.yml, actions/setup-godot, and
                       android/smoke.sh, which tries the Android build on an emulated phone;
                       workflows/mobile.yml, run by hand, builds the apps for Android and iOS,
                       and ios/ holds what tries the iOS one on a simulated iPhone
docs/                  this documentation (ignored by Godot)
```

Every script starts with a description of what it is for, and every function and setting
has a comment, which Godot shows in its built-in help: press **F1** in the editor and search
for a class such as `BuddyImporter`, `Labels`, `MateBrain` or `Painter`.

### How one frame works

1. Each mate's `MateStage` (in `ui/mate_stage.gd`) tells its `MateBrain` the size of the screen,
   then calls `brain.update(delta)`.
2. The brain works out what the mate is doing (a state such as walking or dancing), and turns
   that into a pose: a `BodyPose` (position, lean, squash, spin...) and a `LimbPose` (arm, leg
   and head angles, face). A dance move is just a function from "beats since the move started"
   to a pose, so moves follow whatever tempo is set.
3. The stage moves its window so the mate's feet are in the right place, and asks its
   `MateView` to redraw if the mate would look any different from what the window shows
   (`MatePicture`).
4. The view draws the shadow, then the character (`MateRenderer.draw_character` applies the body
   pose, and the character draws itself standing upright), then the particles.

The performance recorder (`tools/studio/performance_recorder.gd`) runs the very same brain and
drawing into an off-screen picture, with a clock it controls, which is how a performance is
exported as a GIF.

## Checking it

```
godot --headless --import              (once, so Godot knows every class)
godot --headless -s tests/run_tests.gd
```

The tests check the maths, every dance move, dance sessions, the settings, the picture loader,
sprite maps, all three characters, a simulated minute and a half of each mate's life, mates
bumping into each other and meeting up to dance, actions and where they take a mate, the floor,
break reminders, and the whole toolkit: labels (including that every label used in a script
exists, and that each translation has every label, with the same placeholders), folder settings, the
command line, GIF writing and reading (against a GIF made by another program too), exports,
AI prompts, the user's own AI keys (the requests are built and the replies read, but nothing is
ever sent), saving settings (automatically and by hand), choosing where characters are saved,
Buddy Studio and its Settings page (built without a screen), and adding, updating, replacing
and unzipping buddies, the files a phone's file picker hands over, the inbox, that damaged
downloads leave nothing behind, the sounds (which one plays for what, the volume and the switch,
a user's own sound files and the folder they are read from, a note ringing again), a reminder's
colour (one of the eight, or one from the colour picker) and that the app itself keeps the "Dummy" audio
driver: only the two scripts of the copy that plays a sound may use Godot's audio classes. They
also check that what the app is done with
is freed while it runs: the brain of a mate taken away, and a fishing trip that is over. The exit
code is 0 when everything passes. (While they run, Godot prints a few errors about a damaged
`idle.png`: that picture is broken on purpose.) Godot must then shut down without a line saying
something was "leaked at exit" or is "still in use at exit": the automatic build fails on one.

Three more check the app from the outside, on Linux (all three run in the automatic build too):

```
xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . -s tests/desktop/desktop_tour.gd -- --fresh
tests/desktop/command_line_check.sh
tests/desktop/quit_check.sh
```

A fourth opens the exported web build in a browser: `node tests/web/browser_check.js build/web`
(see "In a browser" below).

The **desktop tour** starts the real app in a window and uses it with a real mouse (through
`tests/desktop/x11_input.py`): a click, a double-click, a drag and a throw, the right-click menu,
sizes and characters, several mates and the dance party, a GIF dropped on a mate and a picture
left in the inbox, and every tab of Buddy Studio, which is drawn only when something in it changes.
It checks that a closed menu, a game of hide and seek and a fishing trip that are over, and the
brains of mates taken away, are freed; it fails if anything is left behind when the app quits; and
it removes the buddies and files it added. The **command-line check** runs every option and checks
its exit code, what it prints and the files it makes, and that it leaves nothing behind when it
quits. The **quit check** has five mates switch buddy again and again, then quits while their new
animations are still being decoded, five times over (`ROUNDS=10 LOAD=1` for ten, with every core
kept busy): the app must close by itself each time, with none of its background work left as Godot
shuts down.

**How fast it is.** `tools/benchmark.gd` measures how long each buddy takes to load, the brain and
the drawing per frame, GIF writing and reading, and the whole app with several mates (frame time,
CPU and memory, and with `BENCH_SOAK=1` that memory settles rather than grows):

```
godot --headless --path . -s tools/benchmark.gd
BENCH=app BENCH_MATES=4 xvfb-run -a godot --path . -s tools/benchmark.gd -- --fresh
```

Drawing the windows is most of what the app costs while it sits on the desktop all day, so it
looks at the mates only as often as what is on screen needs: the Smoothness cap (60 out of the
box) while a mate moves, 30 while they rest, 15 while they sleep, 5 while they are out of the way
of a full-screen game, and at most 30 on battery (`BuddyDesktopApp.choose_frame_rate`). A mate is
drawn again, in its own window only, just when it would look different (`MatePicture`). Buddy
Studio's window and the race's are drawn only when something in them changes too (`DrawWhenChanged`;
on Linux only where a compositor runs, as it must for see-through mates): left to Godot, every
window is drawn again whenever any one of them is.

## Exporting (making a program to hand out)

`export_presets.cfg` has presets for **Windows Desktop**, **Linux**, **macOS** (universal: Intel
and Apple Silicon), **Web**, **Android** and **iOS**, each already set to include every `.json` and
`.txt` file (the `config/` files and every `character.json`). Install the export templates (Editor > Manage Export
Templates), then use **Project > Export**. (The iOS preset makes an Xcode project, which a Mac
then builds: see "Apps for phones, built by hand" below.) [docs/CUSTOMIZING.md](docs/CUSTOMIZING.md) has the
checklist for branding and selling a build.

### Automatic builds on GitHub

`.github/workflows/build.yml` builds everything for you on GitHub Actions, with no setup:

| When | What happens |
| --- | --- |
| A push to `main`, or a pull request | The tests run; if they pass, all five builds are made and can be downloaded from the run's **Artifacts** (kept 14 days). The Android build is then installed on an emulated phone and tried. |
| A tag such as `v1.2.0` (`git tag v1.2.0 && git push origin v1.2.0`) | The same, then a **GitHub Release** with the five builds attached. |
| Actions tab > Build > **Run workflow** | The same as a push, whenever you like. |

The builds are `BuddyStudioDesktop-windows-x86_64.zip` (with a `Open Buddy Studio.cmd` launcher),
`BuddyStudioDesktop-linux-x86_64.tar.gz` (keeps the program executable; with a `open-buddy-studio.sh`
launcher), `BuddyStudioDesktop-macos.zip` (the `.app`), `BuddyStudioDesktop-web.zip` and
`BuddyStudioDesktop-android.apk`. The launchers open Buddy Studio on its own (see "Buddy Studio in the
finished program" above). Godot and its
export templates are downloaded from the official Godot release and cached, so later runs are
quick. To build with another Godot version, change `GODOT_VERSION` at the top of the workflow.

The builds are not code-signed, so Windows SmartScreen and macOS Gatekeeper warn about them (on
macOS, right-click the app and choose **Open** the first time). The web build can be published
on GitHub Pages as well: see "In a browser" below.

The pictures of a picture character are read by the app itself. The shipped buddies' sheets and the template
have small `.import` files that tell Godot to "Keep File (exported as is)"; buddies that Buddy
Studio saves into `res://characters` get them automatically. If you copy a picture character into
`res://characters` by hand, select its images in the FileSystem dock and set **Import As: Keep
File** in the Import dock, then click **Reimport**. (Characters in the user's own folders need
nothing: they are never part of the export.)

### Apps for phones, built by hand

`.github/workflows/mobile.yml` builds the app for Android and for iOS. It never runs by itself:
choose **Actions > Mobile apps > Run workflow**, and tick Android, iOS or both. It needs no
setup, and passes with whatever the repository has: each secret below is used when it is
there, and when it is not, the build does what it can without it and says so on the run's
summary page.

| It makes | What that is | With secrets of your own |
| --- | --- | --- |
| `BuddyStudioDesktop-android.apk` | The app, to install on a phone or tablet. | Signed with your key instead of one made up for that build (`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEY_ALIAS`, `ANDROID_KEYSTORE_PASSWORD`, the same three the everyday build looks for). |
| `BuddyStudioDesktop-android.aab` | The same app as the bundle Google Play asks for, built with Gradle. | The same key. Google Play only takes a bundle signed with a key of your own. |
| `BuddyStudioDesktop-ios-xcode-project.tar.gz` | The Xcode project Godot makes for iPhone and iPad. Open it on a Mac to sign the app with your own Apple account and put it on your phone. | Nothing changes. |
| `BuddyStudioDesktop-ios-unsigned.ipa` | The app as Xcode built it on GitHub's Mac, not signed. A phone will not install it as it is. | `BuddyStudioDesktop-ios.ipa` is made as well, signed (`IOS_CERTIFICATE_P12_BASE64`, `IOS_CERTIFICATE_PASSWORD`, `IOS_PROVISIONING_PROFILE_BASE64`). |

The iOS job then starts the app on a simulated iPhone, and fails if it does not stay running
or does not show the room; the screenshot is in the run's `try-ios` artifact. The top of the
workflow file says what each secret holds. Nothing is uploaded to a store from here. On Google
Play the Android app is **Pocket Buddies: Virtual Pet**, `com.friendlyuser.pocketbuddies`; its
name on the phone is "Pocket Buddies". To build, sign and publish it automatically to Google
Play on a `v*` tag push or by hand (choosing a track and rollout), see
`.github/workflows/google-play.yml` and [docs/GOOGLE_PLAY.md](docs/GOOGLE_PLAY.md). Before the
App Store takes the iOS app, change its
`com.example.buddystudiodesktop` to an identifier of your own, and the iOS preset's team
(`XXXXXXXXXX`, a placeholder) to yours:
[docs/CUSTOMIZING.md](docs/CUSTOMIZING.md) > Builds.

## On a phone or tablet (Android, and iOS)

A phone has no desktop for a see-through window to walk about on, so the builds for phones have a
smaller feature set, and [Platform](app/platform.gd) is the one place that decides what is in it:

| On a computer | On a phone |
| --- | --- |
| Each mate is a window of its own on the desktop | The mates share the app's window, standing on a floor ([MateRoom](ui/mate_room.gd)) |
| Click, double-click, drag, right-click | Tap, double-tap, drag, and **hold a finger on the mate** for the menu |
| Settings is a tab of Buddy Studio | **Settings** (the button in the corner, or the menu) fills the screen; the Back button closes it |
| Open the characters folder, choose another one | The folder is shown, and its path can be copied; it is the app's private storage |
| Drag files onto a mate, the inbox folder | **Settings > Add a character from a file...** opens the phone's own file picker |
| Buddy Studio's editors, export, AI and labels tabs | Not on a phone: make and edit characters on a computer |
| Always on top, click through empty space | Not needed |
| The screen sleeps and locks as the computer is set to | The screen stays on while the room is in front, as for a game or a video |
| A sound is played by a copy of the app started for it, so that the app keeps no sound output open ([Sounds](app/sounds.gd)) | On Android the app plays it itself. On iOS, and in a browser, there are no sounds yet |
| A reminder is said by a mate the moment it is due | A phone does not run an app that is out of sight. On Android a reminder that comes due then is a **notification**: tap it, and the app opens with a mate saying it ([PhoneNotifications](app/phone_notifications.gd)). On iOS it is said when the app is next opened |

The room's top bar has **Close**, **Float over apps**, **Reminders** (when the build has them)
and **Settings**. Android's own navigation bars stay on screen (the app is not immersive), so
Back and Home are always there: Back closes what is open, then the app, and with Float over apps
on it leaves the mate floating instead of closing.

**A mate over your other apps.** On Android, the app can keep a mate floating over whatever you
open next, as DeskDancer does on a computer: **Float over apps** asks Android for permission to
draw over other apps, sends the app to the background and starts a foreground service that walks
the mate along the bottom of the screen. Tap it for a hop, double-tap to come back to the app,
drag it (a red X appears at the bottom: drop it there to close both), or use the notification's
**Stop** button. While it floats (and whenever the app is out of sight), the phone also rings for
your reminders: they are handed to Android's own alarm clock, so they come even after the app is
closed, and one makes the floating mate hop and hold up the same note. The switch is on the
Settings page too, and is remembered.

Everything else is the same code: the brain, the dance moves, the party, the menu, the
characters and their settings.

![The room and the Settings page on a phone](docs/phone.png)

To try all of this without a phone, start the app with `--inside`:

```
godot --path . -- --inside
```

To build the APK yourself, install Godot's export templates and set the Android SDK and Java
paths in Editor Settings > Export > Android, then install the Android build template
(Project > Install Android Build Template...) and export the **Android** preset. It is a Gradle
build, which is what takes the app's Android plugin and the reminders' notification library in:
build the plugin first if you want the floating mate in your APK (see `android_plugin/README.md`;
without it the app exports as it always did), and `addons/phone_notify.aar` (about 6 KB, built
from [native/phone_notify](native/phone_notify/README.md)) comes in with the same build. Android
asks the user's leave to show notifications the first time there is a reminder to notify of. The
preset also has `gradle_build/minification` on, so R8 shrinks the app's Java code (about 5 MB
down to 0.6 MB) and puts its mapping file into the bundle for Google Play's crash reports;
the classes the app reaches by name are kept by Godot's rules and the library's own. Its
`package/unique_name` is `com.friendlyuser.pocketbuddies`, the app's identifier on Google Play;
if you ship an app of your own, change it to yours first. The automatic build does all of this
and attaches `BuddyStudioDesktop-android.apk`. It is signed with the repository's own key when
the repository has one (the top of `.github/workflows/build.yml` names the secrets), so a newer
APK installs over an older one; without the key, each build is signed with a key made up for
it, and a newer APK has to replace an older one by hand.

**iOS.** The same room, from the same code: an iPhone or iPad is a phone to
[Platform](app/platform.gd) just as an Android one is. What has been tried is small, and worth
knowing before you rely on it. The app builds with Xcode on GitHub's Mac, and that build,
started on a simulated iPhone, stays running and draws the room. That is all: nothing has
tapped the screen there, the iOS signing steps have never run (the repository has no Apple
certificate), and **nobody has put the app on a real iPhone or iPad yet**. Everything in the
table above was tried on Android only, so on iOS the file picker, the Back gesture and keeping
the screen on are still to be seen. To build it yourself you need a Mac with Xcode: export the
**iOS** preset, open the Xcode project it makes, choose your team and run it on your phone. Or
run the "Mobile apps" workflow ("Apps for phones, built by hand" above) and download the
project from there.

## In a browser (the web build, and GitHub Pages)

A web page has no windows for the mates to live in either, so the **Web** build is the room
again, filling the page ([Platform](app/platform.gd), `in_browser()`). The mouse does what it
does on a computer (click, double-click, drag, and a right-click for the menu), and a finger what
it does on a phone. What is different from the phone's column in the table above:

- **What the app saves is kept by the browser**, for the page's address: the settings, the
  reminders, the achievements. Another browser, or a private window, starts afresh, and clearing
  the site's data clears them.
- **No sounds**, no adding a character or a sound from a file, and no **Quit** in the menu: a page
  is left by closing it.
- **The app stands still while its tab is not in front.** A reminder that came due meanwhile is
  said when the tab is looked at again.
- **The browser fetches the whole build before the app starts**: about 180 MB with every buddy,
  150 MB of it their pictures.

The Web preset is exported without threads, so the build needs none of the special headers that
Godot's threaded web builds need, and any plain web host can serve it, from any folder. GitHub
Pages is one.

### On GitHub Pages

The automatic build publishes the web build at `https://<owner>.github.io/<repository>/` on every
push to `main`, once the repository's owner has set two things on GitHub:

1. **Settings > Pages > Build and deployment > Source**: *GitHub Actions*.
2. **Settings > Secrets and variables > Actions > Variables > New repository variable**:
   `DEPLOY_WEB_TO_PAGES`, with the value `true`.

`privacy.html` is published beside it (`.../privacy.html`), where it was before the web build
was. GitHub Pages takes a site of up to 1 GB and asks it to stay under 100 GB of traffic a month,
which is some 550 first visits with every buddy on the page. To put fewer buddies on the page than
in the downloads, add a variable `PAGES_CHARACTERS` with their folder names, such as
`panda hana mochi`: the page then has those and Remix, and is tried in the browser as well.

### Checked, and not

After every export, the automatic build opens the web build in Chrome
(`tests/web/browser_check.js`), served by a plain web server under a path of its own, as a
project's page is on GitHub Pages. The app has to start; the room has to fill the page with a
buddy standing in it; a right-click on the buddy has to open its menu; the Settings button has to
open the Settings page, and Close bring the room back; the room has to follow the page to another
size; and a switch turned off on the Settings page has to be off still when the page is loaded
again. Anything the browser reports as an error fails it. The pictures it takes are the run's
`web-check` artifact. To run it yourself (it needs Node and Playwright):

```
godot --headless --export-release Web build/web/index.html
node tests/web/browser_check.js build/web
```

**Not checked:** Firefox and Safari; a real phone's browser (a phone-sized page with touch was
tried in Chromium on a computer: the menu opens on a held finger, and the Settings page fits);
and the page as GitHub Pages itself serves it, until the two settings above are made.

## Known limitations

- The mate floating over other apps is Android only, and needs a build made with Gradle and the
  app's Android plugin built first (`android_plugin/README.md`). Android may deliver a
  reminder's alarm a little late (the ordinary kind needs no permission), and a phone may close
  the floating mate when memory is short, as it may any app.
- Godot has no way to keep a window out of the taskbar, so on Windows the DesktopWatch library
  does it (**Keep the mates out of the taskbar** on the Settings page). On Linux the mates never had
  buttons there (Godot makes them windows the window manager does not look after), and on a Mac
  the app has its one icon in the Dock.
- The translations (`config/translations`) were made with an AI model and have not yet been
  checked by native speakers. The help pages, the buddies' names and their own dances' names are
  in English. Chinese, Japanese and Korean text is drawn with the system's own fonts, which Godot
  falls back to: a system with no font for them shows boxes instead. The web build has none to fall
  back on, so it never picks those three by itself (it starts in English, or in another of the
  browser's languages that the app has); chosen on the Settings page, they show as boxes there.
  Traditional Chinese is written for Taiwan, and is also used for Hong Kong and Macau; Spanish is
  one file for Spain and Latin America.
- Time away from the computer counts as a break where the system says how long since the keyboard
  or mouse was used: Windows, and Linux under X11. On a Mac and under Wayland it cannot tell.
- Shapes drawn in code (Remix, the shadow, the sparkles) smooth their own edges instead of
  using Godot's line anti-aliasing, which changed in Godot 4.7. They look the same either way.
- Godot cannot read GIF or animated WebP files itself. GIFs are converted into sprite sheets by
  the toolkit whenever they are added; animated WebP files need `tools/convert_animation.py`.
- Click-through on Windows goes through a window region, which also clips drawing, so a small
  see-through square follows the pointer over a mate's empty space. On a Wayland desktop the app
  runs through XWayland (Godot picks X11 first), where click-through works as under X11. Godot 4.8
  can let clicks through on native Wayland too, but there a window can neither place itself nor
  stay on top, which the mates need.
- On Linux under X11 (XWayland too), Godot 4.6 and later look for X11 events about 1,000 times a
  second, in a thread of their own, even while nothing happens (GH-113537, a fix for slow input).
  In a virtual X server here, that thread took between 2% and 4% of one core while a buddy napped,
  about as much as the app's own main thread. A project cannot change it.
- The full-screen pause needs the DesktopWatch library: it works on Windows and on Linux under
  X11 (not native Wayland, which keeps the window in front to itself). There is no macOS build of
  the library; on a Mac a full-screen app has a Space of its own, where the mates are not shown.
- Perching on other windows needs the same library and a window manager that follows the usual
  standard (Windows, and Linux under X11; not Wayland, and not a Mac). The mates stand on the
  window's outline as the system gives it: a program that draws its own title bar lower down than
  that (some do, inside a frame of their own) has its mates standing a little above it. Windows
  are looked at about once a second, so one that is raised over a mate's spot leaves it standing
  for up to a second before it falls.
- Per-monitor DPI awareness on Windows is set by DesktopWatch while Godot starts (Godot 4.7 and
  4.8 themselves ask for "system" awareness). Godot does not resize its own windows when they cross to a
  screen with another scale; the app does that for the mates and Buddy Studio itself.
- Characters drawn in code (like Remix) can only live inside the project. Loading code from a
  user's folder would let any download run programs on their computer.

## Made with AI

Most of this project (its code, the C++ DesktopWatch library, the tests, the guides and in-app
help, the translations into seven languages, and the scripts that make the pictures
of its buddies) was written by **Claude**, Anthropic's AI model, in Claude Code, with David Li
directing the work. Every such commit says so in a `Co-Authored-By: Claude ...` line. **Pebble,
Lark, Rowan, Biscuit, Mochi, Sherlock and Dracula are made from pictures the author made with an
AI image generator, and Twiga and Kibo from an AI-generated picture the author supplied, and Hana
from another**: a script cuts each picture into parts and animates them, so what you see of those
ten is AI-generated artwork, animated by code. Scarecrow, Jester and Frankie follow AI-generated
reference pictures that are not in the app; they, Kori, Ember and Lightbulb are drawn by
scripts, out of shapes, and Remix by the app's own code. Panda follows a picture of four views
that the author supplied, counted as AI-generated too: a script draws it from a model in three
dimensions fitted to those views, and no pixel of that picture is in the app. The bushes of hide
and seek, and the pond, the old boot and the coin of fishing, are cut out of AI-generated
pictures the author supplied. No AI sound or video generator was used: the app's four sounds are
worked out by a script, from sine waves and noise. The short film in `film/` (*PAO: 5,000 Years
Above Earth*) was written by Claude too, as code: its story, shots, sets and sound are scripts,
and every frame is rendered by Blender from the app's own model of Panda. The details, and how
the app's own optional AI features work, are in
[docs/AI_DISCLOSURE.md](docs/AI_DISCLOSURE.md); the app's About page says the same.

## Open-source licenses

Buddy Studio Desktop is built with the Godot engine (MIT license) and the libraries inside it,
and, for DesktopWatch, godot-cpp (MIT) and on Windows the MinGW-w64 and GCC runtimes. The month of
the Reminders window is laid out by peterhoglund's
[calendar-library](https://github.com/peterhoglund/calendar-library) (MIT), in
`addons/calendar_library`. All their notices are in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt), on the app's Help > Open-source
licenses page, and next to the program in every desktop build. Regenerate the file with
`godot --headless -s tools/write_notices.gd` after changing Godot or adding an add-on.

The film kit in `film/`, with the scripts of the short film *PAO*, is open source too: it is under
the GNU GPL, version 3 or any later version (`film/LICENSE`), and the "Licence" in its manual,
`film/README.md`, says what that covers. The licence stops at that folder. The app and the rest
of this repository are not under it, and neither are the films as they are rendered, *PAO*'s
story, Panda or the app's other characters.

## Credits

Buddy Studio Desktop is made by **David Li**. For more information, questions, ideas or
custom buddies, e-mail [davidli012345@gmail.com](mailto:davidli012345@gmail.com).

Remix, Kori, Ember, Lightbulb, Pebble, Scarecrow, Jester, Lark, Rowan, Biscuit, Twiga, Kibo,
Hana, Mochi and Panda are original characters made for Buddy Studio Desktop, which is built with
the Godot engine. Sherlock, Dracula and Frankie are chibi versions of three public-domain characters:
Arthur Conan Doyle's detective, Bram Stoker's vampire and the creature of Mary Shelley's
*Frankenstein*.

The same credits are inside the app (right-click a mate > **Help > About Buddy Studio Desktop...**, or Buddy
Studio > Help > About and credits) and at the end of `--help`. They come from `app/credits.gd`.
In the Android app the About page also links the privacy policy,
https://friendlyuser.github.io/privacy/pocket-buddies.html (`Credits.PRIVACY_URL`).
