class_name BarSound
extends Node
## The jukebox's music, one loop a mood with its quiet ambience already in it. Nothing plays before the first press
## (browsers allow none). Streamed, never handed to the browser whole: a loop unpacked is 27 MB. While the page is hidden
## or the phone locked, the page itself holds the sound and wakes it again (html/head_include in export_presets.cfg).

const FADE := 1.6

var on := true:
	set(v):
		on = v
		_apply()
var _players: Array[AudioStreamPlayer] = []
var _levels: Array[float] = [0.0, 0.0]
var _path := ""
var _now := 0  # which player carries the music that is wanted
var _pressed := false


func _ready() -> void:
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.playback_type = AudioServer.PLAYBACK_TYPE_STREAM
		add_child(p)
		_players.append(p)


## Fades over to this piece.
func play(path: String) -> void:
	_path = path
	_apply()


## The music has arrived.
func again() -> void:
	_apply()


func _input(event: InputEvent) -> void:
	if not _pressed and (event is InputEventScreenTouch or event is InputEventMouseButton or event is InputEventKey) and event.is_pressed():
		_pressed = true
		_apply()


func _apply() -> void:
	if not _pressed or not is_inside_tree():
		return
	if not on or _path == "":
		for i in 2:
			_quiet(i)
		return
	for i in 2:  # already playing it, or it was fading out and is wanted again
		if _players[i].stream and _players[i].stream.resource_path == _path:
			_now = i
			return
	if not ResourceLoader.exists(_path):  # not come yet (Later): `again` when it has
		return
	_now = 0 if _levels[0] <= _levels[1] else 1
	var p := _players[_now]
	p.stream = load(_path)
	(p.stream as AudioStreamOggVorbis).loop = true
	_levels[_now] = 0.0
	p.volume_linear = 0.0
	p.play()


func _quiet(i: int) -> void:
	_players[i].stop()
	_players[i].stream = null
	_levels[i] = 0.0


func _process(delta: float) -> void:
	for i in 2:
		var to := 1.0 if i == _now else 0.0
		if _players[i].stream == null or _levels[i] == to:
			continue
		_levels[i] = move_toward(_levels[i], to, delta / FADE)
		_players[i].volume_linear = sin(_levels[i] * PI / 2)
		if _levels[i] == 0.0:
			_quiet(i)
