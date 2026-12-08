                                                                                                                                                                                                                         #!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
圣诞树 · 极光流星雨
====================
纯 pygame 实现：极光夜空 + 山脉剪影 + 白银粒子圣诞树（3D 旋转 / 闪烁 / 挂彩球）
+ 树顶星与拖尾 + 流星雨 + 手写体 Merry Christmas + 左侧逐字敲出的代码字幕
+ 下雪（远景细雪 + 近景大雪片，山脊带积雪亮边）。

运行：
    pip install pygame
    python christmas_tree.py

操作：
    开场       圣诞树从树脚盘旋生长到树顶，最后点亮那颗星
    点击       树长成型后，点树（或底部按钮）→ 树从上往下解体，变成往上飘的气球
    自动       气球飘散一会儿后，会很快聚成一个心形，第一张照片铺满爱心里面
    点气球     放大看气球里的照片，再点任意处关闭
    点姓名框   输入名字，祝福语会变成 Merry Christmas, 你的名字（右下角）
    移动鼠标   圣诞树跟着转（左右摆 = 转动，上下移 = 换视角）
    R          重播生长动画
    ESC / Q    退出
    F          全屏切换
    S          截图保存到当前目录

照片：
    把 .jpg / .png 放进脚本旁边的 photos 文件夹，气球里就会出现这些照片。
    照片会自动循环分配到气球上；也可以 --photos 别的文件夹 指定路径。
    爱心里那张大照片默认用 photos 里按文件名排第一张，也可以用 --heart 图片路径 指定，
    或者直接把一张照片拖进窗口，它立刻铺进爱心（不用重启）。
    默认整张照片完整显示、不裁切；想要铺满裁边可加 --fit fill。

调试参数：
    --shot 文件名    不弹窗口，渲染几十帧后存一张 PNG
    --progress 0~1   配合 --shot，指定生长进度
    --dissolve 0~1   配合 --shot，直接看解体到某个进度
    --view           配合 --shot，直接打开第一只气球的照片
    --name 姓名      直接指定祝福语里的名字（不用手输）
"""

import math
import os
import random
import sys
import time


def _import_pygame():
    """部分便携版 Python（比如解压在 D:\\ 根目录的）算错了 site-packages 路径，
    导致 pip 装好了却 import 不到。这里手动补一次搜索路径。"""
    try:
        import pygame
        return pygame
    except ModuleNotFoundError:
        pass

    roots = [os.path.dirname(os.path.abspath(sys.executable)), sys.prefix, sys.base_prefix]
    for root in roots:
        for sub in (("Lib", "site-packages"), ("lib", "site-packages"), ("site-packages",)):
            p = os.path.join(root, *sub)
            if os.path.isdir(p) and p not in sys.path:
                sys.path.insert(0, p)

    try:
        import pygame
        return pygame
    except ModuleNotFoundError:
        print("没找到 pygame。请在命令行（cmd）里执行：")
        print("    %s -m pip install pygame-ce" % sys.executable)
        print("注意要装在运行本脚本的同一个 Python 里，装完再运行本文件。")
        raise


pygame = _import_pygame()

# ==================== 全局参数 ====================
WIDTH, HEIGHT = 1600, 900
FPS = 60
TAU = math.pi * 2

# 摄像机 / 透视（拉远 + 长焦，接近平视，锥体不会被压扁）
TREE_H = 12.0
CAM_DIST = 45.0
CAM_Y = 7.2
PITCH = -0.03
CP = math.cos(PITCH)          # 每帧按鼠标俯仰更新
SP = math.sin(PITCH)
FOCAL = HEIGHT * 2.16
SCREEN_CX, SCREEN_CY = WIDTH / 2, HEIGHT / 2

# 鼠标转向参数
MOUSE_YAW = 1.50              # 左右摆动 ±1.5 弧度（约 ±86°）
MOUSE_PITCH = 0.16            # 上下俯仰幅度
MOUSE_EASE = 7.0              # 跟随速度，越大越跟手

# 生长动画：从树脚沿螺旋线旋上顶点，最后点亮树顶星
GROW_TIME = 7.0               # 整棵树长完需要多少秒
GROW_SPIN = 0.95              # 生长期间的自转速度（弧度/秒）
GROW_AZ = 0.18                # 螺旋权重：同一高度上方位不同则先后出现，形成盘绕上升

# 粒子量（电脑偏弱就把 TREE_N 调小）
TREE_N = 13000
ORNAMENT_N = 110
METEOR_MAX = 8
DUST_N = 90

# 下雪
SNOW_N = 210            # 远景雪花数量
SNOW_FG_N = 26          # 近景大雪片数量（飘在树和气球前面）
SNOW_WIND = 34.0        # 风的横向速度（像素/秒）

# 配色
SILVER = (232, 240, 255)
ORNAMENT_COLORS = [
    (255, 88, 96),     # 红
    (255, 158, 66),    # 橙金
    (128, 176, 255),   # 蓝
    (255, 122, 176),   # 粉
    (255, 226, 130),   # 香槟金
]

# 左侧代码字幕：(行号, 代码, 颜色)
CODE_LINES = [
    ("01", "// Christmas Tree",        (92, 128, 118)),
    ("02", "const tree = new Pine();", (176, 196, 210)),
    ("03", "",                         (120, 140, 150)),
    ("04", "const wind = dust.drift();", (176, 196, 210)),
    ("05", "const wind_rise;",         (150, 176, 196)),
    ("06", "silver.grow(tree);",       (196, 220, 236)),
    ("07", "gold.wave(garland);",      (226, 200, 140)),
    ("08", "",                         (120, 140, 150)),
    ("09", "blue.light(null);",        (140, 176, 236)),
    ("10", "ruby.hang(ornaments);",    (232, 140, 150)),
    ("11", "copper.grow(trunk);",      (214, 168, 120)),
    ("12", "tree.tip = star;",         (200, 216, 236)),
    ("13", "sky.wake(aurora);",        (130, 196, 168)),
    ("14", "dust.write(greeting);",    (168, 190, 206)),
]

# 闪烁查找表（避免每帧算 sin）
TWINKLE = [0.72 + 0.28 * math.sin(i / 64 * TAU) for i in range(64)]


# ==================== 工具函数 ====================
def lerp3(c1, c2, k):
    return (
        int(c1[0] + (c2[0] - c1[0]) * k),
        int(c1[1] + (c2[1] - c1[1]) * k),
        int(c1[2] + (c2[2] - c1[2]) * k),
    )


# 直接按字体文件名加载：部分 Windows 环境下 pygame 枚举系统字体注册表会报错
FONT_CANDIDATES = {
    "cursive": ["MTCORSVA.TTF", "LHANDW.TTF", "segoesc.ttf",
                "BRUSHSCI.TTF", "SCRIPTBL.TTF", "segoepr.ttf"],
    "mono": ["consola.ttf", "cour.ttf", "lucon.ttf", "arial.ttf"],
    "ui": ["msyh.ttc", "Deng.ttf", "simhei.ttf", "simsun.ttc", "arial.ttf"],
}


def load_font(kind, size):
    folder = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for name in FONT_CANDIDATES.get(kind, []):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass
    try:                                    # Linux / macOS 下走系统字体查询
        path = pygame.font.match_font(kind)
        if path:
            return pygame.font.Font(path, size)
    except Exception:
        pass
    return pygame.font.Font(None, size)     # 最后的兜底


# ==================== 夜空 ====================
def build_sky():
    """深蓝夜色渐变 + 细碎星点。"""
    surf = pygame.Surface((WIDTH, HEIGHT)).convert()
    top, mid, low = (7, 15, 26), (11, 33, 42), (7, 17, 22)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        if t < 0.62:                       # 用 smoothstep 过渡，避免出现横向亮带
            k = t / 0.62
            k = k * k * (3 - 2 * k)
            c = lerp3(top, mid, k)
        else:
            k = (t - 0.62) / 0.38
            k = k * k * (3 - 2 * k)
            c = lerp3(mid, low, k)
        pygame.draw.line(surf, c, (0, y), (WIDTH, y))

    for _ in range(320):
        x = random.randrange(WIDTH)
        y = random.randrange(int(HEIGHT * 0.74))
        b = random.randint(45, 165)
        surf.set_at((x, y), (b, b, min(255, b + 25)))
    for _ in range(34):
        x = random.randrange(WIDTH)
        y = random.randrange(int(HEIGHT * 0.62))
        pygame.draw.circle(surf, (208, 224, 246), (x, y), 1)
        surf.set_at((x, y), (245, 250, 255))
    return surf


def build_aurora(sw=360, sh=200):
    """极光幕帘：竖向条带 + 细密光柱 + 底部平滑渐隐，低分辨率生成后放大柔化。"""
    curtains = [
        # (中心x 0~1, 半宽, 摆动幅度, 频率, 相位, 强度)
        (0.18, 0.150, 0.030, 0.80, 0.0, 0.85),
        (0.33, 0.115, 0.045, 1.15, 1.7, 1.00),
        (0.48, 0.170, 0.028, 0.65, 3.1, 0.92),
        (0.63, 0.120, 0.050, 1.00, 4.6, 0.80),
        (0.78, 0.155, 0.035, 0.85, 2.2, 0.72),
        (0.92, 0.100, 0.042, 1.40, 5.3, 0.55),
    ]

    buf = bytearray(sw * sh * 3)
    for y in range(sh):
        t = y / (sh - 1)
        vfall = math.exp(-3.8 * t)                 # 平滑衰减，到地平线几乎为 0
        if vfall < 0.01:
            continue
        centers = [(cx + amp * math.sin(t * freq * TAU + ph)) * sw
                   for (cx, half_w, amp, freq, ph, power) in curtains]
        row = y * sw * 3
        for x in range(sw):
            inten = 0.07                     # 全局底噪，避免幕帘之间出现死黑
            for k, (cx, half_w, amp, freq, ph, power) in enumerate(curtains):
                d = (x - centers[k]) / (half_w * sw)
                if -1.0 < d < 1.0:
                    inten += (1.0 - d * d) ** 2 * power
            # 细密光柱 + 左右两侧压暗，让极光集中在天空中部
            stripe = 0.72 + 0.28 * math.sin(x * 0.85 + y * 0.09)
            env = 0.55 + 0.45 * math.sin(math.pi * x / sw)
            inten *= vfall * stripe * env
            i2 = min(1.0, inten)
            r = int(8 + 20 * i2)
            g = int(58 + 74 * i2)
            b = int(72 + 78 * i2)
            p = row + x * 3
            buf[p] = r
            buf[p + 1] = g
            buf[p + 2] = b

    small = pygame.image.frombuffer(bytes(buf), (sw, sh), "RGB").convert()
    # 放大到比屏幕略大，位移时不会露出黑边
    return pygame.transform.smoothscale(small, (WIDTH + 48, HEIGHT + 48))


def build_mountains():
    """两层远景山脉剪影 + 一层前景坡地（会盖在树脚前面）。"""
    back = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA).convert_alpha()
    fore = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA).convert_alpha()

    def ridge(surf, y_base, amp, layers, color, step=6):
        pts = [(0, HEIGHT)]
        for x in range(0, WIDTH + step, step):
            y = y_base
            for (freq, a, phase) in layers:
                y += a * math.sin(x * freq + phase)
            pts.append((x, y))
        pts.append((WIDTH, HEIGHT))
        pygame.draw.polygon(surf, color, pts)

    ridge(back, HEIGHT * 0.70, 22, [(0.0021, 26, 1.1), (0.0063, 14, 0.4), (0.0135, 6, 2.3)],
          (14, 34, 40))
    ridge(back, HEIGHT * 0.88, 18, [(0.0027, 22, 3.4), (0.0071, 12, 1.9), (0.0161, 5, 0.7)],
          (6, 16, 20))
    ridge(fore, HEIGHT * 0.86, 14, [(0.0031, 16, 2.7), (0.0093, 8, 0.9), (0.0211, 4, 3.1)],
          (2, 7, 9))
    return back, fore


def build_ground_glow(sx=192, sy=72):
    """树脚的地面光晕：椭圆的柔和光斑，随生长一起扩大。"""
    surf = pygame.Surface((sx, sy)).convert()
    surf.fill((0, 0, 0))
    for y in range(sy):
        ny = (y - sy / 2) / (sy / 2)
        for x in range(sx):
            nx = (x - sx / 2) / (sx / 2)
            d = math.sqrt(nx * nx + ny * ny)
            if d >= 1.0:
                continue
            k = (1.0 - d) ** 2.2
            surf.set_at((x, y), (int(24 * k), int(56 * k), int(64 * k)))
    return surf


# ==================== 圣诞树 ====================
TREE_R = 3.7


def tree_radius(h):
    """某一高度处的树半径（含分层枝叶的台阶感）。"""
    r0 = TREE_R * (1.0 - h) ** 0.95
    tier = h * 8.0
    frac = tier - math.floor(tier)
    return r0 * (0.78 + 0.42 * frac)


def grow_order(h, a):
    """每个粒子的"出现时刻"（0~1）。以高度为主、方位为辅，
    于是生长前沿是一条绕着树身向上盘旋的斜线。
    整体缩到 0.97，留出最后一小段给树顶星收尾。"""
    base = h ** 0.92
    k = (1.0 - GROW_AZ) * base + GROW_AZ * ((a / TAU) % 1.0)
    k *= 0.97
    return 0.0 if k < 0.0 else (1.0 if k > 1.0 else k)


def gen_tree():
    """生成 3D 粒子树：银白螺旋灯串 + 蓬松填充 + 彩色挂饰。"""
    pts = []          # (x, y, z, r, g, b, size, 出现时刻)
    R = TREE_R

    def radius_at(h):
        return tree_radius(h)

    # 1) 螺旋灯串（更亮，沿树身螺旋上升的灯带）
    spiral_n = int(TREE_N * 0.35)
    for i in range(spiral_n):
        u = random.random()
        h = u ** 1.30
        y = TREE_H * h + 0.06
        r0 = radius_at(h)
        a = u * 7.0 * TAU + random.uniform(-0.18, 0.18)
        r = r0 * random.uniform(0.96, 1.05)
        x, z = math.cos(a) * r, math.sin(a) * r
        v = random.randint(232, 255)
        pts.append((x, y, z, int(v * 0.92), int(v * 0.96), v, 1.0, grow_order(h, a)))

    # 2) 枝叶填充：按锥面面积加权采样，底部自然更密
    for i in range(TREE_N - spiral_n):
        h = 1.0 - math.sqrt(1.0 - random.random())
        y = TREE_H * h + 0.06 + random.uniform(-0.06, 0.06)
        r0 = radius_at(h) * random.uniform(0.94, 1.08)
        r = r0 * (0.55 + 0.45 * math.sqrt(random.random()))
        a = random.random() * TAU
        x, z = math.cos(a) * r, math.sin(a) * r
        v = random.randint(190, 250)
        # 树脚渐隐进脚下的阴影里，参考图里树底也是这样淡出的
        gain = 0.30 + 0.70 * min(1.0, h / 0.22)
        pts.append((x, y, z, int(v * 0.90), int(v * 0.95), min(255, v + 6), gain,
                    grow_order(h, a)))

    # 3) 彩色挂饰：贴在锥面外侧，稍大一点
    orn = []
    for i in range(ORNAMENT_N):
        h = random.uniform(0.04, 0.93)
        r0 = radius_at(h)
        a = random.random() * TAU
        x, z = math.cos(a) * r0 * 1.02, math.sin(a) * r0 * 1.02
        y = TREE_H * h + 0.06
        c = random.choice(ORNAMENT_COLORS)
        size = random.choice([2, 2, 3, 3, 4])
        orn.append((x, y, z, c[0], c[1], c[2], size, grow_order(h, a) + 0.02))

    return pts, orn


def set_pitch(p):
    """更新俯仰角（鼠标上下移动会调用），连带的 sin/cos 一起算好，避免逐点三角函数。"""
    global PITCH, CP, SP
    PITCH = p
    CP = math.cos(p)
    SP = math.sin(p)


def project(x, y, z, ca, sa):
    xz = x * ca - z * sa
    zz = x * sa + z * ca
    yp = y * CP - zz * SP
    zp = y * SP + zz * CP + CAM_DIST
    if zp <= 0.3:
        return None
    f = FOCAL / zp
    return int(SCREEN_CX + xz * f), int(SCREEN_CY - (yp - CAM_Y) * f), zp


# ==================== 流星 ====================
class Meteor:
    def __init__(self):
        ang = math.radians(random.uniform(196, 244))      # 自右上向左下
        speed = random.uniform(680, 1250)
        self.x = random.uniform(-260, WIDTH + 120)
        self.y = random.uniform(-220, HEIGHT * 0.42)
        self.dx, self.dy = math.cos(ang), math.sin(ang)
        self.v = speed
        self.tail = random.uniform(140, 300)
        self.life = random.uniform(0.75, 1.5)
        self.age = 0.0

    def update(self, dt):
        self.age += dt
        self.x += self.dx * self.v * dt
        self.y += self.dy * self.v * dt

    @property
    def dead(self):
        return self.age >= self.life or self.y > HEIGHT + 160 or self.x < -320


# ==================== 气球 / 照片 ====================
BALLOON_SIZES = (0.82, 1.0, 1.22)
BALLOON_TOTAL = 60
DISSOLVE_TIME = 6.5                 # 从树顶到树脚解体完需要的秒数
FORM_DELAY = 1.0                    # 气球散完之后，等多久开始排心形
FORM_EASE = 1.10                    # 排队速度：越大越快
HEART_H = 0.62                      # 心形高度占屏幕高度的比例

HEART_CX = WIDTH * 0.5
HEART_CY = HEIGHT * 0.42
HEART_W = HEIGHT * HEART_H * 1.08           # 心形的宽度（由参数方程的比例推出）
GREET_RIGHT = WIDTH - 44                    # 祝福语右对齐到这里
GREET_X = int(HEART_CX + HEART_W / 2 + 28)  # 祝福语放在心形右下角
GREET_Y = int(HEART_CY + HEIGHT * HEART_H / 2 - 104)

BALLOON_COLORS = [
    (255, 128, 158), (255, 196, 126), (136, 222, 206),
    (150, 186, 255), (236, 168, 255), (255, 232, 150),
]

PHOTO_DIR_OVERRIDE = None          # 用 --photos 路径 指定别的照片目录
NAME_OVERRIDE = None               # 用 --name 姓名 直接指定祝福语里的名字
HEART_OVERRIDE = None              # 用 --heart 图片路径 指定爱心里那张照片
HEART_FIT = "auto"                 # auto=按比例自动（推荐） / fill=铺满裁边 / contain=整张不裁
HEART_PHOTO_SCALE = 0.66            # 爱心里那张照片相对心形的大小，越小照片越小
HEART_CROP_BIAS = 0.30             # 铺满时竖图的取景偏移：0=顶部对齐，0.5=居中


def photo_folder():
    """脚本旁边的 photos 文件夹：把照片丢进去即可。"""
    if PHOTO_DIR_OVERRIDE:
        return PHOTO_DIR_OVERRIDE
    here = os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv else __file__))
    folder = os.path.join(here, "photos")
    if not os.path.isdir(folder):
        try:
            os.makedirs(folder, exist_ok=True)
            note = os.path.join(folder, "把照片放这里.txt")
            if not os.path.exists(note):
                with open(note, "w", encoding="utf-8") as f:
                    f.write("把 .jpg / .png / .jpeg / .bmp / .webp 照片放进这个文件夹，\n"
                            "然后重新运行 christmas_tree.py（或按 R 重来）即可。\n")
        except OSError:
            pass
    return folder


def load_photos(folder, limit=12):
    exts = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
    paths = []
    try:
        for name in sorted(os.listdir(folder)):
            if name.lower().endswith(exts):
                paths.append(os.path.join(folder, name))
    except OSError:
        pass
    imgs = []
    for path in paths[:limit]:
        try:
            imgs.append(pygame.image.load(path).convert())
        except Exception:
            pass
    return imgs


def load_one_photo(path):
    """读一张图片，失败返回 None。"""
    try:
        return pygame.image.load(path).convert()
    except Exception:
        return None


def make_photo_surface(img, w, h):
    """把照片裁成椭圆（气球内部形状），带透明通道。"""
    w = max(4, int(w))
    h = max(4, int(h))
    iw, ih = img.get_size()
    k = max(w / iw, h / ih)
    sw, sh = max(1, int(iw * k + 0.5)), max(1, int(ih * k + 0.5))
    scaled = pygame.transform.smoothscale(img, (sw, sh))
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    oy = int(-(sh - h) * HEART_CROP_BIAS) if sh > h else (h - sh) // 2
    surf.blit(scaled, ((w - sw) // 2, oy))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, w, h))
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return surf


def build_gloss(w, h):
    """气球表面的两团高光，让球体看起来是鼓的。"""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (255, 255, 255, 70), (int(w * 0.16), int(h * 0.12),
                                                 int(w * 0.30), int(h * 0.18)))
    pygame.draw.ellipse(s, (255, 255, 255, 34), (int(w * 0.12), int(h * 0.30),
                                                 int(w * 0.16), int(h * 0.12)))
    return s


def heart_polygon(w, h, samples=200):
    """心形轮廓多边形（局部坐标 0~w / 0~h），用来给照片做遮罩。"""
    raw = []
    for i in range(samples):
        t = i / samples * TAU
        x = 16.0 * math.sin(t) ** 3
        y = 13.0 * math.cos(t) - 5.0 * math.cos(2 * t) \
            - 2.0 * math.cos(3 * t) - math.cos(4 * t)
        raw.append((x, y))
    xs = [p[0] for p in raw]
    ys = [p[1] for p in raw]
    k = min(w / (max(xs) - min(xs)), h / (max(ys) - min(ys)))
    mx = (max(xs) + min(xs)) / 2
    my = (max(ys) + min(ys)) / 2
    return [((x - mx) * k + w / 2, -(y - my) * k + h / 2) for (x, y) in raw]


def make_frost(silhouette, alpha):
    """按剪影做一层淡白，稍微上移叠在剪影后面，山顶/坡脊就有积雪的亮边。"""
    s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    s.fill((208, 228, 242, 255))
    s.blit(silhouette, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    s.set_alpha(alpha)
    return s


def build_snow_sprite(r, peak=200):
    """一片雪花：径向柔光点，边缘平滑不出现同心圆。"""
    d = max(7, int(r * 6) | 1)
    s = pygame.Surface((d, d), pygame.SRCALPHA)
    c = (d - 1) / 2.0
    rr = d / 2.0
    for y in range(d):
        for x in range(d):
            dist = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            k = 1.0 - dist / rr
            if k <= 0.0:
                continue
            a = int(peak * (k ** 1.7))
            if a > 1:
                s.set_at((x, y), (240, 248, 255, a))
    return s


def heart_blur_back(img, w, h, dim=92):
    """照片按 cover 铺满再糊掉 + 压暗，作为心形的底，避免空白又不会抢照片。"""
    iw, ih = img.get_size()
    k = max(w / iw, h / ih)
    sw, sh = max(1, int(iw * k + 0.5)), max(1, int(ih * k + 0.5))
    big = pygame.transform.smoothscale(img, (sw, sh))
    cover = pygame.Surface((w, h))
    cover.blit(big, ((w - sw) // 2, (h - sh) // 2))
    soft = pygame.transform.smoothscale(cover, (max(2, w // 34), max(2, h // 34)))
    soft = pygame.transform.smoothscale(soft, (w, h))
    # 压暗又压一点饱和，白底图也不会把整个爱心冲成一片灰白
    soft.fill((104, 108, 126), special_flags=pygame.BLEND_RGB_MULT)
    soft.fill((16, 26, 40), special_flags=pygame.BLEND_RGB_ADD)
    shade = pygame.Surface((w, h))
    shade.fill((0, 0, 0))
    shade.set_alpha(dim)
    soft.blit(shade, (0, 0))
    return soft


def rounded_mask(w, h, radius):
    """圆角矩形遮罩，给完整照片做圆角相片边。"""
    m = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, w, h),
                     border_radius=max(0, int(radius)))
    return m


def feather_mask(w, h, feather):
    """四周做一圈渐变透明，让照片边缘融进虚化底，不留硬边。"""
    m = pygame.Surface((w, h), pygame.SRCALPHA)
    m.fill((255, 255, 255, 255))
    feather = max(1, min(feather, w // 3, h // 3))
    for i in range(feather):
        a = int(255 * (i / float(feather)) ** 1.6)
        pygame.draw.line(m, (255, 255, 255, a), (0, i), (w, i))
        pygame.draw.line(m, (255, 255, 255, a), (0, h - 1 - i), (w, h - 1 - i))
        pygame.draw.line(m, (255, 255, 255, a), (i, 0), (i, h))
        pygame.draw.line(m, (255, 255, 255, a), (w - 1 - i, 0), (w - 1 - i, h))
    return m


def poly_contains(poly, x, y):
    """射线法判断点是否在心形轮廓内。"""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xc = (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi
            if x < xc:
                inside = not inside
        j = i
    return inside


def card_fits(poly, cx, cy, w, h, steps=16):
    """矩形四条边都落在心形内才算放得下。"""
    for i in range(steps + 1):
        t = i / steps
        px = cx - w / 2 + t * w
        if not poly_contains(poly, px, cy - h / 2):
            return False
        if not poly_contains(poly, px, cy + h / 2):
            return False
        py = cy - h / 2 + t * h
        if not poly_contains(poly, cx - w / 2, py):
            return False
        if not poly_contains(poly, cx + w / 2, py):
            return False
    return True


def make_heart_photo(img, w, h):
    """把照片做成心形，自动适配照片本身的横竖比例。

    contain—— 整张照片完整不裁（默认），边缘羽化融进虚化的心形底
    fill   —— 放大铺满心形（会裁掉边缘），竖图取景上偏保头
    auto   —— 普通比例走 fill，超长条走 contain
    """
    w = max(16, int(w))
    h = max(16, int(h))
    iw, ih = img.get_size()
    target = w / h
    ratio = (iw / ih) / target

    mode = HEART_FIT
    if mode == "auto":
        # 竖图、方图、普通横图都铺满心形；特别宽的长图才整张不裁，避免被切掉两边
        mode = "contain" if (ratio > 1.95 or ratio < 0.40) else "fill"

    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    if mode == "contain":
        surf.blit(heart_blur_back(img, w, h), (0, 0))
        k = min(w / iw, h / ih)
        # 再缩一点，保证整张照片（含四角）都落在心形轮廓里面，
        # 否则会被心形遮罩切掉边角 —— 那就不是"完整"了
        poly = heart_polygon(w, h, 64)
        cyc = h * 0.44                      # 心形上半部更宽，照片略偏上能大一些
        for _ in range(80):
            if card_fits(poly, w / 2, cyc, iw * k, ih * k, 8):
                break
            k *= 0.985
        sw, sh = max(1, int(iw * k + 0.5)), max(1, int(ih * k + 0.5))
        ox = (w - sw) // 2
        oy = int(cyc - sh / 2)
    else:
        k = max(w / iw, h / ih)
        sw0, sh0 = max(1, int(iw * k + 0.5)), max(1, int(ih * k + 0.5))
        ox = (w - sw0) // 2
        # 竖图裁掉上下时，取景往上偏，别把脑袋裁掉
        oy = int(-(sh0 - h) * HEART_CROP_BIAS) if sh0 > h else 0

    sw, sh = max(1, int(iw * k + 0.5)), max(1, int(ih * k + 0.5))
    scaled = pygame.transform.smoothscale(img, (sw, sh))
    if mode == "contain":
        # 整张照片不裁：圆角相片 + 细边，边界干净，一眼看出照片是完整的
        rad = max(4, int(min(sw, sh) * 0.055))
        photo = pygame.Surface((sw, sh), pygame.SRCALPHA)
        photo.blit(scaled, (0, 0))
        photo.blit(rounded_mask(sw, sh, rad), (0, 0),
                   special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(photo, (ox, oy))
        edge = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.rect(edge, (255, 255, 255, 96), (0, 0, sw, sh),
                         width=1, border_radius=rad)
        surf.blit(edge, (ox, oy))
    else:
        surf.blit(scaled, (ox, oy))

    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), heart_polygon(w, h))
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return surf


def heart_targets(n, cx, cy, height):
    """经典心形参数方程，按弧长均匀取样，返回 n 个屏幕坐标。"""
    raw = []
    steps = 1200
    for i in range(steps):
        t = i / steps * TAU
        hx = 16.0 * math.sin(t) ** 3
        hy = 13.0 * math.cos(t) - 5.0 * math.cos(2 * t) \
            - 2.0 * math.cos(3 * t) - math.cos(4 * t)
        raw.append((hx, hy))

    xs = [p[0] for p in raw]
    ys = [p[1] for p in raw]
    k = height / (max(ys) - min(ys))
    mx = (max(xs) + min(xs)) / 2
    my = (max(ys) + min(ys)) / 2
    pts = [((x - mx) * k + cx, -(y - my) * k + cy) for (x, y) in raw]

    seg = []
    total = 0.0
    for i in range(len(pts)):
        p = pts[i]
        q = pts[(i + 1) % len(pts)]
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        seg.append(d)
        total += d

    step = total / n
    out = []
    acc = 0.0
    i = 0
    for kk in range(n):
        want = kk * step
        while acc + seg[i] < want and i < len(pts) - 1:
            acc += seg[i]
            i += 1
        p = pts[i]
        q = pts[(i + 1) % len(pts)]
        t = (want - acc) / seg[i] if seg[i] > 1e-6 else 0.0
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


class Balloon:
    def __init__(self, x, y, scale, target_x, target_y, photo=None, color=None):
        self.scale = scale
        self.base_x = x
        self.x = x
        self.y = y
        self.rx = 28.0 * scale
        self.ry = 34.0 * scale
        self.target_x = target_x
        self.target_y = target_y
        self.photo = photo
        self.photo_idx = None
        self.color = color or random.choice(BALLOON_COLORS)
        self.vy = random.uniform(-56, -30)
        self.phase = random.uniform(0, TAU)
        self.sway = random.uniform(9, 24)
        self.sway_k = 1.0
        self.forming = False
        self.age = 0.0

    def begin_form(self, tx, ty):
        """开始排队：目标换成心形上的点。"""
        self.forming = True
        self.target_x = tx
        self.target_y = ty

    def update(self, dt):
        self.age += dt
        if self.forming:
            k = min(1.0, dt * FORM_EASE)
            self.base_x += (self.target_x - self.base_x) * k
            self.y += (self.target_y - self.y) * k
            self.sway_k += (0.26 - self.sway_k) * min(1.0, dt * 0.9)
        else:
            self.base_x += (self.target_x - self.base_x) * min(1.0, dt * 0.42)
            if self.y > self.target_y:
                self.y += self.vy * dt
                if self.y < self.target_y:
                    self.y = self.target_y
        self.x = self.base_x + math.sin(self.age * 0.9 + self.phase) * self.sway * self.sway_k

    @property
    def draw_y(self):
        bob = math.sin(self.age * 1.1 + self.phase) * (2.0 if self.forming else 4.0)
        if self.forming or self.y <= self.target_y + 0.5:
            return self.y + bob
        return self.y

    @property
    def pop(self):
        return 0.55 + 0.45 * min(1.0, self.age * 3.0)

    def hit(self, pos):
        dx = (pos[0] - self.x) / (self.rx + 2)
        dy = (pos[1] - self.draw_y) / (self.ry + 2)
        return dx * dx + dy * dy <= 1.0


# ==================== 场景绘制 ====================
class Scene:
    def __init__(self):
        self.sky = build_sky()
        self.aurora = build_aurora()
        self.mountains, self.foreground = build_mountains()
        self.frost_far = make_frost(self.mountains, 78)
        self.frost_near = make_frost(self.foreground, 104)
        self.bg = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.glow = pygame.Surface((WIDTH, HEIGHT)).convert()

        self.pts, self.orn = gen_tree()
        self.ground = build_ground_glow()
        self.star_age = 0.0
        self.meteors = []

        # ---- 交互：生长 -> 点击解体成气球 -> 点气球看照片 ----
        self.state = "grow"          # grow / ready / dissolve / balloon
        self.dissolve = 0.0
        self.cut = 1.0               # 当前还"在"树的最高高度比例
        self.balloons = []
        self.balloon_budget = 0.0
        self.balloon_t = 0.0
        self.heart_done = False
        self.heart_fade = 0.0
        self.viewing = None
        self.view_img = None

        self.photo_dir = photo_folder()
        self.photos = load_photos(self.photo_dir)
        self.photo_cache = {}
        self.gloss_cache = {}
        if self.photos:
            print("已加载 %d 张照片：%s" % (len(self.photos), self.photo_dir))
        else:
            print("还没有照片。把照片放进 %s ，或直接把一张照片拖进窗口，爱心里就会出现它。"
                  % self.photo_dir)

        self.btn = pygame.Rect(WIDTH // 2 - 215, HEIGHT - 136, 430, 48)
        self.font_btn = load_font("ui", 18)
        self.btn_surf = self.font_btn.render("点击圣诞树 · 让它变成气球", True, (232, 244, 250))
        self.btn_glow = self.font_btn.render("点击圣诞树 · 让它变成气球", True, (60, 130, 140))
        self.dust = [
            [random.uniform(0, WIDTH), random.uniform(0, HEIGHT),
             random.uniform(6, 26), random.uniform(-9, 9), random.uniform(1, 3)]
            for _ in range(DUST_N)
        ]

        # ---- 下雪：远景细雪 + 近景大雪片（有视差）----
        self.snow_sprites = {r: build_snow_sprite(r, 120 + 16 * r) for r in (1, 2, 3, 4, 5)}
        self.snow = [
            [random.uniform(-40, WIDTH + 40), random.uniform(0, HEIGHT),
             random.uniform(26, 74), random.choice((1, 1, 2, 2, 3)),
             random.uniform(0.4, 1.3), random.uniform(6, 22),
             random.uniform(0.55, 1.15)]
            for _ in range(SNOW_N)
        ]
        self.snow_fg = [
            [random.uniform(-40, WIDTH + 40), random.uniform(0, HEIGHT),
             random.uniform(95, 165), random.choice((3, 4, 4)),
             random.uniform(0.3, 1.0), random.uniform(14, 34),
             random.uniform(1.1, 1.7)]
            for _ in range(SNOW_FG_N)
        ]

        self.font_title = load_font("cursive", 38)
        self.font_code = load_font("mono", 13)

        # 祝福语 + 姓名输入
        self.name_text = NAME_OVERRIDE or ""
        self.name_active = False
        self.name_rect = pygame.Rect(GREET_RIGHT - 330, GREET_Y - 46, 330, 32)
        self.font_name = load_font("ui", 17)
        self.font_greet_cjk = load_font("ui", 30)
        self.name_ph = self.font_name.render("点这里输入姓名", True, (96, 128, 138))
        self.rebuild_title()

        # 心形中间的大照片
        self.heart_photo = None
        self.heart_photo_t = 0.0
        self.heart_photo_a = 0.0
        self.font_heart_hint = load_font("ui", 19)
        self.heart_hint = [
            self.font_heart_hint.render("把照片拖进这个窗口", True, (226, 240, 248)),
            self.font_heart_hint.render("或放进 photos 文件夹", True, (150, 196, 210)),
        ]
        if HEART_OVERRIDE:
            self.set_heart_photo_from(HEART_OVERRIDE)
        elif self.photos:
            self.heart_photo = self.build_heart_photo(self.photos[0])

        self.code_surfs = []
        num_w = self.font_code.size("00")[0]
        for num, text, color in CODE_LINES:
            n = self.font_code.render(num, True, (62, 84, 92))
            t = self.font_code.render(text, True, color)
            self.code_surfs.append((n, t, num_w, text))

        self.title = self.font_title.render("Merry Christmas", True, (238, 244, 255))
        self.title_glow = self.font_title.render("Merry Christmas", True, (70, 120, 140))
        # 姓名变了就重画一次祝福语
        self.rebuild_title()

        self.font_hint = load_font("ui", 15)
        self.hint = self.font_hint.render(
            "移动鼠标转树 · 点气球看照片 · 点上方框输入姓名      R 重播   ESC 退出",
            True, (150, 190, 200))

        self.total_chars = sum(len(t) for (_, _, _, t) in self.code_surfs)

    def build_heart_photo(self, img):
        """按照片比例决定爱心照片的尺寸：特别宽的图给大一点，免得只剩一条细带。"""
        s = HEART_PHOTO_SCALE
        iw, ih = img.get_size()
        r = (iw / max(1, ih)) / (HEART_W / (HEIGHT * HEART_H))
        if r > 1.5:
            s = max(s, 0.90)
        elif r < 0.75:
            s = max(s, 0.74)
        return make_heart_photo(img, HEART_W * s, HEIGHT * HEART_H * s)

    def set_heart_photo_from(self, path):
        """把指定图片放进爱心正中间（拖进窗口也走这里）。"""
        img = load_one_photo(path)
        if img is None:
            return False
        if path.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp")):
            self.photos.insert(0, img)
            self.photo_cache.clear()
        self.heart_photo = self.build_heart_photo(img)
        self.heart_photo_t = 0.45
        self.heart_photo_a = 1.0 if self.heart_done else 0.0
        return True

    def reload_photos(self):
        """按 R 重播时顺手重新扫描 photos 文件夹，新放进去的照片立刻生效。"""
        fresh = load_photos(self.photo_dir)
        if not fresh:
            return 0
        self.photos = fresh
        self.photo_cache.clear()
        if self.heart_photo is None:
            self.heart_photo = self.build_heart_photo(fresh[0])
            self.heart_photo_t = 0.45
            self.heart_photo_a = 0.0
        return len(fresh)

    def rebuild_title(self):
        """拉丁手写体 + 中文姓名（中文用雅黑，手写体没有汉字字形）。"""
        self.name_text = self.name_text[:16]
        shown = self.name_text.strip()
        latin_s = self.font_title.render("Merry Christmas", True, (238, 244, 255))
        latin_g = self.font_title.render("Merry Christmas", True, (70, 120, 140))
        if not shown:
            self.title, self.title_glow = latin_s, latin_g
        else:
            nm = ", " + shown
            cjk = self.font_greet_cjk.render(nm, True, (238, 244, 255))
            cjk_g = self.font_greet_cjk.render(nm, True, (70, 120, 140))
            gap = 6
            w = latin_s.get_width() + gap + cjk.get_width()
            h = max(latin_s.get_height(), cjk.get_height())
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            g = pygame.Surface((w, h), pygame.SRCALPHA)
            s.blit(latin_s, (0, h - latin_s.get_height()))
            g.blit(latin_g, (0, h - latin_s.get_height()))
            s.blit(cjk, (latin_s.get_width() + gap, h - cjk.get_height()))
            g.blit(cjk_g, (latin_s.get_width() + gap, h - cjk.get_height()))
            self.title, self.title_glow = s, g
        self._title_key = self.name_text

    # ---------- 背景 ----------
    def draw_background(self, t):
        self.bg.blit(self.sky, (0, 0))
        ax = int(10 * math.sin(t * 0.13)) - 24
        ay = int(6 * math.sin(t * 0.09 + 1.2)) - 24
        self.bg.blit(self.aurora, (ax, ay), special_flags=pygame.BLEND_RGB_ADD)
        self.bg.blit(self.mountains, (0, 0))
        return self.bg

    # ---------- 树 ----------
    def draw_tree(self, t, angle, grow):
        glow = self.glow
        ca, sa = math.cos(angle), math.sin(angle)
        tick = int(t * 14)
        edge = 0.10                     # 前沿亮度衰减宽度：刚长出来的粒子会闪一下
        cut = self.cut                  # 解体时：高于这个高度比例的粒子已经没了

        for i, p in enumerate(self.pts):
            newness = grow - p[7]
            if newness < 0.0:           # 还没长到
                continue
            fade = 1.0
            if cut < 1.0:
                # 按序号加一点抖动，解体边界不是一条硬生生的水平线
                jit = ((i * 37) % 101) / 101.0 * 0.09 - 0.045
                d = (cut - (p[1] - 0.06) / TREE_H + jit) / 0.12
                if d <= 0.0:
                    continue
                fade = 1.0 if d > 1.0 else d
            pr = project(p[0], p[1], p[2], ca, sa)
            if pr is None:
                continue
            sx, sy, depth = pr
            if sx < 0 or sx >= WIDTH or sy < 0 or sy >= HEIGHT:
                continue

            # 远处暗、近处亮，制造纵深
            k = 1.02 - (depth - CAM_DIST) * 0.030
            if k < 0.52:
                k = 0.52
            elif k > 1.25:
                k = 1.25
            k *= TWINKLE[(i + tick) & 63] * p[6]
            if newness < edge:          # 生长前沿：亮点更像"点亮"而不是"出现"
                k *= 1.0 + 2.2 * (1.0 - newness / edge)
            if fade < 1.0:              # 解体边缘渐隐
                k *= fade

            r = int(p[3] * k)
            g = int(p[4] * k)
            b = int(p[5] * k)
            if r > 255: r = 255
            if g > 255: g = 255
            if b > 255: b = 255

            pygame.draw.circle(glow, (r, g, b), (sx, sy), 1)

        # 挂饰：小圆点 + 外圈光晕
        for oi, (x, y, z, r, g, b, size, order) in enumerate(self.orn):
            if grow < order:
                continue
            fade_o = 1.0
            if cut < 1.0:
                jit = ((oi * 53) % 97) / 97.0 * 0.09 - 0.045
                d = (cut - (y - 0.06) / TREE_H + jit) / 0.12
                if d <= 0.0:
                    continue
                fade_o = 1.0 if d > 1.0 else d
            pr = project(x, y, z, ca, sa)
            if pr is None:
                continue
            sx, sy, depth = pr
            if not (0 <= sx < WIDTH and 0 <= sy < HEIGHT):
                continue
            fade = 1.02 - (depth - CAM_DIST) * 0.030
            if fade > 1.15:
                fade = 1.15
            elif fade < 0.55:
                fade = 0.55
            if grow - order < 0.08:      # 刚挂上去时更亮
                fade *= 1.0 + 1.5 * (1.0 - (grow - order) / 0.08)
            fade *= fade_o
            rr_ = max(1, min(255, int(r * fade)))
            gg_ = max(1, min(255, int(g * fade)))
            bb_ = max(1, min(255, int(b * fade)))
            if size >= 3:
                pygame.draw.circle(glow, (rr_ // 5, gg_ // 5, bb_ // 5), (sx, sy), size + 2)
            pygame.draw.circle(glow, (rr_, gg_, bb_), (sx, sy), size)

    # ---------- 树顶星 ----------
    def draw_star(self, t, angle, grow):
        if self.cut < 0.995:            # 解体一开始，顶上的星就先散了
            return
        # 最后一刻才亮：整棵树长满之后星星"弹"出来
        pop = (grow - 0.972) / 0.028
        if pop <= 0.0:
            return
        if pop > 1.0:
            pop = 1.0
        pop = 1.0 - (1.0 - pop) ** 3                     # 先快后慢的弹出

        top = project(0.0, TREE_H + 0.42, 0.0, math.cos(angle), math.sin(angle))
        if top is None:
            return
        sx, sy, _ = top
        cx, cy = int(sx), int(sy)
        rot = t * 0.35
        scale = 0.25 + 0.75 * pop

        def star_poly(radius, inner_ratio, rot_off):
            pts = []
            for i in range(10):
                r = radius * scale if i % 2 == 0 else radius * inner_ratio * scale
                a = rot + rot_off + i * math.pi / 5
                pts.append((cx + math.cos(a) * r, cy - math.sin(a) * r))
            return pts

        # 由外到内叠加，做出光晕（glow 表面是覆盖式绘制）
        pygame.draw.polygon(self.glow, (24, 42, 50), star_poly(44, 0.45, 0))
        pygame.draw.polygon(self.glow, (92, 146, 164), star_poly(30, 0.45, 0))
        pygame.draw.polygon(self.glow, (206, 232, 246), star_poly(19, 0.44, 0))
        pygame.draw.circle(self.glow, (255, 255, 255), (cx, cy), max(1, int(3 * scale)))

        # 点亮瞬间：一圈迅速扩散并淡出的光晕
        if self.star_age < 1.1:
            fk = self.star_age / 1.1
            rad = 26 + 210 * fk
            bri = int(150 * (1.0 - fk) ** 2)
            if bri > 3:
                pygame.draw.circle(self.glow, (bri, bri, min(255, bri + 20)),
                                   (cx, cy), int(rad), 2)
                pygame.draw.circle(self.glow, (bri // 2, bri // 2, bri),
                                   (cx, cy), int(rad * 0.72), 1)

        if pop < 0.5:                                    # 星星还没成型，先不画尾巴
            return

        # 星星拖尾（向右上的弧线小尾巴）
        n = 64
        tail_k = (pop - 0.5) / 0.5
        for i in range(n):
            k = i / (n - 1)
            px = cx + 175 * k * tail_k
            py = cy - 66 * k * tail_k - 40 * k * k * tail_k
            bri = int(150 * (1 - k) ** 2)
            if bri <= 4:
                continue
            c = (bri, bri, min(255, bri + 18))
            pygame.draw.circle(self.glow, c, (int(px), int(py)), 2 if k < 0.25 else 1)

    # ---------- 流星雨 ----------
    def update_meteors(self, dt):
        for m in self.meteors:
            m.update(dt)
        self.meteors = [m for m in self.meteors if not m.dead]

        if len(self.meteors) < METEOR_MAX and random.random() < 0.085:
            self.meteors.append(Meteor())

    def draw_meteors(self):
        for m in self.meteors:
            fade = 1.0 - (m.age / m.life) ** 3
            if fade <= 0:
                continue
            seg = 18
            prev = (m.x, m.y)
            for i in range(1, seg + 1):
                k = i / seg
                px = m.x - m.dx * m.tail * k
                py = m.y - m.dy * m.tail * k
                bri = int(255 * (1 - k) ** 2.2 * fade)
                if bri > 3:
                    w = 2 if k < 0.40 else 1
                    pygame.draw.line(self.glow, (bri, min(255, bri + 12), 255),
                                     prev, (px, py), w)
                prev = (px, py)
            # 头部亮点
            pygame.draw.circle(self.glow, (255, 255, 255), (int(m.x), int(m.y)), 2)

    def update_snow(self, dt, t):
        """雪花往下飘，带左右摆动和一阵一阵的风。"""
        wind = SNOW_WIND * (0.7 + 0.45 * math.sin(t * 0.21) + 0.15 * math.sin(t * 0.77))
        for p in self.snow + self.snow_fg:
            p[0] += (math.sin(t * p[4] + p[3] * 2.0) * p[5] + wind * p[6]) * dt
            p[1] += p[2] * dt
            if p[1] > HEIGHT + 10:
                p[1] = -10.0
                p[0] = random.uniform(-50, WIDTH + 50)
            if p[0] > WIDTH + 40:
                p[0] = -40.0
            elif p[0] < -40:
                p[0] = WIDTH + 40.0

    def draw_snow(self, screen, near=False):
        for p in (self.snow_fg if near else self.snow):
            spr = self.snow_sprites[p[3]]
            screen.blit(spr, (int(p[0] - spr.get_width() // 2),
                              int(p[1] - spr.get_height() // 2)))

    # ---------- 浮尘 / 雪点 ----------
    def draw_dust(self, dt):
        for d in self.dust:
            d[1] += d[2] * dt
            d[0] += d[3] * dt
            if d[1] > HEIGHT + 10:
                d[1] = -10
                d[0] = random.uniform(0, WIDTH)
            if d[0] < -10:
                d[0] = WIDTH + 10
            elif d[0] > WIDTH + 10:
                d[0] = -10
            b = random.randint(60, 140)
            pygame.draw.circle(self.glow, (b, b, min(255, b + 30)),
                               (int(d[0]), int(d[1])), int(d[4]))

    # ---------- 文本 ----------
    def draw_texts(self, screen, t, grow):
        # 祝福语 + 姓名框：树长到七成之后再浮现，位置在心形右下角
        fa = (grow - 0.55) / 0.45
        if fa > 0.0:
            a = int(255 * (1.0 if fa > 1.0 else fa))
            if self.heart_fade > 0.0:        # 排成心形后标题淡下去，让心形当主角
                a = int(a * (1.0 - 0.30 * self.heart_fade))
            self.title.set_alpha(a)
            self.title_glow.set_alpha(a)
            tx = max(GREET_X - 40, GREET_RIGHT - self.title.get_width())
            ty = GREET_Y
            screen.blit(self.title_glow, (tx + 2, ty + 2))
            screen.blit(self.title_glow, (tx - 1, ty + 1))
            screen.blit(self.title, (tx, ty))
            self.draw_name_box(screen, t, a)

        # 代码字幕：逐字敲出
        revealed = int(max(0.0, t - 1.0) * 58)
        x0, y0 = 28, int(HEIGHT * 0.19)
        lh = 20
        left = revealed
        for idx, (num_s, txt_s, num_w, text) in enumerate(self.code_surfs):
            if left <= 0:
                break
            y = y0 + idx * lh
            screen.blit(num_s, (x0, y))
            cut = min(len(text), left)
            if cut > 0:
                w = self.font_code.size(text[:cut])[0]
                screen.blit(txt_s, (x0 + num_w + 12, y), (0, 0, w, txt_s.get_height()))
            # 光标
            if cut < len(text) and int(t * 3) % 2 == 0:
                wx = x0 + num_w + 12 + (self.font_code.size(text[:cut])[0] if cut else 0)
                pygame.draw.rect(screen, (120, 200, 180), (wx + 1, y, 6, 13))
            left -= len(text)

    # ---------- 姓名输入框 ----------
    def draw_name_box(self, screen, t, alpha):
        r = self.name_rect
        a = max(alpha, 215)          # 输入框是控件，不要跟着标题一起淡没
        card = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        bg = (120, 210, 226, 54) if self.name_active else (90, 150, 166, 34)
        pygame.draw.rect(card, bg, (0, 0, r.w, r.h), border_radius=14)
        border = (170, 238, 248, 230) if self.name_active else (140, 196, 210, 150)
        pygame.draw.rect(card, border, (0, 0, r.w, r.h), width=1, border_radius=14)
        card.set_alpha(a)
        screen.blit(card, r.topleft)

        if self.name_text:
            txt = self.font_name.render(self.name_text, True, (238, 250, 255))
        else:
            txt = self.name_ph
        txt.set_alpha(a)
        screen.blit(txt, (r.x + 12, r.centery - txt.get_height() // 2))

        if self.name_active and int(t * 2) % 2 == 0:
            cx = r.x + 12 + (txt.get_width() + 2 if self.name_text else 0)
            pygame.draw.line(screen, (160, 236, 246),
                             (cx, r.y + 8), (cx, r.y + r.h - 8), 1)

    def set_name_active(self, flag):
        self.name_active = flag
        try:
            if flag:
                pygame.key.start_text_input()
                pygame.key.set_text_input_rect(self.name_rect)
            else:
                pygame.key.stop_text_input()
        except Exception:
            pass

    def add_name(self, text):
        cleaned = "".join(ch for ch in text if ch.isprintable())
        if not cleaned.strip():
            return
        if not self.name_text:
            cleaned = cleaned.lstrip()
        self.name_text = (self.name_text + cleaned)[:16]
        self.rebuild_title()

    def backspace_name(self):
        if self.name_text:
            self.name_text = self.name_text[:-1]
            self.rebuild_title()

    def paste_name(self):
        try:
            if not pygame.scrap.get_init():
                pygame.scrap.init()
            data = pygame.scrap.get(pygame.SCRAP_TEXT)
            if data:
                if isinstance(data, bytes):
                    data = data.decode("utf-8", "ignore")
                self.add_name(data.replace("\x00", "").strip())
        except Exception:
            pass

    # ---------- 解体 / 气球 ----------
    def start_dissolve(self):
        if self.state == "ready":
            self.state = "dissolve"
            self.dissolve = 0.0
            self.cut = 1.0
            self.balloon_budget = 0.0

    def reset(self):
        self.state = "grow"
        self.dissolve = 0.0
        self.cut = 1.0
        self.balloons = []
        self.balloon_budget = 0.0
        self.balloon_t = 0.0
        self.heart_done = False
        self.heart_fade = 0.0
        self.heart_photo_t = 0.0
        self.heart_photo_a = 0.0
        self.viewing = None
        self.view_img = None
        self.star_age = 0.0

    def photo_for(self, balloon, idx):
        key = (idx, balloon.scale)
        surf = self.photo_cache.get(key)
        if surf is None:
            surf = make_photo_surface(self.photos[idx],
                                      balloon.rx * 1.82, balloon.ry * 1.82)
            self.photo_cache[key] = surf
        return surf

    def gloss_for(self, balloon):
        g = self.gloss_cache.get(balloon.scale)
        if g is None:
            g = build_gloss(int(balloon.rx * 2), int(balloon.ry * 2))
            self.gloss_cache[balloon.scale] = g
        return g

    def spawn_balloon(self, angle):
        """在正在解体的那圈高度上随机取一点，生成一只气球；
        目标位置按网格错开，飘散后不会挤成一团。"""
        ca, sa = math.cos(angle), math.sin(angle)
        h = max(0.03, self.cut - random.uniform(0.0, 0.07))
        r = tree_radius(h) * random.uniform(0.45, 1.02)
        a = random.random() * TAU
        pr = project(math.cos(a) * r, TREE_H * h + 0.06, math.sin(a) * r, ca, sa)
        if pr is None:
            return
        x, y = float(pr[0]), float(pr[1])

        cols, rows = 10, 6
        cell = (len(self.balloons) * 37) % (cols * rows)
        cx_ = cell % cols
        cy_ = cell // cols
        tx = WIDTH * (0.18 + 0.78 * (cx_ + 0.5 + random.uniform(-0.28, 0.28)) / cols)
        if tx > WIDTH - 62:
            tx = WIDTH - 62
        ty = HEIGHT * 0.06 + (cy_ + 0.5 + random.uniform(-0.28, 0.28)) * (HEIGHT * 0.44 / rows)
        if ty > y - 110:                      # 别让气球目标高度比出生点还低
            ty = max(60.0, y - 110)

        b = Balloon(x, y, random.choice(BALLOON_SIZES), tx, ty)
        if self.photos:
            idx = len(self.balloons) % len(self.photos)
            b.photo_idx = idx
            b.photo = self.photo_for(b, idx)
        self.balloons.append(b)

    def start_heart_formation(self):
        """让气球慢慢排成一个心形。"""
        if self.heart_done or not self.balloons:
            return
        self.heart_done = True

        cx, cy = WIDTH * 0.5, HEIGHT * 0.42
        n = len(self.balloons)
        h = HEIGHT * HEART_H
        # 单圈：气球顺着心形轮廓排成一串，边界最清楚
        targets = heart_targets(n, cx, cy, h)

        def ang(x, y):
            return math.atan2(y - cy, x - cx)

        # 按围绕中心的角序配对，气球各走各的路，不会互相穿来穿去
        order_b = sorted(range(len(self.balloons)),
                         key=lambda i: ang(self.balloons[i].x, self.balloons[i].draw_y))
        order_t = sorted(range(len(targets)),
                         key=lambda i: ang(targets[i][0], targets[i][1]))
        for bi, ti in zip(order_b, order_t):
            tx, ty = targets[ti]
            self.balloons[bi].begin_form(tx + random.uniform(-5, 5),
                                         ty + random.uniform(-5, 5))

    def update_balloons(self, dt, angle):
        for b in self.balloons:
            b.update(dt)

        if self.state == "balloon":
            self.balloon_t += dt
            if not self.heart_done and self.balloon_t > FORM_DELAY:
                self.start_heart_formation()
            if self.heart_done:
                self.heart_fade = min(1.0, self.heart_fade + dt * 0.45)
                # 心形排好之后，中间的大照片缓缓浮现
                self.heart_photo_t += dt
                self.heart_photo_a = min(1.0, max(0.0, (self.heart_photo_t - 0.45) / 1.3))

        if self.state != "dissolve":
            return
        self.dissolve = min(1.0, self.dissolve + dt / DISSOLVE_TIME)
        self.cut = 1.0 - self.dissolve
        self.balloon_budget += dt * BALLOON_TOTAL / DISSOLVE_TIME * 1.15
        while self.balloon_budget >= 1.0 and len(self.balloons) < BALLOON_TOTAL:
            self.balloon_budget -= 1.0
            self.spawn_balloon(angle)

        if self.dissolve >= 1.0:                 # 收尾：补满剩下的气球
            while len(self.balloons) < BALLOON_TOTAL:
                self.spawn_balloon(angle)
            self.state = "balloon"

    def balloon_at(self, pos):
        for b in reversed(self.balloons):
            if b.hit(pos):
                return b
        return None

    def draw_balloon(self, screen, b):
        cx = int(b.x)
        cy = int(b.draw_y)
        rx, ry = b.rx * b.pop, b.ry * b.pop

        # 气球线（带一点摆动）
        if b.pop > 0.9:
            last = (cx, cy + ry + 4)
            for i in range(1, 9):
                k = i / 8.0
                py = cy + ry + 4 + 44 * b.scale * k
                px = cx + math.sin(b.age * 1.5 + i * 0.7 + b.phase) * 5.0 * k
                pygame.draw.line(screen, (128, 152, 172), last, (px, py), 1)
                last = (px, py)

        body = (int(cx - rx), int(cy - ry), int(rx * 2), int(ry * 2))
        # 外圈柔光
        pygame.draw.ellipse(screen, lerp3(b.color, (10, 20, 26), 0.72),
                            (body[0] - 3, body[1] - 3, body[2] + 6, body[3] + 6))
        pygame.draw.ellipse(screen, b.color, body)

        if b.photo is not None:
            ph = b.photo
            if b.pop < 0.99:
                ph = pygame.transform.smoothscale(
                    ph, (max(1, int(ph.get_width() * b.pop)),
                         max(1, int(ph.get_height() * b.pop))))
            screen.blit(ph, (cx - ph.get_width() // 2, cy - ph.get_height() // 2))
        else:
            pygame.draw.ellipse(screen, lerp3(b.color, (255, 255, 255), 0.34),
                                (body[0] + 6, body[1] + 8, body[2] - 12, body[3] - 16))

        gloss = self.gloss_for(b)
        screen.blit(gloss, (cx - gloss.get_width() // 2, cy - gloss.get_height() // 2))
        pygame.draw.ellipse(screen, lerp3(b.color, (255, 255, 255), 0.62), body, 1)

        # 系口
        kx = int(5 * b.scale)
        pygame.draw.polygon(screen, lerp3(b.color, (0, 0, 0), 0.38),
                            [(cx - kx, cy + int(ry) - 2), (cx + kx, cy + int(ry) - 2),
                             (cx, cy + int(ry) + int(7 * b.scale))])

    def draw_balloons(self, screen):
        for b in sorted(self.balloons, key=lambda x: x.scale):
            self.draw_balloon(screen, b)

    def draw_button(self, screen, t):
        if self.state != "ready":
            return
        pulse = 0.6 + 0.4 * math.sin(t * 3.0)
        r = self.btn
        card = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(card, (10, 32, 40, int(90 + 70 * pulse)), (0, 0, r.w, r.h),
                         border_radius=24)
        pygame.draw.rect(card, (110, 200, 210, int(70 + 90 * pulse)), (0, 0, r.w, r.h),
                         width=1, border_radius=24)
        screen.blit(card, r.topleft)
        screen.blit(self.btn_surf, (r.centerx - self.btn_surf.get_width() // 2,
                                    r.centery - self.btn_surf.get_height() // 2))

    def open_viewer(self, balloon):
        """点气球：用原图（不是缩略图）生成一张放大的椭圆照片。"""
        self.viewing = balloon
        self.view_img = None
        if balloon is None or balloon.photo_idx is None:
            return
        img = self.photos[balloon.photo_idx]
        iw, ih = img.get_size()
        k = min(WIDTH * 0.50 / iw, HEIGHT * 0.66 / ih)
        self.view_img = make_photo_surface(img, iw * k, ih * k)

    def draw_viewer(self, screen):
        b = self.viewing
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((2, 8, 12, 178))
        screen.blit(ov, (0, 0))

        if b.photo is None:
            l1 = self.font_btn.render("这个气球里还没有照片", True, (210, 232, 240))
            l2 = self.font_btn.render("把照片放进 photos 文件夹后按 R 重来", True, (146, 186, 196))
            screen.blit(l1, (WIDTH // 2 - l1.get_width() // 2, HEIGHT // 2 - 26))
            screen.blit(l2, (WIDTH // 2 - l2.get_width() // 2, HEIGHT // 2 + 10))
        elif self.view_img is not None:
            big = self.view_img
            rect = big.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 6))
            pygame.draw.ellipse(screen, lerp3(b.color, (6, 16, 20), 0.55),
                                rect.inflate(22, 22))
            screen.blit(big, rect)
            pygame.draw.ellipse(screen, lerp3(b.color, (255, 255, 255), 0.5),
                                rect.inflate(4, 4), 2)

        tip = self.font_btn.render("点击任意处关闭", True, (150, 186, 196))
        screen.blit(tip, (WIDTH // 2 - tip.get_width() // 2, HEIGHT // 2 + HEIGHT // 3))

# ---------- 一帧 ----------
    def render(self, screen, t, dt, angle, grow):
        screen.blit(self.draw_background(t), (0, 0))
        # 远山积雪：淡白剪影上移一点，只露出脊线
        screen.blit(self.frost_far, (0, -3))

        if grow >= 1.0:
            self.star_age += dt
        else:
            self.star_age = 0.0

        self.glow.fill((0, 0, 0))
        self.draw_tree(t, angle, grow)
        self.draw_star(t, angle, grow)
        self.draw_meteors()
        self.draw_dust(dt)
        # 先叠加发光，再取较亮值：保证暗背景上的粒子依然清晰
        screen.blit(self.glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        screen.blit(self.glow, (0, 0), special_flags=pygame.BLEND_RGB_MAX)
        # 远雪：在树和山之前
        self.draw_snow(screen, near=False)
        # 前景坡地盖住树脚，避免透视留下一个"蘑菇底"
        screen.blit(self.frost_near, (0, -6))     # 坡脊积雪
        screen.blit(self.foreground, (0, 0))

        # 树脚地面光晕（画在前景之上，随生长扩大）
        base = project(0.0, 0.25, 0.0, math.cos(angle), math.sin(angle))
        if base is not None and grow > 0.02:
            bk = (0.30 + 0.70 * min(1.0, grow * 1.25)) * min(1.0, self.cut * 1.6)
            gw = int((520 + 120 * min(1.0, grow)) * bk)
            gh = int(150 * bk)
            if gw > 8 and gh > 6:
                img = pygame.transform.smoothscale(self.ground, (gw, gh))
                screen.blit(img, (int(base[0]) - gw // 2, int(base[1]) - gh // 2),
                            special_flags=pygame.BLEND_RGB_ADD)

        # 爱心中间的大照片（画在气球下面，被气球环绕）
        if self.heart_photo is not None and self.heart_photo_a > 0.01:
            self.heart_photo.set_alpha(int(255 * self.heart_photo_a))
            screen.blit(self.heart_photo,
                        self.heart_photo.get_rect(
                            center=(int(HEART_CX), int(HEART_CY))))
        elif self.heart_done and self.heart_fade > 0.25:
            # 心形排好了但还没有照片：在爱心中间提示怎么放
            a = min(255, int(255 * self.heart_fade))
            y = int(HEART_CY - 26)
            for i, surf in enumerate(self.heart_hint):
                surf.set_alpha(a)
                screen.blit(surf, (int(HEART_CX - surf.get_width() / 2),
                                   y + i * 32))

        self.draw_balloons(screen)
        # 近雪：飘在气球前面，做出前后层次
        self.draw_snow(screen, near=True)
        self.draw_texts(screen, t, grow)
        self.draw_button(screen, t)

        # 操作提示：整棵树长完之后才提示，几秒后淡出
        if 8.0 < t < 18.0 and self.viewing is None:
            a = 255 if t < 16.0 else int(255 * (18.0 - t) / 2.0)
            self.hint.set_alpha(max(0, a))
            screen.blit(self.hint, (WIDTH // 2 - self.hint.get_width() // 2,
                                    HEIGHT - 42))

        if self.viewing is not None:
            self.draw_viewer(screen)


# ==================== 主程序 ====================
def main():
    shot = None
    progress = None
    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        shot = sys.argv[i + 1] if len(sys.argv) > i + 1 else "christmas_tree.png"
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    if "--progress" in sys.argv:            # 调试用：指定生长进度出图（0~1）
        i = sys.argv.index("--progress")
        progress = float(sys.argv[i + 1]) if len(sys.argv) > i + 1 else 1.0
    frames_max = 420
    if "--frames" in sys.argv:              # 调试用：快进多少帧再出图
        i = sys.argv.index("--frames")
        frames_max = int(sys.argv[i + 1]) if len(sys.argv) > i + 1 else 420
    if "--photos" in sys.argv:              # 指定别的照片文件夹
        i = sys.argv.index("--photos")
        if len(sys.argv) > i + 1:
            globals()["PHOTO_DIR_OVERRIDE"] = sys.argv[i + 1]
    if "--name" in sys.argv:                # 直接指定祝福语里的名字
        i = sys.argv.index("--name")
        if len(sys.argv) > i + 1:
            globals()["NAME_OVERRIDE"] = sys.argv[i + 1]
    if "--heart" in sys.argv:               # 直接指定爱心里的那张照片
        i = sys.argv.index("--heart")
        if len(sys.argv) > i + 1:
            globals()["HEART_OVERRIDE"] = sys.argv[i + 1]
    if "--fit" in sys.argv:                 # auto / fill / contain
        i = sys.argv.index("--fit")
        if len(sys.argv) > i + 1 and sys.argv[i + 1] in ("auto", "fill", "contain"):
            globals()["HEART_FIT"] = sys.argv[i + 1]

    pygame.init()
    pygame.display.set_caption("Merry Christmas — 极光 · 流星雨")
    flags = 0
    screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    clock = pygame.time.Clock()

    scene = Scene()
    t = 0.0
    grow_t = 0.0

    if "--dissolve" in sys.argv:            # 调试用：直接看解体到某个进度
        i = sys.argv.index("--dissolve")
        d = float(sys.argv[i + 1]) if len(sys.argv) > i + 1 else 0.5
        d = max(0.0, min(1.0, d))
        scene.dissolve = d
        scene.cut = 1.0 - d
        for _ in range(int(BALLOON_TOTAL * max(0.2, d))):
            scene.spawn_balloon(0.0)
        scene.state = "balloon"
        grow_t = GROW_TIME
        for _ in range(420):                 # 先让气球飘到位，方便看静止效果
            for bb in scene.balloons:
                bb.update(1 / 60.0)
        if "--view" in sys.argv and scene.balloons:      # 调试用：直接打开某个气球的照片
            scene.open_viewer(scene.balloons[0])
    angle = 0.0
    pitch_cur = PITCH
    fullscreen = False
    running = True
    frames = 0
    t0 = time.time() if shot else None

    while running:
        if shot:                       # 出图模式：用固定步长快进，不等真实帧率
            dt = 1.0 / FPS
        else:
            dt = clock.tick(FPS) / 1000.0
            if dt > 0.05:
                dt = 0.05
        t += dt

        # ---- 生长进度 ----
        grow_t += dt
        grow = grow_t / GROW_TIME
        if grow > 1.0:
            grow = 1.0
        if progress is not None:
            grow = max(0.0, min(1.0, progress))
        elif shot:
            grow = 1.0

        # ---- 鼠标控制：左右摆动转树，上下移动换视角 ----
        if grow < 1.0:
            # 生长阶段：自己慢慢转，视觉上是"盘旋上升"
            angle += GROW_SPIN * dt
            pitch_cur = -0.03
            set_pitch(pitch_cur)
        else:
            if shot:
                mx, my = WIDTH // 2, HEIGHT // 2
            else:
                mx, my = pygame.mouse.get_pos()
            nx = max(-1.0, min(1.0, (mx - SCREEN_CX) / SCREEN_CX))
            ny = max(-1.0, min(1.0, (my - SCREEN_CY) / SCREEN_CY))
            # 鼠标居中时给一点点自转，画面不会完全静止
            target_angle = nx * MOUSE_YAW + 0.05 * math.sin(t * 0.35)
            target_pitch = -0.03 - ny * MOUSE_PITCH
            ease = min(1.0, dt * MOUSE_EASE)
            angle += (target_angle - angle) * ease
            pitch_cur += (target_pitch - pitch_cur) * min(1.0, dt * (MOUSE_EASE * 0.7))
            set_pitch(pitch_cur)

        # ---- 树长满后进入"可点击"状态 ----
        if scene.state == "grow" and grow >= 1.0:
            scene.state = "ready"

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.DROPFILE:            # 把照片拖进窗口
                if scene.set_heart_photo_from(ev.file):
                    print("已把这张照片放进爱心：", ev.file)
                else:
                    print("这张图片读不了：", ev.file)
            elif ev.type == pygame.TEXTINPUT:
                if scene.name_active:
                    scene.add_name(ev.text)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if scene.viewing is not None:          # 正在看照片：关闭
                    scene.viewing = None
                elif scene.name_rect.collidepoint(ev.pos):   # 点姓名框
                    scene.set_name_active(True)
                elif scene.name_active:                # 点别处：收起输入框，同时照常响应原本的点击
                    scene.set_name_active(False)
                    if scene.state in ("dissolve", "balloon"):
                        hit = scene.balloon_at(ev.pos)
                        if hit is not None:
                            scene.open_viewer(hit)
                    elif scene.state == "ready":
                        scene.start_dissolve()
                elif scene.state in ("dissolve", "balloon"):
                    hit = scene.balloon_at(ev.pos)     # 点气球看照片
                    if hit is not None:
                        scene.open_viewer(hit)
                elif scene.state == "ready":           # 点树（或按钮）开始解体
                    scene.start_dissolve()
            elif ev.type == pygame.KEYDOWN:
                if scene.name_active:                  # 输入姓名时不响应快捷键
                    if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                        scene.set_name_active(False)
                    elif ev.key == pygame.K_BACKSPACE:
                        scene.backspace_name()
                    elif ev.key == pygame.K_v and (ev.mod & pygame.KMOD_CTRL):
                        scene.paste_name()
                    continue
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key == pygame.K_r:          # 重播生长动画
                    grow_t = 0.0
                    angle = 0.0
                    n = scene.reload_photos()
                    print("重新读取照片：%d 张" % n)
                    scene.reset()
                elif ev.key == pygame.K_f:
                    fullscreen = not fullscreen
                    screen = pygame.display.set_mode(
                        (WIDTH, HEIGHT), pygame.FULLSCREEN if fullscreen else 0)
                elif ev.key == pygame.K_s:
                    name = "christmas_tree_%d.png" % int(t * 10)
                    pygame.image.save(screen, name)
                    print("已保存截图：", name)

        scene.update_meteors(dt)
        scene.update_snow(dt, t)
        scene.update_balloons(dt, angle)
        scene.render(screen, t, dt, angle, grow)
        pygame.display.flip()

        if shot:
            frames += 1
            if frames >= frames_max:
                pygame.image.save(screen, shot)
                print("已生成：", shot)
                if t0 is not None:
                    print("平均帧耗时：%.1f ms" % ((time.time() - t0) * 1000 / frames))
                running = False

    pygame.quit()


if __name__ == "__main__":
    main()  
