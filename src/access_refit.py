"""TASK-1542: ship-specific access refits, applied at game import, in 10 cm ship coordinates."""

# The key is the unmodified Sculpture work and voxel checksum. Never cut a
# hatch in a revised hull until its deck heights and clearances are rechecked.
WORKS = {
    "apex-two-barbados-01m-assembly": ["barbados", 1953826934],
    "summit-boaviagem-01m-assembly": ["boaviagem", 3495481510],
    "ridge-two-centurion-01m-assembly": ["centurion", 884446036],
    "apex-two-galeon-01m-assembly": ["concepcion", 43003890],
    "basecamp-frigate-constitution-01m-assembly": ["constitution", 2946441604],
    "calli-cosecha-01m-assembly": ["cosecha", 1181370962],
    "trailhead-dingyuan-01m-assembly": ["dingyuan", 2112383855],
    "basecamp-ember-01m-assembly": ["ember", 2382798341],
    "summit-night-falcon-01m-assembly": ["falcon", 3141531906],
    "kotoko-fusta-01m-assembly": ["fusta", 2569101526],
    "kaguya-gloire-01m-assembly": ["gloire", 1488394430],
    "pinnacle-voc-01m-assembly": ["kroon", 1685444547],
    "ridge-001-matsushima-01m-assembly": ["matsushima", 401842921],
    "meadow-monitor-01m-assembly": ["monitor", 3487566345],
    "claude-baghlah-01m-assembly": ["najm", 4232715023],
    "kotoko-napoleon-01m-assembly": ["napoleon", 3557320638],
    "basecamp-nightlamp-01m-assembly": ["nightlamp", 975112016],
    "ridge-two-omanescort-01m-assembly": ["omanescort", 3103518077],
    "kiara-phoenix-01m-assembly": ["phoenix", 22357510],
    "gura-pinas-01m-assembly": ["pinas", 2708852536],
    "summit-stormkaap-01m-assembly": ["stormkaap", 3084579075],
    "ridge-two-surat-01m-assembly": ["surat", 2178035527],
    "crest-001-susquehanna-01m-assembly": ["susquehanna", 1143027569],
    "sirius-tidegrave-01m-assembly": ["tidegrave", 2213855239],
    "erina-tradewind-01m-assembly": ["tradewind", 2877281077],
    "gura-tridente-01m-assembly": ["tridente", 830763425],
    "ame-virginia-01m-assembly": ["virginia", 1589310301],
}

# Deck level, deck key, name, walking surface. z is the first clear cell.
BILGES = {
    "barbados": "106:4,280:4",
    "boaviagem": "178:4,249:4",
    "centurion": "160:5,330:5",
    "concepcion": "246:8,495:8",
    "constitution": "267:17,523:17",
    "cosecha": "220:10,420:10",
    "dingyuan": "260:5,440:5",
    "ember": "266:17,510:17,545:17,620:17",
    "kroon": "276:6,580:6",
    "najm": "108:8,240:8",
    "nightlamp": "305:11,385:11,475:17,510:17",
    "omanescort": "155:1,290:1",
    "phoenix": "175:8,380:8",
    "pinas": "247:9,440:9",
    "stormkaap": "178:11,224:7,343:7,417:5,462:6",
    "surat": "155:1,290:1",
    "tidegrave": "201:9,480:9",
    "tradewind": "140:4,221:4",
    "tridente": "265:9,540:9",
}


def refit(h, body, admin):
    key = WORKS.get(h.get("work"))
    if (
        not key
        or key[1] != h["checksum"]
        or any(p.get("meta", {}).get("id", "").startswith("access-") for p in h.get("parts", []))
    ):
        return None
    import numpy as np

    sid = key[0]
    sx, sy, sz = h["size"]
    parts = h["parts"]

    def part(name, meta, points):
        parts.append(
            dict(
                path="access-" + name,
                src=h["work"],
                turn=0,
                mirror="",
                box=[0, 0, 0, sx - 1, sy - 1, sz - 1],
                meta=meta,
                points=points,
            )
        )

    def deck(name, title, level, floor):
        part(
            name,
            dict(
                kind="deck",
                deck=name,
                name=title,
                level=level,
                floor=floor,
                thick=1,
                id="access-" + name,
            ),
            {},
        )

    if sid in BILGES or sid == "fusta":
        regular = [p for p in parts if p.get("meta", {}).get("kind") == "deck"]
        target = (
            "main"
            if sid == "fusta"
            else min(regular, key=lambda p: float(p["meta"]["level"]))["meta"]["deck"]
        )
        next(p["meta"] for p in regular if p["meta"]["deck"] == target)["crew_wait"] = 1
    if sid in BILGES:
        deck("bilge", "艙底", -2, BILGES[sid])
    if sid == "stormkaap":
        deck("loft", "艉部走台", -0.5, "141:47,173:47")
        deck("locker", "艙內平台", -1, "150:29,174:29")
    if sid == "napoleon":
        deck("service", "機艙走台", -0.5, "433:54,448:54,576:56,591:56")
    if sid == "matsushima":
        deck("landing", "中層走台", 3.5, "300:125,323:125")
    if sid in ("phoenix", "tidegrave"):
        deck("stores", "艙內平台", -1, "180:34,390:34" if sid == "phoenix" else "242:32,484:32")
    if sid not in GEOMETRY:
        return body
    xyz = admin._grid_cells(body, h["nchunks"])
    g = np.zeros(h["size"], dtype=np.uint8)
    g[tuple(xyz[:3])] = xyz[3]

    def opening(x, y, z, w, d, height):
        g[x : x + w, y : y + d, z : z + height] = 0

    def ladder(name, x, y, z, run, top, levels):
        # Lower landing, stringers and treads, upper landing. Clear only the
        # stairwell and leave the original solid floor at both landings.
        end = x + run
        col = int(g[x, y, z - 1]) or 104
        step = 1 if run > 0 else -1
        assert abs(run) >= 9 and top - z >= 9
        for j in range(abs(run)):
            u = x + j * step
            b = z + (top - z) * max(0, j - 2) // (abs(run) - 3)
            opening(u, y - 4, b, 1, 9, min(top + 1, b + 17) - b)
        ticks = list(range(z + 3, top - 1, 3))
        pts = []
        cells = set()
        for i, v in enumerate(ticks):
            u = x + step * round(3 + (abs(run) - 6) * i / max(1, len(ticks) - 1))
            pts.append([u, y, v])
            g[u, y - 3 : y + 4, v - 1] = col
            cells.update(u + sx * (yy + sy * (v - 1)) for yy in range(y - 3, y + 4))
        for j in range(2, abs(run) - 1):
            u = x + j * step
            a = z + round((top - z) * (j - 2) / (abs(run) - 4))
            b = z + round((top - z) * (j - 1) / (abs(run) - 4))
            # Each step and both stringers must share a face, even after
            # rounding a steep flight to individual cells.
            tread = [v for xx, _, v in pts if xx == u]
            if not tread and 3 <= j <= abs(run) - 3:
                v = min(pts, key=lambda p: abs(p[0] - u))[2]
                g[u, y - 3 : y + 4, v - 1] = col
                cells.update(u + sx * (yy + sy * (v - 1)) for yy in range(y - 3, y + 4))
                tread = [v]
            a = min([a] + tread)
            b = max([b] + tread)
            for yy in (y - 4, y + 4):
                g[u, yy, a - 1 : b] = col
                cells.update(u + sx * (yy + sy * v) for v in range(a - 1, b))
        loc = [[x, y, z], pts[0], pts[-1], [end, y, top]]
        part(
            name,
            dict(kind="ladders", id="access-" + name, decks=levels),
            {k: [v + 0.5 for v in p] for k, p in zip(("foot", "lo", "hi", "head"), loc)},
        )
        runs = []
        at = 0
        for i in sorted(cells):
            if i == at and runs:
                runs[-1] += 1
            else:
                runs.extend([i - at, 1])
            at = i + 1
        parts[-1]["cellRuns"] = runs

    apply(sid, g, opening, ladder, parts)
    cells = np.nonzero(g)
    colors = g[cells].astype(np.int64)
    h["voxels"] = len(colors)
    h["checksum"] = admin.vox_checksum(*cells, colors)
    h["colors"] = {str(i): int(n) for i, n in enumerate(np.bincount(colors)) if n}
    # Keep the per-material masks aligned with openings in the original planks.
    for field in ("materials", "render"):
        mask = h.get(field)
        if mask and mask.get("runs"):
            occupied = cells[0] + sx * (cells[1] + sy * cells[2])
            mask["runs"] = admin._rs_runs(mask["runs"], sx, sy, 1, occupied)
            if field == "materials" and mask.get("ids"):
                counts = np.asarray(mask["runs"]).reshape(-1, 3)
                mask["voxels"] = {
                    name: int(counts[counts[:, 2] == i, 1].sum())
                    for i, name in enumerate(mask["ids"], 1)
                }
    h["nchunks"], body = admin._grid_chunks(*cells, colors)
    return body


GEOMETRY = set(
    "centurion cosecha phoenix pinas tidegrave constitution ember fusta virginia susquehanna gloire dingyuan falcon monitor napoleon stormkaap matsushima".split()
)


def apply(sid, g, opening, ladder, parts):
    import numpy as np

    if sid == "centurion":
        ladder("hold", 203, 128, 5, 19, 32, "bilge,orlop")
    if sid == "cosecha":
        ladder("hold", 287, 144, 12, 22, 46, "bilge,orlop")
        for x in (160, 176):
            opening(x - 1, 143, 90, 3, 8, 12)
    if sid == "phoenix":
        ladder("hold", 226, 90, 7, 24, 51, "bilge,gun")
    if sid == "pinas":
        ladder("hold", 261, 153, 9, 12, 25, "bilge,orlop")
    if sid == "tidegrave":
        ladder("hold", 322, 129, 9, 34, 66, "bilge,lower")
    if sid in ("constitution", "ember"):
        opening(587 + (66 if sid == "ember" else 0), 139, 42, 3, 8, 14)
    if sid == "fusta":
        opening(88, 76, 10, 15, 9, 12)
        opening(88, 77, 4, 12, 7, 3)
        g[88:100, 77:84, 3] = 104
        next(p["meta"] for p in parts if p.get("meta", {}).get("deck") == "hold")[
            "floor"
        ] = "86:4,100:4,130:6"
        next(p for p in parts if "hold.foot" in p.get("points", {}))["points"]["hold.foot"][2] = 4.5
    if sid == "napoleon":
        for y in (175, 225):
            for x, z in ((438, 54), (577, 56)):
                g[x : x + 10, y - 4 : y + 5, z - 1] = 104
                for u in (x, x + 9):
                    for v in (y - 4, y + 4):
                        supports = np.flatnonzero(g[u, v, : z - 1])
                        if len(supports):
                            g[u, v, supports[-1] + 1 : z - 1] = 104
    if sid == "dingyuan":
        ladder("port", 532, 45, 61, 14, 85, "lower,main")
        ladder("starboard", 626, 149, 61, 14, 85, "lower,main")
    if sid == "falcon":
        ladder("aft", 93, 74, 25, -12, 43, "main,quarter")
    if sid == "gloire":
        ladder("service", 561, 172, 70, 13, 90, "orlop,gun")
    if sid == "susquehanna":
        ladder("service", 560, 170, 50, 12, 66, "orlop,berth")
        m = next(p["meta"] for p in parts if p.get("meta", {}).get("deck") == "gun")
        m.update(walk="495:90,498:94,517:94,520:90", walk_y="142:150")
        # Planked crossing above the transverse casing.
        g[498:518, 142:151, 93] = 104
        g[496:500, 142:151, 90:92] = 104
        g[516:520, 142:151, 90:92] = 104
    if sid == "virginia":
        ladder("passage", 277, 85, 23, 15, 47, "hold,berth")
        ladder("outer", 221, 42, 47, 15, 69, "berth,main")
    if sid == "monitor":
        g[311:315, 60:66, 31] = 104
        next(p for p in parts if "turret.hi" in p.get("points", {}))["points"]["turret.hi"] = [
            312.5,
            60.5,
            32.5,
        ]
        ladder("roof", 263, 56, 35, 9, 64, "")
    if sid == "matsushima":
        p = next(x for x in parts if "barbette.head" in x.get("points", {}))
        p["points"]["barbette.head"] = [302.5, 102.5, 125.5]
        p["points"]["barbette.hi"] = [298.5, 101.5, 122.5]
        g[297:301, 90:104, 121] = 104
        g[300:304, 99:106, 124] = 104
        p["meta"]["barbette.decks"] = "lower,landing"
    if sid == "phoenix":
        g[399:412, 91:98, 50] = 104
        ladder("aft", 196, 99, 34, 12, 51, "stores,gun")
        ladder("fore", 361, 99, 34, 12, 51, "stores,gun")
    if sid == "tidegrave":
        ladder("port", 322, 111, 9, 34, 66, "bilge,lower")
        ladder("aft", 247, 109, 32, 22, 66, "stores,lower")
        ladder("fore", 451, 109, 32, 22, 66, "stores,lower")
    if sid == "stormkaap":
        g[183:194, 133:140, 11] = 104
        opening(183, 133, 12, 11, 7, 13)
        next(p for p in parts if "hold-mag.foot" in p.get("points", {}))["points"]["hold-mag.foot"] = [
            185.5,
            136.5,
            12.5,
        ]
        ladder("loft-steps", 148, 122, 29, 13, 47, "locker,loft")
