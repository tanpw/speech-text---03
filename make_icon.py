from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join([c * 2 for c in h])
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def draw_icon(size: int) -> Image.Image:
    """简易几何：左侧声波 -> 右侧文字线条，扁平/微渐变风格。"""
    # 颜色（可按需改）
    bg = (0, 0, 0, 0)
    left_c = hex_to_rgb("#1E3A8A")  # 深蓝
    right_c = hex_to_rgb("#06B6D4")  # 蓝绿

    img = Image.new("RGBA", (size, size), bg)
    d = ImageDraw.Draw(img)

    # 统一尺度
    pad = max(2, int(size * 0.12))
    stroke = max(2, int(size * 0.10))
    cap_r = stroke // 2

    # 绘制一个圆角底板（提高小尺寸辨识度）
    plate_r = max(4, int(size * 0.22))
    plate = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    plate_fill = (255, 255, 255, 18)  # 轻微底板
    pd.rounded_rectangle(
        [pad // 2, pad // 2, size - pad // 2, size - pad // 2],
        radius=plate_r,
        fill=plate_fill,
        outline=(255, 255, 255, 22),
        width=max(1, int(size * 0.02)),
    )
    img.alpha_composite(plate)

    # 布局：左声波区、右文字区
    x0 = pad
    x1 = size - pad
    y_mid = size // 2

    wave_w = int((x1 - x0) * 0.50)
    text_w = (x1 - x0) - wave_w

    # 声波：3条竖柱+圆头，形成起伏
    # heights 相对值
    rel = [0.40, 0.80, 0.55]
    col_xs = [
        x0 + int(wave_w * 0.22),
        x0 + int(wave_w * 0.46),
        x0 + int(wave_w * 0.70),
    ]

    def grad_color(t: float) -> tuple[int, int, int]:
        return (
            int(lerp(left_c[0], right_c[0], t)),
            int(lerp(left_c[1], right_c[1], t)),
            int(lerp(left_c[2], right_c[2], t)),
        )

    for i, (cx, r) in enumerate(zip(col_xs, rel)):
        h = int((size - 2 * pad) * r)
        y0 = y_mid - h // 2
        y1 = y_mid + h // 2
        t = (cx - x0) / max(1, (x1 - x0))
        c = grad_color(t) + (235,)
        # 主柱
        d.rounded_rectangle(
            [cx - cap_r, y0, cx + cap_r, y1],
            radius=cap_r,
            fill=c,
        )

    # 过渡箭头（用“>”形状的简化几何箭头）
    arrow_x = x0 + wave_w + int(text_w * 0.06)
    arrow_y = y_mid
    arrow_len = max(8, int(size * 0.18))
    arrow_th = max(2, int(size * 0.07))
    t_arrow = (arrow_x - x0) / max(1, (x1 - x0))
    arrow_c = grad_color(t_arrow) + (220,)

    # 两段斜线拼成 >
    p1 = (arrow_x - arrow_len // 2, arrow_y - arrow_len // 2)
    p2 = (arrow_x + arrow_len // 2, arrow_y)
    p3 = (arrow_x - arrow_len // 2, arrow_y + arrow_len // 2)
    d.line([p1, p2, p3], fill=arrow_c, width=arrow_th, joint="curve")

    # 文字线条：3条横线，右侧更趋于蓝绿
    line_left = x0 + wave_w + int(text_w * 0.20)
    line_right = x1 - int(text_w * 0.04)

    # 3条线的y位置
    ys = [
        y_mid - int(size * 0.18),
        y_mid,
        y_mid + int(size * 0.18),
    ]

    # 小尺寸时简化：减少线条长度差
    lens = [1.00, 0.86, 0.72]

    for y, k in zip(ys, lens):
        xr = int(lerp(line_left, line_right, k))
        t = (xr - x0) / max(1, (x1 - x0))
        c = grad_color(t) + (235,)
        # 圆角横线
        d.rounded_rectangle(
            [line_left, y - cap_r, xr, y + cap_r],
            radius=cap_r,
            fill=c,
        )

    return img


def main() -> None:
    out_dir = Path("assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 多尺寸：常用 + 你指定必须包含 64
    sizes = [16, 24, 32, 48, 64, 128, 256]

    images: list[Image.Image] = []
    for s in sizes:
        im = draw_icon(s)
        im.save(out_dir / f"icon_{s}.png")
        images.append(im)

    # 保存 ICO（Pillow 会把多张图片打包进一个 ico）
    ico_path = Path("icon.ico")
    images[0].save(ico_path, format="ICO", sizes=[(s, s) for s in sizes])


if __name__ == "__main__":
    main()
