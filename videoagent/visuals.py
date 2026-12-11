"""Draw one still per scene with Pillow. Add a layout here and in storyboard.LAYOUTS."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .storyboard import ASPECTS

PALETTES = {  # background top, background bottom, text, muted, accent, card
    "midnight": ("#0f1226", "#1d1f45", "#f4f5ff", "#a9aed6", "#7c8cff", "#272a58"),
    "paper": ("#faf6ee", "#f0e8d8", "#232019", "#6d6556", "#c2502e", "#ffffff"),
    "forest": ("#0c201a", "#143529", "#eef7f1", "#9fc2b1", "#4fd19a", "#1d4636"),
}
FONTS = {
    False: ["DejaVuSans.ttf", "arial.ttf", "Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf"],
    True: ["DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf",
           "/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
}


def font(size, bold=False):
    for name in FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        while draw.textlength(word, font=f) > width and len(word) > 1:  # very long token
            cut = len(word) - 1
            while cut > 1 and draw.textlength(word[:cut], font=f) > width:
                cut -= 1
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:cut])
            word = word[cut:]
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=f) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def fit(draw, text, size, width, height, bold=False):
    """Largest font (up to size) whose wrapped text fits the box."""
    while True:
        f = font(size, bold)
        lines = wrap(draw, text, f, width)
        step = int(size * 1.25)
        if step * len(lines) <= height or size <= 18:
            return f, lines, step
        size -= 4


def text_block(draw, xy, text, size, width, height, fill, bold=False, center=False):
    f, lines, step = fit(draw, text, size, width, height, bold)
    x, y = xy
    for line in lines:
        offset = (width - draw.textlength(line, font=f)) / 2 if center else 0
        draw.text((x + offset, y), line, font=f, fill=fill)
        y += step
    return y


def draw_scene(scene, board, index, out):
    W, H = ASPECTS[board["aspect"]]
    top, bottom, fg, muted, accent, card = PALETTES[board["theme"]]
    ramp = Image.linear_gradient("L").resize((W, H))
    img = Image.composite(Image.new("RGB", (W, H), bottom), Image.new("RGB", (W, H), top), ramp)
    d = ImageDraw.Draw(img)
    u = min(W, H) / 1080  # scale unit
    m = int(110 * u)      # margin
    cw = W - 2 * m        # content width
    layout, heading, points = scene["layout"], scene["heading"], scene["points"]
    total = len(board["scenes"])

    if layout == "title":
        y = int(H * 0.30)
        d.rounded_rectangle([W / 2 - 80 * u, y - 70 * u, W / 2 + 80 * u, y - 56 * u],
                            radius=7 * u, fill=accent)
        y = text_block(d, (m, y), heading or board["title"], int(112 * u), cw,
                       int(H * 0.34), fg, bold=True, center=True)
        if points:
            text_block(d, (m, y + int(40 * u)), points[0], int(48 * u), cw,
                       int(H * 0.2), muted, center=True)
    else:
        y = text_block(d, (m, m), heading, int(72 * u), cw, int(H * 0.22), fg, bold=True)
        d.rounded_rectangle([m, y + 14 * u, m + 120 * u, y + 26 * u], radius=6 * u, fill=accent)
        y += int(90 * u)
        room = H - y - m
        if layout == "stat":
            figure = points[0] if points else heading
            size = int(260 * u)
            while size > 100 * u and d.textlength(figure, font=font(size, True)) > cw:
                size -= 4  # keep a short figure on one line
            end = text_block(d, (m, y + room * 0.08), figure, size, cw,
                             int(room * 0.6), accent, bold=True, center=True)
            if len(points) > 1:
                text_block(d, (m, end + int(20 * u)), points[1], int(52 * u), cw,
                           H - end - m, muted, center=True)
        elif layout == "quote":
            quote = points[0] if points else heading
            f, lines, step = fit(d, f"“{quote}”", int(76 * u), cw - int(60 * u),
                                 int(room * 0.65))
            y += max(0, (room - step * len(lines)) * 0.3)
            d.rectangle([m, y, m + 14 * u, y + step * len(lines)], fill=accent)
            end = text_block(d, (m + 60 * u, y), f"“{quote}”", int(76 * u),
                             cw - int(60 * u), int(room * 0.65), fg)
            if len(points) > 1:
                text_block(d, (m + 60 * u, end + 30 * u), f"— {points[1]}", int(42 * u),
                           cw - int(60 * u), int(room * 0.2), muted)
        elif points:  # bullets and steps share the card list
            gap = int(28 * u)
            ch = min(int((220 if H > W else 180) * u),
                     (room - gap * (len(points) - 1)) // len(points))
            y += max(0, (room - len(points) * (ch + gap) + gap) // 2)
            for i, p in enumerate(points):
                cy = y + i * (ch + gap)
                d.rounded_rectangle([m, cy, W - m, cy + ch], radius=24 * u, fill=card)
                mid, bx = cy + ch / 2, m + 68 * u
                if layout == "steps":
                    d.ellipse([bx - 34 * u, mid - 34 * u, bx + 34 * u, mid + 34 * u], fill=accent)
                    d.text((bx, mid), str(i + 1), font=font(int(36 * u), True), fill=card,
                           anchor="mm")
                else:
                    d.ellipse([bx - 13 * u, mid - 13 * u, bx + 13 * u, mid + 13 * u], fill=accent)
                tx, tw = m + int(135 * u), cw - int(170 * u)
                f, lines, step = fit(d, p, int(56 * u), tw, ch - int(20 * u))
                ty = mid - step * len(lines) / 2
                for line in lines:
                    d.text((tx, ty + step / 2), line, font=f, fill=fg, anchor="lm")
                    ty += step

    d.rectangle([0, H - 12 * u, W * (index + 1) / total, H], fill=accent)
    d.text((W - m, H - 50 * u), f"{index + 1} / {total}", font=font(int(26 * u)),
           fill=muted, anchor="rm")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
