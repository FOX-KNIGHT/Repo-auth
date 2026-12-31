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
    projects = projects or ["projects"]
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


def city(projects, bg, far, near, accent):
    spots = {(1 + i % 2, round((i - (len(projects) - 1) / 2) * 3)): (p, 1.0 - i * 0.1) for i, p in enumerate(projects)}
    out, labels = "", ""
    for row in range(4, 0, -1):
        for col in range(-7, 8):
            name, h = spots.get((row, col), ("", 0.1 + 0.2 * abs(math.sin(col * 1.7 + row * 2.3))))
            z, x = row * 0.2, col * 0.17
            fronts, tops = [], []
            for f in range(9):
                y = h * (1 + 0.1 * math.sin(2 * math.pi * f / 8 + col + row))
                front = [screen(x - 0.06, 0, z), screen(x + 0.06, 0, z), screen(x + 0.06, y, z), screen(x - 0.06, y, z)]
                top = [front[3], front[2], screen(x + 0.06, y, z + 0.1), screen(x - 0.06, y, z + 0.1)]
                fronts.append(" ".join(f"{a:.0f},{b:.0f}" for a, b in front))
                tops.append(" ".join(f"{a:.0f},{b:.0f}" for a, b in top))
            edge = accent if name else (near if row < 2 else far)
            for frames, fill in ((fronts, bg), (tops, edge)):
                out += (f'<polygon points="{frames[0]}" fill="{fill}" stroke="{edge}">'
                        f'{animate("points", frames)}</polygon>')
            if name:
                a, b = screen(x, h * 1.1, z)
                labels += label(a, b - 16, name, accent)
    return out + labels


def tunnel(projects, bg, far, near, accent):
    projects = projects or ["projects"]
    out = ""
    for i in range(14):
        rx, ry, opacity = [], [], []
        for f in range(25):
            depth = (i / 14 - f / 24) % 1  # 1 is farthest; rings fly toward the viewer
            s = 1 / (0.12 + depth * 1.6)
            rx.append(f"{70 * s:.0f}")
            ry.append(f"{22 * s:.0f}")
            opacity.append(f"{(1 - depth) * min(1, depth * 6):.2f}")
        out += (f'<ellipse cx="880" cy="200" rx="{rx[0]}" ry="{ry[0]}" fill="none" stroke="{near if i % 2 else far}" '
                f'stroke-width="2" stroke-opacity="{opacity[0]}">{animate("rx", rx, "10s")}'
                f'{animate("ry", ry, "10s")}{animate("stroke-opacity", opacity, "10s")}</ellipse>')
    for i, name in enumerate(projects):
        angle = 2 * math.pi * i / len(projects) - math.pi / 2
        x, y = 880 + 230 * math.cos(angle), 195 + 115 * math.sin(angle)
        out += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="{accent}"/>' + label(x, y - 12, name, accent)
    return out


def helix(projects, bg, far, near, accent):
    projects = projects or ["projects"]
    out, count = "", 44
    marked = {int((i + 0.5) * count / len(projects)): p for i, p in enumerate(projects)}
    for i in range(count):
        x = 420 + i * 17
        for strand, colour in ((0, far), (math.pi, near)):
            ys, sizes = [], []
            for f in range(17):
                angle = i * 0.32 + strand + 2 * math.pi * f / 16
                ys.append(f"{235 + 70 * math.sin(angle):.0f}")
                sizes.append(f"{3.4 + 1.6 * math.cos(angle):.1f}")
            out += (f'<circle cx="{x}" cy="{ys[0]}" r="{sizes[0]}" fill="{colour}">'
                    f'{animate("cy", ys, "6s")}{animate("r", sizes, "6s")}</circle>')
        if i in marked:
            out += f'<circle cx="{x}" cy="235" r="5" fill="{accent}"/>' + label(x, 340, marked[i], accent)
    return out


SCENES = (terrain, sphere, city, tunnel, helix)


def render(name, tagline, projects, month):
    bg, far, near, accent, ink = PALETTES[month % len(PALETTES)]
    scene = SCENES[month % len(SCENES)](projects or ["projects"], bg, far, near, accent)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 360" role="img" aria-label="{html.escape(name)}">'
            f'<clipPath id="c"><rect width="1200" height="360" rx="18"/></clipPath>'
            f'<g clip-path="url(#c)" font-family="Segoe UI, Helvetica, Arial, sans-serif">'
            f'<rect width="1200" height="360" fill="{bg}"/>{scene}'
            f'<text x="56" y="82" fill="{ink}" font-size="56" font-weight="700">{html.escape(name)}</text>'
            f'<text x="58" y="120" fill="{ink}" opacity="0.75" font-size="22">{html.escape(tagline)}</text></g></svg>')
