class_name DrinkCard
extends Control
## The face of the menu card (menu_card.gd is the card itself, its frame and where it goes): cream paper. Shows a drink (name, glass, stars, ingredients
## with amounts, method, garnish, notes), or holds the editor (drink_editor.gd). Symbols mark the sections instead of headings.

signal closed
signal saved(drink: Dictionary)
signal deleted(id: String)
signal tried(drink: Dictionary)  # a choice made while editing, not saved: show it; after a cancel, the drink as it was
signal rated(id: String, stars: int)
signal changed_look  # it shows something else: its picture has to be drawn again

const POLE := 22.0  # what the bamboo frame covers of its edge
const PAD := 34.0
const PICTURE := 56.0  # an ingredient's picture stands where other sections have their mark, so its words lose no room

var drink: Dictionary = {}
var editing := false
var read_only := false  # a visitor's: no edit, no delete, and the stars are only looked at
var _is_new := false
var _was: Dictionary = {}  # as it stood when editing began

var _scroll: ScrollContainer
var _body: VBoxContainer
var _footer: HBoxContainer
var _close: TikiButton
var editor: DrinkEditor  # while it is being edited
var others: Callable  # gives the drinks on the bar, for the editor
var _stars: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	TikiStyle.scroll_style(_scroll)
	add_child(_scroll)
	_body = VBoxContainer.new()
	_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_body.add_theme_constant_override("separation", 18)
	_scroll.add_child(_body)
	_footer = HBoxContainer.new()
	_footer.alignment = BoxContainer.ALIGNMENT_CENTER
	_footer.add_theme_constant_override("separation", 36)
	add_child(_footer)
	_close = TikiButton.make("close", 76)
	_close.pressed.connect(_on_close)
	add_child(_close)
	resized.connect(_layout)
	_layout()


func _layout() -> void:
	var inner := Rect2(Vector2(POLE + PAD, POLE + PAD), size - Vector2(POLE + PAD, POLE + PAD) * 2)
	var foot_h := 0.0 if read_only and not editing else 92.0
	_scroll.position = inner.position
	_scroll.size = Vector2(inner.size.x, inner.size.y - foot_h - 10)
	_footer.position = Vector2(inner.position.x, inner.end.y - foot_h + 8)
	_footer.size = Vector2(inner.size.x, foot_h)
	_close.position = Vector2(size.x - POLE - 76 - 2, POLE + 2)
	_close.size = Vector2(76, 76)
	if editing:
		editor.size = size
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), TikiStyle.PAPER)
	# faint fibres in the paper
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in 60:
		var p := Vector2(rng.randf_range(POLE, size.x - POLE), rng.randf_range(POLE, size.y - POLE))
		draw_line(p, p + Vector2(rng.randf_range(8, 30), rng.randf_range(-2, 2)), Color(TikiStyle.BAMBOO_DARK, 0.08), 1.0)
	# the light that falls on the drink reaches the top of the card, and the frame's poles throw their shadow on it
	var dusk := Color(0.30, 0.16, 0.05)
	_shade(Rect2(0, size.y * 0.35, size.x, size.y * 0.65), Color(dusk, 0.0), Color(dusk, 0.17), true)
	_shade(Rect2(0, POLE, size.x, 26), Color(dusk, 0.42), Color(dusk, 0.0), true)
	_shade(Rect2(POLE, 0, 16, size.y), Color(dusk, 0.30), Color(dusk, 0.0), false)
	_shade(Rect2(size.x - POLE - 16, 0, 16, size.y), Color(dusk, 0.0), Color(dusk, 0.30), false)


## A stretch of shade running from one colour to another, downward or to the right.
func _shade(r: Rect2, a: Color, b: Color, down: bool) -> void:
	draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]),
		PackedColorArray([a, a if down else b, b, b if down else a]))


func scrolled() -> int:
	return editor.scrolled() if editing else _scroll.scroll_vertical


## With a phone's keyboard up only the card's upper part is seen: the field being typed in goes to the top of it.
func keep_in_view(field: Control) -> void:
	if not editing or not DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):
		return
	await get_tree().process_frame
	if editing and is_instance_valid(field) and field.is_inside_tree():
		editor.keep_in_view(field)
		changed_look.emit()


# ---------------------------------------------------------------- showing

func show_drink(d: Dictionary) -> void:
	drink = d.duplicate(true)
	editing = false
	_clear()
	_show_parts()
	_layout()
	var title := TikiStyle.label(drink["name"] if drink["name"] != "" else "?", 50, TikiStyle.CORAL_DARK, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_body.add_child(_beside_close(title))
	var top := HBoxContainer.new()
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	top.add_theme_constant_override("separation", 22)
	var g := TikiIcon.new()
	g.icon = drink["glass"]
	g.colour = TikiStyle.INK_SOFT
	g.custom_minimum_size = Vector2(70, 70)
	top.add_child(g)
	if not read_only:
		top.add_child(_star_row(52, true))
	elif int(drink["rating"]) > 0:
		top.add_child(_star_row(52, false))
		for b: TikiButton in _stars:
			b.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.focus_mode = Control.FOCUS_NONE
	_body.add_child(top)
	_body.add_child(_rule())
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 2)
	for ing in drink["ingredients"]:
		if str(ing["amount"]).strip_edges() == "" and str(ing["item"]).strip_edges() == "":
			continue
		grid.add_child(IngredientIcon.make(ing["item"], PICTURE))
		var a := TikiStyle.label(ing["amount"], 28, TikiStyle.LAGOON)
		a.autowrap_mode = TextServer.AUTOWRAP_OFF
		grid.add_child(a)
		var it := TikiStyle.label(ing["item"], 28)
		it.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(it)
	if grid.get_child_count() > 0:
		_body.add_child(grid)
	for pair in [["shaker", "method"], ["lime", "garnish"], ["note", "notes"]]:
		if str(drink[pair[1]]).strip_edges() != "":
			_body.add_child(_section(pair[0], TikiStyle.label(drink[pair[1]], 28)))
	if not read_only:
		var edit := TikiButton.make("edit", 84)
		edit.pressed.connect(func(): edit_drink(drink, false))
		_footer.add_child(edit)
		var trash := TikiButton.make("trash", 84)
		trash.pressed.connect(_ask_delete)
		_footer.add_child(trash)
	_scroll.scroll_vertical = 0
	changed_look.emit()


## The first line leaves the corner to the closing button, and stays in the middle.
func _beside_close(line: Control) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override("margin_left", 48)
	m.add_theme_constant_override("margin_right", 48)
	m.add_child(line)
	return m


func _ask_delete() -> void:
	for c in _footer.get_children():
		c.queue_free()
	var warn := TikiIcon.new()
	warn.icon = "trash"
	warn.colour = TikiStyle.CORAL_DARK
	warn.custom_minimum_size = Vector2(64, 64)
	_footer.add_child(warn)
	var no := TikiButton.make("close", 84)
	no.pressed.connect(func(): show_drink(drink))
	_footer.add_child(no)
	var yes := TikiButton.make("check", 84, "coral")
	yes.pressed.connect(func(): deleted.emit(drink["id"]))
	_footer.add_child(yes)


# ---------------------------------------------------------------- editing

func edit_drink(d: Dictionary, is_new: bool) -> void:
	drink = d.duplicate(true)
	_was = d.duplicate(true)
	_is_new = is_new
	_clear()
	editing = true
	editor = DrinkEditor.make(d, is_new, others.call() if others.is_valid() else [])
	editor.tried.connect(tried.emit)
	editor.changed_look.connect(changed_look.emit)
	editor.saved.connect(_on_edited)
	editor.left.connect(_cancel_edit)
	editor.size = size
	add_child(editor)
	_show_parts()
	changed_look.emit()


func _show_parts() -> void:
	for c: Control in [_scroll, _footer, _close]:
		c.visible = not editing


## The drink as it would be if it were saved now.
func trial() -> Dictionary:
	return editor.result()


func _on_edited(d: Dictionary) -> void:
	editing = false
	saved.emit(d)
	show_drink(d)


func _cancel_edit() -> void:
	if _is_new:
		editing = false
		_on_close()
	else:
		show_drink(_was)
		tried.emit(drink)


func _on_close() -> void:
	closed.emit()


# ---------------------------------------------------------------- pieces

func _clear() -> void:
	for c in _body.get_children():
		c.queue_free()
	for c in _footer.get_children():
		c.queue_free()
	_stars.clear()
	if editor:
		editor.queue_free()
		remove_child(editor)
		editor = null


func _section(icon_name: String, content: Control) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 16)
	var ic := TikiIcon.new()
	ic.icon = icon_name
	ic.colour = TikiStyle.BAMBOO_DARK
	ic.custom_minimum_size = Vector2(40, 40)
	ic.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(ic)
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(content)
	return h


func _rule() -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = 10
	c.draw.connect(func():
		var w := c.size.x
		c.draw_line(Vector2(w * 0.1, 5), Vector2(w * 0.9, 5), Color(TikiStyle.BAMBOO_DARK, 0.45), 2.0)
		c.draw_circle(Vector2(w * 0.5, 5), 4, Color(TikiStyle.CORAL, 0.8)))
	return c


func _star_row(px: float, live: bool) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 2)
	_stars.clear()
	for i in 5:
		var b := TikiButton.make("star", px, "paper")
		b.pressed.connect(_set_stars.bind(i + 1, live))
		_stars.append(b)
		h.add_child(b)
	_paint_stars()
	return h


func _set_stars(n: int, live: bool) -> void:
	drink["rating"] = 0 if drink["rating"] == n else n  # tapping the top star again clears it
	_paint_stars()
	if live:
		rated.emit(drink["id"], drink["rating"])


func _paint_stars() -> void:
	for i in _stars.size():
		var b: TikiButton = _stars[i]
		b.icon_filled = i < int(drink.get("rating", 0))
		b.icon_colour = TikiStyle.STAR if b.icon_filled else TikiStyle.BAMBOO_DARK
		b.queue_redraw()
