shader_type spatial;
// Clear glass for the drinks. StandardMaterial3D cannot do this: glass is nearly nothing face on and bright and solid at
// its edges, so how much shows must depend on the angle it is seen from. No lights are summed (it reads one painted
// picture of the room), so it costs a phone less than the lit see-through material it replaced.
// UV.x = how thick the glass is there (0 a wall, 1 a solid base or stem). COLOR = the drink's colour, caught in the base.
render_mode unshaded, cull_back, depth_draw_never, blend_mix, shadows_disabled;

uniform sampler2D shine : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 lamp = vec3(1.0);  // the lamps' light just now
uniform vec3 back = vec3(0.0);  // the counter's backlight, coming up through the foot and round the edges

vec3 room(vec3 way) {
	float m = 2.0 * sqrt(way.x * way.x + way.y * way.y + (way.z + 1.0) * (way.z + 1.0)) + 0.001;
	return texture(shine, vec2(way.x, -way.y) / m * 0.985 + 0.5).rgb;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float facing = clamp(dot(n, v), 0.0, 1.0);
	float edge = pow(1.0 - facing, 2.6);
	float thick = clamp(UV.x, 0.0, 1.0);
	vec3 off = room(reflect(-v, n));
	float glint = smoothstep(0.35, 0.95, dot(off, vec3(0.4, 0.4, 0.2)));
	// a thick piece bends the room behind it, upside down
	vec3 bent = refract(-v, n, 0.66);
	vec3 through = room(normalize(vec3(-bent.x * 2.2, -bent.y * 2.2, 0.42)));
	through = mix(through, COLOR.rgb * (0.35 + dot(through, vec3(0.6))), 0.42);
	// and each cut face turns it lighter or darker
	float tilt = dot(n, vec3(-0.62, 0.70, 0.35));
	through *= mix(0.45, 2.1, smoothstep(-0.15, 0.75, tilt));
	float solid = thick * (0.36 + 0.42 * edge);
	float wall = 0.045 + 0.40 * edge;
	vec3 glow = off * (0.16 + 1.15 * edge) + vec3(glint) * vec3(1.0, 0.93, 0.8) * (0.42 + 0.3 * edge);
	vec3 lit = back * (0.015 + 0.75 * edge + thick * (0.34 + 0.5 * edge));
	glow += lit;
	vec3 sum = glow + through * solid * 1.25 + vec3(0.42, 0.50, 0.47) * wall * 0.45;
	float a = clamp(max(max(glow.r, glow.g), glow.b) * 0.62 + solid + wall, 0.03, 0.96);
	ALBEDO = sum / a * lamp;
	ALPHA = a;
}
