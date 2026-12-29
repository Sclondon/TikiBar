class_name DrinkEditor
extends Control
## Making a drink, or changing one, on the menu card: one thing at a time. Four pages under a row of paper tabs, in any order:
## its name and what goes in it, its glass and colour, its ice and garnish, how it is made. An ingredient is picked by its
## picture and its amount by tapping a common measure; anything else can be typed. The cross and the tick stand in the same
## places on every page, also on the two that open over the first (the picture picker and the amount).
##
## `drink` is changed only where something is really touched, so a drink opened and saved again is the same to the letter.

signal tried(drink: Dictionary)  # a choice was made: show it on the drink, nothing is saved
signal saved(drink: Dictionary)
signal left  # without saving
signal changed_look

const POLE := DrinkCard.POLE
const PAD := DrinkCard.PAD
const TAB_H := 84.0
const FOOT_H := 96.0
const GAP := 8.0
const NUMBERS := ["1/4", "1/2", "3/4", "1", "1 1/2", "2", "3", "4"]
const UNITS := ["oz", "dash", "drop", "barspoon", "leaf", "piece"]
const MANY := {"oz": "oz", "dash": "dashes", "drop": "drops", "barspoon": "barspoons", "leaf": "leaves", "piece": "pieces"}

## What the picker offers, by the names people write; each finds its picture by them (IngredientMatch). The drinks already on the bar
## come first, in the user's own words.
const OFFERED := [
	"White rum", "Gold rum", "Aged rum", "Dark rum", "Overproof rum", "Spiced rum", "Coconut rum", "Cachaça",
	"Lime juice", "Lemon juice", "Orange juice", "Pineapple juice", "Grapefruit juice", "Passion fruit", "Cranberry juice", "Coconut cream",
	"Simple syrup", "Demerara syrup", "Orgeat", "Grenadine", "Cinnamon syrup", "Passion fruit syrup", "Honey", "Vanilla syrup",
	"Ginger syrup", "Raspberry syrup", "Maple syrup", "Lime cordial", "Falernum", "Allspice dram", "Orange curaçao", "Blue curaçao",
	"Angostura bitters", "Orange bitters", "Absinthe", "Maraschino", "Campari", "Aperol", "Amaro", "Chartreuse",
	"Gin", "Vodka", "Blanco tequila", "Reposado tequila", "Mezcal", "Pisco", "Bourbon", "Rye", "Scotch", "Cognac",
	"Coffee liqueur", "Amaretto", "Banana liqueur", "Crème de cacao", "Crème de cassis", "Peach liqueur", "Melon liqueur", "Cherry liqueur",
	"Ginger liqueur", "Elderflower liqueur", "Sweet vermouth", "Dry vermouth", "Sherry", "Port", "Red wine", "White wine", "Champagne", "Beer",
	"Soda water", "Tonic", "Ginger beer", "Cola", "Lemonade", "Water", "Tomato juice", "Apple juice", "Milk", "Cream", "Coffee",
	"Lime", "Lemon", "Orange", "Pineapple", "Banana", "Strawberry", "Raspberry", "Blackberry", "Cranberry", "Apple", "Peach", "Mango", "Watermelon",
	"Coconut", "Cherry", "Mint", "Basil", "Rosemary", "Cucumber", "Ginger", "Chili", "Cinnamon", "Nutmeg", "Vanilla", "Star anise",
	"Sugar", "Salt", "Egg white", "Olive", "Orchid", "Crushed ice"]

var drink: Dictionary = {}
var page := 0
var known: Array = []  # the drinks on the bar, whose ingredients the picker offers first

var _was: Dictionary = {}
var _is_new := false
var _tabs: PageTabs
var _scroll := ScrollContainer.new()
var _body := VBoxContainer.new()
var _foot := Control.new()
var _over := ""  # "" = a page, "pick" = the picture picker, "amount" = one ingredient's amount
var _at := -1  # which ingredient that is
var _before: Dictionary = {}  # that ingredient as it was
var _fresh := false  # it was not there before
var _asking := false
var _grids := {}
var _name: LineEdit
var _rows: Array[Control] = []
var _find: LineEdit
var _cells: GridContainer
var _amount: LineEdit
var _measures := {}
var _papers: HBoxContainer
var _swatches: Array = []
var _stars: Array = []
var _names_before: PackedStringArray


static func make(d: Dictionary, is_new: bool, others: Array) -> DrinkEditor:
	var e := DrinkEditor.new()
	e.drink = d.duplicate(true)
	e._was = d.duplicate(true)
	e._is_new = is_new
	e.known = others
	if is_new:  # (a blank drink holds one empty line, for the first version's editor)
		e.drink["ingredients"] = e.drink["ingredients"].filter(func(i: Dictionary) -> bool: return i["item"] != "" or i["amount"] != "")
	return e


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_PASS
	_tabs = PageTabs.new()
	_tabs.picked.connect(show_page)
	add_child(_tabs)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.scroll_deadzone = 12
	TikiStyle.scroll_style(_scroll)
	add_child(_scroll)
	_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_body.add_theme_constant_override("separation", 16)
	_scroll.add_child(_body)
	add_child(_foot)
	resized.connect(_layout)
	_layout()
	show_page(0)


func _layout() -> void:
	var x := POLE + PAD - 12.0
	var top := POLE + 8.0
	var tabs := _over == ""
	_tabs.visible = tabs
	_tabs.position = Vector2(POLE, POLE)
	_tabs.size = Vector2(size.x - POLE * 2, TAB_H)
	if tabs:
		top += TAB_H + 12.0
	_scroll.position = Vector2(x, top)
	_scroll.size = Vector2(size.x - x * 2, size.y - top - FOOT_H - POLE - 4)
	_foot.position = Vector2(x, size.y - POLE - FOOT_H)
	_foot.size = Vector2(size.x - x * 2, FOOT_H)


func scrolled() -> int:
	return _scroll.scroll_vertical


## The room across for what a page holds (the scroll bar's strip left free on both sides).
func _across() -> float:
	return size.x - (POLE + PAD - 12.0) * 2 - 24.0


# ---------------------------------------------------------------- pages

func show_page(n: int) -> void:
	page = n
	_over = ""
	_asking = false
	_fresh_page()
	_tabs.chosen = n
	_tabs.glass = drink["glass"]
	match n:
		0: _page_what()
		1: _page_glass()
		2: _page_dress()
		3: _page_how()
	_show_foot()


func _fresh_page() -> void:
	var held := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	if held and is_ancestor_of(held):
		held.release_focus()
	for c in _body.get_children():
		_body.remove_child(c)
		c.queue_free()
	_grids.clear()
	_rows.clear()
	_stars.clear()
	_measures.clear()
	_scroll.scroll_vertical = 0
	_layout()
	changed_look.emit()


## Room under the last field, so that with a phone's keyboard up it can go to the top of the card too.
func _tail() -> void:
	if DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):
		var t := Control.new()
		t.custom_minimum_size.y = _scroll.size.y * 0.8
		_body.add_child(t)


func keep_in_view(field: Control) -> void:
	if _scroll.is_ancestor_of(field):
		_scroll.scroll_vertical += int(field.global_position.y - _scroll.global_position.y - 6.0)


func _field(text: String, px: int, title := false) -> LineEdit:
	var f := LineEdit.new()
	f.text = text
	TikiStyle.style_field(f, px, title)
	return f


# ---- its name and what goes in it

func _page_what() -> void:
	_name = _field(drink["name"], 42, true)
	_name.placeholder_text = "Name"
	_name.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.text_changed.connect(func(t: String) -> void: drink["name"] = t; _show_foot())
	_body.add_child(_name)
	var list := VBoxContainer.new()
	list.name = "List"
	list.add_theme_constant_override("separation", 6)
	_body.add_child(list)
	_fill_list(list)
	var more := AddLine.new()
	more.name = "More"
	more.custom_minimum_size = Vector2(0, 92)
	more.pressed.connect(func() -> void: _pick(-1))
	_body.add_child(more)
	_tail()


func _fill_list(list: VBoxContainer) -> void:
	for c in list.get_children():
		list.remove_child(c)
		c.queue_free()
	_rows.clear()
	for i in (drink["ingredients"] as Array).size():
		var row := IngredientLine.make(drink["ingredients"][i])
		row.opened.connect(func() -> void: _open_amount(_rows.find(row), false))
		row.item_opened.connect(func() -> void: _pick(_rows.find(row)))
		row.moved.connect(_move.bind(row))
		list.add_child(row)
		_rows.append(row)


## A line dragged by its handle changes places with the one it has been pulled over.
func _move(by: float, row: IngredientLine) -> void:
	var i := _rows.find(row)
	var step := 1 if by > 0.0 else -1
	var j := i + step
	if j < 0 or j >= _rows.size() or absf(by) < (row.size.y + 6.0) * 0.6:
		return
	var all: Array = drink["ingredients"]
	var held: Dictionary = all[i]
	all[i] = all[j]
	all[j] = held
	_rows[i] = _rows[j]
	_rows[j] = row
	row.get_parent().move_child(row, j)
	row.went(step)
	changed_look.emit()


# ---- its glass and colour

func _page_glass() -> void:
	var kinds := GlassKinds.TIKI + GlassKinds.CLASSIC
	var colour := 68.0
	var fit := _fit([kinds.size()], colour * 2 + 8 + 16 * 2 + 3)
	var all := SymbolStrip.grid(kinds, fit.x, int(fit.y))
	all.picked.connect(func(id: String) -> void:
		drink["glass"] = id
		all.choose([id])
		_tabs.glass = id
		_try())
	all.choose([drink["glass"]])
	_grids["glass"] = all
	_body.add_child(all)
	_body.add_child(_rule())
	var cols := GridContainer.new()
	cols.columns = 10 if _scroll.size.y < 520.0 else 5
	cols.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	cols.add_theme_constant_override("h_separation", 26)
	cols.add_theme_constant_override("v_separation", 8)
	_swatches.clear()
	for hexs: String in DrinkBook.COLOURS:
		var s := _swatch(hexs, colour, hexs == drink["colour"])
		s.pressed.connect(func() -> void:
			drink["colour"] = hexs
			for i in _swatches.size():
				_swatches[i].selected = DrinkBook.COLOURS[i] == hexs
			_try())
		_swatches.append(s)
		cols.add_child(s)
	_body.add_child(cols)


## The biggest symbols that let blocks of so many stand on the page without scrolling, with `beside` left for the rest, and how
## many go in a row: six or seven, whichever comes out bigger. A short card (a phone on its side) scrolls rather than shrink further.
func _fit(blocks: Array, beside: float) -> Vector2:
	var best := Vector2.ZERO
	for across: int in [6, 7]:
		var rows := 0
		for n: int in blocks:
			rows += ceili(n / float(across))
		var wide := (_across() + GAP) / across - GAP
		var high := (_scroll.size.y - 4.0 - beside) / rows - GAP
		var px := floorf(minf(minf(wide, high), 100.0))
		if px > best.x:
			best = Vector2(px, across)
	return best if best.x >= 72.0 else Vector2(floorf(minf((_across() + GAP) / 7.0 - GAP, 96.0)), 7)


func _swatch(hexs: String, px: float, chosen: bool) -> TikiButton:
	var s := TikiButton.make("", px, "swatch")
	s.swatch = Color(hexs)
	s.selected = chosen
	s.mouse_filter = Control.MOUSE_FILTER_PASS
	return s


# ---- its ice, garnish and extras

func _page_dress() -> void:
	var bits := DrinkDress.GARNISH + DrinkDress.EXTRAS  # one block, so that no row is left half empty between them
	var ice := ["auto"] + DrinkDress.ICE
	var fit := _fit([ice.size(), bits.size()], 16 * 2 + 3)
	var top := SymbolStrip.grid(ice, fit.x, int(fit.y))
	top.picked.connect(pick_dress.bind("ice"))
	_grids["ice"] = top
	_body.add_child(top)
	_body.add_child(_rule())
	var all := SymbolStrip.grid(bits, fit.x, int(fit.y))
	all.picked.connect(pick_dress.bind("bits"))
	_grids["garnish"] = all
	_grids["extras"] = all
	_body.add_child(all)
	_show_dress()


func _show_dress() -> void:
	var now := DrinkDress.of(drink)
	_grids["ice"].choose([now["ice"]] + ([] if DrinkDress.by_hand(drink) else ["auto"]))
	_grids["garnish"].choose(now["bits"])
	_grids["extras"].choose(now["bits"])
	if _papers == null or not is_instance_valid(_papers) or _papers.is_queued_for_deletion():
		return
	_papers.visible = "umbrella" in now["bits"]
	for i in DrinkDress.PAPERS.size():
		_papers.get_child(i).selected = DrinkDress.PAPERS[i] == now["umbrella"]


## The first choice made here starts from how the drink had dressed itself; the sparkles go back to that.
func pick_dress(id: String, row: String) -> void:
	if id == "auto":
		drink.erase("dress")
	else:
		var now := DrinkDress.of(drink)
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


# ---- how it is made, and what the user thinks of it

func _page_how() -> void:
	var stars := HBoxContainer.new()
	stars.alignment = BoxContainer.ALIGNMENT_CENTER
	stars.add_theme_constant_override("separation", 10)
	for i in 5:
		var b := TikiButton.make("star", 74, "paper")
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.pressed.connect(func() -> void:
			drink["rating"] = 0 if int(drink["rating"]) == i + 1 else i + 1  # the top star again clears it
			_paint_stars())
		_stars.append(b)
		stars.add_child(b)
	_paint_stars()
	_body.add_child(stars)
	for f: Array in [["shaker", "method", 150], ["lime", "garnish", 0], ["note", "notes", 150]]:
		var key: String = f[1]
		var box: Control
		if f[2] > 0:
			var t := TextEdit.new()
			t.text = drink[key]
			t.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
			t.custom_minimum_size.y = f[2]
			t.scroll_fit_content_height = true
			TikiStyle.style_field(t, 28)
			t.text_changed.connect(func() -> void: drink[key] = t.text)
			box = t
		else:
			var l := _field(drink[key], 28)
			l.text_changed.connect(func(s: String) -> void: drink[key] = s)
			box = l
		box.name = key
		box.focus_exited.connect(func() -> void:  # its words may dress the drink
			if not DrinkDress.by_hand(drink):
				_try())
		_body.add_child(_marked(f[0], box))
	_tail()


func _paint_stars() -> void:
	for i in _stars.size():
		var b: TikiButton = _stars[i]
		b.icon_filled = i < int(drink["rating"])
		b.icon_colour = TikiStyle.STAR if b.icon_filled else TikiStyle.BAMBOO_DARK
		b.queue_redraw()


func _marked(icon_name: String, content: Control) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	var ic := TikiIcon.new()
	ic.icon = icon_name
	ic.colour = TikiStyle.BAMBOO_DARK
	ic.custom_minimum_size = Vector2(46, 46)
	ic.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(ic)
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(content)
	return h


func _rule() -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = 3
	c.draw.connect(func() -> void: c.draw_line(Vector2(c.size.x * 0.1, 1), Vector2(c.size.x * 0.9, 1), Color(TikiStyle.BAMBOO_DARK, 0.4), 2.0))
	return c


# ---------------------------------------------------------------- over the first page: the picture picker

## Opens the picker for ingredient `i`, or for a new one (-1).
func _pick(i: int) -> void:
	_over = "pick"
	_at = i
	_fresh_page()
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 12)
	var glass := TikiIcon.new()
	glass.icon = "find"
	glass.colour = TikiStyle.BAMBOO_DARK
	glass.custom_minimum_size = Vector2(52, 60)
	top.add_child(glass)
	_find = _field("", 32)
	_find.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_find.text_changed.connect(func(t: String) -> void: _offer(t))
	_find.text_submitted.connect(func(t: String) -> void:
		if t.strip_edges() != "":
			_take(_first(t)))
	top.add_child(_find)
	_body.add_child(top)
	_cells = GridContainer.new()
	_cells.columns = 3
	_cells.add_theme_constant_override("h_separation", 6)
	_cells.add_theme_constant_override("v_separation", 6)
	_body.add_child(_cells)
	_names_before = _own_words()
	_offer("")
	_tail()
	_show_foot()


## What the drinks on the bar are made of, the commonest first, as the user wrote it.
func _own_words() -> PackedStringArray:
	var count := {}
	var spelt := {}
	for d: Dictionary in known:
		for ing: Dictionary in d["ingredients"]:
			var item := str(ing["item"]).strip_edges()
			if item != "":
				count[item.to_lower()] = int(count.get(item.to_lower(), 0)) + 1
				spelt[item.to_lower()] = item
	var keys := count.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return count[a] > count[b] if count[a] != count[b] else a < b)
	return PackedStringArray(keys.map(func(k: String) -> String: return spelt[k]))


func _matching(typed: String) -> PackedStringArray:
	var said := IngredientMatch.words(typed)
	var out := PackedStringArray()
	var had := {}
	for item: String in Array(_names_before) + OFFERED:
		if had.has(item.to_lower()):
			continue
		var its := " " + " ".join(IngredientMatch.words(item))
		if Array(said).all(func(w: String) -> bool: return its.contains(" " + w)):
			had[item.to_lower()] = true
			out.append(item)
	return out


## Shows what fits the words typed so far. Words that are no whole match can be taken just as they are: they end the first row.
func _offer(typed: String) -> void:
	for c in _cells.get_children():
		_cells.remove_child(c)
		c.queue_free()
	var own := typed.strip_edges()
	var fits := _matching(typed)
	if own != "" and not Array(fits).any(func(f: String) -> bool: return f.to_lower() == own.to_lower()):
		fits.insert(mini(fits.size(), 2), own)
	var w := floorf((_across() - 12.0) / 3.0)
	for item in fits:
		var c := PictureCell.make(item, w)
		c.pressed.connect(func() -> void: _take(item))
		_cells.add_child(c)
	_scroll.scroll_vertical = 0
	changed_look.emit()


## The keyboard's return takes what was typed, in the usual spelling if it is a known one.
func _first(typed: String) -> String:
	for f in _matching(typed):
		if f.to_lower() == typed.strip_edges().to_lower():
			return f
	return typed.strip_edges()


func _take(item: String) -> void:
	if _at < 0:
		drink["ingredients"].append({"amount": "", "item": item})
		_open_amount(drink["ingredients"].size() - 1, true)
		return
	var was: Dictionary = drink["ingredients"][_at].duplicate()
	drink["ingredients"][_at]["item"] = item
	if _before.is_empty():  # straight from the list: back to it
		show_page(0)
	else:
		_open_amount(_at, _fresh, _before if not _before.is_empty() else was)


# ---------------------------------------------------------------- over the first page: how much of it

func _open_amount(i: int, fresh: bool, before := {}) -> void:
	_over = "amount"
	_at = i
	_fresh = fresh
	var ing: Dictionary = drink["ingredients"][i]
	_before = (before if not before.is_empty() else ing).duplicate()
	_fresh_page()
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 12)
	var what := PictureName.make(ing["item"])
	what.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	what.pressed.connect(func() -> void: _pick(_at))
	head.add_child(what)
	var bin := TikiButton.make("trash", 76)
	bin.name = "Bin"
	bin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bin.pressed.connect(func() -> void:
		drink["ingredients"].remove_at(_at)
		_before = {}
		show_page(0))
	head.add_child(bin)
	_body.add_child(head)
	_amount = _field(ing["amount"], 44)
	_amount.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_amount.add_theme_color_override("font_color", TikiStyle.LAGOON)
	_amount.text_changed.connect(func(t: String) -> void: drink["ingredients"][_at]["amount"] = t; _show_measures())
	_amount.text_submitted.connect(func(_t: String) -> void: _amount.release_focus())
	_body.add_child(_amount)
	for set_: Array in [[NUMBERS, 4, 40], [UNITS, 3, 30]]:
		var g := GridContainer.new()
		g.columns = set_[1]
		g.add_theme_constant_override("h_separation", 10)
		g.add_theme_constant_override("v_separation", 10)
		var w := floorf((_across() - 10.0 * (set_[1] - 1)) / set_[1])
		for id: String in set_[0]:
			var b := MeasureButton.make(id, Vector2(w, 82), set_[2])
			b.pressed.connect(_measure.bind(id))
			_measures[id] = b
			g.add_child(b)
		_body.add_child(g)
	_show_measures()
	_tail()
	_show_foot()


## An amount as a common measure: [number, unit], or empty strings where it is something of the user's own.
static func parts_of(amount: String) -> Array:
	var said := amount.strip_edges()
	for u: String in UNITS:
		for spelt: String in [u, MANY[u]]:
			if said == spelt:
				return ["", u]
			if said.ends_with(" " + spelt):
				var n := said.trim_suffix(" " + spelt).strip_edges()
				return [n, u] if _is_number(n) else ["", ""]
	return [said, ""] if _is_number(said) else ["", ""]


static func _is_number(n: String) -> bool:
	return RegEx.create_from_string("^(\\d+([.,]\\d+)?|\\d+/\\d+|\\d+ \\d+/\\d+)$").search(n) != null


static func said(number: String, unit: String) -> String:
	if number == "" or unit == "":
		return number + unit
	return number + " " + (unit if number in ["1/4", "1/2", "3/4", "1"] else MANY[unit])


func _measure(id: String) -> void:
	var now := parts_of(_amount.text)
	if id in NUMBERS:
		now = [id, now[1] if now[1] != "" else "oz"]
	else:
		now = [now[0] if now[0] != "" else "1", id]
	_amount.text = said(now[0], now[1])
	drink["ingredients"][_at]["amount"] = _amount.text
	_show_measures()


func _show_measures() -> void:
	var now := parts_of(_amount.text)
	for id: String in _measures:
		_measures[id].chosen = id == now[0] or id == now[1]
	changed_look.emit()


# ---------------------------------------------------------------- the foot of every page

func _changed() -> bool:
	return not DrinkBook._same(_result(), _was)


## The cross at the left and the tick at the right, always. Between them, over an ingredient just added, the next one.
func _show_foot() -> void:
	for c in _foot.get_children():
		_foot.remove_child(c)
		c.queue_free()
	if _asking:  # going without saving: the bin throws the changes away, the pencil (under the finger) goes on
		_foot_button("edit", "wood", 0.0, func() -> void: _asking = false; _show_foot()).name = "Back"
		_foot_button("trash", "wood", 0.5, func() -> void: left.emit()).name = "Throw"
		_foot_button("check", "coral", 1.0, _save).name = "Save"
	elif _over == "":
		_foot_button("close", "wood", 0.0, _leave).name = "Cancel"
		_foot_button("check", "coral", 1.0, _save).name = "Save"
		if page == 2:
			_umbrella_papers()
	elif _over == "pick":
		_foot_button("close", "wood", 0.0, _back).name = "Cancel"
	else:
		_foot_button("close", "wood", 0.0, _undo).name = "Cancel"
		_foot_button("plus", "wood", 0.5, func() -> void: _before = {}; _pick(-1)).name = "Next"
		_foot_button("check", "coral", 1.0, func() -> void: _before = {}; show_page(0)).name = "Save"
	changed_look.emit()


func _foot_button(icon_name: String, kind: String, across: float, what: Callable) -> TikiButton:
	var b := TikiButton.make(icon_name, 92, kind)
	b.size = Vector2(92, 92)
	b.position = Vector2(12.0 + (_foot.size.x - 24.0 - 92.0) * across, 0)
	b.pressed.connect(what)
	_foot.add_child(b)
	return b



## The umbrella's papers, between the cross and the tick while there is an umbrella.
func _umbrella_papers() -> void:
	var n := DrinkDress.PAPERS.size()
	var room := _foot.size.x - (12.0 + 92.0 + 14.0) * 2
	var px := minf(floorf((room + 4.0) / n - 4.0), 68.0)
	_papers = HBoxContainer.new()
	_papers.add_theme_constant_override("separation", 4)
	_papers.position = Vector2((_foot.size.x - n * (px + 4.0) + 4.0) * 0.5, (92.0 - px) * 0.5)
	for hexs: String in DrinkDress.PAPERS:
		var s := _swatch(hexs, px, false)
		s.pressed.connect(func() -> void:
			var now := DrinkDress.of(drink)
			now["umbrella"] = hexs
			drink["dress"] = now
			_show_dress()
			_try())
		_papers.add_child(s)
	_foot.add_child(_papers)
	_show_dress()

func _back() -> void:
	if _at >= 0 and not _before.is_empty():
		_open_amount(_at, _fresh, _before)
	else:
		show_page(0)


## The cross over an amount: the ingredient as it was, or gone if it had only just been added.
func _undo() -> void:
	if _fresh:
		drink["ingredients"].remove_at(_at)
	else:
		drink["ingredients"][_at] = _before.duplicate()
	_before = {}
	show_page(0)


func _leave() -> void:
	if _changed():
		_asking = true
		_show_foot()
	else:
		left.emit()


## The drink as it would be saved now: words trimmed only where they were touched, lines left empty gone.
func _result() -> Dictionary:
	var d := drink.duplicate(true)
	for k: String in ["name", "method", "garnish", "notes"]:
		if d[k] != _was[k]:
			d[k] = str(d[k]).strip_edges()
	if JSON.stringify(d["ingredients"]) != JSON.stringify(_was["ingredients"]):
		var kept := []
		for ing: Dictionary in d["ingredients"]:
			if ing not in _was["ingredients"]:
				ing["amount"] = str(ing["amount"]).strip_edges()
				ing["item"] = str(ing["item"]).strip_edges()
			if ing["amount"] != "" or ing["item"] != "":
				kept.append(ing)
		d["ingredients"] = kept
		if _is_new and kept.is_empty():
			d["ingredients"] = (_was["ingredients"] as Array).duplicate(true)
	return d


func result() -> Dictionary:
	return _result()


func _save() -> void:
	_asking = false
	if str(drink["name"]).strip_edges() == "":  # it needs a name: shows where
		show_page(0)
		_name.grab_focus()
		return
	saved.emit(_result())


func _try() -> void:
	tried.emit(_result())
	changed_look.emit()


# ---------------------------------------------------------------- pieces

## The paper tabs along the top of the card, like a file's: the open one is one with the page.
class PageTabs:
	extends Control
	signal picked(page: int)
	const ICONS := ["jigger", "", "lime", "shaker"]
	var chosen := 0:
		set(v):
			chosen = v
			queue_redraw()
	var glass := "rocks":
		set(v):
			glass = v
			queue_redraw()
	var _down := -1

	func tab_rect(i: int) -> Rect2:
		var w := size.x / ICONS.size()
		return Rect2(w * i, 0, w, size.y)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(TikiStyle.BAMBOO_DARK, 0.30))
		for i in ICONS.size():
			var r := tab_rect(i).grow_individual(-5, -8 if i == chosen else -14, -5, 0)
			var s := StyleBoxFlat.new()
			s.bg_color = TikiStyle.PAPER if i == chosen else TikiStyle.PAPER.lerp(TikiStyle.BAMBOO_DARK, 0.28)
			s.corner_radius_top_left = 20
			s.corner_radius_top_right = 20
			if i == chosen:
				s.shadow_color = Color(0.2, 0.1, 0.02, 0.35)
				s.shadow_size = 7
			draw_style_box(s, r)
			var ic: String = ICONS[i] if ICONS[i] != "" else DrinkBook.shown_glass(glass)
			TikiIcon.draw_icon(self, ic, Rect2(r.get_center() - Vector2(27, 25), Vector2(54, 54)),
				TikiStyle.CORAL_DARK if i == chosen else TikiStyle.INK_SOFT, 0.09)
		draw_rect(Rect2(0, size.y - 2, size.x, 4), TikiStyle.PAPER)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			var i := clampi(int(e.position.x / (size.x / ICONS.size())), 0, ICONS.size() - 1)
			if e.pressed:
				_down = i
			elif _down == i and Rect2(Vector2.ZERO, size).grow(12).has_point(e.position) and i != chosen:
				picked.emit(i)
			accept_event()


## One ingredient on the first page: its picture and words (tap to pick another), its amount (tap to change it), and a handle to
## drag it up or down by.
class IngredientLine:
	extends Control
	signal opened
	signal item_opened
	signal moved(by: float)
	const HANDLE := 58.0
	const AMOUNT := 168.0
	var ing: Dictionary
	var _pic: IngredientIcon
	var _from := 0.0
	var _hold := false
	var _by := 0.0

	static func make(d: Dictionary) -> IngredientLine:
		var l := IngredientLine.new()
		l.ing = d
		l.custom_minimum_size = Vector2(0, 86)
		l.mouse_filter = Control.MOUSE_FILTER_PASS
		l._pic = IngredientIcon.make(d["item"], 66)
		l._pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		l.add_child(l._pic)
		for side in 2:
			var b := Button.new()
			b.flat = true
			b.focus_mode = Control.FOCUS_NONE
			b.mouse_filter = Control.MOUSE_FILTER_PASS
			b.name = ["Item", "Amount"][side]
			b.pressed.connect((l.item_opened if side == 0 else l.opened).emit)
			l.add_child(b)
		var h := Control.new()
		h.name = "Handle"
		h.mouse_filter = Control.MOUSE_FILTER_STOP
		h.gui_input.connect(l._drag)
		l.add_child(h)
		l.resized.connect(l._lay)
		return l

	func _lay() -> void:
		var x := size.x - HANDLE - AMOUNT
		_pic.position = Vector2(4, 10)
		_pic.size = Vector2(66, 66)
		(get_node("Item") as Control).position = Vector2.ZERO
		(get_node("Item") as Control).size = Vector2(x, size.y)
		(get_node("Amount") as Control).position = Vector2(x, 0)
		(get_node("Amount") as Control).size = Vector2(AMOUNT, size.y)
		(get_node("Handle") as Control).position = Vector2(size.x - HANDLE, 0)
		(get_node("Handle") as Control).size = Vector2(HANDLE, size.y)
		queue_redraw()

	func _drag(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			_hold = e.pressed
			_from = (e as InputEventMouseButton).global_position.y
			_by = 0.0
			queue_redraw()
		elif e is InputEventMouseMotion and _hold:
			_by = (e as InputEventMouseMotion).global_position.y - _from
			moved.emit(_by)
			queue_redraw()
		(get_node("Handle") as Control).accept_event()

	## It has changed places with its neighbour: the finger is measured from there on.
	func went(step: int) -> void:
		_from += step * (size.y + 6.0)
		_by = 0.0

	func _draw() -> void:
		var s := StyleBoxFlat.new()
		s.bg_color = Color(1, 1, 1, 0.42) if not _hold else Color(1, 1, 1, 0.85)
		s.set_corner_radius_all(14)
		draw_style_box(s, Rect2(Vector2.ZERO, size))
		var f := TikiStyle.body_font()
		var x := size.x - HANDLE - AMOUNT
		_text(f, ing["item"], Rect2(82, 0, x - 90, size.y), 30, TikiStyle.INK, HORIZONTAL_ALIGNMENT_LEFT)
		var pill := StyleBoxFlat.new()
		pill.bg_color = Color(TikiStyle.LAGOON, 0.13)
		pill.set_corner_radius_all(22)
		var r := Rect2(x + 4, 15, AMOUNT - 10, size.y - 30)
		draw_style_box(pill, r)
		if str(ing["amount"]) == "":
			TikiIcon.draw_icon(self, "jigger", Rect2(r.get_center() - Vector2(18, 18), Vector2(36, 36)), Color(TikiStyle.LAGOON, 0.6), 0.09)
		else:
			_text(f, ing["amount"], r.grow_individual(-8, 0, -8, 0), 28, TikiStyle.LAGOON, HORIZONTAL_ALIGNMENT_CENTER)
		for k in 3:
			var y := size.y * 0.5 + (k - 1) * 11.0
			draw_line(Vector2(size.x - HANDLE + 16, y), Vector2(size.x - 14, y), Color(TikiStyle.BAMBOO_DARK, 0.75), 4.0, true)

	## Words in a box, one line or two, smaller if they must be and cut short only at the very last.
	func _text(f: Font, t: String, r: Rect2, px: int, c: Color, how: HorizontalAlignment) -> void:
		DrinkEditor.words_in(self, f, t, r, px, c, how)


static func words_in(ci: CanvasItem, f: Font, t: String, r: Rect2, px: int, c: Color, how: HorizontalAlignment) -> void:
	var p := px
	while p > 20 and f.get_multiline_string_size(t, how, r.size.x, p).y > r.size.y - 6:
		p -= 1
	var lines := maxi(1, int((r.size.y - 2) / f.get_height(p)))
	var high := minf(f.get_multiline_string_size(t, how, r.size.x, p, lines).y, r.size.y)
	ci.draw_multiline_string(f, Vector2(r.position.x, r.position.y + (r.size.y - high) * 0.5 + f.get_ascent(p)), t, how, r.size.x, p, lines, c)


## The line under the last ingredient that adds another.
class AddLine:
	extends BaseButton

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size).grow(-3)
		var s := StyleBoxFlat.new()
		s.bg_color = Color(TikiStyle.CORAL, 0.10 if get_draw_mode() != DRAW_PRESSED else 0.25)
		s.set_corner_radius_all(16)
		s.set_border_width_all(3)
		s.border_color = Color(TikiStyle.CORAL, 0.55)
		draw_style_box(s, r)
		var mid := size * 0.5
		var icons := ["rum_gold", "lime", "pineapple"]
		for i in 3:
			IngredientIcon.draw_cell(self, icons[i], Rect2(mid + Vector2(-122 + i * 62, -30), Vector2(60, 60)))
		TikiIcon.draw_icon(self, "plus", Rect2(mid + Vector2(78, -28), Vector2(56, 56)), TikiStyle.CORAL_DARK, 0.12)


## One ingredient in the picker: its picture, and its name small under it.
class PictureCell:
	extends BaseButton
	const NAME_PX := 28
	var item := ""

	static func make(t: String, w: float) -> PictureCell:
		var c := PictureCell.new()
		c.item = t
		c.focus_mode = Control.FOCUS_NONE
		c.mouse_filter = Control.MOUSE_FILTER_PASS
		# as high as its name needs at one size of letter for all: never cut short
		var words := TikiStyle.body_font().get_multiline_string_size(t, HORIZONTAL_ALIGNMENT_CENTER, w - 12, NAME_PX).y
		c.custom_minimum_size = Vector2(w, 100 + maxf(words, TikiStyle.body_font().get_height(NAME_PX) * 2) + 8)
		return c

	func _draw() -> void:
		var s := StyleBoxFlat.new()
		s.bg_color = Color(1, 1, 1, 0.36 if get_draw_mode() != DRAW_PRESSED else 0.8)
		s.set_corner_radius_all(14)
		draw_style_box(s, Rect2(Vector2.ZERO, size))
		var pic := IngredientMatch.find(item)
		if pic == "":
			TikiIcon.draw_icon(self, "edit", Rect2(Vector2(size.x * 0.5 - 26, 16), Vector2(52, 52)), TikiStyle.INK_SOFT, 0.09)
		else:
			IngredientIcon.draw_cell(self, pic, Rect2(Vector2(size.x * 0.5 - 46, 2), Vector2(92, 92)))
		var f := TikiStyle.body_font()
		draw_multiline_string(f, Vector2(6, 100 + f.get_ascent(NAME_PX)), item, HORIZONTAL_ALIGNMENT_CENTER, size.x - 12, NAME_PX, -1, TikiStyle.INK)


## The ingredient an amount is being chosen for: tap it to pick another.
class PictureName:
	extends BaseButton
	var item := ""

	static func make(t: String) -> PictureName:
		var c := PictureName.new()
		c.item = t
		c.name = "What"
		c.focus_mode = Control.FOCUS_NONE
		c.mouse_filter = Control.MOUSE_FILTER_PASS
		c.custom_minimum_size = Vector2(0, 112)
		return c

	func _draw() -> void:
		var pic := IngredientMatch.find(item)
		if pic != "":
			IngredientIcon.draw_cell(self, pic, Rect2(0, 2, 108, 108))
		DrinkEditor.words_in(self, TikiStyle.title_font(), item, Rect2(120, 0, size.x - 126, size.y), 36, TikiStyle.CORAL_DARK, HORIZONTAL_ALIGNMENT_LEFT)


## A common number or unit, on a slip of paper.
class MeasureButton:
	extends BaseButton
	var word := ""
	var px := 40
	var chosen := false:
		set(v):
			chosen = v
			queue_redraw()

	static func make(t: String, box: Vector2, letter: int) -> MeasureButton:
		var b := MeasureButton.new()
		b.word = t
		b.px = letter
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size = box
		return b

	func _draw() -> void:
		var s := StyleBoxFlat.new()
		s.bg_color = TikiStyle.KOA if not chosen else TikiStyle.PAPER
		if get_draw_mode() == DRAW_PRESSED:
			s.bg_color = s.bg_color.lightened(0.15)
		s.set_corner_radius_all(20)
		s.set_border_width_all(5)
		s.border_color = TikiStyle.BAMBOO if not chosen else TikiStyle.CORAL
		draw_style_box(s, Rect2(Vector2.ZERO, size))
		DrinkEditor.words_in(self, TikiStyle.body_font(), word, Rect2(Vector2.ZERO, size).grow(-7), px, TikiStyle.CREAM if not chosen else TikiStyle.CORAL_DARK, HORIZONTAL_ALIGNMENT_CENTER)
