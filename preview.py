"""A millimeter-scale thickness map and profile, rendered entirely with Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK = "#172E40"
MUTED = "#526879"
TEAL = "#006E70"
RULE = "#CEDADE"
PAPER = "#F8FAFA"
SIDE = 480
LEFT, RIGHT, TOP = 56, 584, 96
PLOT_X, PLOT_Y = 112, 724
PLOT_WIDTH, PLOT_HEIGHT, PAD = 1024, 168, 5
COLORS = (
    (255, 244, 168),
    (113, 212, 175),
    (29, 145, 150),
    (34, 82, 123),
    (22, 28, 63),
)


def thickness_color(fraction: float) -> tuple[int, int, int]:
    """Interpolate from pale yellow (thin) through teal to navy (thick)."""
    position = min(1.0, max(0.0, fraction)) * (len(COLORS) - 1)
    i = min(int(position), len(COLORS) - 2)
    a, b = COLORS[i], COLORS[i + 1]
    t = position - i
    return (
        round(a[0] + t * (b[0] - a[0])),
        round(a[1] + t * (b[1] - a[1])),
        round(a[2] + t * (b[2] - a[2])),
    )


def _profile(values: list[float], maximum: float) -> Image.Image:
    # Supersample only the profile so the two pixel grids stay sharp.
    scale = 3
    w, h = PLOT_WIDTH * scale, PLOT_HEIGHT * scale
    pad = PAD * scale
    plot = Image.new("RGB", (w + 2 * pad, h + 2 * pad), PAPER)
    draw = ImageDraw.Draw(plot)
    for y in (0, h // 2, h):
        draw.line((pad, y + pad, pad + w, y + pad), RULE, scale)
    points = [
        (pad + round(i * w / (len(values) - 1)), pad + h - round(value / maximum * h))
        for i, value in enumerate(values)
    ]
    draw.polygon([(pad, h + pad), *points, (pad + w, pad + h)], "#C6E8E3")
    draw.line(points, TEAL, 3 * scale)
    for x, y in points:
        r = 4 * scale
        draw.ellipse((x - r, y - r, x + r, y + r), TEAL)
    draw.line((pad, h + pad, pad + w, h + pad), INK, 2 * scale)
    return plot.resize(
        (plot.width // scale, plot.height // scale), Image.Resampling.LANCZOS
    )


def write_preview(
    path: Path,
    source: Image.Image,
    heights: list[list[float]],
    width: float,
    minimum: float,
    maximum: float,
) -> None:
    """Use the configured scale even for uniform or low-contrast images."""
    page = Image.new("RGB", (1216, 976), PAPER)
    draw = ImageDraw.Draw(page)
    title = ImageFont.load_default(size=32)
    label = ImageFont.load_default(size=22)
    tick = ImageFont.load_default(size=20)
    span = maximum - minimum
    row = source.height // 2
    heat = Image.new("RGB", source.size)
    heat.putdata(
        [thickness_color((v - minimum) / span) for line in heights for v in line]
    )

    for x, name, size, image in [
        (LEFT, "Grayscale", f"{source.width} x {source.height} px", source),
        (RIGHT, "Thickness (mm)", f"{width:.4g} x {width:.4g} mm", heat),
    ]:
        draw.text((x, 52), name, INK, title, anchor="lm")
        draw.text((x + SIDE, 52), size, MUTED, label, anchor="rm")
        page.paste(image.resize((SIDE, SIDE), Image.Resampling.NEAREST), (x, TOP))
        draw.rectangle((x - 1, TOP - 1, x + SIDE, TOP + SIDE), outline=RULE)
        y = TOP + round((row + 0.5) * SIDE / source.height)
        for start, direction in [(x - 4, -1), (x + SIDE + 4, 1)]:
            end = start + direction * 12
            draw.polygon([(start, y), (end, y - 7), (end, y + 7)], TEAL)

    bar = RIGHT + SIDE + 36
    for i in range(SIDE):
        draw.line(
            (bar, TOP + i, bar + 18, TOP + i), thickness_color(1 - i / (SIDE - 1))
        )
    for i in range(5):
        y = TOP + round(i * (SIDE - 1) / 4)
        draw.text(
            (bar + 31, y), f"{minimum + (4 - i) * span / 4:.4g}", INK, tick, anchor="lm"
        )

    draw.line((LEFT, 618, page.width - LEFT, 618), RULE, 2)
    draw.text((LEFT, 664), f"Cross-section at row {row + 1}", INK, title, anchor="lm")
    draw.text(
        (page.width - LEFT, 664),
        "Thickness in mm   /   Axes scaled independently",
        MUTED,
        label,
        anchor="rm",
    )
    page.paste(_profile(heights[row], maximum), (PLOT_X - PAD, PLOT_Y - PAD))
    for i in range(3):
        y = PLOT_Y + PLOT_HEIGHT * i // 2
        draw.text(
            (PLOT_X - 21, y), f"{maximum * (1 - i / 2):.4g}", MUTED, tick, anchor="rm"
        )
    for i in range(5):
        x = PLOT_X + PLOT_WIDTH * i // 4
        draw.text(
            (x, PLOT_Y + PLOT_HEIGHT + 34),
            f"{width * i / 4:.4g} mm",
            MUTED,
            tick,
            anchor="mm",
        )
    page.save(path, format="PNG")
