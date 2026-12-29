extends SceneTree
## Makes the web build's second file, index.later.pck, from Later.THINGS (scripts/later.gd). Run after the export:
##   godot --headless --path . -s res://tools/pack_later.gd -- <full path of build/index.later.pck>
## Stops with 1 if something on the list is not left out of the first file (export_presets.cfg), or it would be sent twice.

func _initialize() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var things: Array = (load("res://scripts/later.gd") as GDScript).get_script_constant_map()["THINGS"]
	var cfg := ConfigFile.new()
	cfg.load("res://export_presets.cfg")
	var left_out := str(cfg.get_value("preset.0", "exclude_filter")).split(", ")
	var p := PCKPacker.new()
	var bad := p.pck_start(out) != OK
	var total := 0
	for t: String in things:
		if not t.trim_prefix("res://") in left_out:
			print("NOT LEFT OUT of the first file: ", t)
			bad = true
		if FileAccess.file_exists(t + ".import"):
			var imp := ConfigFile.new()
			imp.load(t + ".import")
			var made: String = imp.get_value("remap", "path")
			bad = p.add_file(t + ".import", t + ".import") != OK or p.add_file(made, made) != OK or bad
			total += FileAccess.get_file_as_bytes(made).size()
		else:
			bad = p.add_file(t, t) != OK or bad
			total += FileAccess.get_file_as_bytes(t).size()
	bad = p.flush() != OK or bad
	print("LATER %s: %d things, %.2f MB" % ["FAILED" if bad else "made", things.size(), total / 1048576.0])
	quit(1 if bad else 0)
