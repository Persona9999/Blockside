# 透明底、青髮／洋紅制服原稿 ⇒ art/crew.png（1 欄×14 列、每格 96×192）。
# 用法：python -I src/art/src/make_crew.py [原稿資料夾] [--check 檢視圖.png]
#       python -I src/art/src/make_crew.py --append-stoker 只更新第 14 列。
import argparse
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
RAW = HERE / 'crew-keyed'
DST = HERE.parent / 'crew.png'
L_MID = 100
L_STEP = 4


CW, CH = 96, 192
H_PX = 164                       # 站著的人在格子裡的高度（格高 192 的 85%）
# 列：（立繪, 身高倍率, 道具）
ROWS = [
    ('braid', 1.0, None),          # 0 砲手
    ('chestnut', 0.75, None),      # 1 送藥手（小孩）
    ('first_mate', 1.0, 'sword'),  # 2 軍官
    ('chestnut', 1.0, 'musket'),   # 3 陸戰隊
    ('boatswain', 1.0, None),      # 4 桅頂水手（繩圈）
    ('chestnut', 1.0, None),       # 5 舵手
    ('captain', 1.0, 'sword'),     # 6 船長
    ('surgeon', 1.0, None),        # 7 護士（船醫那張；Tim：醫療艙換成護士）
    ('carpenter', 1.0, None),      # 8 木匠
    ('cook', 1.0, None),           # 9 廚師
    ('sailmaker', 1.0, None),      # 10 帆匠
    ('navigator', 1.0, None),      # 11 航海士
    ('quartermaster', 1.0, None),  # 12 軍需官
    ('stoker', 1.0, None),         # 13 司爐（meadow；青髮／洋紅工作服）
]


def load(raw_dir, name, scale):
    """依原稿 alpha 及指定色分材質，再用面積平均縮圖。"""
    path = raw_dir / (name + '.png')
    with Image.open(path) as src:
        alpha = src.convert('RGBA').getchannel('A')
        bbox = alpha.point(lambda a: 255 if a >= 128 else 0).getbbox()
        if not bbox or alpha.getextrema()[0] != 0 or bbox == (0, 0, src.width, src.height):
            raise ValueError('%s: a transparent source with a visible figure is required' % path)
        pixels = np.asarray(src.convert('RGBA').crop(bbox))

    r, g, b = np.moveaxis(pixels[..., :3].astype(np.int16), -1, 0)
    hair = (g - r >= 22) & (b - r >= 22) & (g * 2 > b) & (b * 2 > g)
    cloth = (r - g >= 28) & (b - g >= 16) & ((r + b) - 2 * g >= 55) & ~hair
    alpha = pixels[..., 3].astype(np.float32) / 255
    h = round(H_PX * scale)
    w = max(1, round(pixels.shape[1] * h / pixels.shape[0]))
    if w > CW - 2:
        raise ValueError('%s: figure too wide for the crew cell (%d px)' % (path, w))

    def box(channel):
        return np.asarray(Image.fromarray(channel).resize((w, h), Image.Resampling.BOX))

    masks = (~hair & ~cloth, hair, cloth)
    coverage = np.stack([box(alpha * mask) for mask in masks], axis=-1)
    visible = coverage.sum(axis=-1) >= 0.5
    owner = coverage.argmax(axis=-1)  # 權重相同時，保留自然色。
    out = np.zeros((h, w, 4), np.uint8)
    for i, mask in enumerate(masks):
        selected = visible & (owner == i)
        weight = alpha * mask
        rgb = np.stack([box(pixels[..., c] * weight) for c in range(3)], axis=-1)
        out[selected, :3] = np.clip(np.rint(rgb[selected] / coverage[selected, i, None]), 0, 255).astype(np.uint8)
    out[..., 3] = np.where(visible, 255, 0)
    return out, visible & (owner == 1), visible & (owner == 2)


def encode(fig, hair, cloth):
    """換色亮度以各角色各材質的中位亮度 100 為基準。"""
    if not hair.any() or not cloth.any():
        raise ValueError('Missing hair or uniform material')
    out = fig.copy()
    y = luma(out[..., :3].astype(np.float32))
    cl = level(y[cloth], float(np.median(y[cloth])))
    hl = level(y[hair], float(np.median(y[hair])))
    old_cloth, old_hair = markers(out)
    out[old_cloth, 1] = 1
    out[old_hair, 0] = 1
    out[cloth, :3] = np.column_stack((cl, np.zeros_like(cl), cl))
    out[hair, :3] = np.column_stack((np.zeros_like(hl), hl, hl))
    return Image.fromarray(out, 'RGBA')


def luma(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def level(y, mid):
    return np.clip(np.round(y / mid * L_MID / L_STEP) * L_STEP, L_STEP, 252).astype(np.uint8)


def cell(fig, prop):
    """一格：腳底（最下面 14 列不透明像素的平均欄）放在格子底邊正中。"""
    c = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
    a = np.asarray(fig)[..., 3] > 0
    foot = np.nonzero(a[-14:])[1].mean() + 0.5
    x0, y0 = int(round(CW / 2 - foot)), CH - 2 - fig.height
    x0 = min(max(0, x0), CW - fig.width)
    c.alpha_composite(fig, (x0, y0))
    d = ImageDraw.Draw(c)
    w, h = fig.width, fig.height
    if prop == 'musket':                                                # 火槍：直立靠在右手邊
        d.line([(x0 + w * 0.80, y0 + h * 0.97), (x0 + w * 0.86, y0 + h * 0.22)], fill=(75, 54, 33, 255), width=3)
    if prop == 'sword':                                                 # 劍：掛在腰間
        d.line([(x0 + w * 0.70, y0 + h * 0.50), (x0 + w * 0.88, y0 + h * 0.78)], fill=(207, 214, 220, 255), width=2)
    return c


def markers(rgba):
    op = rgba[..., 3] > 0
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    return op & (g == 0) & (r == b), op & (r == 0) & (g == b)


def to_png8(rgba):
    """調色盤自己排：0 透明、布與頭髮的標記色每一階一格（精確）、其他顏色 k-means ⇒ 存成 PNG-8。"""
    H, W = rgba.shape[:2]
    mc, mh = markers(rgba)
    lc, lh = np.unique(rgba[mc][:, 0]), np.unique(rgba[mh][:, 1])
    rest = (rgba[..., 3] > 0) & ~mc & ~mh
    n_rest = 255 - 1 - len(lc) - len(lh)
    px = rgba[rest][:, :3].astype(np.float32)
    # k-means：每種顏色的份量 ＝ √點數 ⇒ 小塊的顏色（船醫的綠領巾、航海士的青領巾）也分得到格子（median cut 會把它們併成灰）
    u, cnt = np.unique(px, axis=0, return_counts=True)
    c, _ = kmeans2(np.repeat(u, np.ceil(np.sqrt(cnt)).astype(int), axis=0), n_rest, minit='++', iter=30, seed=1)
    qp = np.clip(np.round(c), 0, 255).astype(np.uint8)
    qp[(qp[:, 1] == 0) & (qp[:, 0] == qp[:, 2]), 1] = 1                # 量化後的顏色也不准撞標記色
    qp[(qp[:, 0] == 0) & (qp[:, 1] == qp[:, 2]), 0] = 1
    idx = np.zeros((H, W), np.uint8)
    idx[mc] = np.searchsorted(lc, rgba[mc][:, 0]) + 1
    idx[mh] = np.searchsorted(lh, rgba[mh][:, 1]) + 1 + len(lc)
    idx[rest] = cKDTree(qp.astype(np.float32)).query(px)[1] + 1 + len(lc) + len(lh)
    pal = [0, 0, 0] + [v for l in lc for v in (int(l), 0, int(l))] + [v for l in lh for v in (0, int(l), int(l))] + qp.reshape(-1).tolist()
    out = Image.fromarray(idx, 'P')
    out.putpalette(pal + [0] * (768 - len(pal)))
    out.info['transparency'] = 0
    return out, (len(lc), len(lh), n_rest)



def append_stoker(raw_dir):
    """保持前 13 列完全不變，可重跑。"""
    old = Image.open(DST).convert('RGBA')
    if old.width != CW or old.height not in (13 * CH, 14 * CH):
        raise ValueError('Expected a 96 px wide crew atlas with 13 or 14 rows')
    fig, hair, cloth = load(raw_dir, 'stoker', 1.0)
    out = Image.new('RGBA', (CW, 14 * CH))
    out.paste(old.crop((0, 0, CW, 13 * CH)), (0, 0))
    out.paste(cell(encode(fig, hair, cloth), None), (0, 13 * CH))
    out.save(DST, optimize=True)
    back = Image.open(DST).convert('RGBA')
    assert np.array_equal(np.asarray(back)[:13 * CH], np.asarray(old)[:13 * CH])


def main():
    parser = argparse.ArgumentParser(description='Pack the transparent, material-keyed Blockside crew artwork.')
    parser.add_argument('raw_dir', nargs='?', type=Path, default=RAW)
    parser.add_argument('--check', type=Path)
    parser.add_argument('--append-stoker', action='store_true')
    args = parser.parse_args()
    if args.append_stoker:
        append_stoker(args.raw_dir)
        return
    cells = Image.new('RGBA', (CW, CH * len(ROWS)))
    check = Image.new('RGBA', (CW * len(ROWS), CH)) if args.check else None
    figures = {}
    for row, (name, scale, prop) in enumerate(ROWS):
        key = (name, scale)
        if key not in figures:
            figures[key] = load(args.raw_dir, name, scale)
        fig, hair, cloth = figures[key]
        if not hair.any() or not cloth.any():
            raise ValueError('%s: missing hair or uniform material' % name)
        cells.paste(cell(encode(fig, hair, cloth), prop), (0, row * CH))
        if check:
            preview = fig.copy()
            preview[hair, :3] = [0, 240, 60]
            preview[cloth, :3] = [240, 0, 220]
            check.paste(cell(Image.fromarray(preview, 'RGBA'), prop), (row * CW, 0))
        print('%2d %-13s hair %4d  cloth %4d' % (row, name, hair.sum(), cloth.sum()))
    rgba = np.asarray(cells)
    out, _ = to_png8(rgba)
    out.save(DST, optimize=True)
    back = np.asarray(Image.open(DST).convert('RGBA'))
    mc, mh = markers(rgba)
    bc, bh = markers(back)
    assert np.array_equal(back[..., 3], rgba[..., 3]), 'Alpha changed during packing'
    assert np.array_equal(bc, mc) and np.array_equal(bh, mh), 'Material mask changed during packing'
    assert np.array_equal(back[mc], rgba[mc]) and np.array_equal(back[mh], rgba[mh]), 'Material brightness changed during packing'
    print('%s (%d x %d, %d bytes)' % (DST, out.width, out.height, os.path.getsize(DST)))
    if check:
        check.save(args.check)


if __name__ == '__main__':
    main()
