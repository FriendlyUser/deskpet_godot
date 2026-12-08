"""The world of the film: how big things are, where they are, and its colours.

Every set takes these from here, so that the dome seen from the valley floor, from the loft
under its crown and from outside is one dome.

Lengths are metres. In every set x is to our right, y is away from us and z is up; each set
has its own middle, and says where that is.
"""

PAO_TALL = 1.2                      # Pao, from the floor to the top of his ears, about

# Sanctuary Dome-04: half a ball of glass and steel over a valley, with one great dead tree
# in the middle of it, as tall as the dome. In the dome set the middle is the foot of the tree.
DOME = 48.0                         # the dome's radius: its floor is 96 m across
DOME_PANELS = 36                    # glass panels round one ring of it
DOME_RINGS = 9                      # rings of panels from the floor to the crown
CROWN_UP = 82.0                     # how far up the dome the steel crown starts, in degrees from the floor
CROWN = 6.7                         # the crown's radius: a steel cap, where the glass ends
TREE = 44.0                         # how tall the tree is: its top limbs brace against the crown
# sets/shell.forma is this dome, made by Forma with the same numbers. Every set that shows the
# dome brings that one file. Its pane k of a ring is k * 10 degrees round from +x.
HATCH = (0.0, 0.0, 48.0)            # Airlock 00, in the middle of the crown: the top of the dome
CRACK = "glass_up8_0"               # the pane that fails: the top ring of glass, on the +x side

# The vault's blast door is in a terrace wall at the valley's edge, and faces the tree.
DOOR = (0.0, -40.0, 1.0)            # the middle of its sill, in the dome set
DOOR_WIDE, DOOR_HIGH = 3.0, 3.2

# The loft is the highest cabin of the treehouse: on a deck among the top limbs, right under
# the crown. Its lantern hangs outside, on the side of the door, and is seen from the valley.
LOFT_FLOOR = 43.0                   # the height of its floor in the dome set (the loft set's own floor is z = 0)
LOFT = (0.0, 0.0, LOFT_FLOOR)       # the middle of its floor, in the dome set: right under the hatch
LANTERN = (0.0, -3.6, 44.5)         # where the lantern hangs, in the dome set
HATCH_UP = HATCH[2] - LOFT_FLOOR    # how far the hatch is above the loft's floor

# Colours, as on a screen. The world is ash and bone; each light in it means one thing.
ASH = "#8d8f94"                     # dust, silt, the Moon
BONE = "#cfc8b4"                    # dead bamboo
BARK = "#5b4a3c"
WOOD = "#7a5a3c"
STEEL = "#6d737c"
RUST = "#7a4a2e"
CONCRETE = "#74756f"
GLASS = "#cfe6ff"
FROST = "#e2f4ff"
CYAN = "#39e6ff"                    # machines that still work: the pod, the helmet
GOLD = "#ffb347"                    # the lantern: someone was here
RED = "#ff2a1a"                     # the dome failing
GREEN = "#3dff7a"                   # the way home: the seed, the beacon
EARTH = "#3a78ff"
SUNLIGHT = "#fff1dc"                # the sun, low and hard
EARTHLIGHT = "#8fb4ff"              # the light of the Earth, soft and blue
