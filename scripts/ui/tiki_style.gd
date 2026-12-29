class_name TikiStyle
extends RefCounted
## The UI's look in one place: colours, fonts, and the boxes and fields built from them.
## Concept (see CLAUDE.md "UI concept"): a cream menu card in a lashed bamboo frame, round carved-wood coaster
## buttons with cream symbols, one hibiscus-coral button to add, Kavoon for names, Fredoka for the rest.

const TEAK := Color("2a160c")
const KOA := Color("5a3218")
const KOA_LIGHT := Color("7a4a28")
const BAMBOO := Color("d9b26a")
const BAMBOO_DARK := Color("8f6a35")
const CREAM := Color("f3e6c8")
const PAPER := Color("f7edd6")
const INK := Color("3a2414")
const INK_SOFT := Color("7a5a3e")
const CORAL := Color("e8573f")
const CORAL_DARK := Color("a8331f")
const LAGOON := Color("1f8a8a")
const AMBER := Color("ffb347")
const STAR := Color("f2a72e")

static var _title: Font
static var _body: Font


static func title_font() -> Font:
	if _title == null:
		_title = load("res://fonts/Kavoon-Regular.ttf")
	return _title


static func body_font() -> Font:
	if _body == null:
		_body = load("res://fonts/Fredoka.ttf")
	return _body


static func label(text: String, size: int, colour: Color = INK, title := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", title_font() if title else body_font())
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


static func field_box(focus := false) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(1, 1, 1, 0.55) if not focus else Color(1, 1, 1, 0.85)
	s.border_color = BAMBOO_DARK if not focus else LAGOON
	s.border_width_bottom = 3
	s.corner_radius_top_left = 8
	s.corner_radius_top_right = 8
	s.content_margin_left = 12
	s.content_margin_right = 12
	s.content_margin_top = 8
	s.content_margin_bottom = 8
	return s


static func style_field(c: Control, size := 28, title := false) -> void:
	c.add_theme_font_override("font", title_font() if title else body_font())
	c.add_theme_font_size_override("font_size", size)
	c.set("context_menu_enabled", false)  # its window would open in the wrong place from the card
	c.add_theme_color_override("font_color", INK)
	c.add_theme_color_override("font_placeholder_color", Color(INK_SOFT, 0.55))
	c.add_theme_color_override("caret_color", CORAL)
	c.add_theme_color_override("selection_color", Color(LAGOON, 0.35))
	c.add_theme_stylebox_override("normal", field_box())
	c.add_theme_stylebox_override("focus", field_box(true))
	c.add_theme_stylebox_override("read_only", field_box())


static func scroll_style(sc: ScrollContainer) -> void:
	var grab := StyleBoxFlat.new()
	grab.bg_color = Color(BAMBOO_DARK, 0.7)
	grab.set_corner_radius_all(4)
	var bar := StyleBoxFlat.new()
	bar.bg_color = Color(0, 0, 0, 0.06)
	bar.set_corner_radius_all(4)
	bar.content_margin_left = 5
	bar.content_margin_right = 5
	var vb := sc.get_v_scroll_bar()
	vb.add_theme_stylebox_override("grabber", grab)
	vb.add_theme_stylebox_override("grabber_highlight", grab)
	vb.add_theme_stylebox_override("grabber_pressed", grab)
	vb.add_theme_stylebox_override("scroll", bar)
