class_name IngredientIcon
extends Control
## The small picture of an ingredient beside its line on a drink's card. `text` is the user's own words, only read
## (IngredientMatch); words it does not know leave the place empty. One sheet of pictures, textures/ingredients.png.

static var _sheet: Texture2D
static var _cells := {}

var text := "":
	set(v):
		text = v
		var was := _picture
		_picture = IngredientMatch.find(v)
		if was != _picture:
			queue_redraw()
var _picture := ""


static func make(words: String, px: float) -> IngredientIcon:
	var i := IngredientIcon.new()
	i.custom_minimum_size = Vector2(px, px)
	i.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	i.mouse_filter = Control.MOUSE_FILTER_IGNORE
	i.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	i.text = words
	return i


static func has(picture: String) -> bool:
	if _cells.is_empty():
		for i in IngredientCells.NAMES.size():
			_cells[IngredientCells.NAMES[i]] = i
	return _cells.has(picture)


func _draw() -> void:
	if not has(_picture):
		return
	if _sheet == null:
		_sheet = load("res://textures/ingredients.png")
	var n: int = _cells[_picture]
	var c: int = IngredientCells.CELL
	var side := minf(size.x, size.y)
	draw_texture_rect_region(_sheet, Rect2((size - Vector2(side, side)) * 0.5, Vector2(side, side)),
		Rect2(n % IngredientCells.ACROSS * c, n / IngredientCells.ACROSS * c, c, c))
