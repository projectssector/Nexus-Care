"""Draws the Nexus Care icon (teal disc + eye). Used for the tray, the window and the exe icon."""
from PIL import Image, ImageDraw


def draw(size=256):
    s = size * 4  # supersample for smooth edges
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill="#1aa6ba")
    c = s / 2
    d.ellipse([c - s * .36, c - s * .20, c + s * .36, c + s * .20], fill="white")      # eye
    d.ellipse([c - s * .15, c - s * .15, c + s * .15, c + s * .15], fill="#0e1621")    # iris
    d.ellipse([c - s * .06, c - s * .11, c + s * .02, c - s * .03], fill="white")      # glint
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    draw(256).save("icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
