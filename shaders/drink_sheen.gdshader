shader_type spatial;
// Everything about a drink that is not glass, glazed mug or fruit, in one material and so one draw for many drinks: the
// drink itself, slush, ice, polished metal, paper and plastic. Like drink_glass it reads the painted room instead of
// summing the lamps: metal has something to reflect, and a drink lets light through, neither of which
// StandardMaterial3D gives here. UV.x says what a corner is (see tools/build_classics.py), COLOR its colour.
render_mode unshaded, cull_back;

uniform sampler2D shine : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 lamp = vec3(1.0);
uniform vec3 back = vec3(0.0);  // the counter's backlight: it shines up through whatever lets light through
varying vec3 spot;

vec3 room(vec3 way) {
	float m = 2.0 * sqrt(way.x * way.x + way.y * way.y + (way.z + 1.0) * (way.z + 1.0)) + 0.001;
	return texture(shine, vec2(way.x, -way.y) / m * 0.985 + 0.5).rgb;
}

float speck(vec3 p) {
	p = fract(floor(p) * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	spot = VERTEX;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float facing = clamp(dot(n, v), 0.0, 1.0);
	float edge = pow(1.0 - facing, 3.0);
	vec3 off = room(reflect(-v, n));
	float glint = smoothstep(0.35, 0.95, dot(off, vec3(0.4, 0.4, 0.2)));
	float up = 0.5 + 0.5 * (INV_VIEW_MATRIX * vec4(n, 0.0)).y;
	int kind = int(UV.x + 0.5);
	float h = 1.0 - UV.y;
	vec3 c = COLOR.rgb;
	vec3 o;
	if (kind == 0) {  // the drink: light comes through its edges and its foot
		if (h <= 1.0) {
			vec3 deep = c * c * 0.15 + c * 0.66;
			o = mix(deep, c * 1.12, clamp(0.25 + 0.55 * pow(1.0 - facing, 1.4) + 0.30 * (1.0 - h), 0.0, 1.0)) + c * 0.10;
		} else {
			float ring = h - 1.0;
			o = c * mix(1.06, 0.82, smoothstep(0.25, 0.88, ring)) + c * 0.45 * smoothstep(0.90, 0.99, ring);
			o += off * (0.05 + 0.75 * edge) + vec3(glint * 0.22);
		}
	} else if (kind == 1) {  // slush
		float g = speck(spot * 900.0);
		// lit through: white where it stands up to the light, the drink's own colour gathering in the folds and the depth
		vec3 frost = mix(c, vec3(1.0), 0.50);
		o = mix(c * 1.02 + 0.06 * frost, frost * 1.14, clamp(0.30 + 0.75 * (up - 0.35) + 0.10 * (g - 0.5), 0.0, 1.0));
		o += frost * edge * 0.22 + vec3(step(0.972, g) * 0.30);
	} else if (kind == 2) {  // ice: v = how far it stands out of the drink
		vec3 bent = refract(-v, n, 0.76);
		vec3 through = room(normalize(vec3(-bent.x * 2.0, -bent.y * 2.0, 0.5)));
		vec3 pale = mix(c * 1.1, vec3(0.84, 0.95, 1.0), 0.22 + 0.30 * clamp(h, 0.0, 1.0));
		o = pale * (0.48 + 0.36 * up + dot(through, vec3(0.30))) + c * 0.12 + off * (0.12 + 0.75 * edge) + vec3(glint * 0.5);
	} else if (kind == 3) {  // one clear block
		vec3 bent = refract(-v, n, 0.76);
		vec3 through = room(normalize(vec3(-bent.x * 2.0, -bent.y * 2.0, 0.5)));
		o = mix(c * 0.85, vec3(0.86, 0.93, 0.96), 0.16 + 0.25 * up * clamp(h, 0.0, 1.0)) * (0.60 + dot(through, vec3(0.42))) + off * (0.18 + 0.8 * edge) + vec3(glint * 0.6);
	} else if (kind == 4) {  // metal
		o = c * (off * 1.35 + vec3(0.10) + 0.16 * up) + vec3(glint * 0.30);
	} else if (kind == 7) {  // crushed: every splinter catches the light in its own way
		float high = floor(h) / 8.0;
		float own = fract(h);
		vec3 frost = mix(c, vec3(0.93, 0.98, 1.0), 0.30 + 0.42 * high);
		vec3 deep = c * (0.62 + 0.35 * high);
		o = mix(deep, frost * 1.12, clamp(0.18 + 0.55 * up * high + 0.62 * own, 0.0, 1.0));
		o += off * (0.10 + 0.5 * edge) + vec3(smoothstep(0.90, 1.0, sin(own * 61.0 + (n.x * 1.3 + n.y) * 7.0)) * (0.25 + 0.45 * high));
	} else {  // paper and wood, or plastic
		o = c * (0.62 + 0.40 * up + 0.14 * facing);
		if (kind == 6) {
			o += off * (0.08 + 0.55 * edge) + vec3(glint * 0.35);
		}
	}
	o *= lamp;
	// how much of the backlight gets through, and the colour it comes out in: the drink's own, so that a dark one glows
	// deep and a pale one nearly white; the light's colour only leans on it
	float power = max(back.r, max(back.g, back.b));
	vec3 hue = mix(back, vec3(power), 0.55);
	vec3 rich = c / max(max(c.r, max(c.g, c.b)), 0.06);
	rich *= 0.35 + 0.65 * rich;
	if (kind == 0) {
		float foot = clamp(1.0 - h, 0.0, 1.0);
		o *= 1.0 - 0.30 * min(power, 1.0) * (1.0 - foot);
		o += hue * rich * (0.20 + 0.34 * dot(c, vec3(0.3, 0.5, 0.2))) * (h <= 1.0 ? 0.25 + 1.9 * foot * foot + 0.5 * edge : 0.55);
	} else if (kind == 1 || kind == 7) {
		o += hue * mix(rich, vec3(1.0), 0.22) * 0.20 * (1.15 - 0.5 * up);
	} else if (kind == 2 || kind == 3) {
		o += hue * mix(rich, vec3(1.0), 0.30) * (0.12 + 0.42 * edge) * (1.2 - 0.5 * up);
	} else {  // metal, paper: it only catches their edges
		o += back * (0.05 + 0.55 * edge) * (1.25 - 0.8 * up);
	}
	ALBEDO = o;
}
