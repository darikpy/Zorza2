export function getSeconds(timeStr) {
    const [h, m] = timeStr.split(':').map(Number);
    return h * 3600 + m * 60;
}

export function formatMinSec(totalSeconds) {
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
}

// Returns a deterministic HSL color for a subject abbreviation.
// Hue range 70–320° avoids --danger (red ~2°) and --warning (yellow ~42°).
// If a custom color is stored in localStorage under 'subjectColor_<short>', it takes priority.
export function subjectColor(subjectShort, seed = 2) {
    const custom = localStorage.getItem('subjectColor_' + subjectShort);
    if (custom) return custom;

    let h = seed;
    const s = subjectShort || '';

    for (let i = 0; i < s.length; i++) {
        h = (Math.imul(31, h) + s.charCodeAt(i)) | 0;
    }

    const goldenRatioConjugate = 0.618033988749895;
    let hueFraction = (Math.abs(h) * goldenRatioConjugate) % 1;

    const minHue = 70;
    const maxHue = 320;
    const hue = Math.floor(minHue + hueFraction * (maxHue - minHue));

    const saturationOptions = [50, 65, 80];
    const saturation = saturationOptions[Math.abs(h >> 4) % saturationOptions.length];

    const lightnessOptions = [45, 55, 65];
    const lightness = lightnessOptions[Math.abs(h >> 8) % lightnessOptions.length];

    return `hsl(${hue}, ${saturation}%, ${lightness}%)`;
}

// Converts hsl(...) string or hex string to a #rrggbb hex value for <input type="color">.
export function colorToHex(color) {
    if (!color) return '#4da8dc';
    if (color.startsWith('#')) return color;
    const match = color.match(/hsl\(\s*(\d+)\s*,\s*(\d+)%\s*,\s*(\d+)%\s*\)/);
    if (!match) return '#4da8dc';
    let h = parseInt(match[1]) / 360;
    const s = parseInt(match[2]) / 100;
    const l = parseInt(match[3]) / 100;
    let r, g, b;
    if (s === 0) {
        r = g = b = l;
    } else {
        const hue2rgb = (p, q, t) => {
            if (t < 0) t += 1;
            if (t > 1) t -= 1;
            if (t < 1 / 6) return p + (q - p) * 6 * t;
            if (t < 1 / 2) return q;
            if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
            return p;
        };
        const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
        const p = 2 * l - q;
        r = hue2rgb(p, q, h + 1 / 3);
        g = hue2rgb(p, q, h);
        b = hue2rgb(p, q, h - 1 / 3);
    }
    const toHex = x => Math.round(x * 255).toString(16).padStart(2, '0');
    return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}