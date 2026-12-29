class_name DrinkLight
extends Node3D
## What happens round a drink while its card is open: a dark curtain hangs just behind it, and a warm light falls on it.
## The curtain is one see-through black sheet drawn over the finished room, so everything goes dim alike (lamps, lanterns,
## hologram, portholes, the other drinks), in any mood, and no light of the room is changed: closing only fades it out.
## Only materials the room already draws with, so nothing is compiled when a card opens.

const CURTAIN := 20  # drawn after everything see-through in the room (the porthole's veil is 5), before the drink's own glass
const DROP := 0.13  # metres under the drink's foot that stay free of the sheet's lower part

var dim := 0.82  # how dark the room goes: 0 = not at all, 1 = black
var strength := 1.0  # of the light on the drink
var amount := 0.0  # how far along it is, 0..1
## THE one number for "a drink is being shown", eased: 0 = the bar as it is, 1 = the room dark and the drink in its light.
## The curtain already darkens everything seen behind the drink, whatever lights it or glows by itself, so new lights and
## glowing things need nothing. Only a light that reaches the shown drink itself must read this and step back:
## energy * (1.0 - 0.7 * main.light.on).
var on := 0.0

var _curtain := MeshInstance3D.new()
var _shaft := MeshInstance3D.new()
var _lamp := OmniLight3D.new()
var _at := Vector3.ZERO  # the drink's foot, gliding from one drink to the next
var _half := 0.15  # its size, half


func _ready() -> void:
	var black := StandardMaterial3D.new()  # (the same kind as Looks' "veil")
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	black.cull_mode = BaseMaterial3D.CULL_DISABLED
	black.render_priority = CURTAIN
	_curtain.material_override = black
	var rows := []  # (many rows: over two long triangles its picture would bend)
	var v := []
	for i in 13:
		rows.append(Vector3(lerpf(0.07, 0.25, i / 12.0), lerpf(1.0, -0.35, i / 12.0), 0))
		v.append(i / 12.0)
	_shaft.mesh = _sheet(rows, v)
	_shaft.material_override = OutsideScene.light("shaft", Color.BLACK)
	(_shaft.material_override as StandardMaterial3D).render_priority = CURTAIN + 1
	for mi: MeshInstance3D in [_curtain, _shaft]:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
	# a round lamp, not a SpotLight3D: the room has none, and the first would have every material compiled again
	_lamp.light_color = Color("ffdcae")
	_lamp.light_energy = 0.0
	_lamp.omni_range = 1.5
	add_child(_lamp)


## Rows of [half width, height, depth], each with its height on the picture, as one strip.
static func _sheet(rows: Array, v: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in rows.size() - 1:
		for c: Array in [[i, -1], [i, 1], [i + 1, 1], [i, -1], [i + 1, 1], [i + 1, -1]]:
			var p: Vector3 = rows[c[0]]
			st.set_uv(Vector2(0.5 + 0.5 * c[1], v[c[0]]))
			st.add_vertex(Vector3(p.x * c[1], p.y, p.z))
	return st.commit()


## Each frame: `showing` = a drink is off the counter with its card open, standing at `foot` and `half` as wide.
func follow(delta: float, showing: bool, cam: Camera3D, foot: Vector3, half: float) -> void:
	amount = move_toward(amount, 1.0 if showing else 0.0, delta / (0.5 if showing else 0.5))
	if showing:  # (from one open drink straight to another it glides)
		var k := 1.0 if amount < 0.1 else 1.0 - exp(-delta * 7.0)
		_at = _at.lerp(foot, k)
		_half = lerpf(_half, half, k)
	on = smoothstep(0.0, 1.0, amount)
	var s := on
	_curtain.visible = s > 0.0
	_shaft.visible = s > 0.0
	_lamp.light_energy = 2.4 * strength * s
	if s == 0.0:
		return
	var eye := cam.get_camera_transform().orthonormalized()
	var seen := eye.affine_inverse() * _at
	var deep := -seen.z + minf(_half, 0.24)  # behind the drink, but before its neighbours on the counter
	# behind the drink it stands upright to the camera; under the drink it comes forward, and goes on down just behind the
	# menu card (which hangs at 0.72 of the way to the drink), so the counter, the stools and the floor are covered too and
	# the card is not. Every line of sight but the drink's and the card's meets it once.
	var close := -seen.z * 0.8
	var knee := seen.y - DROP
	_curtain.mesh = _sheet([Vector3(6, 5, -deep), Vector3(6, knee, -deep), Vector3(6, knee * close / deep - 0.02, -close), Vector3(6, -5, -close)], [0.0, 0.3, 0.6, 1.0])
	_curtain.global_transform = eye
	(_curtain.material_override as StandardMaterial3D).albedo_color = Color(0.012, 0.008, 0.01, clampf(dim, 0.0, 1.0) * s)
	var out := Vector3(eye.basis.z.x, 0, eye.basis.z.z).normalized()
	_shaft.global_transform = Transform3D(Basis(Vector3.UP.cross(out) * clampf(_half / 0.13, 0.8, 1.5), Vector3.UP, out), _at - out * minf(_half, 0.2) * 0.8)
	(_shaft.material_override as StandardMaterial3D).albedo_color = Color(1.0, 0.72, 0.42, clampf(0.5 * strength, 0.0, 1.0) * s)
	_lamp.global_position = _at + Vector3(0, 0.66, 0) + out * 0.52


## The light on the drink's glass, ice and liquid, whose shaders add up no lamps; `room` = what the room's lamps give them.
func on_drink(room: Color) -> Color:
	return room.lerp(Color(1.32, 1.22, 1.06) * strength, on)
