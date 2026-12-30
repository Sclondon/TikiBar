class_name Moods
extends Node
## Runs the room's moods: which one is on, the change from one to the next (light, glass, hologram and music together),
## and remembering the choice and the sound switch in a small file of their own.
## `next()` goes to the next in LIST; `go(id)` to one of them.

signal changed

const LIST := ["res://moods/sunset.tres", "res://moods/storm.tres", "res://moods/deep.tres"]
const TIME := 1.6  # seconds for the light to turn
const VEIL := 0.6  # for the glass to cloud over, and again to clear: the view is swapped in between

var main: Node3D
var keep_in := "user://bar_room.cfg"  # "" = remember nothing (the tests)
var sound := BarSound.new()
var later := Later.new()  # the other moods' views and all the music, in a web build
var mood: RoomMood

var _room: BarRoom
var _holo := Hologram.new()
var _from := {}
var _last := {}  # what the room looks like now, perhaps half way through a change
var _t := 1.0  # how far the light has turned, 0..1
var _shown := ""  # the mood whose view and hologram are up
var _veil := 1.0
var _clock := 0.0
var _focus := 0.0


func _ready() -> void:
	_room = main.room
	add_child(sound)
	add_child(later)
	later.came.connect(sound.again)
	_room.hologram.add_child(_holo)
	var cfg := ConfigFile.new()
	var id := ""
	if keep_in != "" and cfg.load(keep_in) == OK:
		id = str(cfg.get_value("room", "mood", ""))
		sound.on = bool(cfg.get_value("room", "sound", true))
	mood = _find(id)
	_look(_values(mood))
	if _here():
		_swap()  # the first view is behind the clouded glass, which clears as the game opens
	sound.play(mood.music)


static func _find(id: String) -> RoomMood:
	for path: String in LIST:
		var m := load(path) as RoomMood
		if m.id == id:
			return m
	return load(LIST[0])


func next() -> void:
	for i in LIST.size():
		if (load(LIST[i]) as RoomMood).id == mood.id:
			go((load(LIST[(i + 1) % LIST.size()]) as RoomMood).id)
			return


func go(id: String) -> void:
	_from = _last
	mood = _find(id)
	_t = 0.0
	sound.play(mood.music)
	_keep()
	changed.emit()


func toggle_sound() -> void:
	sound.on = not sound.on
	_keep()
	changed.emit()


func _keep() -> void:
	if keep_in == "":
		return
	var cfg := ConfigFile.new()
	cfg.set_value("room", "mood", mood.id)
	cfg.set_value("room", "sound", sound.on)
	cfg.save(keep_in)


func _process(delta: float) -> void:
	_clock += delta
	var step := minf(delta, 0.05)  # (the long frame while a view loads must not skip the change)
	if _t < 1.0:
		_t = minf(_t + step / TIME, 1.0)
		var s := smoothstep(0.0, 1.0, _t)
		var to := _values(mood)
		var mid := {}
		for k: String in to:
			mid[k] = lerp(_from[k], to[k], s)
		_look(mid)
	# the glass clouds and the hologram sinks until the right view is behind them
	var clouding := _shown != mood.id
	if clouding or _veil > 0.0:
		_veil = move_toward(_veil, 1.0 if clouding else 0.0, step / VEIL)
		Looks.named("veil").albedo_color.a = smoothstep(0.0, 1.0, _veil)
		_room.veil.visible = _veil > 0.0
		_holo.show_amount = 1.0 - _veil
		if _veil == 1.0 and clouding and _here():  # (else the glass stays clouded until it has come)
			_swap()
	var view := _room.outside.current as OutsideScene
	var day: Color = _last["daylight"]
	var wave: float = _last["shimmer"]
	day.a = day.a * (1.0 + wave * sin(_clock * 1.7) + 0.5 * wave * sin(_clock * 2.9 + 1.0)) + 0.55 * (view.flash if view else 0.0)
	Looks.named("daylight").albedo_color = day
	if not is_equal_approx(_focus, main.light.on):
		_focus = main.light.on
		_backlight()


## Has this mood's view arrived? (Always, but in a web build's first seconds.)
func _here() -> bool:
	return Later.here or ResourceLoader.exists(mood.hologram)


## Is the mood that is on the one to be seen?
func settled() -> bool:
	return _shown == mood.id


func _swap() -> void:
	_shown = mood.id
	_room.outside.scene = load(mood.outside)
	_holo.wear(mood)


## A mood's numbers, by the names _look knows.
static func _values(m: RoomMood) -> Dictionary:
	return {"lamps": m.lamps, "lamp_colour": m.lamp_colour, "roof": m.roof, "roof_colour": m.roof_colour, "high": m.high,
		"high_colour": m.high_colour, "ambient": m.ambient, "ambient_colour": m.ambient_colour, "exposure": m.exposure,
		"lanterns": m.lanterns, "shelf": m.shelf, "pools": m.pools, "daylight": m.daylight, "shimmer": m.shimmer,
		"veil": m.veil, "glow": m.glow,
		"backlight": m.backlight, "backlight_power": m.backlight_power, "cove": m.cove, "cove_power": m.cove_power,
		"totem_uplight": m.totem_uplight, "totem_glow": m.totem_glow}


func _look(v: Dictionary) -> void:
	_last = v
	main.lamp_energy = v["lamps"]
	for l in _room.lamps:
		l.light_color = v["lamp_colour"]
	_room.roof.light_energy = v["roof"]
	_room.roof.light_color = v["roof_colour"]
	_room.high.light_energy = v["high"]
	_room.high.light_color = v["high_colour"]
	var env: Environment = main.env
	env.ambient_light_color = v["ambient_colour"]
	env.ambient_light_energy = v["ambient"]
	env.tonemap_exposure = v["exposure"]
	Looks.named("bits_glow").albedo_color = v["lanterns"]
	var shelf: Color = v["shelf"]
	Looks.named("glow_panel").albedo_color = shelf
	Looks.named("bottles").emission = shelf.lerp(Color.WHITE, 0.4)  # that panel shines through the bottles before it
	Looks.named("pool").albedo_color.a = v["pools"]
	Looks.named("veil").albedo_color = Color(v["veil"], Looks.named("veil").albedo_color.a)
	Looks.set_glow(v["glow"])
	_backlight()
	var cove: Color = v["cove"]
	Looks.named("bar_wash").albedo_color = Color(cove, clampf(v["cove_power"], 0.0, 4.0))
	Looks.light_totems(v["totem_uplight"], v["totem_glow"])


## The lit stone on the counter, and what it does to the drinks. The drink over its card has left it behind.
func _backlight() -> void:
	var c: Color = _last["backlight"]
	var power: float = _last["backlight_power"]
	var bright := c.lerp(Color.WHITE, 0.05)
	power = maxf(power, 0.0)
	Looks.named("bar_stone").albedo_color = Color(bright.r, bright.g, bright.b) * (1.5 * power)
	_room.behind.light_color = c
	_room.behind.light_energy = 9.0 * power
	var lit := Color(c.r * power, c.g * power, c.b * power)
	DrinkModels.backlight(lit, lit * (1.0 - main.light.on))


## The dev panel's knobs: changes one of the numbers the room is lit by, until the mood is changed.
func tune(what: String, value: Variant) -> void:
	_last[what] = value
	_look(_last)
