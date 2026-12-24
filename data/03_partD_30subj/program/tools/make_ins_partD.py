# -*- coding: utf-8 -*-
"""make_ins_partD.py —— 生成实验二指导语图片（含左右示意图）

左侧：试次流程 4 格（长杆转 -> 变短 -> 消失 -> 出现半透明杆）
      ★ 同一帧 + 同一个裁剪窗口 + 同一个缩放：
        - 同一帧 -> 探针不会跑到画面另一侧，窗口能收紧，内容放大
        - 同一窗口/缩放 -> "变短"真实可见，不会被放大掩盖
        - 窗口由 alpha 通道算出，包含物体 + 影子
      ★ 不用箭头，只靠 ①②③④ 编号表达顺序
中间：版本 B 文字
右侧：应答示意（虚线 = 消失时的朝向，半透明杆 = 探针，弧形箭头 = 转过去）

反应键：f = 逆时针，j = 顺时针，空格 = 确认

用法：  python make_ins_partD.py
输出：  stimuli/Pic/ins_partD.jpg
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # 包根目录（tools 的上一级），改名/搬移都不用改这里
STIM = os.path.join(ROOT, "stimuli")
OBJ  = os.path.join(STIM, "object")
SHT  = os.path.join(STIM, "object_nocap")
SHD  = os.path.join(STIM, "shadow", "LL")
OUT  = os.path.join(STIM, "Pic", "ins_partD.jpg")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

W, H = 2560, 1440
BG   = np.array([194, 192, 194], dtype=np.float32)
BG3  = tuple(int(v) for v in BG)
INK  = (26, 26, 26)
MUTE = (110, 110, 110)
KEY  = (60, 60, 60)
FONT  = r"C:\Windows\Fonts\msyh.ttc"
FONTB = r"C:\Windows\Fonts\msyhbd.ttc"
MONO  = r"C:\Windows\Fonts\consola.ttf"

F_MAIN = 46          # 4 格统一用这一帧

def F(sz, bold=False):
    try:
        return ImageFont.truetype(FONTB if bold else FONT, sz)
    except OSError:
        return ImageFont.load_default()

def FK(sz):
    for fp in (MONO, FONTB, FONT):
        try:
            return ImageFont.truetype(fp, sz)
        except OSError:
            continue
    return ImageFont.load_default()

def load(p):
    return np.asarray(Image.open(p).convert("RGBA")).astype(np.float32)

def comp(obj_png, shd_png=None, fadeO=1.0):
    C = np.tile(BG, (540, 540, 1))
    if shd_png:
        a = load(shd_png); al = a[:, :, 3:4] / 255.0
        C = a[:, :, :3] * al + C * (1 - al)
    a = load(obj_png); al = a[:, :, 3:4] / 255.0 * fadeO
    C = a[:, :, :3] * al + C * (1 - al)
    return Image.fromarray(np.clip(C, 0, 255).astype(np.uint8))

def alpha_mask(p):
    return np.asarray(Image.open(p).convert("RGBA"))[:, :, 3] > 20

def content_box():
    ms = []
    for dd in (OBJ, SHT):
        m = alpha_mask(os.path.join(dd, "%04d.png" % F_MAIN))
        m |= alpha_mask(os.path.join(SHD, "%04d.png" % F_MAIN))
        ms.append(m)
    ys, xs = np.nonzero(np.any(ms, axis=0))
    pad = 26
    return (max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad),
            min(539, int(xs.max()) + pad), min(539, int(ys.max()) + pad))

BOX = content_box()
BW, BH = BOX[2] - BOX[0], BOX[3] - BOX[1]

PH = 430
PW = max(1, round(PH * BW / BH))

img_long  = comp(os.path.join(OBJ, "%04d.png" % F_MAIN), os.path.join(SHD, "%04d.png" % F_MAIN))
img_short = comp(os.path.join(SHT, "%04d.png" % F_MAIN), os.path.join(SHD, "%04d.png" % F_MAIN))
img_gone  = Image.new("RGB", (540, 540), BG3)
img_probe = comp(os.path.join(OBJ, "%04d.png" % F_MAIN), None, fadeO=0.30)

canvas = Image.new("RGB", (W, H), BG3)
d = ImageDraw.Draw(canvas)

# ---------------- 标题 ----------------
title = "判断物体消失时的朝向"
d.text(((W - d.textlength(title, font=F(90, True))) / 2, 46), title, font=F(90, True), fill=INK)

# ---------------- 左：流程 4 格（2×2，无箭头）----------------
LX, LY = 96, 208
GAPX   = 40
ROWST  = PH + 132

panels = [
    (img_long,  "① 物体在转动"),
    (img_short, "② 有时会变短"),
    (img_gone,  "③ 然后突然消失"),
    (img_probe, "④ 出现半透明的杆"),
]
for i, (im, cap) in enumerate(panels):
    col, row = i % 2, i // 2
    x = LX + col * (PW + GAPX)
    y = LY + row * ROWST
    canvas.paste(im.crop(BOX).resize((PW, PH), Image.LANCZOS), (x, y))
    d.rectangle([x, y, x + PW, y + PH], outline=(152, 152, 152), width=3)
    d.text((x, y + PH + 18), cap, font=F(38), fill=INK)

# ---------------- 中：正文（版本 B）----------------
CX = LX + 2 * PW + GAPX + 92
body = [
    ("屏幕上会有一个物体在转动", 40),
    ("转一会儿它会突然消失", 40),
    ("", 0),
    ("转动过程中物体有时会由长变短，", 40),
    ("这是正常的", 40),
    ("", 0),
    ("有些试次画面上还会出现物体投下的影子", 40),
    ("", 0),
    ("消失后会出现一根半透明的杆", 40),
    ("请把它转到物体消失那一刻的朝向", 40),
]
y = 232
for t, sz in body:
    if t:
        d.text((CX, y), t, font=F(sz), fill=INK)
        y += sz + 26
    else:
        y += 26

# ---------------- 按键说明（f / j）----------------
ky = y + 40
d.rounded_rectangle([CX, ky - 6, CX + 62, ky + 66], radius=10, outline=KEY, width=3)
d.text((CX + 18, ky + 6), "f", font=FK(54), fill=INK)
d.text((CX + 80, ky + 12), "逆时针", font=F(40), fill=INK)

x2 = CX + 268
d.rounded_rectangle([x2, ky - 6, x2 + 62, ky + 66], radius=10, outline=KEY, width=3)
d.text((x2 + 18, ky + 6), "j", font=FK(54), fill=INK)
d.text((x2 + 80, ky + 12), "顺时针", font=F(40), fill=INK)

x3 = CX + 536
d.rounded_rectangle([x3, ky - 6, x3 + 168, ky + 66], radius=10, outline=KEY, width=3)
d.text((x3 + 16, ky + 10), "空格", font=F(40), fill=INK)
d.text((x3 + 196, ky + 12), "确认", font=F(40), fill=INK)

d.text((CX, ky + 108), "按住不放会越转越快；慢慢调，不用急，可以反复微调", font=F(32), fill=MUTE)

# ---------------- 右：应答示意 ----------------
# 标签改成放在圆上方的图例，避免文字超出画布被裁掉
RS  = 440
cx  = 2160
cy  = 520

# 图例
LY1, LY2 = 208, 264
for _k in range(6):
    if _k % 2:
        continue
    d.line([cx - 214 + _k * 10, LY1 - 4, cx - 214 + (_k + 1) * 10, LY1 - 4],
           fill=(76, 76, 76), width=7)
d.text((cx - 214 + 76, LY1 - 26), "消失时的朝向（目标）", font=F(32), fill=(60, 60, 60))

d.line([cx - 214, LY2 - 4, cx - 214 + 62, LY2 - 4], fill=(206, 206, 206), width=22)
d.line([cx - 214, LY2 - 4, cx - 214 + 62, LY2 - 4], fill=(176, 176, 176), width=11)
d.text((cx - 214 + 76, LY2 - 24), "半透明的杆（你调它）", font=F(32), fill=(124, 124, 124))

d.ellipse([cx - RS / 2, cy - RS / 2, cx + RS / 2, cy + RS / 2], outline=(170, 170, 170), width=3)

def polar(ang, r):
    a = math.radians(ang)
    return cx + r * math.cos(a), cy - r * math.sin(a)

TRUE_ANG = 68
r0, r1 = 44, RS / 2 - 28
nseg = 30
for k in range(nseg):
    if k % 2:
        continue
    x0, y0 = polar(TRUE_ANG, r0 + (r1 - r0) * k / nseg)
    x1, y1 = polar(TRUE_ANG, r0 + (r1 - r0) * (k + 1) / nseg)
    d.line([x0, y0, x1, y1], fill=(76, 76, 76), width=7)

PROBE_ANG = TRUE_ANG - 34
px0, py0 = polar(PROBE_ANG, r0)
px1, py1 = polar(PROBE_ANG, r1)
d.line([px0, py0, px1, py1], fill=(212, 212, 212), width=28)
d.line([px0, py0, px1, py1], fill=(176, 176, 176), width=14)
d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(84, 84, 84))

# 弧形箭头：从探针转向目标
arc_r = RS / 2 - 50
d.arc([cx - arc_r, cy - arc_r, cx + arc_r, cy + arc_r],
      start=-PROBE_ANG, end=-TRUE_ANG, fill=(96, 96, 96), width=6)
ax, ay = polar(TRUE_ANG, arc_r)
ah = math.radians(TRUE_ANG + 90)
tx, ty = ax + 22 * math.cos(ah), ay - 22 * math.sin(ah)
d.line([tx, ty, ax, ay], fill=(96, 96, 96), width=6)
ang_line = math.atan2(ay - ty, ax - tx)
for sg in (+1, -1):
    d.line([ax, ay,
            ax - 20 * math.cos(ang_line - sg * 0.5),
            ay - 20 * math.sin(ang_line - sg * 0.5)], fill=(96, 96, 96), width=6)

lab = "把它转到这个方向"
d.text((cx - d.textlength(lab, font=F(38)) / 2, cy + RS / 2 + 14), lab, font=F(38), fill=MUTE)

canvas.save(OUT, quality=92, subsampling=0)
print("->", OUT, canvas.size, "%.0f KB" % (os.path.getsize(OUT) / 1024))
print("裁剪窗口 %s  %dx%d  ->  面板 %dx%d" % (BOX, BW, BH, PW, PH))
