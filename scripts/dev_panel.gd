class_name DevPanel
extends PanelContainer
## Testing knobs (not for players): light, camera, glass size, frame rate, and putting the six classic drinks back.
## Sliders go well past their defaults and typed numbers may go past the slider's ends.

var main: Node

var _fps: Label


func _ready() -> void:
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.08, 0.05, 0.03, 0.88)
	bg.set_corner_radius_all(10)
	bg.content_margin_left = 14
	bg.content_margin_right = 14
	bg.content_margin_top = 10
	bg.content_margin_bottom = 10
	add_theme_stylebox_override("panel", bg)
	custom_minimum_size.x = 420
	var v := VBoxContainer.new()
	add_child(v)
	_fps = _text("", v)
	_slider(v, "Lantern light", 0.0, 8.0, main.lamp_energy, 0.05,
		"(Each mood brings its own: changing mood puts this back.) How bright the lantern light round the bar and the light over the bottles are. 0 = out (only the light in the "
		+ "roof remains), 8 = blazing, washing out the bar top. Default 1.15. They flicker a little either way.",
		func(x): main.lamp_energy = x)
	_slider(v, "Room glow", 0.0, 3.0, main.env.ambient_light_energy, 0.05,
		"Light that comes from nowhere in particular and fills the shadows. 0 = only the lamps light anything "
		+ "(deep, dark corners), 3 = flat and evenly lit. Default 0.35.",
		func(x): main.env.ambient_light_energy = x)
	_slider(v, "Exposure", 0.1, 4.0, main.env.tonemap_exposure, 0.05,
		"Brightens or darkens the whole picture, as a camera's exposure would. Default 0.95.",
		func(x): main.env.tonemap_exposure = x)
	# the mood's own light: each is put back when the mood is changed
	_slider(v, "Backlight", 0.0, 6.0, main.moods.mood.backlight_power, 0.05,
		"(Each mood brings its own.) How strong the lit stone under the drinks on the counter is, and how much of it shines up "
		+ "through them and round the mugs. 0 = off, the drinks have only the lamps; 6 = the stone goes white and glares. "
		+ "Default 1 at sunset, 0.85 in the storm, 0.9 in the deep sea.",
		func(x): main.moods.tune("backlight_power", x))
	_slider(v, "Hidden strips", 0.0, 4.0, main.moods.mood.cove_power, 0.02,
		"(Each mood brings its own.) The light that spills from strips you cannot see: down the bar's front, up inside the "
		+ "straw canopy, along the foot of the seating, on the wood beside the lit stone. 0 = none, 4 = everything washed over "
		+ "with that colour. Default 0.42 at sunset, 0.32 in the storm, 0.36 in the deep sea.",
		func(x): main.moods.tune("cove_power", x))
	_colours(v, [["Backlight", "backlight", "The lit stone under the drinks, and the light coming up through them."],
		["Strips", "cove", "The hidden strips under the counter's edge, in the canopy and along the seating."],
		["Shelves", "shelf", "The lit panels behind the bottles, and what shines through the bottles."],
		["Lamps", "lamp_colour", "The lamps round the bar: wood, counter, stools and seating. The drinks take only a little of it."],
		["Roof", "roof_colour", "The light up in the roof, on the walls and the ceiling."],
		["Lanterns", "lanterns", "The lanterns and puffer fish themselves, not the light they give."]])
	_slider(v, "Lens (degrees)", 15.0, 110.0, main.cam.fov, 1.0,
		"How wide the camera sees, top to bottom, in degrees. Low = zoomed and flat, like a long lens; high = wide "
		+ "and bent at the edges. Default 42 on a wide screen, 58 on a phone held upright. The overview steps back or in to keep the bar in frame; turning a phone or resizing the window puts it back.",
		func(x):
			main.cam.fov = x
			main.cam.overview())
	_slider(v, "Glass size", 0.3, 4.0, main.glass_scale, 0.05,
		"Size of every drink's glass, times. 1 = the models as built (about one and a half times life size), "
		+ "default 1.3. Above about 2 neighbours round the counter touch.",
		func(x):
			main.glass_scale = x
			main._refresh_drinks())
	_slider(v, "Drink: room dims", 0.0, 1.0, main.light.dim, 0.01,
		"How dark everything behind a drink goes while its card is open. 0 = the room stays as bright as it was, 1 = black, "
		+ "only the drink can be seen. Default 0.82. The mood's own light is untouched and is back when the card closes.",
		func(x): main.light.dim = x)
	_slider(v, "Drink: spotlight", 0.0, 6.0, main.light.strength, 0.05,
		"How strong the warm light from above on the open drink is, with the soft shaft behind it. 0 = no light, the drink goes "
		+ "nearly black, 6 = glaring, colours burnt out. Default 1.",
		func(x): main.light.strength = x)
	_slider(v, "Drink: turning", -360.0, 360.0, main.turn_speed, 1.0,
		"How fast the open drink turns by itself, in degrees a second. 0 = it stands still, 360 = once round every second, "
		+ "below 0 = the other way round. Default 22 (once round in about 16 seconds).",
		func(x): main.turn_speed = x)
	_slider(v, "Drink: lean", -45.0, 90.0, main.lean, 1.0,
		"How far the open drink's rim tips toward you, in degrees, so that you see what is in it. 0 = upright, 90 = lying down with its "
		+ "open top to you, below 0 = away from you. Tall glasses take up to 1.4 times this, wide shallow ones a little less. Default 22.",
		func(x):
			main.lean = x
			main.reframe())
	_slider(v, "Drink: pause", 0.0, 30.0, main.turn_pause, 0.1,
		"How long the open drink stays as you left it after you let go of it, in seconds, before it starts turning again. "
		+ "0 = at once, 30 = half a minute. Default 2.",
		func(x): main.turn_pause = x)
	_slider(v, "Totems: uplights", 0.0, 8.0, Looks.uplight, 0.05,
		"How strongly the lamps in the planters light the totems from below, with the haze over them. 0 = off, and the totems have the "
		+ "soft warm light they had before the lamps; 8 = glaring, the carving burnt out near the foot. Default 1. The colour is the mood's.",
		func(x):
			Looks.uplight = x
			Looks.relight_totems()
			main.room.set_faces())
	_slider(v, "Totems: glow", 0.0, 8.0, Looks.totem_glow, 0.05,
		"How brightly the glowing totems' eyes, mouths and edges shine, and the light they throw on the wood round them. 0 = dark, the same "
		+ "as plain wood; 8 = blazing, the shapes lost in the light. Default 1. The colour is the mood's.",
		func(x):
			Looks.totem_glow = x
			Looks.relight_totems())
	_slider(v, "Totems: breathing", 0.0, 1.0, Looks.totem_breath, 0.01,
		"How far that glow slowly sinks and swells, once in about 8 seconds. 0 = quite steady, 1 = nearly out and back to twice as bright. Default 0.14.",
		func(x):
			Looks.totem_breath = x
			Looks.relight_totems())
	var names := ["snarler", "shouter", "dreamer", "grinner"]
	var boxes: Array[CheckBox] = []
	var row := HBoxContainer.new()
	v.add_child(row)
	var all := CheckBox.new()
	all.text = "Totems glow"
	all.tooltip_text = "All eight totems glowing, or all plain wood. The eight small boxes do one each."
	all.button_pressed = true
	row.add_child(all)
	for k in 8:
		var b := CheckBox.new()
		b.text = str(k)
		b.button_pressed = main.room.totem_glows(k)
		b.tooltip_text = "The %s, place %d (%s): ticked = glowing, not ticked = plain wood. To keep a choice, set it in TOTEM_GLOWS in bar_room.gd." \
			% [names[k % 4], k, ["at the back", "back left", "left", "front left", "at the front", "front right", "right", "back right"][k]]
		b.toggled.connect(func(on: bool): main.room.glow_totem(k, on))
		row.add_child(b)
		boxes.append(b)
	all.toggled.connect(func(on: bool):
		for b in boxes:
			b.button_pressed = on)
	var reset := Button.new()
	reset.text = "Put back the six classics"
	reset.tooltip_text = "Mai Tai, Zombie, Painkiller, Jungle Bird, Navy Grog and Daiquiri go back to how they first were " \
		+ "(changes to those six are lost). Every other drink stays."
	reset.pressed.connect(func(): main.book.restore_seeds())
	reset.visible = main.book.can_edit
	main.book.changed.connect(func(): reset.visible = main.book.can_edit)
	v.add_child(reset)


func _text(t: String, parent: Control) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", 20)
	parent.add_child(l)
	return l


func _slider(parent: Control, title: String, lo: float, hi: float, value: float, step: float, tip: String,
		set_it: Callable) -> void:
	var h := HBoxContainer.new()
	h.tooltip_text = tip
	parent.add_child(h)
	var l := _text(title, h)
	l.custom_minimum_size.x = 150
	l.tooltip_text = tip
	l.mouse_filter = Control.MOUSE_FILTER_PASS
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = value
	s.custom_minimum_size.x = 150
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.tooltip_text = tip
	h.add_child(s)
	var box := SpinBox.new()
	box.min_value = lo
	box.max_value = hi
	box.step = step
	box.allow_greater = true
	box.allow_lesser = true
	box.value = value
	box.tooltip_text = tip
	h.add_child(box)
	s.value_changed.connect(func(x):
		if not is_equal_approx(box.value, x):
			box.value = x
		set_it.call(x))
	box.value_changed.connect(func(x):
		if not is_equal_approx(s.value, x):
			s.set_value_no_signal(x)
		set_it.call(x))


## Small colour buttons in rows of three; each opens a picker and changes the bar as you drag.
func _colours(parent: Control, list: Array) -> void:
	var grid := GridContainer.new()
	grid.columns = 6
	parent.add_child(grid)
	for c: Array in list:
		var tip: String = c[2] + " (Each mood brings its own: changing mood puts it back.)"
		var l := _text(c[0], grid)
		l.tooltip_text = tip
		l.mouse_filter = Control.MOUSE_FILTER_PASS
		var b := ColorPickerButton.new()
		b.custom_minimum_size = Vector2(56, 34)
		b.tooltip_text = tip
		b.edit_alpha = false
		b.color = main.moods.mood.get(c[1])
		b.color_changed.connect(func(x: Color): main.moods.tune(c[1], x))
		grid.add_child(b)
		main.moods.changed.connect(func(): b.color = main.moods.mood.get(c[1]))

func _process(_d: float) -> void:
	if visible:
		_fps.text = "%d fps" % Engine.get_frames_per_second()
