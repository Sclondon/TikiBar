// Everything solid outside the portholes: sky, sea, islands, reef, fish. Unlit; one picture each. The models' point
// colours are numbers (tools/build_outside.py): red heaves with the sea, green sways, blue when, alpha clear of haze.
// One of the project's two shaders.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D picture : source_color, repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 haze : source_color = vec3(0.0);
uniform vec2 drift = vec2(0.0);      // the picture slides this much a second
uniform float heave = 0.0;           // metres
uniform float pace = 1.0;            // how fast it heaves and sways
uniform float sway = 0.0;            // metres
uniform float along = 1.0;           // sways 1 = round the room (plants), 0 = to and from it (fishes' tails)
// the sea only: its two colours and its foam, read from the picture's red and green
uniform float sea = 0.0;
uniform vec3 low : source_color = vec3(0.0);
uniform vec3 high : source_color = vec3(1.0);
uniform vec3 foam : source_color = vec3(0.0);
// lightning inside the cloud, over one part of the sky
uniform vec3 flash : source_color = vec3(0.0);
uniform vec2 flash_way = vec2(0.0, -1.0);

// the menu card's face (menu_card.gd) wears this shader too, so that it needs no program of its own: over 0 = the camera's
// exposure, and the picture comes out on screen in just the colours it was drawn in
uniform float as_drawn = 0.0;

varying float crest;
varying vec2 way;

void vertex() {
	float t = TIME * pace;
	vec2 p = VERTEX.xz;
	crest = sin(p.x * 0.62 + p.y * 0.35 + t) * 0.5 + sin(p.y * 0.83 - p.x * 0.3 - t * 1.23) * 0.32 + sin((p.x + p.y) * 1.7 + t * 1.9) * 0.18;
	crest *= COLOR.r;
	VERTEX.y += crest * heave;
	way = normalize(p);
	vec2 to = mix(way, vec2(way.y, -way.x), along);
	VERTEX.xz += to * (sin(t * mix(5.0, 1.3, along) + COLOR.b * 6.283) * sway * COLOR.g);
}

void fragment() {
	vec4 a = texture(picture, UV + drift * TIME);
	vec3 c = a.rgb * tint;
	if (sea > 0.5) {
		float b = texture(picture, UV * vec2(1.0, 0.8) - drift.yx * TIME * 0.7 + 0.37).r;
		float r = clamp(a.r * 0.55 + b * 0.55 + crest * 0.28, 0.0, 1.0);
		c = mix(low, high, r) + foam * a.g * clamp(0.25 + crest, 0.0, 1.0);
	}
	c = mix(haze, c, COLOR.a);
	float f = max(dot(way, flash_way), 0.0);
	c += flash * f * f * f * f * (0.35 + a.b * 2.0);
	if (as_drawn > 0.0) {  // undoes the filmic tone curve (white at 1), which would make small print pale
		vec3 k = clamp(c, 0.0, 0.995) * 0.5784 + 0.03333;
		vec3 qa = 0.88 * (1.0 - k);
		vec3 qb = 0.06 - 0.6 * k;
		vec3 qc = 0.002 - 0.06 * k;
		c = (sqrt(max(qb * qb - 4.0 * qa * qc, 0.0)) - qb) / (2.0 * qa) / as_drawn;
	}
	ALBEDO = c;
}
