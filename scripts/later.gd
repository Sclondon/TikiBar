class_name Later
extends Node
## What nobody can see or hear as the bar opens comes in a second file, so the first is smaller: all the music (nothing plays
## before the first press) and the views and holograms of every mood but the first. The page fetches it while the engine
## starts and says when it is there (web/shell.html); tools/pack_later.gd makes it. Everywhere but in a web export the
## things are simply there.

signal came

const FILE := "/later.pck"  # where the page puts it
const THINGS := ["res://sounds/sunset.ogg", "res://sounds/storm.ogg", "res://sounds/deep.ogg",
	"res://models/outside_reef.glb", "res://models/holo_jelly.glb", "res://models/holo_octopus.glb", "res://models/fish_a.res",
	"res://models/fish_b.res", "res://textures/fish.png", "res://textures/sky_storm.png", "res://textures/sky_reef.png",
	"res://textures/rain_glass.png", "res://textures/rain_fall.png"]  # the same list is left out in export_presets.cfg

## What web/shell.html does, for a page that does not know of the file (its `engine` is the page's own).
const ASK := """(function get() {
	fetch('index.later.pck').then(function (r) { return r.ok ? r.arrayBuffer() : Promise.reject(r.status); }).then(function (bytes) {
		engine.copyToFS('/later.pck', bytes);
		window.tikiBarLaterHere = true;
		window.tikiBarLater();
	}).catch(function () { setTimeout(get, 4000); });
})();"""

static var here := false

var _callback: JavaScriptObject


func _ready() -> void:
	here = ResourceLoader.exists(THINGS[0])
	if here or not OS.has_feature("web"):
		return
	_callback = JavaScriptBridge.create_callback(_take)
	JavaScriptBridge.get_interface("window").tikiBarLater = _callback
	if JavaScriptBridge.eval("!!window.tikiBarLaterHere", true):
		_take([])
	elif not JavaScriptBridge.eval("!!window.tikiBarLaterAsked", true):  # a page from before there was one, kept by the browser
		JavaScriptBridge.eval(ASK, true)


func _take(_args: Array) -> void:
	if here:
		return
	ProjectSettings.load_resource_pack(FILE, false)
	here = ResourceLoader.exists(THINGS[0])
	if here:
		came.emit()
