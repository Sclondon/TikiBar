extends SceneTree
## Draws the buttons that are always on screen into textures/buttons.png (see SHEET in scripts/ui/tiki_button.gd). Run it
## again after changing one of their symbols or the coaster. Needs a window; give this file's full path.
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 400x300 -s C:/.../tools/bake_buttons.gd


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var view := SubViewport.new()
	view.size = Vector2i(1024, 512) * 2
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	for i in TikiButton.SHEET.size():
		var b := TikiButton.make(TikiButton.SHEET[i], 512, "coral" if i == 0 else "wood")
		b.baked = false
		b.position = Vector2(i % 4, i / 4) * 512
		b.size = Vector2(512, 512)
		view.add_child(b)
	await create_timer(0.5).timeout
	await RenderingServer.frame_post_draw
	var img := view.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	img.resize(1024, 512, Image.INTERPOLATE_LANCZOS)
	for y in img.get_height():  # soft edges come out darkened by their own alpha
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			if c.a > 0.0 and c.a < 1.0:
				img.set_pixel(x, y, Color(minf(c.r / c.a, 1.0), minf(c.g / c.a, 1.0), minf(c.b / c.a, 1.0), c.a))
	img.save_png("res://textures/buttons.png")
	quit()
