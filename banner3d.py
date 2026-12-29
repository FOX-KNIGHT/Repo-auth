"""Profile banner: a 3D scene as a self-contained animated SVG. Scene and colours change every month."""
import html, math

PALETTES = [  # background, far lines, near lines, accent, text
    ("#0b0f2a", "#3d48a8", "#8e9cff", "#ffc46b", "#eef0ff"),
    ("#0d1f1c", "#1f6f63", "#6fe0c4", "#ff9d7a", "#effffa"),
    ("#1c0f24", "#6b3a8f", "#d69bff", "#7fe3ff", "#fbf0ff"),
    ("#f4f1ea", "#9aa3c7", "#2f3f9e", "#c8461f", "#171c3a"),
]


def screen(x, y, z):
    """Perspective: a larger z is farther away, so smaller and nearer the horizon."""
    s = 1 / (1 + 1.6 * z)
    return 600 + x * 600 * s, 170 + 220 * s - y * 150 * s


def animate(attr, values, dur="8s"):
    return f'<animate attributeName="{attr}" dur="{dur}" repeatCount="indefinite" values="{";".join(values)}"/>'


def label(x, y, text, colour, inner=""):
    return (f'<text x="{x:.0f}" y="{y:.0f}" fill="{colour}" font-size="15" text-anchor="middle">'
            f'{html.escape(text[:20])}{inner}</text>')


def terrain(projects, bg, far, near, accent):
    peaks = [((i - (len(projects) - 1) / 2) * 0.42, 0.62 if i % 2 else 0.34, 1.0 - i * 0.08, p)
             for i, p in enumerate(projects)]

    def height(x, z, phase):
        h = 0.07 * math.sin(6 * x + phase) * math.cos(8 * z + phase)
        for px, pz, size, _ in peaks:
            d = math.hypot(x - px, z - pz)
            h += size * math.exp(-40 * d * d) + 0.05 * math.sin(30 * d - 2 * phase) * math.exp(-5 * d)
        return h

    out = ""
    for row in range(15, -1, -1):  # far to near, so near ridges hide far ones
        z = row / 15
        half = 1.04 * (1 + 1.6 * z)
        frames = []
        for f in range(13):
            phase = 2 * math.pi * f / 12
            points = [screen(x, height(x, z, phase), z) for x in (-half + 2 * half * c / 71 for c in range(72))]
            line = " ".join(f"{a:.0f},{b:.0f}" for a, b in points)
            frames.append(f"{line} {points[-1][0]:.0f},420 {points[0][0]:.0f},420")
        out += (f'<polyline points="{frames[0]}" fill="{bg}" stroke="{near if z < 0.5 else far}" stroke-width="1.5">'
                f'{animate("points", frames)}</polyline>')
    for px, pz, size, name in peaks:
        x, y = screen(px, size, pz)
        out += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="{accent}"/>' + label(x, y - 14, name, accent)
    return out


def sphere(projects, bg, far, near, accent):
    total, out = 90, ""
    marked = {int((i + 0.5) * total / len(projects)): p for i, p in enumerate(projects)}
    for i in range(total):
        up = 1 - 2 * (i + 0.5) / total
        ring = math.sqrt(1 - up * up)
        xs, ys, sizes = [], [], []
        for f in range(25):
            angle = i * 2.39996 + 2 * math.pi * f / 24
            s = 3 / (3 + ring * math.sin(angle))
            xs.append(f"{880 + ring * math.cos(angle) * 140 * s:.0f}")
            ys.append(f"{190 - up * 135 * s:.0f}")
            sizes.append(f"{(5 if i in marked else 2) * s:.1f}")
        moves = animate("cx", xs, "16s") + animate("cy", ys, "16s") + animate("r", sizes, "16s")
        out += f'<circle cx="{xs[0]}" cy="{ys[0]}" r="{sizes[0]}" fill="{accent if i in marked else near}">{moves}</circle>'
        if i in marked:
            out += (f'<text x="{xs[0]}" y="{ys[0]}" dy="-10" fill="{accent}" font-size="15" text-anchor="middle">'
                    f'{html.escape(marked[i][:20])}{animate("x", xs, "16s")}{animate("y", ys, "16s")}</text>')
    return out
