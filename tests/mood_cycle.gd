extends SceneTree
## Goes round every mood again and again with the music on, once calmly and once by hurried taps, and prints what the
## game holds after each round: nothing should grow. Ends "CYCLE ok" or "CYCLE BAD".
##   godot --path . --audio-driver Dummy --position 400,1500 --resolution 390x844 -s res://tests/mood_cycle.gd -- <an empty folder>

var main: Node
var bad := 0


func _initialize() -> void:
	_run.call_deferred()


func _held() -> Array:
	return [Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT),
		Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT), Performance.get_monitor(Performance.OBJECT_COUNT),
		roundi(Performance.get_monitor(Performance.MEMORY_STATIC) / 1e4) / 100.0, roundi(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e4) / 100.0]


func _run() -> void:
	main = (load("res://main.tscn") as PackedScene).instantiate()
	main.moods.keep_in = ""
	main.book.dir = OS.get_cmdline_user_args()[0]
	root.add_child(main)
	var press := InputEventMouseButton.new()
	press.pressed = true
	press.position = Vector2(5, 5)
	Input.parse_input_event(press)
	await create_timer(3.0).timeout
	var rounds := []
	for r in 5:
		for i in 3:
			if r == 3:  # hurried: far quicker than a change takes, ending where it began
				for q in 4:
					main.moods.next()
					await create_timer(0.23).timeout
			else:
				main.moods.next()
			await create_timer(2.6).timeout
			var p: Array = main.moods.sound._players.filter(func(x): return x.playing)
			if p.size() != 1 or p[0].stream.resource_path != main.moods.mood.music or main.moods._shown != main.moods.mood.id \
					or main.moods._veil != 0.0 or not is_equal_approx(p[0].volume_linear, 1.0):
				bad += 1
				print("BAD after a change: ", main.moods.mood.id, " ", p.size(), " ", main.moods._veil)
		rounds.append(_held())
		print("ROUND %d nodes, orphans, resources, objects, MB, video MB: %s" % [r, rounds.back()])
	if rounds[4][0] != rounds[1][0] or rounds[4][2] > rounds[1][2] or rounds[4][4] > rounds[1][4] + 1.0 or rounds[4][5] > rounds[1][5] + 1.0:
		bad += 1
	main.moods.toggle_sound()
	await create_timer(0.2).timeout
	if main.moods.sound._players.any(func(x): return x.playing):
		bad += 1
	print("CYCLE ok" if bad == 0 else "CYCLE BAD")
	quit(1 if bad else 0)
