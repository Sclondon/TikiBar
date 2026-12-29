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


func _process(_d: float) -> void:
	if visible:
		_fps.text = "%d fps" % Engine.get_frames_per_second()
