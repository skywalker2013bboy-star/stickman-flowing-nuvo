"""Compose turntable_360.png (8-angle labeled sheet), expressions_sheet.png (5-panel labeled), + bloom + MP4/GIF."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = "/workspace/characters/flowing-nuvo"
WIP = os.path.join(ROOT, "wip")
RENDERS = os.path.join(ROOT, "renders")
TT_FRAMES = os.path.join(WIP, "tt_frames")
EXPR_FRAMES = os.path.join(WIP, "expr_frames")

def apply_bloom_img(im):
    rgb = im.convert("RGB")
    bright = rgb.point(lambda p: p if p > 225 else 0)
    g1 = bright.filter(ImageFilter.GaussianBlur(radius=6))
    g2 = bright.filter(ImageFilter.GaussianBlur(radius=16))
    g1 = g1.point(lambda p: int(p * 0.28))
    g2 = g2.point(lambda p: int(p * 0.14))
    out = ImageChops.add(rgb, g1)
    out = ImageChops.add(out, g2)
    return out

# Apply subtle bloom to all 24 turntable frames & 5 expression frames
for i in range(24):
    p = os.path.join(TT_FRAMES, f"tt_{i:02d}.png")
    apply_bloom_img(Image.open(p)).save(p)

for ename in ("FlowFocus", "FlowCalm", "FlowIntense", "Blink", "Neutral"):
    p = os.path.join(EXPR_FRAMES, f"expr_{ename}.png")
    apply_bloom_img(Image.open(p)).save(p)

def get_font(size):
    for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()

# 1) 8-angle 4x2 turntable contact sheet
angles = [(0, "0° Front"), (3, "45° Front-Right"), (6, "90° Right"), (9, "135° Back-Right"),
          (12, "180° Back"), (15, "225° Back-Left"), (18, "270° Left"), (21, "315° Front-Left")]
cw, ch = 480, 480
pad, hdr = 16, 66
sheet = Image.new("RGB", (4 * cw + 5 * pad, 2 * ch + 3 * pad + hdr), (14, 18, 28))
draw = ImageDraw.Draw(sheet)
draw.text((pad + 6, 18), "FLOWING NUVŌ — 360° TURNTABLE SHEET", fill=(240, 245, 255), font=get_font(28))
f_lbl = get_font(18)
for idx, (frame_i, label) in enumerate(angles):
    r, c = divmod(idx, 4)
    im = Image.open(os.path.join(TT_FRAMES, f"tt_{frame_i:02d}.png")).resize((cw, ch), Image.LANCZOS)
    x = pad + c * (cw + pad)
    y = hdr + pad + r * (ch + pad)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y + ch - 32, x + cw, y + ch], fill=(10, 14, 22))
    draw.text((x + 12, y + ch - 27), label, fill=(225, 235, 250), font=f_lbl)
tt_sheet_out = os.path.join(RENDERS, "turntable_360.png")
sheet.save(tt_sheet_out)
print("SAVED:", tt_sheet_out)

# 2) 5-panel visor expression sheet
exprs = [
    ("FlowFocus", "FlowFocus (Default)"),
    ("FlowCalm", "FlowCalm"),
    ("FlowIntense", "FlowIntense"),
    ("Blink", "Blink"),
    ("Neutral", "Neutral"),
]
ew, eh = 380, 380
esheet = Image.new("RGB", (5 * ew + 6 * pad, eh + 2 * pad + hdr), (14, 18, 28))
edraw = ImageDraw.Draw(esheet)
edraw.text((pad + 6, 18), "FLOWING NUVŌ — VISOR EXPRESSION SHAPE KEYS", fill=(240, 245, 255), font=get_font(26))
for idx, (ename, label) in enumerate(exprs):
    im = Image.open(os.path.join(EXPR_FRAMES, f"expr_{ename}.png")).resize((ew, eh), Image.LANCZOS)
    x = pad + idx * (ew + pad)
    y = hdr + pad
    esheet.paste(im, (x, y))
    edraw.rectangle([x, y + eh - 32, x + ew, y + eh], fill=(10, 14, 22))
    edraw.text((x + 10, y + eh - 27), label, fill=(225, 235, 250), font=f_lbl)
expr_out = os.path.join(RENDERS, "expressions_sheet.png")
esheet.save(expr_out)
print("SAVED:", expr_out)

# 3) Looping MP4 & GIF with ffmpeg
mp4_out = os.path.join(RENDERS, "turntable_360.mp4")
gif_out = os.path.join(RENDERS, "turntable_360.gif")
subprocess.run([
    "ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(TT_FRAMES, "tt_%02d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", mp4_out
], check=True)
subprocess.run([
    "ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(TT_FRAMES, "tt_%02d.png"),
    "-vf", "scale=480:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
    "-loop", "0", gif_out
], check=True)
print("SAVED:", mp4_out, gif_out)
