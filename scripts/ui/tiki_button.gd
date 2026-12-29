class_name TikiButton
extends BaseButton
## A round button drawn as a carved coaster: a bamboo-gold rim, a koa disc with growth rings, a cream symbol.
## kind: "wood" (the usual), "coral" (the one big add button), "paper" (a flat symbol on the card, e.g. a star),
## "swatch" (a disc of `swatch` colour, for picking a drink's colour). `selected` turns it pale with a coral ring.

var icon := "plus"
var kind := "wood"
var swatch := Color.WHITE
var selected := false:
	set(v):
		selected = v
		queue_redraw()
var icon_colour := TikiStyle.CREAM
var icon_filled := true
var icon_share := 0.52  # how much of the disc the symbol takes, half across
var photo: Texture2D  # a picture to show instead of drawing: this button at photo_at, and below it the chosen one
var photo_at := Vector2.ZERO
var photo_px := 0.0

## The buttons that are always on screen come from one picture (tools/bake_buttons.gd draws it with the code below):
## drawn as shapes, each costs over twenty draws a frame. Their places in it, 4 x 2:
const SHEET_PICTURE := preload("res://textures/buttons.png")
const SHEET := ["plus", "sunset", "storm", "reef", "sound", "sound_off"]
var baked := true  # false: always draw the shapes (the baking tool)


static func make(icon_name: String, px: float, button_kind := "wood") -> TikiButton:
	var b := TikiButton.new()
	b.icon = icon_name
	b.kind = button_kind
	b.custom_minimum_size = Vector2(px, px)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	return b


func _ready() -> void:
	button_down.connect(queue_redraw)
	button_up.connect(queue_redraw)
	mouse_entered.connect(queue_redraw)
	mouse_exited.connect(queue_redraw)


func _draw() -> void:
	var s: float = min(size.x, size.y)
	var c := size * 0.5
	var r := s * 0.5
	var down := get_draw_mode() == DRAW_PRESSED or get_draw_mode() == DRAW_HOVER_PRESSED
	var dim := 0.45 if disabled else 1.0
	match kind:
		"paper":
			var col := icon_colour
			if is_hovered() and not disabled:
				col = col.lightened(0.15)
			TikiIcon.draw_icon(self, icon, Rect2(c - Vector2(r, r) * 0.9, Vector2(r, r) * 1.8), Color(col, dim), 0.09,
				icon_filled)
			return
		"swatch":
			draw_circle(c + Vector2(0, s * 0.04), r * 0.86, Color(0, 0, 0, 0.25))
			draw_circle(c, r * 0.86, TikiStyle.BAMBOO_DARK if not selected else TikiStyle.CORAL)
			draw_circle(c, r * (0.7 if selected else 0.76), swatch)
			draw_circle(c - Vector2(r, r) * 0.22, r * 0.14, Color(1, 1, 1, 0.35))
			return
	var press := Vector2(0, s * 0.03) if down else Vector2.ZERO
	if photo:  # a SymbolStrip has already drawn it, plain and chosen
		draw_texture_rect_region(photo, Rect2(press, size), Rect2(photo_at + Vector2(0, floorf(photo_px * 1.1) if selected else 0.0), Vector2(photo_px, photo_px)),
			Color(1.1, 1.1, 1.1) if is_hovered() else Color.WHITE)
		return
	var cell := SHEET.find(icon) if baked and not disabled and not selected and (kind == "coral") == (icon == "plus") else -1
	if cell >= 0:
		draw_texture_rect_region(SHEET_PICTURE, Rect2(c - Vector2(r, r) + press, Vector2(s, s)),
			Rect2(cell % 4 * 256, cell / 4 * 256, 256, 256), Color(1.1, 1.1, 1.1) if is_hovered() else Color.WHITE)
		return
	# shadow, rim, disc, rings
	draw_circle(c + Vector2(0, s * 0.05), r * 0.96, Color(0, 0, 0, 0.35))
	var rim := TikiStyle.BAMBOO if kind == "wood" else TikiStyle.CORAL_DARK
	if selected:
		rim = TikiStyle.CORAL
	draw_circle(c + press, r * 0.96, Color(rim, dim))
	var disc := TikiStyle.KOA if kind == "wood" else TikiStyle.CORAL
	if selected:
		disc = TikiStyle.PAPER
	if is_hovered() and not disabled:
		disc = disc.lightened(0.1)
	draw_circle(c + press, r * (0.78 if selected else 0.82), Color(disc, dim))
	for k in 3:
		draw_arc(c + press + Vector2(s * 0.02, -s * 0.015), r * (0.3 + k * 0.17), 0.0, TAU, 32,
			Color(disc.darkened(0.18), 0.6 * dim), max(1.0, s * 0.012), true)
	draw_arc(c + press, r * 0.82, PI * 1.05, PI * 1.6, 16, Color(1, 1, 1, 0.18), max(1.0, s * 0.03), true)
	var ic := icon_colour if kind == "wood" else TikiStyle.PAPER
	if DrinkIcon.TINTS.has(icon):
		ic = Color(DrinkIcon.TINTS[icon])
		if selected:
			ic = ic.darkened(0.14)
	elif selected:
		ic = TikiStyle.CORAL_DARK
	TikiIcon.draw_icon(self, icon, Rect2(c + press - Vector2(r, r) * icon_share, Vector2(r, r) * icon_share * 2.0), Color(ic, dim), 0.1,
		icon_filled)
