// The jukebox's holograms, all of them: see-through, glowing, brightest where a surface turns away from you, with
// fine bands of light climbing it. `show` 0..1 draws it up from the projector. One of the project's two shaders.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 body : source_color = vec3(0.2, 0.7, 1.0);
uniform vec3 edge : source_color = vec3(0.8, 0.95, 1.0);
uniform float power = 1.0;
uniform float show = 1.0;
uniform float foot = 0.0;    // world height of the projector
uniform float tall = 0.8;
uniform float marks = 0.0;   // how much of the picture's own light and dark shows (the macaw's feathers)
uniform sampler2D picture : source_color, hint_default_white, filter_linear_mipmap;

varying float high;

void vertex() {
	high = ((MODEL_MATRIX * vec4(VERTEX, 1.0)).y - foot) / tall;
}

void fragment() {
	float rim = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	rim = rim * rim;
	float bands = 0.8 + 0.2 * sin(high * 210.0 - TIME * 7.0);
	float sweep = fract(high * 0.7 - TIME * 0.16);
	float glow = (0.26 + 1.2 * rim) * bands + 0.35 * smoothstep(0.93, 1.0, sweep) * (0.4 + rim);
	vec3 c = mix(body, edge, clamp(rim * 1.3 - 0.15, 0.0, 1.0));
	vec3 ink = texture(picture, UV).rgb;
	float light = max(ink.r, max(ink.g, ink.b));
	c = mix(c, ink, marks * 0.25);
	glow *= mix(1.0, 0.45 + 1.1 * light, marks);
	float line = show * 1.6 - 0.3;             // the height it is drawn up to
	float there = 1.0 - smoothstep(line, line + 0.05, high);
	glow = (glow + 1.6 * smoothstep(line - 0.09, line, high) * step(show, 0.99)) * there * power;
	ALBEDO = c * glow;
	ALPHA = clamp(0.3 + glow * 0.5, 0.0, 0.85) * there;  // it also dims what is behind, or bright straw would drown it
}
