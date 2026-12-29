// The carved wood with pictures of its own: the four totems and the jukebox's body, so they stay one kind of material
// for the browser to compile. Ordinary lit wood, plus what its light picture holds (tools/bake_totem_light.py):
// red = the lamps at the foot looking up, green = what glows, blue = that glow falling on the wood round it.
// Both light colours belong to the mood. With `up` and `glow` at nought it is the plain wood.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D wood : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D cuts : hint_roughness_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D light : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform float rough = 0.6;
uniform vec3 up_colour = vec3(1.0, 0.6, 0.3);
uniform float up = 0.0;
uniform vec3 glow_colour = vec3(1.0, 0.42, 0.24);
uniform float glow = 0.0;
uniform float hot = 0.28;      // how far the hottest parts go toward white
uniform float breath = 0.0;   // how far the glow sinks and swells, 0..1

varying float slow;

void vertex() {
	slow = 1.0 + breath * sin(TIME * 0.75 + VERTEX.x * 0.5 + VERTEX.y * 0.35);
}

void fragment() {
	vec3 w = texture(wood, UV).rgb;
	vec3 l = texture(light, UV).rgb;
	ALBEDO = w;
	NORMAL_MAP = texture(cuts, UV).rgb;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
	float g = glow * slow;
	// the hottest parts go toward white, as a lamp's own light does; the light on the wood never does
	vec3 core = mix(glow_colour, vec3(1.0), hot * l.g * l.g) * l.g * 1.7;
	EMISSION = w * (up_colour * (l.r * l.r * up) + glow_colour * (l.b * l.b * g * 3.0)) + core * g;
}
