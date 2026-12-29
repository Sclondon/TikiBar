class_name DrinkCard
extends Control
## The face of the menu card (menu_card.gd is the card itself, its frame and where it goes): cream paper. Shows a drink (name, glass, stars, ingredients
## with amounts, method, garnish, notes) or edits one. Symbols mark the sections instead of headings.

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
var _is_new := false
var _was: Dictionary = {}  # as it stood when editing began

var _scroll: ScrollContainer
var _body: VBoxContainer
var _footer: HBoxContainer
var _close: TikiButton
# edit fields
var _name_edit: LineEdit
var _glass_strips: Array[SymbolStrip] = []
var _dress_strips := {}  # "ice", "garnish", "extras"
var _papers: HBoxContainer  # the umbrella's colours
var _swatches: Array = []
var _rows: VBoxContainer
var _method: TextEdit
var _garnish: LineEdit
var _notes: TextEdit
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
	var foot_h := 92.0
	_scroll.position = inner.position
	_scroll.size = Vector2(inner.size.x, inner.size.y - foot_h - 10)
	_footer.position = Vector2(inner.position.x, inner.end.y - foot_h + 8)
	_footer.size = Vector2(inner.size.x, foot_h)
	_close.position = Vector2(size.x - POLE - 76 - 2, POLE + 2)
	_close.size = Vector2(76, 76)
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


## Something on it is sliding by itself after a flick.
func moving() -> bool:
	if not editing:
		return false
	for strip: SymbolStrip in _glass_strips + _dress_strips.values():
		if is_instance_valid(strip) and strip.sliding():
			return true
	return false


func scrolled() -> int:
	return _scroll.scroll_vertical


## With a phone's keyboard up only the card's upper part is seen: the field being typed in goes to the top of it.
func keep_in_view(field: Control) -> void:
	if not editing or not DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD) or not _scroll.is_ancestor_of(field):
		return
	await get_tree().process_frame
	if is_instance_valid(field) and field.is_inside_tree():
		_scroll.scroll_vertical += int(field.global_position.y - _scroll.global_position.y - 8.0)
		changed_look.emit()


# ---------------------------------------------------------------- showing

func show_drink(d: Dictionary) -> void:
	drink = d.duplicate(true)
	editing = false
	_clear()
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
	top.add_child(_star_row(52, true))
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
	editing = true
	_is_new = is_new
	_clear()
	_name_edit = LineEdit.new()
	_name_edit.text = drink["name"]
	_name_edit.placeholder_text = "Name"
	_name_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	TikiStyle.style_field(_name_edit, 40, true)
	_name_edit.text_changed.connect(func(_t): _update_save())
	_body.add_child(_beside_close(_name_edit))
	# glass
	var glasses := VBoxContainer.new()
	glasses.add_theme_constant_override("separation", 8)
	_glass_strips.clear()
	for set_: Array in [GlassKinds.TIKI, GlassKinds.CLASSIC]:
		var strip := SymbolStrip.make(set_, 84)
		strip.picked.connect(func(kind: String): _pick_glass(kind); _try())
		_glass_strips.append(strip)
		glasses.add_child(strip)
	_body.add_child(glasses)
	# colour
	var cols := HFlowContainer.new()
	cols.alignment = FlowContainer.ALIGNMENT_CENTER
	cols.add_theme_constant_override("h_separation", 5)
	cols.add_theme_constant_override("v_separation", 8)
	_swatches.clear()
	for hexs in DrinkBook.COLOURS:
		var s := TikiButton.make("", 50, "swatch")
		s.swatch = Color(hexs)
		s.selected = hexs == drink["colour"]
		s.pressed.connect(_pick_colour.bind(hexs))
		_swatches.append(s)
		cols.add_child(s)
	_body.add_child(cols)
	_body.add_child(_dress_box())
	var stars := _star_row(56, false)
	stars.alignment = BoxContainer.ALIGNMENT_CENTER
	_body.add_child(stars)
	_body.add_child(_rule())
	# ingredients
	_rows = VBoxContainer.new()
	_rows.add_theme_constant_override("separation", 8)
	for ing in drink["ingredients"]:
		_add_row(ing["amount"], ing["item"])
	if drink["ingredients"].is_empty():
		_add_row("", "")
	var ing_box := VBoxContainer.new()
	ing_box.add_child(_rows)
	var more := TikiButton.make("plus", 60)
	more.pressed.connect(func(): _add_row("", "").get_child(1).grab_focus())
	var under := MarginContainer.new()  # under the amounts
	under.add_theme_constant_override("margin_left", int(PICTURE))
	more.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	under.add_child(more)
	ing_box.add_child(under)
	_body.add_child(ing_box)
	_method = _text_edit(drink["method"], 120)
	_body.add_child(_section("shaker", _method))
	_garnish = LineEdit.new()
	_garnish.text = drink["garnish"]
	TikiStyle.style_field(_garnish, 28)
	_body.add_child(_section("lime", _garnish))
	_notes = _text_edit(drink["notes"], 140)
	_body.add_child(_section("note", _notes))
	var cancel := TikiButton.make("close", 84)
	cancel.pressed.connect(_cancel_edit)
	_footer.add_child(cancel)
	var ok := TikiButton.make("check", 84, "coral")
	ok.name = "Save"
	ok.pressed.connect(_save)
	_footer.add_child(ok)
	_garnish.text_changed.connect(func(_t): _show_dress())  # until it is chosen by hand, it follows the words
	_method.text_changed.connect(_show_dress)
	_garnish.focus_exited.connect(_try_words)
	_method.focus_exited.connect(_try_words)
	_pick_glass(drink["glass"])
	_show_dress()
	_bring_chosen.call_deferred()
	if DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):  # so that the last field can go to the top too
		var tail := Control.new()
		tail.custom_minimum_size.y = size.y * 0.6
		_body.add_child(tail)
	changed_look.emit()
	_update_save()
	_scroll.scroll_vertical = 0
	if is_new:
		_name_edit.call_deferred("grab_focus")


func _add_row(amount: String, item: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var pic := IngredientIcon.make(item, PICTURE - 8)
	row.add_child(pic)
	var a := LineEdit.new()
	a.text = amount
	a.placeholder_text = "1 oz"
	a.custom_minimum_size.x = 128
	TikiStyle.style_field(a, 26)
	row.add_child(a)
	var it := LineEdit.new()
	it.text = item
	it.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	TikiStyle.style_field(it, 26)
	it.text_changed.connect(func(t: String): pic.text = t)
	row.add_child(it)
	var x := TikiButton.make("close", 48, "paper")
	x.icon_colour = TikiStyle.INK_SOFT
	x.pressed.connect(func(): row.queue_free())
	row.add_child(x)
	_rows.add_child(row)
	return row


func _text_edit(text: String, h: float) -> TextEdit:
	var t := TextEdit.new()
	t.text = text
	t.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	t.custom_minimum_size.y = h
	t.scroll_fit_content_height = true
	TikiStyle.style_field(t, 26)
	return t


func _pick_glass(kind: String) -> void:
	drink["glass"] = kind
	for strip in _glass_strips:
		strip.choose([kind])


## Ice, garnishes and accessories: one row each, and the umbrella's paper when it has one.
func _dress_box() -> VBoxContainer:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	_dress_strips.clear()
	for row: Array in [["ice", ["auto"] + DrinkDress.ICE], ["garnish", DrinkDress.GARNISH], ["extras", DrinkDress.EXTRAS]]:
		var strip := SymbolStrip.make(row[1], 80)
		strip.picked.connect(_pick_dress.bind(row[0]))
		_dress_strips[row[0]] = strip
		box.add_child(strip)
	_papers = HBoxContainer.new()
	_papers.alignment = BoxContainer.ALIGNMENT_CENTER
	_papers.add_theme_constant_override("separation", 8)
	for hexs: String in DrinkDress.PAPERS:
		var s := TikiButton.make("", 56, "swatch")
		s.swatch = Color(hexs)
		s.pressed.connect(_pick_paper.bind(hexs))
		_papers.add_child(s)
	box.add_child(_papers)
	return box


func _dress_now() -> Dictionary:
	return DrinkDress.of(drink if DrinkDress.by_hand(drink) else _collect())


func _show_dress() -> void:
	var now := _dress_now()
	_dress_strips["ice"].choose([now["ice"]] + ([] if DrinkDress.by_hand(drink) else ["auto"]))
	_dress_strips["garnish"].choose(now["bits"])
	_dress_strips["extras"].choose(now["bits"])
	_papers.visible = "umbrella" in now["bits"]
	for i in DrinkDress.PAPERS.size():
		_papers.get_child(i).selected = DrinkDress.PAPERS[i] == now["umbrella"]


## The first choice made here starts from how the drink had dressed itself; the sparkles go back to that.
func _pick_dress(id: String, row: String) -> void:
	if id == "auto":
		drink.erase("dress")
	else:
		var now := _dress_now()
		if row == "ice":
			now["ice"] = id
		elif id in now["bits"]:
			now["bits"].erase(id)
		else:
			now["bits"].append(id)
			for one: Array in [["salt_rim", "sugar_rim"], ["straw_paper", "straw_bamboo", "straw_metal"]]:  # one of these at a time
				if id in one:
					for other: String in one:
						if other != id:
							now["bits"].erase(other)
		drink["dress"] = now
	_show_dress()
	_try()


func _pick_paper(hexs: String) -> void:
	var now := _dress_now()
	now["umbrella"] = hexs
	drink["dress"] = now
	_show_dress()
	_try()


## The drink as it would be if it were saved now.
func trial() -> Dictionary:
	return _collect()


func _try() -> void:
	tried.emit(trial())


func _try_words() -> void:
	if editing and is_inside_tree() and not _garnish.is_queued_for_deletion() and not DrinkDress.by_hand(drink):
		_try()


func _bring_chosen() -> void:
	for strip in _glass_strips:
		strip.bring(drink["glass"])
	var now := _dress_now()
	_dress_strips["ice"].bring("auto")
	for row: String in ["garnish", "extras"]:
		for id: String in _dress_strips[row].buttons:
			if id in now["bits"]:
				_dress_strips[row].bring(id)
				break


func _pick_colour(hexs: String) -> void:
	drink["colour"] = hexs
	_try()
	for i in _swatches.size():
		_swatches[i].selected = DrinkBook.COLOURS[i] == hexs


func _update_save() -> void:
	var ok := _footer.get_node_or_null("Save") as TikiButton
	if ok:
		ok.disabled = _name_edit.text.strip_edges() == ""


func _collect() -> Dictionary:
	var d := drink.duplicate(true)
	d["name"] = _name_edit.text.strip_edges()
	var ing: Array = []
	for row in _rows.get_children():
		if row.is_queued_for_deletion():
			continue
		var a: String = (row.get_child(1) as LineEdit).text.strip_edges()
		var it: String = (row.get_child(2) as LineEdit).text.strip_edges()
		if a != "" or it != "":
			ing.append({"amount": a, "item": it})
	d["ingredients"] = ing
	d["method"] = _method.text.strip_edges()
	d["garnish"] = _garnish.text.strip_edges()
	d["notes"] = _notes.text.strip_edges()
	return d


func _save() -> void:
	if _name_edit.text.strip_edges() == "":
		return
	var d := _collect()
	editing = false
	saved.emit(d)
	show_drink(d)


func _cancel_edit() -> void:
	if _is_new:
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
	_glass_strips.clear()
	_dress_strips.clear()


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
