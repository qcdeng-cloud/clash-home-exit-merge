#!/usr/bin/env python3
"""Render assets/routing-diagram.png (code-drawn, no AI image)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1800, 1000
BG = (13, 27, 46)
CARD = (22, 44, 72)
EDGE = (64, 110, 165)
ACCENT = (255, 138, 61)
WHITE = (245, 248, 252)
MUTED = (168, 188, 214)
GREEN = (74, 205, 140)

SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SANS_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"


def font(size, bold=False):
    return ImageFont.truetype(SANS_B if bold else SANS, size, index=2)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((W // 2, 78), "家宽出口叠加机场节点 · 路由图", font=font(54, True),
       fill=WHITE, anchor="mm")
d.text((W // 2, 140), "Residential exit chained behind an airport node",
       font=font(30), fill=MUTED, anchor="mm")

boxes = [
    ("你的设备", "Your device", "Clash Meta 客户端", WHITE),
    ("机场节点（前置）", "Airport node (front)", "便宜、快，负责送达\ndialer-proxy", ACCENT),
    ("家宽出口", "Residential exit", "HTTPS / SOCKS5\n真实住宅 IP", GREEN),
    ("AI 网站", "AI websites", "看到的是家宽 IP\n不是机房 IP", WHITE),
]
bw, bh, y0, gap = 360, 300, 250, 90
x0 = (W - (bw * 4 + gap * 3)) // 2

for i, (title, sub, body, color) in enumerate(boxes):
    x = x0 + i * (bw + gap)
    d.rounded_rectangle([x, y0, x + bw, y0 + bh], radius=28, fill=CARD,
                        outline=color, width=4)
    d.text((x + bw // 2, y0 + 72), title, font=font(40, True), fill=color, anchor="mm")
    d.text((x + bw // 2, y0 + 128), sub, font=font(26), fill=MUTED, anchor="mm")
    d.multiline_text((x + bw // 2, y0 + 215), body, font=font(30), fill=WHITE,
                     anchor="mm", align="center", spacing=12)
    if i < 3:
        ax, ay = x + bw + 12, y0 + bh // 2
        d.line([ax, ay, ax + gap - 24, ay], fill=ACCENT, width=8)
        d.polygon([(ax + gap - 24, ay - 16), (ax + gap - 24, ay + 16),
                   (ax + gap - 2, ay)], fill=ACCENT)

notes = [
    "最终出口 IP = 家宽 IP：机场只负责把流量送到家宽出口，不决定出口身份",
    "只叠加你选中的链路，其余机场节点保持原出口——家宽户主下线时切回普通节点即可",
    "Final exit IP is residential · plain airport nodes stay as fallback",
]
for i, line in enumerate(notes):
    d.text((W // 2, 660 + i * 86), line, font=font(34 if i < 2 else 28, i == 0),
           fill=WHITE if i == 0 else MUTED, anchor="mm")

out = Path(__file__).with_name("routing-diagram.png")
img.save(out)
print(out)
