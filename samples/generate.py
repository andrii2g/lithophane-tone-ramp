"""Regenerate the four bundled 48 x 48 grayscale PNGs with Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw


def silhouette() -> Image.Image:
    """An asymmetric scene for spotting flipped or mirrored panels."""
    image = Image.new("L", (48, 48), 210)
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, 16, 16), fill=255)
    for x, y in [(22, 8), (31, 4), (39, 11)]:
        draw.line([(x - 2, y), (x, y + 1), (x + 2, y)], fill=55)
    draw.polygon(
        [(0, 24), (10, 18), (23, 26), (41, 16), (47, 19), (47, 32), (0, 32)], 158
    )
    draw.polygon([(0, 22), (17, 29), (27, 31), (47, 23), (47, 33), (0, 33)], 105)
    draw.rectangle((0, 32, 47, 47), 178)
    for y, x, length in [(33, 2, 9), (36, 8, 4), (39, 5, 11), (43, 1, 8), (46, 7, 5)]:
        draw.line((x, y, x + length, y), 242)
    draw.line((29, 11, 29, 36), 18)
    draw.polygon([(27, 14), (27, 33), (14, 33)], 255)
    draw.polygon([(31, 18), (31, 33), (40, 33)], 45)
    draw.polygon([(12, 35), (43, 35), (37, 39), (18, 39)], 0)
    draw.line((20, 41, 36, 41), 89)
    draw.line((24, 44, 31, 44), 134)
    return image


def main() -> None:
    folder = Path(__file__).parent
    for name, values in {
        "ramp": [85 * (x // 12) for x in range(48)] * 48,
        "gradient": [round(255 * x / 47) for x in range(48)] * 48,
        "checkerboard": [255 * ((x + y) % 2) for y in range(48) for x in range(48)],
    }.items():
        Image.frombytes("L", (48, 48), bytes(values)).save(folder / f"{name}.png")
    silhouette().save(folder / "silhouette.png")


if __name__ == "__main__":
    main()
