class_name RoomMood
extends Resource
## One mood of the bar: its light, what is outside the portholes, the jukebox's hologram and its music. Each is a file
## in moods/; to add one, copy a file there, change it and add its path to Moods.LIST.

@export var id := ""
@export var icon := "sunset"  ## its symbol on the mood button (tiki_icon.gd)
@export_group("Light")
@export var lamps := 1.15  ## the lanterns round the bar and the light over the bottles
@export var lamp_colour := Color("ffc08a")
@export var roof := 1.4  ## the light up in the roof, on walls and ceiling
@export var roof_colour := Color("ff9a5c")
@export var high := 0.32  ## straight down on thatch, palms and seating
@export var high_colour := Color("ffb878")
@export var ambient := 0.45
@export var ambient_colour := Color("4a4440")
@export var exposure := 0.95
@export var lanterns := Color(0.92, 0.76, 0.56)  ## how bright the lanterns themselves look
@export var shelf := Color(0.86, 0.7, 0.5)  ## the lit panels behind the bottles
@export var pools := 0.38  ## lamp light lying on floor and tables
@export_group("Backlight")
@export var backlight := Color(1, 0.46, 0.32)  ## the lit strip under and behind the drinks on the counter, and what shines through them
@export var backlight_power := 1.0  ## how strong it is: 0 = off
@export var cove := Color(1, 0.55, 0.24)  ## the hidden strips: under the counter's edge, inside the canopy, along the seating
@export var cove_power := 1.0
@export var totem_uplight := Color(1, 0.6, 0.3)  ## the lamps at the totems' feet, looking up at them
@export var totem_glow := Color(1, 0.42, 0.24)  ## what glows on the totems themselves: eyes, mouths, rims
@export_group("Outside")
@export_file("*.tscn") var outside := ""
@export var daylight := Color(0, 0, 0)  ## what comes in at the portholes, on their rims and on the floor (black = none)
@export var shimmer := 0.0  ## how much that light wavers, as through water
@export var veil := Color("d08a60")  ## the glass goes this colour for a moment while the view changes
@export_group("Jukebox")
@export_file("*.glb") var hologram := ""
@export var clips := PackedStringArray(["loop"])  ## played one after another, round and round
@export var hologram_size := 1.0
@export var hologram_up := 0.0  ## metres its feet stand above the projector
@export_file("*.png") var hologram_picture := ""  ## its own markings, if they should show
@export var glow := Color("4fd8ff")  ## the hologram, its beam and everything that glows on the jukebox
@export var glow_edge := Color("d8f8ff")
@export_file("*.ogg") var music := ""
