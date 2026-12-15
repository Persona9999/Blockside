# 區塊職責：《憲法號對轟》的設定後台（TASK-0542）—— config/game.json（各項設定的初始值）與 config/ships/<代號>.json（每艘船一個檔：船隻設定、選船卡片、.vxk 指紋；FAR-85）的唯一寫入端：
#           驗設定、照船隻清單填 template.html 的船標籤、重建單檔成品、匯入新船、重新匯入舊船、合併後重建產物（remerge）；serve 開一頁本機後台（同一組函式）。
# 物理意義：遊戲建置時把 game.json（接回 ships）內嵌進成品（js/00_config.js 讀成 CFG）⇒ 改預設 ＝ 改這份檔再重建，不是改 js。
#           船的 .vxk 由 senate 從雕刻作品匯出到 VoxelKit/_cache/（不入版控），vxk_inline.py 內嵌進成品。
# 失敗處置：設定不合法 ⇒ 列出每一格錯在哪、不寫檔；匯出／建置失敗 ⇒ 原樣印出那支工具的輸出、非零結束；
#           重新匯入失敗 ⇒ 舊的 .vxk 不動（新的先寫到 .new，成功才換上，舊的留成 .prev）。
#           _cache 跟指紋（config/ships/<代號>.json 的 lock）對不上 ⇒ 建置前從版控的成品換回，換不回就擋下（cache_guard）。
#
# 用法（在這個資料夾）：
#   python -I admin.py serve [--port 8642] [--open]  開設定後台（只聽 127.0.0.1）⇒ 瀏覽器開 http://127.0.0.1:8642/（--open 自動開；已經開著 ⇒ 只開頁面）
#     一鍵：雙擊 Blockside 根目錄的 admin.cmd（＝ serve --open）
#   python -I admin.py check                      驗 config/game.json＋config/ships/
#   python -I admin.py build                      照設定重建 ../index.html（Blockside 根目錄 ＝ GitHub Pages 的首頁）
#   python -I admin.py build --code [--base <版>]  只重建程式（入口 index.html；船檔 ships/ 照舊）—— 沒有 VoxelKit/_cache 的機器用，船變了就擋（見「只重建程式」）
#   python -I admin.py build --ship <船的代號> [--base <版>]  只建一艘：這艘（改裝船家族一起）的船檔＋入口，_cache 只要有這幾艘；別的船變了就擋（見「只建一艘」）
#   python -I admin.py shell <外殼設定> [--check]  外掛外殼：拿建好的成品套別的遊戲的外殼寫成另一頁（見「外掛外殼」）
#   python -I admin.py shellsync [--check]        外殼頁跟著核心：這份是別的遊戲的 submodule 時，外層用這份成品套的頁全部重套（.githooks 的 post-* 會叫；見「外殼頁跟著核心」）
#   python -I admin.py layers [--shell]           分層讀數：模擬層直接用到上層的名字；--shell ＝ 核心直接用到外殼（主選單、設定頁；SHELL_UI）的名字、直接碰 #cover 的 DOM（--shell 的兩個數字建置前會擋：都要是 0，TASK-0774）
#   python -I admin.py remerge                    合併後重建產物：git merge 有衝突、來源解完之後跑；入口、船檔、anchor.js、showlod.js、選船縮圖不用手解（見「合併後重建產物」）
#   python -I admin.py split-ships [--no-build]   一次性搬移：game.json 的 ships、ship_cards.json、vxk_lock.json ⇒ 每艘一個檔（FAR-85；見「每艘一個檔的搬移」）
#   python -I admin.py reseg                      船檔照現在的切法重切（ship_segments 改了、這台沒有 _cache 時；解回來逐位元組相同才寫，見「船檔重切」）
#   python -I admin.py import --work <雕刻作品 ID> --id <船的代號> --name <名字>   匯入新船（匯出 .vxk、登記、重建）
#   python -I admin.py metasync --id <船的代號>   只同步 meta 與固定點（作品改了 meta、加了固定點，格子不動；TASK-0572）
#   python -I admin.py reimport --id <船的代號> [--work <作品 ID>]                 重新匯入（換新的 .vxk、印跟上一版的差別、重建）
#   python -I admin.py cache                      _cache/ 缺的、跟指紋不同的 .vxk 從版控那份成品裡解回來（換機器、只改程式時用；建置也會自己做）
#   python -I admin.py ids --id <船的代號> [--dry]  物件 id：發號、指名別的部件的 meta 換成 id、寫回雕刻作品再 metasync（TASK-0715；造船規格 §12）
#   python -I admin.py ropebind [--id <船的代號>]   繩端綁定：成品算好每條繩兩端綁在哪、寫進 .vxk 檔頭、出報表（TASK-0716；匯入、重新匯入、metasync、ids 會自己跑）
#   python -I admin.py cells --id <船的代號>      只寫動力件、梯子、揚弾筒的格子清單（meta、格子不動；TASK-0676 木匠照它還原整件梯子）
#   python -I admin.py relock --id <船的代號>     指紋改成 _cache 現在那份（手動換過 .vxk 時；平常匯入／重新匯入／metasync 會自己更新）
#   加 --no-build：匯入／重新匯入之後不重建（也不烘表演船低模；之後 build 的最後一行列出哪幾型要 showlod）
#   加 --only：匯入／重新匯入之後只建這艘（build --ship）—— _cache 不齊的機器（新機器、Linux 主機）也匯得進一艘船
import argparse, base64, hashlib, json, math, os, posixpath, re, shutil, socket, struct, subprocess, sys, urllib.request, webbrowser, zlib
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_P = os.path.join(HERE, 'config', 'game.json')
TPL = os.path.join(HERE, 'template.html')
OUT = os.path.normpath(os.path.join(HERE, '..', 'index.html'))   # 成品在 Blockside 根目錄（GitHub Pages 發的就是這一份）
PAGE = os.path.normpath(os.path.join(HERE, '..', 'admin.html'))
VKD = os.path.normpath(os.path.join(HERE, '..', 'VoxelKit'))   # Blockside 自己帶一份 VoxelKit（2026-10-15 從 ArtGallery/VoxelKit 複製，853b4e7）
CACHE = os.path.join(VKD, '_cache')
INLINE = os.path.join(VKD, 'vxk_inline.py')
SHIPS_A, SHIPS_B = '—— ships 開始 -->\n', '<!-- ships 結束 -->'


# ───────────────────────── _cache 的指紋（.vxk 跟版控對得上才建） ─────────────────────────
# _cache 不入版控、建置直接讀它 ⇒ 它落後了（別的工作區 reimport／metasync 過、只拿到版控的成品）建置不會叫，成品默默換成舊船
#   （2026-10-14 bc1dfd9：艙房、甲板 meta 全掉）。⇒ 每艘 .vxk 的指紋記在那艘的 config/ships/<代號>.json 的 lock（入版控；FAR-85 以前是 config/vxk_lock.json），建置前比：
#   對得上 ⇒ 照建；對不上 ⇒ 版控的成品裡內嵌的那份對得上指紋就自動換回（原檔留成 .stale）；也對不上 ⇒ 擋下不建（⛔ 不猜哪一份才對）。
#   匯入／重新匯入／metasync 寫了 .vxk 就更新指紋；要改用 _cache 現在那份（例如手動換過檔）⇒ relock。
MUSIC_JS = os.path.join(HERE, 'js', '02_music.js')


def theme_ids():
    """船的主題曲（TASK-0681）：js/02_music.js 的 THEMES 裡有哪些 id（ships[].theme 要是其中一個）。照原文抓 `var THEMES = [` 到下一個 `];` 之間的 `{ id: '…'` —— 抓不到 ⇒ 空（每艘寫了 theme 的都會報錯，不會靜靜放過）。"""
    try:
        t = open(MUSIC_JS, encoding='utf-8').read()
    except OSError:
        return []
    m = re.search(r'^var THEMES = \[(.*?)^\];', t, re.S | re.M)
    return re.findall(r"^  \{ id: '([a-z0-9_-]+)'", m.group(1), re.M) if m else []




def sha1_bytes(b):
    return hashlib.sha1(b).hexdigest()


def vxk_fp(blob):
    """.vxk 的內容指紋（TASK-0586）：header（拿掉 exported_at、照鍵排序）＋格子那一段的 sha1，前面加 c:。
    ⛔ 不用整個檔的 sha1：同一件作品換一台機器重新匯出，匯出時間不同、壓縮串也可能不同 ⇒ 檔案雜湊一定不同，
    就沒辦法拿來「比對來源」（換機器時 _cache 是空的，只能從雕刻作品重新匯出）。跟 VoxelKit/vxk_compare.py 一樣只不比 exported_at。"""
    raw = zlib.decompress(blob, -15)
    n = struct.unpack('<I', raw[4:8])[0]
    return head_fp(json.loads(raw[8:8 + n].decode('utf-8')), raw[8 + n:])


def head_fp(h, body):
    """vxk_fp 拆開的那一半：檔頭 h（dict）＋格子那一段 body ⇒ 指紋（h 不改）。"""
    h = {k: v for k, v in h.items() if k != 'exported_at'}
    hb = json.dumps(h, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return 'c:' + sha1_bytes(hb + body)


def file_fp(path):
    return vxk_fp(open(path, 'rb').read()) if os.path.exists(path) else None


def lock_load():
    """{ .vxk: 指紋 }（記在每艘船自己的 config/ships/<代號>.json 的 lock，FAR-85）。"""
    return src_cfg(work_read)[1]


def lock_save(L):
    old_layout_guard()
    R = recs_read(work_read)
    miss = set(L) - {r['ship'].get('vxk') for r in R.values()}
    if miss:
        raise Fail('船隻清單沒有用 %s 的船 ⇒ 指紋沒地方記（先登記進船隻清單）' % '、'.join(sorted(miss)))
    for r in R.values():
        if L.get(r['ship']['vxk']):
            r['lock'] = L[r['ship']['vxk']]
        else:
            r.pop('lock', None)
    recs_write(R)


def lock_put(vxk):
    """_cache 那份 .vxk 寫好之後：指紋換成它。"""
    L = lock_load()
    L[vxk] = file_fp(os.path.join(CACHE, vxk))
    lock_save(L)
    return '  指紋 %s ← %s（config/ships 那艘的 lock，要跟成品一起提交）' % (vxk, L[vxk][:12])


def built_vxk(html, el):
    m = re.search(r'<script type="application/x-vxk" id="%s">([^<]*)</script>' % re.escape(el), html)
    return base64.b64decode(m.group(1)) if m else None


def cache_guard():
    """建置前：_cache 的每艘 .vxk 對指紋（見上）。回傳要印的行；對不上又換不回 ⇒ Fail。"""
    cfg, L, log, html, dirty = load(), lock_load(), [], None, False
    os.makedirs(CACHE, exist_ok=True)
    for s in cfg['ships']:
        p, want = os.path.join(CACHE, s['vxk']), L.get(s['vxk'])
        if want and not want.startswith('c:') and os.path.exists(p) and sha1_bytes(open(p, 'rb').read()) == want:
            want = L[s['vxk']] = file_fp(p)              # 舊指紋（整個檔的 sha1）對得上 ⇒ 換成內容指紋（TASK-0586）
            dirty = True
            log.append('  指紋 %s：換成內容指紋 %s（舊的是整個檔的 sha1）' % (s['vxk'], want[:14]))
        have = file_fp(p)
        if want is None:                                 # 還沒登記（這個機制之前的船）⇒ 照 _cache 現在那份登記
            if have:
                L[s['vxk']], dirty = have, True
                log.append('  指紋 %s：第一次登記 %s（照 _cache 現在那份）' % (s['vxk'], have[:14]))
            continue
        if have == want:
            continue
        if not os.path.exists(p):
            raise Fail('%s：_cache 沒有這艘（換了機器？）⇒ python -I admin.py cache（從雕刻作品重新匯出、跟指紋比）' % s['vxk'])
        if html is None:
            html = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        b = built_vxk(html, s['el'])                     # 原格式的成品（build --raw）才換得回；壓縮版的網格換成了池子 ⇒ 指紋一定不同
        if b is not None and vxk_fp(b) == want:
            if have:
                shutil.copy2(p, p + '.stale')
            open(p, 'wb').write(b)
            log.append('  ↺ %s：_cache %s 跟指紋 %s 不同 ⇒ 從版控的成品換回%s' % (s['vxk'], (have or '（沒有）')[:12], want[:12], '（原檔留成 %s.stale）' % s['vxk'] if have else ''))
            continue
        raise Fail('%s：_cache %s 跟指紋 %s 不同，成品裡內嵌的也不是指紋那一份 ⇒ 不建（會把船換成別的版本）。\n'
                   '  要用 _cache 現在這份 ⇒ python -I admin.py relock --id %s；要雕刻作品的最新版 ⇒ python -I admin.py reimport --id %s'
                   % (s['vxk'], (have or '（沒有）')[:12], want[:12], s['id'], s['id']))
    if dirty:
        lock_save(L)
    return log


def act_relock(sid):
    cfg = load()
    s = next((x for x in cfg['ships'] if x['id'] == sid), None)
    if not s:
        raise Fail('沒有代號 %s 的船' % sid)
    if not os.path.exists(os.path.join(CACHE, s['vxk'])):
        raise Fail('_cache 沒有 ' + s['vxk'])
    return [lock_put(s['vxk'])]


def act_authors():
    """建造者（Tim 2026-10-15）：每艘船照 _cache 那份 .vxk 檔頭的 owner 記 ships[].author（匯入／重新匯入會自己記；這一支補以前匯入的船）。
    只改不一樣的；檔頭沒有 owner ⇒ 不動、照實列出來。⛔ 不重建（改的只是設定檔，下一次建置才進成品）。"""
    cfg = load()
    log, n = [], 0
    for s in cfg['ships']:
        info = vxk_info(os.path.join(CACHE, s['vxk']))
        own = (info or {}).get('owner')
        if not own:
            log.append('  ⚠ %s（%s）：%s' % (s['name'], s['id'], '_cache 沒有 ' + s['vxk'] if not info else '.vxk 檔頭沒有 owner ⇒ 不動'))
        elif s.get('author') == own:
            log.append('  ＝ %s（%s）：%s' % (s['name'], s['id'], own))
        else:
            log.append('  ✓ %s（%s）：%s → %s' % (s['name'], s['id'], s.get('author') or '（沒記）', own))
            s['author'] = own
            n += 1
    if n:
        save(cfg)
    return ['建造者（ships[].author ← .vxk 檔頭 owner）：改了 %d 艘' % n] + log

MENU = {'play': ('fun', 'real'), 'mode': ('pve', 'eve', 'sandbox', 'observe'), 'sail': ('auto', 'manual', 'off'),
        'gfx': ('low', 'mid', 'high', 'ultra'), 'phx': ('full', 'high', 'mid', 'low')}
SHIP_CFG_KEYS = ('hard', 'flood', 'gunw', 'speed', 'agile', 'upwind', 'base', 'pump', 'avoid')          # 每艘船的船隻設定（壓艙物照船算，不在這裡）；avoid：防撞參數（物件，不是滑桿；js/52_fleet.js avoidCfg）
MAT_ID = r'[a-z][a-z0-9_]{0,31}'                                                      # 材質 ID（TASK-0616）：雕刻作品關聯的 meta material 照它認

def mat_mix_err(mid, mids):
    """混合材質 ID（遊戲 05_material.js matMix；Tim 2026-10-21）：`iron*0.1`、`iron*0.5+oak*0.5`，成分是材質表的 ID 或 air、比例 0～1、加起來 ≤ 1、第一個不是 air。
    純 ID 也收（要在 mids 裡）。回錯誤字串；對 ⇒ None。"""
    if not isinstance(mid, str) or not mid:
        return '要是字串'
    if '*' not in mid and '+' not in mid:
        return None if mid in mids else '材質表沒有 %s' % mid
    tot = 0.0
    for k, q in enumerate(mid.split('+')):
        m = re.fullmatch(r'(' + MAT_ID + r')(?:\*(\d*\.?\d+))?', q)
        if not m:
            return '成分 %s 要寫成 <材質 ID>*<比例>' % q
        f = 1.0 if m.group(2) is None else float(m.group(2))
        if not 0 < f <= 1:
            return '成分 %s 的比例要在 0～1' % q
        if m.group(1) != 'air' and m.group(1) not in mids:
            return '材質表沒有 %s' % m.group(1)
        if k == 0 and m.group(1) == 'air':
            return '第一個成分不能是 air（外觀照第一個成分）'
        tot += f
    return None if tot <= 1 + 1e-9 else '比例加起來 %.3g，要 ≤ 1（沒寫滿的是空氣）' % tot
MAT_KINDS = ('wood', 'metal', 'other')                                               # 材質的分類（後台分組、之後燃燒照它）
MAT_NUMS = (('density', 0.05, 25, '比重（一格 0.1 m ＝ 1 公升 ⇒ 每格幾 kg；橡木 0.7）'), ('hard', 0.05, 50, '硬度倍率（乘在船隻設定的船殼硬度上；橡木 1）'),
            ('flammable', 0, 1, '易燃性（0 ＝ 不會燒、1 ＝ 一點就著；著火照它點、照它燒多久，js/49_burn.js）'))
# 著火（TASK-0717；js/49_burn.js 讀 CFG.burn，⛔ js 裡沒有第二份）：(鍵, 下限, 上限, 說明)；多的鍵、少的鍵都擋
BURN_NUMS = (('tick', 0.05, 2, '一拍幾秒（每格延燒、燒穿、救火照這個節奏）'), ('pace', 0.05, 4, '燒的快慢倍率（熱度、燒穿、延燒、竄火、帆；潑水與下雨照真的時間）'),
             ('ign', 1, 30, '希臘火潑開的點火半徑（格）'), ('ignP', 0, 1, '點火機率（× 材質的 flammable）'), ('ignMax', 1, 2000, '一發最多點著幾格'),
             ('h0', 0.05, 1, '延燒過去的格一開始的熱度（0–1；希臘火點的 ＝ 1）'), ('grow', 0, 5, '熱度每秒長多少（× flammable）'),
             ('spread', 0, 50, '滿熱度時每秒往鄰格試幾次'), ('up', 0, 20, '往上延燒的權重（橫向 ＝ 1）'), ('down', 0, 20, '往下延燒的權重'),
             ('jump', 0, 5, '火苗竄上一層的機率／秒（滿熱度）'), ('jumpZ', 2, 60, '火苗往上竄幾格內'),
             ('life', 1, 600, '橡木滿熱度燒穿要幾秒（× (1.5 − flammable)）'), ('reK', 0, 1, '焦過的格再著火的機率倍率'),
             ('max', 1, 100000, '每艘同時最多燒著幾格'), ('outMax', 1, 5000, '每拍最多燒穿幾格'), ('tintMax', 1, 20000, '每拍最多換色幾格（重建網格的量）'),
             ('crewPer', 1, 2000, '每幾格派一個人救火'), ('crewSpot', 0, 40, '每個火場最多幾個人'), ('crewShip', 0, 200, '每艘最多幾個人救火'),
             ('reach', 1, 100, '站的地方跟火的高度差（格）'), ('douse', 0, 500, '一個人每秒潑掉多少（熱度 × 格）'),
             ('hurt', 0, 200, '火場旁的人每秒燒傷（滿熱度，HP）'), ('hurtR', 0, 100, '燒傷的半徑（格，再加 √格數）'),
             ('keg', 0, 2000, '火場旁的火藥桶每秒扣多少（滿熱度）'), ('kegR', 0, 100, '烤火藥桶的半徑（格，再加 √格數）'),
             ('rain', 0, 10, '露天的格淋雨每秒降多少熱度（暴風雨）'), ('flameK', 0, 50, '火焰高度（格）＝ flameK × √格數（燒到帆）'), ('sailCatch', 0, 10, '火焰碰到帆的著火率／秒'),
             ('sailR', 0, 100, '希臘火潑開時點著帆的半徑（格）'), ('sailV', 0.01, 10, '帆上的火每秒燒多遠（m，橫向）'), ('sailUp', 0, 20, '往上燒快幾倍（垂直時 1＋sailUp）'),
             ('sailBurn', 0.5, 120, '火燒到之後幾秒燒穿成洞'), ('sailHp', 0, 5, '洞的面積比例 × 這個 ⇒ 扣幾成血量'), ('sailDrop', 0.05, 1, '燒掉幾成帆就掉'),
             ('sailJump', 0, 1, '燒口跳到旁邊那面帆的機率'), ('sailJumpR', 0, 100, '跳到旁邊的帆的距離（格）'),
             ('sailCrew', 0, 20, '每面著火的帆派幾個人'), ('cutT', 0, 120, '站到帆底下幾秒才潑熄／割下來'), ('sailReach', 0, 300, '帆腳離露天甲板幾格內潑得到（再高 ⇒ 割下來）'),
             ('rainSail', 0, 5, '下雨熄掉帆火的機率／秒（暴風雨）'),
             ('wetPer', 0, 2000, '潑濕：一個人（或一條水帶的一份）罩得住幾格不延燒、不重新著火'),
             ('hoseK', 0, 100, '一條水帶滿出水 ＝ 幾個人提水桶'), ('hoseR', 0, 1000, '水帶多長（格，平面距離）'), ('hoseZ', 0, 200, '水帶上下夠得到幾格'),
             ('engCrew', 0, 40, '內建消防泵幾個人搖（0 ＝ 沒有內建消防泵）'))
# 廚房（TASK-0720；js/45_galley.js 讀 CFG.galley，⛔ js 裡沒有第二份；加成的 % 在 lim.galley 滑桿）：(鍵, 下限, 上限, 整數?, 說明)；多的鍵、少的鍵都擋
IDLE_NUMS = (('arc', 0, 90, '閒著的砲班（TASK-0722）：射界外再多看幾度'), ('r', 0, 10, '射程的幾倍內都沒有敵艦才算閒著（0 ＝ 關掉：砲班一直守著自己的砲）'),
             ('t', 0.5, 30, '每幾秒判斷一次'), ('hold', 0, 120, '連續閒著幾秒才把砲手放出去當預備水手'))
# 火槍命中率（TASK-0633；js/40_crew.js musketP，沒寫的鍵照程式裡的預設；射程是另一格 lim.musket）
MUSKET_NUMS = (('sigma', 0.001, 0.2, '散布（弧度；1811 年 Brown Bess 試射反推 0.013）'), ('w', 0.1, 3, '露出來的寬（m）'),
               ('h', 0.1, 3, '甲板上的人露出來的高（m；舷牆後面只露上半身）'), ('hTop', 0.1, 3, '從桅頂往下看露出來的高（m）'),
               ('sway', 0, 2, '自己的船晃的影響（秒：散布多 sway × 船轉得多快 rad/s）'))
GALLEY_NUMS = (('cooks', 1, 4, True, '每座爐灶幾位廚師（全船上限 ＝ 船員配置 crew.cook）'), ('cookT', 1, 120, False, '一位效率 1 的廚師做好一鍋（一桌的份）要幾秒'),
               ('stock', 1, 40, True, '爐灶旁最多放幾鍋（開戰時是滿的）'), ('mess', 1, 40, True, '一桌幾個人物（伙夫一趟領一桌的飯）'),
               ('go', 1, 20, True, '同時最多幾個伙夫在路上或在領'), ('fetchT', 0, 30, False, '伙夫在爐灶旁盛飯要站幾秒'), ('waitT', 0, 120, False, '沒鍋可領最多等幾秒'),
               ('hold', 0, 600, False, '吃完滿加成維持幾秒（過了就算餓、開始派伙夫）'), ('fade', 0, 600, False, '之後線性退回 1 要幾秒'),
               ('start', 0, 1, True, '1 ＝ 開局算剛吃過'), ('douse', 0, 1, True, '1 ＝ 史實模式：敵艦進 dousR 內就熄火（不做新的，現成的照領）'), ('dousR', 50, 5000, False, '熄火距離（m）'))
# 航海士、軍需官的加成（TASK-0825；js/39_duty.js 讀 CFG.duty，⛔ js 裡只有沒寫時的同一組預設）：(鍵, 下限, 上限, 說明)；多的鍵、少的鍵都擋
DUTY_NUMS = (('navSpd', 0, 50, '航海士在崗：最高航速加幾 %（推力照平方乘；沒有動力 ⇒ 不會動）'), ('navTurn', 0, 100, '航海士在崗：最大轉向率加幾 %'),
             ('qmFill', 0, 200, '軍需官在崗：送藥手在取用點裝藥包快幾 %'), ('standIn', 0, 1, '航海士／軍需官不在崗、還有軍官能動 ⇒ 加成剩幾成（0 ＝ 不頂替）'))
MAT_OPT = (('metal', 0, 1, '金屬度（選填；0 ＝ 不反光、1 ＝ 金屬：太陽高光＋天空反射；TASK-0627）'), ('rough', 0, 1, '粗糙度（選填；0 ＝ 鏡面、1 ＝ 很霧；沒寫 ＝ 0.5）'),
           ('clear', 0, 0.95, '透明度（選填；0 ＝ 不透明、0.95 ＝ 幾乎看不見；寫了 ⇒ 這種材質的格畫成半透明的平面、看得到後面，反光照 rough 走同一條光滑表面（菲涅耳＋太陽高光）。TASK-0753 玻璃 glass）'),
           ('pen', 1, 5000, '擊穿門檻（選填；每格板厚要幾 kJ，船殼硬度倍率 1 時；寫了 ⇒ 實心彈照能量與入射角判穿／凹／彈，TASK-0621）'))
MAT_BOOL = (('smooth', '平滑（選填 true／false；true ⇒ 這種材質的格沒寫 render 也畫成平滑面＋金屬反光，螺旋槳整份平滑；關聯明寫 render=voxel 照方塊。Tim 2026-10-17：鐵甲、鍋爐開，包銅皮不開）'),)
CREW = {'officers': (0, 8, True), 'helm': (0, 4, True), 'marines': (0, 60, True), 'marineGap': (5, 200, True),
        'top': (0, 8, True), 'monkeys': (0, 2, True), 'handsK': (0, 4, False), 'shelter': (0, 1, True),   # shelter：船員避開露天甲板（TASK-0637；0／1）
        'surgeon': (0, 60, True), 'carpenter': (1, 20, True), 'sailmaker': (1, 20, True), 'cook': (0, 4, True), 'navigator': (0, 1, True), 'quartermaster': (0, 1, True),
        'stokers': (0, 4, True)}   # 司爐：每座鍋爐幾位（TASK-1092，js/40_crew.js stokerCrew；有鍋爐的蒸汽船才上船）   # 航海士、軍需官（TASK-0825，js/39_duty.js）   # 廚師（TASK-0720；有廚房 kind=galley 的船才上船）   # 帆匠（TASK-0699）                                           # 木匠（TASK-0676 ②）                                                                       # 船醫（TASK-0676；有醫療艙才上船）
CREW_SHIP = {'hands': (0, 120, True)}          # 只在每艘船寫（TASK-0570 船隻配置頁的預設）：預備水手人數；沒寫 ＝ lim.hands × handsK
GUN_CREW_MAX = 8                               # 砲班滿編上限（砲旁的站位；遊戲 05_hull.js GUN_CREW_MAX）
GEO_PAIRS = ('marines', 'aimZ', 'deckAim', 'rigAim')
GEO_NUMS = ('center', 'aim', 'marineY', 'qx')   # marineY：陸戰隊量甲板高度的那一欄離中線幾格；qx：沒有舵輪時軍官從外框起點往前幾格（40_crew.js；TASK-1152 窄船）


# ───────────────────────── 讀寫 ─────────────────────────
# 每艘船一個檔（FAR-85；Tim 2026-11-19「ship_cards.json 是否可以改成每艘船一個.json（避免改一艘船全部變動&衝突）」）：
#   config/ships/<代號>.json ＝ { order: 在船隻清單上的順序, ship: 船隻設定（以前 game.json ships[] 那一筆）, card: 選船卡片（shipcheck 量的）, lock: .vxk 的指紋 }；
#   game.json 只放其他設定。load() 照 (order, 代號) 把船接回 ships、放在 SHIPS_AT 那一鍵後面 ⇒ 程式、遊戲讀到的設定跟以前一樣；
#   建置時內嵌的 game.json、ship_cards.json 由這幾個檔組出來（build_srcs），template.html 的船標籤也是建置時才照 ships 填（tpl_fill）。
#   兩條分支各加一艘、各改一艘不同的船 ⇒ 改到的是不同的檔，設定不會衝突；兩條分支同時加的船 order 一樣 ⇒ 照代號排，順序照樣固定。
#   FAR-85 以前的版本（ships 在 game.json 裡、vxk_lock.json、ship_cards.json）照樣讀得到（src_cfg：build --code 對舊版、合併舊分支），不會再寫。
SHIPS_REL = 'src/config/ships'
SHIPS_D = os.path.join(HERE, 'config', 'ships')
CFG_REL, CARDS_REL, LOCK_REL = 'src/config/game.json', 'src/config/ship_cards.json', 'src/config/vxk_lock.json'
SHIPS_AT = 'materials'


def work_ls(d):
    """工作區某個資料夾（根目錄的相對路徑）裡的檔名；沒有 ⇒ []。"""
    p = os.path.join(ROOT, *d.split('/'))
    return sorted(f for f in os.listdir(p) if os.path.isfile(os.path.join(p, f))) if os.path.isdir(p) else []


def ls_of(read, d):
    """read 看得到的那一份，資料夾 d 裡的檔名（GitRead、Overlay 有自己的 ls；其他 ⇒ 工作區）。"""
    f = getattr(read, 'ls', None)
    return f(d) if f else work_ls(d)


def recs_read(read):
    """config/ships/*.json ⇒ { 代號: 那一份 }（read 看得到的那一份）。"""
    R = {}
    for f in ls_of(read, SHIPS_REL):
        if not f.endswith('.json'):
            continue
        p, sid = SHIPS_REL + '/' + f, f[:-5]
        try:
            r = json.loads(read(p).decode('utf-8'))
        except ValueError as e:
            raise Fail('%s 不是 JSON（合併衝突還沒解？）：%s' % (p, e))
        if not (isinstance(r, dict) and isinstance(r.get('ship'), dict) and r['ship'].get('id') == sid and isnum(r.get('order'))):
            raise Fail('%s 要是 { "order": 數字, "ship": { "id": "%s", … } }' % (p, sid))
        R[sid] = r
    return R


def recs_order(R):
    return sorted(R, key=lambda k: (R[k]['order'], k))


def cfg_join(base, R):
    """game.json（沒有 ships）＋每艘一個檔 ⇒ 完整的設定：ships 照 (order, 代號) 排，放在 SHIPS_AT 後面（跟拆開以前同一個鍵順序）。"""
    ships, out = [R[k]['ship'] for k in recs_order(R)], {}
    for k, v in base.items():
        out[k] = v
        if k == SHIPS_AT:
            out['ships'] = ships
    out.setdefault('ships', ships)
    return out


def src_cfg(read):
    """read 看得到的那一份 ⇒ (完整的設定, { .vxk: 指紋 }, 每艘一個檔 { 代號: 那一份 })。
    FAR-85 以前的版本（ships 在 game.json 裡）⇒ 第三個是 None，指紋照 vxk_lock.json。"""
    b = read(CFG_REL)
    if b is None:
        raise Fail('讀不到 ' + CFG_REL)
    base = json.loads(b.decode('utf-8'))
    if 'ships' in base:
        return base, json.loads((read(LOCK_REL) or b'{}').decode('utf-8')), None
    R = recs_read(read)
    return cfg_join(base, R), {r['ship']['vxk']: r['lock'] for r in R.values() if r.get('lock')}, R


def load():
    return src_cfg(work_read)[0]


def dumps(o, ind=0):
    """JSON：純量的陣列、只含純量的短物件寫在一行（diff 好讀）；其餘照縮排。數字照 Python repr（跟 JS 的 JSON.stringify 同一個最短表示）。"""
    pad, pad1 = '  ' * ind, '  ' * (ind + 1)

    def flat(v):
        return not isinstance(v, (dict, list)) or (isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v))
    if isinstance(o, list):
        if all(flat(x) for x in o):
            return json.dumps(o, ensure_ascii=False, separators=(', ', ': '))
        return '[\n' + ',\n'.join(pad1 + dumps(x, ind + 1) for x in o) + '\n' + pad + ']'
    if isinstance(o, dict):
        one = json.dumps(o, ensure_ascii=False, separators=(', ', ': '))
        if all(flat(v) for v in o.values()) and len(one) + len(pad) < 150:
            return one
        return '{\n' + ',\n'.join(pad1 + json.dumps(k, ensure_ascii=False) + ': ' + dumps(v, ind + 1) for k, v in o.items()) + '\n' + pad + '}'
    return json.dumps(o, ensure_ascii=False)


def write_text(path, t):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)
    os.replace(tmp, path)


def rec_text(r):
    return dumps({k: r[k] for k in ('order', 'ship', 'card', 'lock') if k in r}) + '\n'


def recs_write(R):
    """每艘一個檔寫回去：內容變了的才寫（沒動的船沒有 diff）；不在 R 的（船隻清單拿掉的船）刪掉。"""
    os.makedirs(SHIPS_D, exist_ok=True)
    for sid, r in R.items():
        p, t = os.path.join(SHIPS_D, sid + '.json'), rec_text(r)
        if not os.path.exists(p) or open(p, encoding='utf-8', newline='').read() != t:
            write_text(p, t)
    for f in work_ls(SHIPS_REL):
        if f.endswith('.json') and f[:-5] not in R:
            os.remove(os.path.join(SHIPS_D, f))


def old_layout_guard():
    if any(os.path.exists(os.path.join(ROOT, *p.split('/'))) for p in (LOCK_REL, CARDS_REL)) or 'ships' in json.loads(work_read(CFG_REL).decode('utf-8')):
        raise Fail('設定還是 FAR-85 以前的格式（ships 在 game.json 裡、vxk_lock.json、ship_cards.json）⇒ 先 python -I src/admin.py split-ships')


def save(cfg):
    """game.json（ships 以外）＋每艘一個檔。每艘的卡片照代號、指紋照 .vxk 留著（改了代號指紋還在）；
    order：原本的照舊；新的船、在清單上挪了位置的 ⇒ 前一艘的 order ＋ 10（接在最後 ＝ 最大值 ＋ 10）。"""
    old_layout_guard()
    R0 = recs_read(work_read)
    lock = {r['ship'].get('vxk'): r['lock'] for r in R0.values() if r.get('lock')}
    R, last = {}, None
    for s in cfg['ships']:
        r = {k: v for k, v in (R0.get(s['id']) or {}).items() if k != 'lock'}
        r['ship'] = s
        if lock.get(s.get('vxk')):
            r['lock'] = lock[s['vxk']]
        if r.get('order') is None or (last and (r['order'], s['id']) <= last):
            r['order'] = (last[0] if last else 0) + 10
        last, R[s['id']] = (r['order'], s['id']), r
    write_text(CFG_P, dumps({k: v for k, v in cfg.items() if k != 'ships'}) + '\n')
    recs_write(R)


# ───────────────────────── 驗設定 ─────────────────────────
def isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def isint(v):
    return isnum(v) and float(v).is_integer()


def validate(cfg, prev=None):
    """回傳錯誤清單（空 ＝ 合法）。prev：磁碟上原本那份 ⇒ 原本有的鍵不能少（遊戲每一個都會讀）。"""
    E = []

    def err(p, m):
        E.append('%s：%s' % (p, m))
    if not isinstance(cfg, dict):
        return ['整份：不是物件']
    if cfg.get('v') != 1:
        err('v', '要是 1')
    L = cfg.get('limits') or {}
    ms = L.get('maxShips')
    if not (isint(ms) and 2 <= ms <= 16):
        err('limits.maxShips', '2～16 的整數（同時在場最多幾艘；著色器的陣列照它配）')
        ms = 16
    if not (isint(L.get('maskNear')) and 1 <= L.get('maskNear') <= ms):
        err('limits.maskNear', '1～同時在場上限 的整數')
    if not (isint(L.get('fleetMax')) and 2 <= L.get('fleetMax') <= 99):
        err('limits.fleetMax', '2～99 的整數（編成最多幾艘）')
    M = cfg.get('menu') or {}
    for k, opts in MENU.items():
        if M.get(k) not in opts:
            err('menu.' + k, '要是 ' + '／'.join(opts) + ' 其中一個')
    lim = cfg.get('lim')
    if not isinstance(lim, dict) or not lim:
        err('lim', '要是非空物件')
        lim = {}
    for k, r in lim.items():
        if not (isinstance(r, list) and len(r) == 3 and all(isnum(x) for x in r)):
            err('lim.' + k, '要是 [下限, 上限, 預設] 三個數字')
        elif not (r[0] <= r[2] <= r[1]):
            err('lim.' + k, '要 下限 ≤ 預設 ≤ 上限（%s）' % r)
    d = cfg.get('dist')
    if not (isinstance(d, list) and len(d) == 3 and all(isint(x) for x in d) and 1 <= d[0] <= d[2] <= d[1]):
        err('dist', '要是 [下限, 上限, 預設] 三個整數、下限 ≤ 預設 ≤ 上限')
    A = cfg.get('ammo') or {}
    al = A.get('lim')
    if not (isinstance(al, list) and len(al) == 2 and all(isint(x) for x in al) and 0 <= al[0] <= al[1]):
        err('ammo.lim', '要是 [下限, 上限] 兩個整數')
        al = [0, 1e9]
    ak = A.get('k')
    if not (isinstance(ak, list) and len(ak) == 3 and all(isinstance(r, list) and len(r) == 3 and all(isint(x) and al[0] <= x <= al[1] for x in r) for r in ak)):
        err('ammo.k', '要是 3×3 的整數（列 ＝ 實心／爆裂／鏈彈，欄 ＝ 對砲／對帆／對人），每格在 ammo.lim 裡')
    FI = cfg.get('fire')                                                                # 希臘火（TASK-0693；js/28_fire.js）
    if not (isinstance(FI, dict) and isinstance(FI.get('k'), list) and len(FI['k']) == 3 and all(isint(x) and 0 <= x <= 1000 for x in FI['k'])):
        err('fire.k', '要是三個整數（對砲／對帆／對人，%；0～1000）')
    elif not (isnum(FI.get('r')) and 1 <= FI['r'] <= 60):
        err('fire.r', '潑開的半徑（格，1～60）')
    BU = cfg.get('burn')                                                                # 著火（TASK-0717；js/49_burn.js）
    if not isinstance(BU, dict):
        err('burn', '要是物件（著火的參數，見 admin.py BURN_NUMS）')
    else:
        for f, lo, hi, what in BURN_NUMS:
            v = BU.get(f)
            if not (isnum(v) and lo <= v <= hi):
                err('burn.' + f, '%s（%s～%s）' % (what, lo, hi))
        for f in BU:
            if f not in [x[0] for x in BURN_NUMS]:
                err('burn.' + f, '不認得的鍵（admin.py BURN_NUMS 沒有）')
    DU = cfg.get('duty')                                                                # 航海士、軍需官（TASK-0825；js/39_duty.js）
    if not isinstance(DU, dict):
        err('duty', '要是物件（航海士、軍需官的加成，見 admin.py DUTY_NUMS）')
    else:
        for f, lo, hi, what in DUTY_NUMS:
            x = DU.get(f)
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi:
                err('duty.' + f, '%s（%s～%s 的數字）' % (what, lo, hi))
        for f in DU:
            if f not in [x[0] for x in DUTY_NUMS]:
                err('duty.' + f, '不認得的鍵（admin.py DUTY_NUMS 沒有）')
    GA = cfg.get('galley')                                                              # 廚房（TASK-0720；js/45_galley.js）
    if not isinstance(GA, dict):
        err('galley', '要是物件（廚房的參數，見 admin.py GALLEY_NUMS）')
    else:
        for f, lo, hi, it, what in GALLEY_NUMS:
            v = GA.get(f)
            if not ((isint(v) if it else isnum(v)) and lo <= v <= hi):
                err('galley.' + f, '%s（%s～%s 的%s）' % (what, lo, hi, '整數' if it else '數字'))
        for f in GA:
            if f not in [x[0] for x in GALLEY_NUMS]:
                err('galley.' + f, '不認得的鍵（admin.py GALLEY_NUMS 沒有）')
    CG = cfg.get('cargo')                                                               # 載重：設計水線排水量的幾成可以換成貨（js/32_hull.js cargoOf；Tim 2026-10-26）
    if CG is not None:
        if not (isinstance(CG, dict) and set(CG) <= {'merchant', 'war'} and all(isnum(CG[k]) and 0 <= CG[k] <= 1 for k in CG)):
            err('cargo', '{ merchant: 0～1, war: 0～1 }（設計水線排水量的幾成是載重；船寫 role 選哪一個，沒寫 ＝ war）')
    ID = cfg.get('idle')                                                                # 閒著的砲班當預備水手（TASK-0722；js/42_hands.js gunIdle）
    if not isinstance(ID, dict):
        err('idle', '要是物件（閒著的砲班的參數，見 admin.py IDLE_NUMS）')
    else:
        for f, lo, hi, what in IDLE_NUMS:
            v = ID.get(f)
            if not (isnum(v) and lo <= v <= hi):
                err('idle.' + f, '%s（%s～%s）' % (what, lo, hi))
        for f in ID:
            if f not in [x[0] for x in IDLE_NUMS]:
                err('idle.' + f, '不認得的鍵（admin.py IDLE_NUMS 沒有）')
    MK = cfg.get('musket')                                                              # 火槍命中率（TASK-0633；js/40_crew.js musketP）：選填，寫了就驗
    if MK is not None:
        if not isinstance(MK, dict):
            err('musket', '要是物件（火槍命中率的參數，見 admin.py MUSKET_NUMS）')
        else:
            for f, lo, hi, what in MUSKET_NUMS:
                if f in MK and not (isnum(MK[f]) and lo <= MK[f] <= hi):
                    err('musket.' + f, '%s（%s～%s）' % (what, lo, hi))
            for f in MK:
                if f not in [x[0] for x in MUSKET_NUMS]:
                    err('musket.' + f, '不認得的鍵（admin.py MUSKET_NUMS 沒有）')
    G = cfg.get('guns')
    if not isinstance(G, dict) or not G:
        err('guns', '要是非空物件')
        G = {}
    codes = set()
    for k, g in G.items():
        p = 'guns.' + k
        if not isinstance(g, dict):
            err(p, '要是物件')
            continue
        for f in ('code', 'name', 'short'):
            if not (isinstance(g.get(f), str) and g.get(f)):
                err(p + '.' + f, '要是非空字串')
        if g.get('code') in codes:
            err(p + '.code', '跟別的砲種重複（雕刻作品的 meta gun 照它認）')
        codes.add(g.get('code'))
        for f in ('V', 'reload'):
            if not (isnum(g.get(f)) and g.get(f) > 0):
                err(p + '.' + f, '要是正數')
        if not (isnum(g.get('mass')) and g.get('mass') >= 0):
            err(p + '.mass', '要是 ≥ 0 的數字（噸）')
        if not isinstance(g.get('big'), bool):
            err(p + '.big', '要是 true／false')
        if 'hole' in g and not (isnum(g['hole']) and g['hole'] > 0):
            err(p + '.hole', '要是正數（沒寫 ＝ 1）')
        if 'shot' in g and not (isnum(g['shot']) and 0.1 <= g['shot'] <= 500):
            err(p + '.shot', '彈重：0.1～500 kg（沒寫 ＝ pen.ref；能量 ＝ ½ × 彈重 × 初速²，TASK-0621）')
        if 'hpK' in g and not (isnum(g['hpK']) and 0.1 <= g['hpK'] <= 20):
            err(p + '.hpK', '血量倍率：0.1～20（沒寫 ＝ 1；鐵甲砲塔這種整座的才調）')
        if 'burst' in g and not (isint(g['burst']) and 1 <= g['burst'] <= 20):
            err(p + '.burst', '連發：一份彈藥打幾發，1～20 的整數（沒寫 ＝ 1）')
        if 'burstGap' in g and not (isnum(g['burstGap']) and 0.02 <= g['burstGap'] <= 2):
            err(p + '.burstGap', '連發間隔：0.02～2 秒（沒寫 ＝ 0.15）')
        if 'ammos' in g and not (isinstance(g['ammos'], list) and g['ammos'] and len(set(g['ammos'])) == len(g['ammos']) and set(g['ammos']) <= {'solid', 'shell', 'chain'}):
            err(p + '.ammos', '打得出哪幾種彈：solid／shell／chain 的非空清單、不重複（沒寫 ＝ 三種都打；TASK-0828）')
        if 'box' in g and not (isint(g['box']) and 1 <= g['box'] <= 10):
            err(p + '.box', '彈藥量倍率：1～10 的整數（砲旁藥箱放 細節設定的份數 × 它；沒寫 ＝ 1）')
        if 'elev' in g and not (isnum(g['elev']) and 5 <= g['elev'] <= 85):
            err(p + '.elev', '最大仰角：5～85 度（沒寫 ＝ 15 度）')
        if 'lob' in g and not isinstance(g['lob'], bool):
            err(p + '.lob', '曲射：true／false（true ⇒ 走高的那條拋物線，投石機、臼砲）')
        if not (isint(g.get('crew')) and 1 <= g.get('crew') <= 8):
            err(p + '.crew', '1～8 的整數（砲旁的站位只有 8 個）')
        elif not (isint(g.get('min')) and 1 <= g.get('min') <= g.get('crew')):
            err(p + '.min', '1～滿編 的整數')

    def geo(gx, p, full):
        if not isinstance(gx, dict):
            err(p, '要是物件')
            return
        for k, v in gx.items():
            if k == 'spar':
                if v is not None and not (isinstance(v, list) and len(v) == 2 and all(isint(x) for x in v) and v[0] <= v[1]):
                    err(p + '.spar', 'null 或 [z0, z1] 兩個整數')
            elif k in GEO_PAIRS:
                if not (isinstance(v, list) and len(v) == 2 and all(isnum(x) for x in v) and (k == 'marines' or v[0] <= v[1])):
                    err(p + '.' + k, '要是兩個數字' + ('' if k == 'marines' else '、前 ≤ 後'))
            elif k in GEO_NUMS:
                if not isnum(v):
                    err(p + '.' + k, '要是數字')
            else:
                err(p + '.' + k, '不認得的鍵')
        if full:
            for k in ('spar',) + GEO_PAIRS + GEO_NUMS:
                if k not in gx:
                    err(p + '.' + k, '缺')

    def crew(cx, p, full):
        if not isinstance(cx, dict):
            err(p, '要是物件')
            return
        for k, v in cx.items():
            if k == 'guns' and not full:           # 每艘船的砲班滿編 { 砲種: 人 }（TASK-0570）：最少 ＝ 砲種表的 min
                if not isinstance(v, dict):
                    err(p + '.guns', '要是物件')
                    continue
                G = cfg.get('guns') if isinstance(cfg.get('guns'), dict) else {}
                for t, n in v.items():
                    g = G.get(t)
                    if not isinstance(g, dict):
                        err(p + '.guns.' + t, '不認得的砲種')
                    elif not (isint(n) and isint(g.get('min')) and g['min'] <= n <= GUN_CREW_MAX):
                        err(p + '.guns.' + t, '%s～%s 的整數' % (g.get('min'), GUN_CREW_MAX))
                continue
            spec = CREW.get(k) or (None if full else CREW_SHIP.get(k))
            if not spec:
                err(p + '.' + k, '不認得的鍵')
                continue
            lo, hi, it = spec
            if not ((isint(v) if it else isnum(v)) and lo <= v <= hi):
                err(p + '.' + k, '%s～%s 的%s' % (lo, hi, '整數' if it else '數字'))
        if full:
            for k in CREW:
                if k not in cx:
                    err(p + '.' + k, '缺')
    geo(cfg.get('geo0'), 'geo0', True)
    crew(cfg.get('crew0'), 'crew0', True)
    FU, RT = cfg.get('furniture') or {}, cfg.get('rooms') or {}
    for fid, f in FU.items():                            # 道具的數字（js/67_furncfg.js 調得到的那幾格；遊戲照它擺、算抽水、治療）
        for k, lo, hi in (('tpm', 0, 120), ('crew', 1, 12), ('cap', 0, 300), ('hold', 1, 4), ('rate', 1, 10), ('doc', 0, 1), ('hp', 10, 1000)):   # rate：躺在上面治療快幾倍、doc：要船醫才收傷員（手術台；js/44_medic.js）
            if isinstance(f, dict) and k in f and not (isnum(f[k]) and lo <= f[k] <= hi):
                err('furniture.%s.%s' % (fid, k), '%s～%s 的數字' % (lo, hi))
        if isinstance(f, dict) and 'auto' in f and not (isint(f['auto']) and 1 <= f['auto'] <= 4):
            err('furniture.%s.auto' % fid, '1～4 的整數（每船至少幾張）')
        if isinstance(f, dict) and 'autoDeck' in f and not (isint(f['autoDeck']) and 0 <= f['autoDeck'] <= 4):   # 抽水機（TASK-0604；js/45_pumps.js pumpFill）：甲板是自動的時候擺幾台
            err('furniture.%s.autoDeck' % fid, '0～4 的整數（甲板是自動的時候每船擺幾台；0 ＝ 不擺）')
        for k, lo, hi in (('wood', 0, 20000), ('cloth', 0, 20000), ('carry', 10, 2000)):   # 木工台的木材（js/46_carpenter.js）、帆布櫃的帆布（js/47_sailmaker.js）
            if isinstance(f, dict) and k in f and not (isint(f[k]) and lo <= f[k] <= hi):
                err('furniture.%s.%s' % (fid, k), '%s～%s 的整數' % (lo, hi))
        hb = (f.get('buff') or {}).get('heal') if isinstance(f, dict) else None
        if hb is not None and not (isnum(hb) and 0 <= hb <= 1):
            err('furniture.%s.buff.heal' % fid, '0～1（治療速度加成）')
        st = f.get('staff') if isinstance(f, dict) else None                # 設施配員（TASK-0676；js/36_rooms.js staffSlots）：{ 職位: 每件幾位 }
        if st is not None and not (isinstance(st, dict) and all(k in ('surgeon', 'carpenter', 'sailmaker') and isint(v) and (1 if k in ('carpenter', 'sailmaker') else 0) <= v <= 4 for k, v in st.items())):
            err('furniture.%s.staff' % fid, '{ surgeon: 0～4、carpenter: 1～4、sailmaker: 1～4 的整數 }（每件配幾位；木匠、帆匠每船至少一位）')
        if isinstance(f, dict) and (f.get('role') == 'post') != ('post' in f) or isinstance(f, dict) and 'post' in f and f['post'] not in ('officer', 'monkey', 'marine'):   # 站位（TASK-1225；js/40_posts.js）：role post ⇔ 寫了職位
            err('furniture.%s.post' % fid, 'role post 要寫 post：officer｜monkey｜marine（站位物件：甲板編輯器擺的那個職位站哪裡）')
    PT = cfg.get('parts')                                 # 零件表（TASK-0714；admin.py parts 寫的）：{ guns: { 砲種: { 砲架類別: '<船 id>#<模型 id>' } } }
    if PT is not None:
        G0 = cfg.get('guns') if isinstance(cfg.get('guns'), dict) else {}
        SID = {x.get('id') for x in (cfg.get('ships') or []) if isinstance(x, dict)}
        PG = PT.get('guns') if isinstance(PT, dict) else None
        if not (isinstance(PT, dict) and set(PT) <= {'guns'} | set(FIT_KINDS) and isinstance(PG, dict)):
            err('parts', '零件表 { guns: { 砲種: { 砲架類別: "<船 id>#<模型 id>" } }, <kind>: { "<船 id>#<模型 id>": 名字 } }（python -I admin.py parts 寫的，別手改）')
        else:
            for t, v in PG.items():
                if t not in G0 or not isinstance(v, dict) or not all(isinstance(r, str) and r.count('#') == 1 and r.split('#')[0] in SID and ID_RE.fullmatch(r.split('#')[1]) for r in v.values()):
                    err('parts.guns.' + str(t), '砲種要在 guns 裡，值 { 砲架類別: "<船 id>#<模型 id>" }、船要在 ships 裡（python -I admin.py parts 重產）')
            for k in set(PT) - {'guns'}:
                v = PT[k]
                if not (isinstance(v, dict) and all(isinstance(r, str) and r.count('#') == 1 and r.split('#')[0] in SID and isinstance(n, str) for r, n in v.items())):
                    err('parts.' + k, '{ "<船 id>#<模型 id>": 名字 }、船要在 ships 裡（python -I admin.py parts 重產）')
    KY = cfg.get('keys')                                  # 鍵位的出廠預設（js/66_keys.js：{ 動作: 鍵 }；動作的清單在遊戲裡 ⇒ 這裡只驗形狀，認不得的動作遊戲不收）
    if KY is not None:
        if not isinstance(KY, dict):
            err('keys', '要是 { 動作: 鍵 }')
        else:
            for a, k in KY.items():
                if not (isinstance(k, str) and 1 <= len(k) <= 12) or re.match(r'^(escape|arrow(up|down|left|right)|tab|capslock|meta|os|control|contextmenu|f\d+|\?)$', k):
                    err('keys.%s' % a, '一個鍵（KeyboardEvent.key 小寫，空白鍵 ＝ " "；Esc、方向鍵、Tab、F1–F12 不能綁）')
    RP = cfg.get('report')                                 # 問題回報送到 Discord（js/01_gl.js errPost；Tim 2026-10-18「幫我額外傳送資訊到這個Discord webhook」）：webhook 空 ⇒ 沒有「送出回報」
    if RP is not None:
        if not isinstance(RP, dict):
            err('report', '要是 { webhook, cooldown, perSession }')
        else:
            for k in RP:
                if k not in ('webhook', 'cooldown', 'perSession'):
                    err('report.' + k, '不認得的鍵（webhook、cooldown、perSession）')
            wh = RP.get('webhook')
            if wh and not (isinstance(wh, str) and wh.startswith('x1:') and HOOK_RE.match(hook_dec(wh))):
                err('report.webhook', '要是加密過的 Discord webhook（x1:…；在設定後台貼明文網址，存檔時自動加密）；空字串 ＝ 不送'
                    if isinstance(wh, str) and HOOK_RE.match(wh) else '解不開或不是 Discord webhook 網址（https://discord.com/api/webhooks/<id>/<token>）；空字串 ＝ 不送')
            if 'cooldown' in RP and not (isnum(RP['cooldown']) and 10 <= RP['cooldown'] <= 3600):
                err('report.cooldown', '兩次送出至少隔幾秒：10～3600')
            if 'perSession' in RP and not (isint(RP['perSession']) and 1 <= RP['perSession'] <= 50):
                err('report.perSession', '開一次遊戲最多送幾則：1～50')
    for kd, f in (cfg.get('drvparts') or {}).items():     # 動力件（TASK-0653；js/31_drive.js DRVP、67_furncfg.js DRV_ITEMS）
        if kd not in DRV_KINDS + VOXM_KINDS + HPM_KINDS or not isinstance(f, dict):
            err('drvparts.%s' % kd, '種類只有 ' + '／'.join(DRV_KINDS + VOXM_KINDS + HPM_KINDS))
            continue
        for k, lo, hi in (('lo', 0, 0.95), ('hi', 0.05, 1), ('wet', 0, 1), ('cell', 0, 1), ('hpK', 0.1, 5)):
            if k in f and not (isnum(f[k]) and lo <= f[k] <= hi):
                err('drvparts.%s.%s' % (kd, k), '%s～%s 的數字' % (lo, hi))
        if isnum(f.get('lo')) and isnum(f.get('hi')) and not f['lo'] < f['hi']:
            err('drvparts.%s' % kd, 'lo（剩幾成就沒力）要小於 hi（剩幾成還是全力）')
    for sec, most in (('teamCloth', 8), ('hairColors', 16)):   # 船員換色（js/41_crew_art.js：隊色照船的 team、髮色每人挑一個；著色器的表最多 8 隊、16 色）
        T = cfg.get(sec)
        if T is None:
            continue
        if not (isinstance(T, dict) and 1 <= len(T) <= most):
            err(sec, '要是 { 英文 ID: [R, G, B] }，1～%d 個' % most)
            continue
        for k, c in T.items():
            if not (re.match(r'^[a-z][a-z0-9_]*$', k) and isinstance(c, list) and len(c) == 3 and all(isint(x) and 0 <= x <= 255 for x in c)):
                err('%s.%s' % (sec, k), 'ID 英文小寫；顏色 [R, G, B] 各 0～255 的整數')

    def rooms(rm, p):
        # 甲板與艙房的預設（TASK-0568；遊戲 36_rooms.js）：{ 房名: '類型'（艙房自動擺滿）｜{ type, items: [{ it, x, y, r }] }（自訂；甲板 type=deck）}
        #   房名、格子要船型才驗得了 ⇒ 這裡只驗形狀；開戰時遊戲照格子再驗一次（擺不下的不擺）
        if not isinstance(rm, dict):
            return err(p, '要是物件 { 房名: 類型或擺法 }')
        for k, v in rm.items():
            q = p + '.' + k
            if isinstance(v, str):
                if v not in RT or RT[v].get('deck'):
                    err(q, '不認得的艙房類型 %s（rooms 裡的：%s）' % (v, '、'.join(x for x in RT if not RT[x].get('deck'))))
                continue
            if not (isinstance(v, dict) and v.get('type') in RT and isinstance(v.get('items'), list)):
                err(q, "要是類型字串或 { type, items }")
                continue
            for j, it in enumerate(v['items']):
                if not (isinstance(it, dict) and it.get('it') in FU and isint(it.get('x')) and isint(it.get('y')) and 0 <= it['x'] < 400 and 0 <= it['y'] < 400 and it.get('r', 0) in (0, 1)):
                    err('%s.items[%d]' % (q, j), '{ it: 物品, x, y: 0～399 的整數, r: 0 或 1 }')
                elif RT[v['type']].get('items') and it['it'] not in RT[v['type']]['items']:
                    err('%s.items[%d]' % (q, j), '%s 不能擺在 %s' % (it['it'], v['type']))
    DV = cfg.get('drive')                                # 動力（TASK-0630，31_drive.js）：kDrag 水阻係數、side 帆的側向力、tele 俥鐘每一格的航速比例、teleNames 名字
    if DV is not None:
        if not isinstance(DV, dict):
            err('drive', '要是物件')
        else:
            if 'kDrag' in DV and not (isnum(DV['kDrag']) and DV['kDrag'] > 0):
                err('drive.kDrag', '正數（水阻係數：k ＝ kDrag × 排水量^⅔）')
            if 'side' in DV and not (isnum(DV['side']) and 0 <= DV['side'] <= 3):
                err('drive.side', '0～3（帆的側向力 ＝ 推力 × side × |sin 相對風向|）')
            T = DV.get('tele')
            if T is not None and not (isinstance(T, list) and len(T) >= 2 and all(isnum(x) and -1 <= x <= 1 for x in T) and 1 in T):
                err('drive.tele', '俥鐘每一格的航速比例：−1～1 的數字清單，要有 1（全速前進）')
            N = DV.get('teleNames')
            if N is not None and not (isinstance(N, list) and isinstance(T, list) and len(N) == len(T) and all(isinstance(x, str) and x for x in N)):
                err('drive.teleNames', '跟 tele 一樣多個名字')
            if 'partCheck' in DV and not isinstance(DV['partCheck'], bool):
                err('drive.partCheck', 'true／false（動力件檢查：戰鬥中數主機、鍋爐、軸還剩幾成；預設關，TASK-0673）')
    PN = cfg.get('pen', {})                              # 實心彈與爆裂彈照能量算（TASK-0621；js/21_gunnery.js 的 PEN）：沒寫的鍵照程式裡的預設
    if not isinstance(PN, dict):
        err('pen', '要是物件')
    else:
        for f, lo, hi, what in (('lo', 0, 5, '擊穿機率曲線的下緣（比值低於它 ⇒ 0）'), ('hi', 0.1, 10, '上緣（比值高於它 ⇒ 必穿）'), ('k', 0.2, 10, '曲線的次方（越大 ⇒ 下緣附近越難）'),
                                ('rico', 30, 89, '彈開的入射角（度，跟法線的夾角）'), ('wood', 0.05, 20, '打木頭每消耗一單位扣幾 kJ（船殼硬度倍率 1）'), ('splinter', 1, 1000, '碎片傷人的基準能量（kJ）'),
                                ('shellR', 1, 20, '爆裂彈的爆炸半徑（格；24 磅、船殼硬度倍率 1 的橡木）'), ('shellHard', 0, 2, '爆炸半徑照硬度打折的次方'), ('ref', 0.1, 500, '沒寫彈重的砲當幾 kg'),
                                ('uwMin', 0, 500, '落水後繼續走的最小彈重（kg；TASK-0642）'), ('uwDrag', 0.001, 1, '水的阻力（每走 1 m 速度 × e^(−uwDrag／半徑)）'),
                                ('muzzle', 0, 1, '帶裝甲的砲被打中砲口、砲被打飛時砲班另外吃的那一份的倍率（TASK-0644）')):
            if f in PN and not (isnum(PN[f]) and lo <= PN[f] <= hi):
                err('pen.' + f, '%s：%s～%s' % (what, lo, hi))
        for f in PN:
            if f not in ('lo', 'hi', 'k', 'rico', 'wood', 'splinter', 'shellR', 'shellHard', 'ref', 'uwMin', 'uwDrag', 'muzzle'):
                err('pen.' + f, '不認得的鍵')
        if isnum(PN.get('lo', 0.4)) and isnum(PN.get('hi', 1.3)) and PN.get('lo', 0.4) >= PN.get('hi', 1.3):
            err('pen.hi', '要大於 lo')
    MT = cfg.get('materials')                            # 材質表（TASK-0616）：{ default: ID, list: { ID: { name, kind, density, hard, flammable } } }；ID 英文小寫，雕刻那側關聯 meta material 寫它
    MIDS = set()
    THEME_IDS = theme_ids()
    if not (isinstance(MT, dict) and isinstance(MT.get('list'), dict) and MT['list']):
        err('materials', '要是 { default: 材質 ID, list: { ID: 參數 } }，list 至少一種')
    else:
        for k, m in MT['list'].items():
            p = 'materials.list.' + k
            if not re.fullmatch(MAT_ID, k):
                err(p, '材質 ID：小寫英文開頭、只有小寫英文數字底線（雕刻作品的 meta material 照它認）')
            MIDS.add(k)
            if not isinstance(m, dict):
                err(p, '要是物件')
                continue
            if not (isinstance(m.get('name'), str) and m['name'].strip()):
                err(p + '.name', '要有顯示名')
            if m.get('kind') not in MAT_KINDS:
                err(p + '.kind', '要是 ' + '／'.join(MAT_KINDS) + ' 其中一個（分類）')
            for f, lo, hi, what in MAT_NUMS:
                if not (isnum(m.get(f)) and lo <= m[f] <= hi):
                    err(p + '.' + f, '%s：%s～%s' % (what, lo, hi))
            for f, lo, hi, what in MAT_OPT:
                if f in m and not (isnum(m[f]) and lo <= m[f] <= hi):
                    err(p + '.' + f, '%s：%s～%s' % (what, lo, hi))
            for f, what in MAT_BOOL:
                if f in m and not isinstance(m[f], bool):
                    err(p + '.' + f, what)
            for f in m:
                if f not in ('name', 'kind') and f not in [x[0] for x in MAT_NUMS + MAT_OPT + MAT_BOOL]:
                    err(p + '.' + f, '不認得的鍵')
        if MT.get('default') not in MIDS:
            err('materials.default', '要是材質表裡的一種（沒寫材質的船、子作品都用它）')
    S = cfg.get('ships')
    if not (isinstance(S, list) and S):
        err('ships', '至少要有一艘')
        S = []
    # 改裝船（TASK-0657）：原船要在清單裡（打包時格子存成跟它的差 ⇒ 兩艘要一起匯入）、不成環
    byid = {s.get('id'): s for s in S if isinstance(s, dict)}
    for s in S:
        if not (isinstance(s, dict) and isinstance(s.get('variant_of'), str) and s['variant_of'] != s.get('id')):
            continue
        seen, cur = [s.get('id')], s
        while isinstance(cur.get('variant_of'), str):
            nxt = byid.get(cur['variant_of'])
            if nxt is None:
                err('ships[%s].variant_of' % s.get('id'), '原船 %s 不在船隻清單裡 ⇒ 先匯入原船（改裝船存成跟它的差，兩艘要一起在）' % cur['variant_of'])
                break
            if nxt.get('id') in seen:
                err('ships[%s].variant_of' % s.get('id'), '原船成環：%s' % ' → '.join(seen + [nxt.get('id')]))
                break
            seen.append(nxt.get('id'))
            cur = nxt
    ids, els = set(), set()
    for i, s in enumerate(S):
        p = 'ships[%d]' % i
        if not isinstance(s, dict):
            err(p, '要是物件')
            continue
        p = 'ships[%s]' % s.get('id', i)
        if not (isinstance(s.get('id'), str) and re.fullmatch(r'[a-z][a-z0-9_]{0,31}', s['id'])):
            err(p + '.id', '小寫英文開頭、只有小寫英文數字底線（網址 ?blue= 與存檔用它）')
        elif s['id'] in ids:
            err(p + '.id', '重複')
        ids.add(s.get('id'))
        if not (isinstance(s.get('el'), str) and re.fullmatch(r'[a-z][a-z0-9-]{0,47}', s['el'])):
            err(p + '.el', '內嵌標籤的 id：小寫英文開頭、只有小寫英文數字與 -')
        elif s['el'] in els or s['el'] in ('game-config',):
            err(p + '.el', '重複')
        els.add(s.get('el'))
        if not (isinstance(s.get('name'), str) and s['name'].strip()):
            err(p + '.name', '要有名字')
        if not (isinstance(s.get('vxk'), str) and re.fullmatch(r'[A-Za-z0-9_.-]+\.vxk', s['vxk'])):
            err(p + '.vxk', '_cache 裡的檔名（xxx.vxk）')
        if not isinstance(s.get('work', ''), str):
            err(p + '.work', '雕刻作品 ID（字串）')
        if 'material' in s and mat_mix_err(s['material'], MIDS):
            err(p + '.material', '全船預設材質要是材質表裡的一種（%s）或混合材質（%s）；沒寫 ＝ materials.default' % ('、'.join(sorted(MIDS)), mat_mix_err(s['material'], MIDS)))
        if 'matMap' in s:                                # 這一艘遊戲裡換掉的材質（作品不動；05_material.js hullMaterials）：{ 作品裡的材質 ID: 換成的材質（可以是混合材質）}
            if not (isinstance(s['matMap'], dict) and s['matMap']):
                err(p + '.matMap', '要是 { 材質 ID: 換成的材質 }，至少一筆')
            else:
                for k, v in s['matMap'].items():
                    if not re.fullmatch(MAT_ID, k):
                        err(p + '.matMap.' + k, '鍵要是作品裡的材質 ID')
                    elif mat_mix_err(v, MIDS):
                        err(p + '.matMap.' + k, mat_mix_err(v, MIDS))
        if 'zw0' in s and not (isint(s['zw0']) and s['zw0'] > 0):
            err(p + '.zw0', '正整數（作品沒有水線 meta 時的設計水線）')
        if 'floodRim' in s:
            rim = s['floodRim']
            if not (isinstance(rim, list) and len(rim) >= 2 and all(
                    isinstance(point, list) and len(point) == 3 and all(isnum(v) and v >= 0 for v in point)
                    and isint(point[2]) and point[2] > 0
                    for point in rim)):
                err(p + '.floodRim', '至少兩個擋水舷緣點，各為船格座標 [x, y, z]，z 取該格的上表面')
        if 'role' in s and s['role'] not in ('merchant', 'war'):
            err(p + '.role', 'merchant（商船）或 war（戰艦，預設）：載重照 cargo 那一節的比例（js/32_hull.js cargoOf）')
        if 'cargoT' in s and not (isinstance(s['cargoT'], (int, float)) and not isinstance(s['cargoT'], bool) and s['cargoT'] >= 0):
            err(p + '.cargoT', '載重（噸，≥ 0）：明寫就不照 role 的比例算')
        if 'drive' in s and s['drive'] not in ('steam', 'magic'):
            err(p + '.drive', '額外動力的種類：steam（蒸汽機，預設）或 magic（魔法／幽靈船）；沒有額外動力（cfg.base）就不用寫')
        if 'theme' in s and not (isinstance(s['theme'], str) and s['theme'] in THEME_IDS):
            err(p + '.theme', '主題曲的 id（js/02_music.js 的 THEMES：%s；TASK-0681）' % ('、'.join(THEME_IDS) or '—'))
        if 'navPump' in s and s['navPump'] is not False:
            err(p + '.navPump', '只能寫 false（開敞小艇不在走路格強塞鏈式抽水機）')
        if 'fireEngine' in s and s['fireEngine'] is not False:
            err(p + '.fireEngine', '只能寫 false（這艘沒有內建消防泵：古代的槳帆船；沒寫 ＝ 有，49_burn.js）')
        if 'town' in s and not (s.get('fixed') is True and isinstance(s['town'], str) and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', s['town'])):
            err(p + '.town', '城鎮模型的名字（Blocksail townkit，例 carib-fort）：航海時點到這種模型的那一棟 ⇒ 換成這一座（只給 fixed 的寫；TASK-0955）')
        if 'fixed' in s and s['fixed'] is not True:
            err(p + '.fixed', '只能寫 true（固定在地上的戰鬥單位：堡壘、砲台 —— 不浮、不進水、不動，選單不列；TASK-0954）；船不用寫')
        if 'author' in s and not (isinstance(s['author'], str) and s['author'].strip()):
            err(p + '.author', '建造者（雕刻作品的作者；匯入時從 .vxk 檔頭 owner 記，沒有就不寫這個鍵）')
        if 'variant_of' in s and not (isinstance(s['variant_of'], str) and s['variant_of'] != s.get('id')):
            err(p + '.variant_of', '原船的 id（改裝船，TASK-0657；字串、不能是自己）')
        if 'idNext' in s and not (isinstance(s['idNext'], dict) and all(re.fullmatch(r'[a-z][a-z0-9_]*', k) and isint(v) and v >= 1 for k, v in s['idNext'].items())):
            err(p + '.idNext', '物件 id 每一類的下一號 { 類別: 正整數 }（admin.py ids 寫的，TASK-0715；別手改）')
        if 'fit' in s:                                     # 出廠的換裝表（TASK-0714；js/38_fit.js）：{ 掛點的 id: 砲種 }；掛點在不在、放不放得下要載船才知道 ⇒ 匯入檢查報
            G0 = cfg.get('guns') if isinstance(cfg.get('guns'), dict) else {}
            def fit_ok(v):
                return (v in G0 and not (G0[v] or {}).get('weapon')) or v in ('', '*') or (isinstance(v, str) and re.fullmatch(r'[a-z][a-z0-9_]*#[a-z0-9_./-]+', v) is not None)
            if not (isinstance(s['fit'], dict) and all(isinstance(k, str) and ID_RE.fullmatch(k) and isinstance(v, str) and fit_ok(v) for k, v in s['fit'].items())):
                err(p + '.fit', '換裝表 { 掛點的 id（例 gun-3）: 砲種（guns 的鍵；弩砲這類不換）｜"<船 id>#<模型 id>"（零件表 parts.<kind>）｜"*"（原本雕的）｜""（拆空）}（TASK-0713／0714）')
        for k, v in (s.get('cfg') or {}).items():
            if k not in SHIP_CFG_KEYS:
                err(p + '.cfg.' + k, '不認得的鍵（%s）' % '、'.join(SHIP_CFG_KEYS))
            elif k == 'avoid':
                if not isinstance(v, dict):
                    err(p + '.cfg.avoid', '防撞參數是物件：{ near（m）, hard（m）, t（秒）, foe（false ＝ 不讓敵艦）}，沒寫的照預設')
                else:
                    for ak, av in v.items():
                        if ak in ('near', 'hard', 't'):
                            if not (isnum(av) and 0 < av <= 200):
                                err(p + '.cfg.avoid.' + ak, '正的數字（m／秒，≤ 200）')
                        elif ak == 'foe':
                            if not isinstance(av, bool):
                                err(p + '.cfg.avoid.foe', 'true／false（false ＝ 裝撞角、要撞上去：不讓敵艦）')
                        else:
                            err(p + '.cfg.avoid.' + ak, '不認得的鍵（near、hard、t、foe）')
            elif k in lim and isinstance(lim[k], list) and len(lim[k]) == 3 and not (isnum(v) and lim[k][0] <= v <= lim[k][1]):
                err(p + '.cfg.' + k, '要在滑桿範圍 %s～%s 裡' % (lim[k][0], lim[k][1]))
        if 'geo' in s:
            geo(s['geo'], p + '.geo', False)
        if 'crew' in s:
            crew(s['crew'], p + '.crew', False)
        if 'rooms' in s:
            rooms(s['rooms'], p + '.rooms')
        if 'flags' in s:   # 陣營旗（77_colours.js）：[{kind: pennant／ensign, at: [x, y, z] 桅頂那一格, pole: 旗桿公尺, scale: 大小倍率} 或 {kind, replace: 作品裡那面旗的名字}]；沒寫 ⇒ 每根桅頂自動一根旗桿（主桅長旗、其他戰鬥旗）
            L = s['flags']
            if not (isinstance(L, list) and len(L) <= 8):
                err(p + '.flags', '最多 8 面的清單（空清單 ＝ 這艘不掛陣營旗）')
            else:
                for j, q in enumerate(L):
                    qp = '%s.flags[%d]' % (p, j)
                    if not (isinstance(q, dict) and q.get('kind') in ('pennant', 'ensign')):
                        err(qp + '.kind', 'pennant（長旗）或 ensign（戰鬥旗）')
                        continue
                    if 'replace' in q:
                        if not (isinstance(q['replace'], str) and q['replace'].strip()):
                            err(qp + '.replace', '作品裡那面旗的名字（例：ensign）—— 布料照原本那面，只換成陣營旗的貼圖')
                        continue
                    if not (isinstance(q.get('at'), list) and len(q['at']) == 3 and all(isnum(v) for v in q['at'])):
                        err(qp + '.at', '[x, y, z]（桅頂那一格的格座標，旗桿從這裡往上），或改給 replace')
                    if 'pole' in q and not (isnum(q['pole']) and 0.5 <= q['pole'] <= 12):
                        err(qp + '.pole', '旗桿長 0.5～12 公尺')
                    if 'scale' in q and not (isnum(q['scale']) and 0.2 <= q['scale'] <= 3):
                        err(qp + '.scale', '大小倍率 0.2～3')
        if 'gangway' in s:   # 舷梯燈（只有光、沒有模型；停港的夜裡進城鎮光源格，63_shipwin.js townShipLamps）：[[x, y, z], …] 船的格座標，最多 4 盞
            L = s['gangway']
            if not (isinstance(L, list) and len(L) <= 4 and all(isinstance(q, list) and len(q) == 3 and all(isnum(v) for v in q) for q in L)):
                err(p + '.gangway', '最多 4 盞的 [x, y, z]（船的格座標）清單')
        if 'lamps' in s:   # 船殼上的燈（格子做的；60_render.js vlampSet）：[{at: [x, y, z], r: 半徑幾格, color: 發光的格子 rgb332 代碼, rgb: [r, g, b] 光色 0～1}]，最多 4 盞
            L = s['lamps']
            if not (isinstance(L, list) and len(L) <= 4):
                err(p + '.lamps', '最多 4 盞的清單')
            else:
                for j, q in enumerate(L):
                    qp = '%s.lamps[%d]' % (p, j)
                    if not (isinstance(q, dict) and isinstance(q.get('at'), list) and len(q['at']) == 3 and all(isnum(v) for v in q['at'])):
                        err(qp + '.at', '[x, y, z]（船的格座標）')
                    elif not (isnum(q.get('r')) and 0 < q['r'] <= 30):
                        err(qp + '.r', '半徑 0～30 格')
                    elif not (isint(q.get('color')) and 0 <= q['color'] <= 255):
                        err(qp + '.color', '發光的格子顏色（rgb332 代碼 0～255）')
                    elif not (isinstance(q.get('rgb'), list) and len(q['rgb']) == 3 and all(isnum(v) and 0 <= v <= 2 for v in q['rgb'])):
                        err(qp + '.rgb', '光色 [r, g, b]，0～2')
    if prev:
        for sec in ('limits', 'menu', 'lim', 'guns', 'geo0', 'crew0', 'fire', 'burn', 'galley', 'duty', 'idle'):
            for k in (prev.get(sec) or {}):
                if k not in (cfg.get(sec) or {}):
                    err(sec + '.' + k, '原本有、這份少了（遊戲會讀它）')
    return E


# ───────────────────────── 船：template 標籤、.vxk ─────────────────────────
def ship_tags(cfg):
    return ''.join('<script type="application/x-vxk" id="%s" src="../VoxelKit/_cache/%s"></script>\n' % (s['el'], s['vxk']) for s in cfg['ships'])


def tpl_fill(t, cfg):
    """template.html 的全文，兩個註解記號中間填上照 ships 寫的船標籤（FAR-85：檔裡這一段是空的，建置、來源清單才填）。"""
    a, b = t.find(SHIPS_A), t.find(SHIPS_B)
    if a < 0 or b < a:
        raise Fail('template.html 找不到船標籤的記號（%s … %s）' % (SHIPS_A.strip(), SHIPS_B))
    a += len(SHIPS_A)
    return t[:a] + ship_tags(cfg) + t[b:]


CARDS_ABOUT = '選船彈窗的卡片（主選單；js/72_shippick.js）：每艘船開戰那一刻量的排水量、水線長、砲、齊射彈重、動力、帆、船員。admin.py shipcheck 產生（js/75_shipcheck.js shipCard），不要手改。'


def cards_text(cfg, cards):
    """內嵌的 ship_cards.json（照船隻清單的順序；一艘一行）；一張都沒有 ⇒ None（素材是 optional：卡片只寫名字）。"""
    C = [(s['id'], cards[s['id']]) for s in cfg['ships'] if s['id'] in cards]
    if not C:
        return None
    return '{\n  "about": %s,\n  "ships": {\n%s\n  }\n}\n' % (json.dumps(CARDS_ABOUT, ensure_ascii=False),
           ',\n'.join('    %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False, separators=(', ', ': '))) for k, v in C))


def build_srcs(read, split_cfg=False):
    """建置內嵌時換掉的檔（FAR-85）：template.html 填好船標籤、game.json 接回 ships、ship_cards.json 從每艘的卡片組出來 ⇒ { 根目錄的相對路徑: bytes｜None（沒有這個檔） }。
    split_cfg=True ⇒ 船隻設定與卡片改走外部 ships/ships_cfg.js：game.json 不接 ships、ship_cards.json 留空。FAR-85 以前的版本 ⇒ {}（檔照原樣內嵌）。"""
    cfg, lock, R = src_cfg(read)
    if R is None:
        return {}
    tpl = tpl_fill(read('src/template.html').decode('utf-8'), cfg).encode('utf-8')
    if split_cfg:
        return {'src/template.html': tpl, CFG_REL: read(CFG_REL), CARDS_REL: None}
    ct = cards_text(cfg, {k: r['card'] for k, r in R.items() if 'card' in r})
    return {'src/template.html': tpl,
            CFG_REL: (dumps(cfg) + '\n').encode('utf-8'), CARDS_REL: ct and ct.encode('utf-8')}


def vxk_header(raw):
    """.vxk（raw deflate：'VXK1'、header 長度、header JSON、格子…）只解到 header 為止（格子不解 ⇒ 不用整份解壓）。格式見 VoxelKit/voxel_export.py pack／unpack。"""
    d, buf, tail = zlib.decompressobj(-15), b'', raw

    def need(n):
        nonlocal buf, tail
        while len(buf) < n:
            chunk = d.decompress(tail, n - len(buf))
            tail = d.unconsumed_tail
            if not chunk:
                raise ValueError('.vxk 太短')
            buf += chunk
    need(8)
    if buf[:4] != b'VXK1':
        raise ValueError('不是 VXK1')
    n = struct.unpack('<I', buf[4:8])[0]
    need(8 + n)
    return json.loads(buf[8:8 + n].decode('utf-8'))


def vxk_info(path):
    """.vxk 的 header 讀數：格數、checksum、尺寸、繩帆模型數、作品 ID、作者（owner：雕刻作品的作者 persona，senate 匯出時寫的）、匯出時間、檔案雜湊。"""
    if not os.path.exists(path):
        return None
    raw = open(path, 'rb').read()
    h = vxk_header(raw)
    rig = h.get('rig') or {}
    return {'voxels': h.get('voxels'), 'checksum': h.get('checksum'), 'size': h.get('size'), 'meters_per_voxel': h.get('meters_per_voxel'),
            'ropes': len(rig.get('ropes') or []), 'sails': len(rig.get('sails') or []), 'models': len(rig.get('models') or []),
            'parts': len(h.get('parts') or []), 'work': h.get('work'), 'owner': h.get('owner'), 'exported_at': h.get('exported_at'), 'materials': (h.get('materials') or {}).get('ids') or [],
            'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()[:12]}


DIFF_KEYS = (('voxels', '格數'), ('checksum', 'checksum'), ('size', '尺寸'), ('ropes', '繩'), ('sails', '帆'), ('models', '模型'),
             ('parts', '零件'), ('meters_per_voxel', '公尺／格'), ('work', '作品'), ('exported_at', '匯出時間'), ('bytes', '檔案大小'), ('sha256', '檔案雜湊'))


def vxk_diff(a, b):
    out = []
    for k, name in DIFF_KEYS:
        va, vb = (a or {}).get(k), (b or {}).get(k)
        if va == vb:
            out.append('  %s：%s（沒變）' % (name, va))
        elif isnum(va) and isnum(vb) and k not in ('checksum',):
            out.append('  %s：%s → %s（%+d）' % (name, va, vb, vb - va))
        else:
            out.append('  %s：%s → %s' % (name, va, vb))
    return out


def run(cmd, cwd=HERE):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def export(work, dest):
    """senate 從雕刻作品匯出 .vxk（連繩、帆、模型、零件外框、meta）。"""
    senate = shutil.which('senate')
    if not senate:
        raise RuntimeError('找不到 senate（匯出 .vxk 要它）')
    code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=vxk', '--arg', 'work=' + work,
                     '--arg', 'include=rig,models,parts,meta,ends,recipe', '--arg', 'out=' + os.path.abspath(dest)])   # ends：繩兩端的參照（帆腳綁哪條繩照它）；recipe：帆的配方（TASK-0602 ①：成品只存配方，遊戲照配方生帆）
    if code != 0 or not os.path.exists(dest):
        raise RuntimeError('匯出失敗（exit %d）：\n%s' % (code, out.strip()))
    raw = zlib.decompress(open(dest, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    log, dl = anchor_cells(h), drive_cells(h)
    pl = prop_vox(h, parts_models(h.get('work') or work))
    if log is not None or dl is not None or pl is not None:
        vxk_write(dest, h, raw[8 + n:])
        out += '\n' + '\n'.join((log or []) + (dl or []) + (pl or []))
    try:
        sl = vox_rescale(dest)                                             # 不是 0.1 m 一格的作品（加拉塔堡、加拉塔塔 0.2 m；TASK-1025）⇒ 一格拆成 k³ 格；0.1 m 的作品不動
    except Fail as e:                                                      # 換不了 ⇒ 不留半份（呼叫端照匯出失敗處理）
        os.remove(dest)
        raise RuntimeError(str(e))
    if sl:
        out += '\n' + '\n'.join(sl)
    # TASK-1542: the same access refit runs on reimport and cache recovery.
    import runpy
    refit = runpy.run_path(os.path.join(HERE, 'access_refit.py'))['refit']
    if not sl:
        body = refit(h, raw[8 + n:], sys.modules[__name__])
        if body is not None:
            vxk_write(dest, h, body)
            out += '\n套用船內通道修正 TASK-1542'
    return out


def vxk_write(path, h, body):
    """header 換掉、格子那一段原樣（同 metasync 的寫法）。"""
    hb = json.dumps(h, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    open(path + '.tmp', 'wb').write(co.compress(b'VXK1' + struct.pack('<I', len(hb)) + hb + body) + co.flush())
    os.replace(path + '.tmp', path)


# ───────────────────────── 0.2 m 一格的作品 ⇒ 0.1 m（TASK-1025；Tim 2026-11-04「匯入時轉」） ─────────────────────────
# 遊戲一場只吃一個比例（05_hull.js：S 不一樣就不載），而且材質比重、打洞半徑、走路、梯子都照「一格 ＝ 0.1 m」寫 ⇒ 匯入時把一格拆成 k × k × k 格（k ＝ 公尺／格 ÷ 0.1），
#   下游（遊戲、ropebind、shipcheck、ladcheck、rooms）全部只看到 0.1 m。同色的 2×2×2 ⇒ 外觀跟城裡畫的一樣，只是打洞細到 0.1 m。
# 座標照意思換（k ＝ 2 的例子）：
#   · 格的上下界（size、bbox、parts[].box、meta 的 floor／walk 的 z、walk_y）：下界 c ⇒ 2c、含的上界 c ⇒ 2c＋1；格數（thick、base）⇒ ×2
#   · 雕出來的幾何（帆的頂點與角、模型的 origin／bbox／points、模型網格的頂點）：連續座標 ⇒ ×2
#   · 標記點（points、parts[].points；格中心 c＋0.5）：落在原來那一格的下半格中心 2c＋0.5（站的點踩在地板上）；名字最後一段是 max／hi 的 ⇒ 上半格 2c＋1.5
#   · floor／walk 的 x（沿長的位置，點之間內插）：c ⇒ 2c＋0.5 ⇒ 範圍外緣 ±0.5 剛好蓋住新的兩格
#   · 帆角的參照寫成格座標 "x,y,z" 的 ⇒ 那一格的下半格（同標記點）
# ⛔ 看不懂的就擋（Fail，不寫半份）：meta 裡不在下面兩張表的數字鍵、繩（兩件作品都沒有、沒樣本可對）、parts 的格子清單（cells／cellRuns／vox：照來源作品的比例算的）。
#   要支援新的鍵 ⇒ 先找一件有它的作品對過，再加進表。
VOX_M = 0.1                                                                # 遊戲的公尺／格（admin.py MAT_NUMS 的比重寫的是「一格 0.1 m ＝ 1 公升」）
RESCALE_META_FREE = ('level', 'powder_lb', 'deckz', 'wallin')             # 沒有單位的數字、公尺（城鎮圖層的水上建築：deckz 甲板高、wallin 落在堤面上的長度；Blocksail tools/townmodels.py）：照抄
RESCALE_META_CELLS = ('thick', 'base')                                     # 格數：×k


def _rs_point(v, k, hi):
    """標記點（格中心）⇒ 原來那一格的下半格中心（hi ⇒ 上半格）。"""
    return [k * a - (k - 1) / 2 + (k - 1 if hi else 0) for a in v]


def _rs_points(P, k):
    out = {}
    for name, v in P.items():
        if isinstance(v, dict):
            out[name] = _rs_points(v, k)
        elif isinstance(v, list) and len(v) == 3 and all(isinstance(a, (int, float)) for a in v):
            out[name] = _rs_point(v, k, re.split(r'[.\-]', name)[-1] in ('max', 'hi'))
        else:
            raise Fail('比例換算：標記點 %s 不是 [x, y, z]（%s）⇒ 不知道怎麼換' % (name, json.dumps(v, ensure_ascii=False)[:60]))
    return out


def _rs_box(b, k):
    """格的外框 [x0, y0, z0, x1, y1, z1]（含兩端）。"""
    return [k * a for a in b[:3]] + [k * a + k - 1 for a in b[3:]]


def _rs_meta(m, k, where):
    out = {}
    for key, v in (m or {}).items():
        if key in ('floor', 'walk') and isinstance(v, str):
            def pt(s):
                a = s.split(':')
                if len(a) != 2:
                    raise Fail('比例換算：%s 的 %s 寫法看不懂（%s）' % (where, key, v))
                return '%s:%d' % (_rs_num(k * float(a[0]) + (k - 1) / 2), k * int(a[1]))
            out[key] = ','.join(pt(s) for s in v.split(',') if s.strip())
        elif key == 'walk_y' and isinstance(v, str):
            y0, y1 = (int(a) for a in v.split(':'))
            out[key] = '%d:%d' % (k * y0, k * y1 + k - 1)
        elif key in RESCALE_META_CELLS and isinstance(v, (int, float)):
            out[key] = k * v
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and key not in RESCALE_META_FREE:
            raise Fail('比例換算：%s 的 meta %s ＝ %s 不知道是不是格數 ⇒ 不換（加進 admin.py RESCALE_META_FREE／RESCALE_META_CELLS 前先找一件有它的作品對過）' % (where, key, v))
        else:
            out[key] = v
    return out


def _rs_num(v):
    return int(v) if float(v).is_integer() else v


def _rs_runs(R, sx, sy, k, occ):
    """材質／渲染段落 [跟上一段結尾差幾、長度、索引]（線性索引 x＋sx·(y＋sy·z)；05_material.js）⇒ 拆格之後的段落。occ：原來有格的線性索引（排好的）。"""
    import numpy as np
    R = np.asarray(R, np.int64).reshape(-1, 3)
    if not len(R):
        return []
    start = np.cumsum(R[:, 0] + np.concatenate([[0], R[:-1, 1]]))
    lin = np.repeat(start, R[:, 1]) + (np.arange(R[:, 1].sum()) - np.repeat(np.cumsum(R[:, 1]) - R[:, 1], R[:, 1]))
    idx = np.repeat(R[:, 2], R[:, 1])
    keep = np.isin(lin, occ)                                               # 遊戲只認有格的地方（段落可以跨空格）⇒ 只帶那幾格
    lin, idx = lin[keep], idx[keep]
    x, y, z = lin % sx, (lin // sx) % sy, lin // (sx * sy)
    X, Y = sx * k, sy * k
    L, I = [], []
    for d in range(k ** 3):
        L.append((k * x + d % k) + X * ((k * y + d // k % k) + Y * (k * z + d // (k * k))))
        I.append(idx)
    L, I = np.concatenate(L), np.concatenate(I)
    o = np.argsort(L, kind='stable')
    L, I = L[o], I[o]
    cut = np.flatnonzero((np.diff(L) != 1) | (np.diff(I) != 0)) + 1
    s0 = np.concatenate([[0], cut]); s1 = np.concatenate([cut, [len(L)]])
    st, ln, ix = L[s0], s1 - s0, I[s0]
    gap = st - np.concatenate([[0], st[:-1] + ln[:-1]])
    return np.stack([gap, ln, ix], 1).reshape(-1).tolist()


def vox_checksum(x, y, z, c):
    """VoxelKit.verify 的 checksum（hashVoxel 的和 mod 2³²）。"""
    import numpy as np
    u = np.uint32
    h = (x.astype(u) * u(73856093)) ^ (y.astype(u) * u(19349663)) ^ (z.astype(u) * u(83492791)) ^ (c.astype(u) * u(2654435761))
    return int(h.astype(np.uint64).sum() % (1 << 32))


def vox_rescale(path):
    """path 的 .vxk 不是 0.1 m 一格 ⇒ 就地拆成 0.1 m（見上面的換算規則）。回：None ＝ 本來就是 0.1 m；不然 ＝ 讀數（每條一行）。"""
    import numpy as np
    raw = zlib.decompress(open(path, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    mpv = h.get('meters_per_voxel')
    if mpv is None or abs(mpv - VOX_M) < 1e-9:
        return None
    k = mpv / VOX_M
    if abs(k - round(k)) > 1e-6 or round(k) < 2:
        raise Fail('比例換算：%s 公尺一格不是 %s 的整數倍 ⇒ 拆不成整數格' % (mpv, VOX_M))
    k = int(round(k))
    if h.get('mirror') or h.get('variant'):
        raise Fail('比例換算：檔頭有 mirror／variant（成品格式）⇒ 這裡只吃 senate 剛匯出的 .vxk')
    rig = h.get('rig') or {}
    if rig.get('ropes'):
        raise Fail('比例換算：有繩（%d 條）—— 繩的換算還沒有作品對過 ⇒ 不換' % len(rig['ropes']))
    for q in h.get('parts') or []:
        bad = [f for f in ('cells', 'cellRuns', 'vox') if f in q]
        if bad:
            raise Fail('比例換算：關聯 %s 有 %s（照來源作品的比例算的格子）⇒ 不換' % (q.get('path'), '、'.join(bad)))
    sx, sy, sz = h['size']
    x, y, z, c = _grid_cells(raw[8 + n:], h['nchunks'])
    occ = np.sort(x + sx * (y + sy * z))
    X, Y, Z, C = [], [], [], []
    for d in range(k ** 3):
        X.append(k * x + d % k); Y.append(k * y + d // k % k); Z.append(k * z + d // (k * k)); C.append(c)
    X, Y, Z, C = np.concatenate(X), np.concatenate(Y), np.concatenate(Z), np.concatenate(C)
    nch, body = _grid_chunks(X, Y, Z, C)
    g = dict(h)
    g['meters_per_voxel'] = VOX_M
    g['rescaled'] = {'from': mpv, 'k': k}                                  # 留住址：這一份是拆過的（城裡畫的那一份照舊 0.2 m）
    g['size'] = [k * sx, k * sy, k * sz]
    g['bbox'] = _rs_box(h['bbox'], k)
    g['voxels'] = int(len(X))
    g['checksum'] = vox_checksum(X, Y, Z, C)
    g['nchunks'] = nch
    g['colors'] = {ci: v * k ** 3 for ci, v in (h.get('colors') or {}).items()}
    if 'points' in h:
        g['points'] = _rs_points(h['points'], k)
    parts = []
    for q in h.get('parts') or []:
        q = dict(q)
        if 'box' in q:
            q['box'] = _rs_box(q['box'], k)
        if 'points' in q:
            q['points'] = _rs_points(q['points'], k)
        if 'meta' in q:
            q['meta'] = _rs_meta(q['meta'], k, '關聯 ' + str(q.get('path')))
        parts.append(q)
    if 'parts' in h:
        g['parts'] = parts
    for key in ('materials', 'render'):
        if h.get(key):
            M = dict(h[key])
            if M.get('index') not in (None, 'x+sx*(y+sy*z)'):
                raise Fail('比例換算：%s 的索引是 %s ⇒ 看不懂' % (key, M.get('index')))
            M['runs'] = _rs_runs(M.get('runs') or [], sx, sy, k, occ)
            if isinstance(M.get('voxels'), dict):
                M['voxels'] = {i: v * k ** 3 for i, v in M['voxels'].items()}
            g[key] = M
    R = dict(rig)
    R['sails'] = []
    for s in rig.get('sails') or []:
        s = dict(s)
        if 'verts' in s:
            s['verts'] = [k * a for a in s['verts']]
        if 'recipe' in s:
            r = dict(s['recipe'])
            r['corners'] = [[k * a for a in v] for v in r.get('corners') or []]
            r['refs'] = [','.join(str(k * int(a)) for a in ref.split(',')) if re.fullmatch(r'-?\d+,-?\d+,-?\d+', ref or '') else ref for ref in r.get('refs') or []]
            s['recipe'] = r
        if 'meta' in s:
            s['meta'] = _rs_meta(s['meta'], k, '帆 ' + str(s.get('name')))
        R['sails'].append(s)
    R['models'] = []
    for m in rig.get('models') or []:
        m = dict(m)
        for f in ('origin', 'bbox'):
            if f in m:
                m[f] = [k * a for a in m[f]]
        if 'points' in m:
            m['points'] = {p: [k * a for a in v] for p, v in m['points'].items()}
        if 'meta' in m:
            m['meta'] = _rs_meta(m['meta'], k, '模型 ' + str(m.get('name')))
        R['models'].append(m)
    R['meshes'] = []
    for m in rig.get('meshes') or []:
        m = dict(m)
        m['verts'] = [k * a for a in m.get('verts') or []]
        R['meshes'].append(m)
    if rig:
        g['rig'] = R
    vxk_write(path, g, body)
    return ['比例換算（TASK-1025）：%s 公尺一格 ⇒ %s（一格拆 %d 格）：%d 格 ⇒ %d、%s ⇒ %s、%d 塊'
            % (mpv, VOX_M, k ** 3, h['voxels'], g['voxels'], '×'.join(map(str, h['size'])), '×'.join(map(str, g['size'])), nch)]


def anchor_cells(h):
    """錨的關聯（meta kind=anchor；TASK-0601，Tim 2026-10-16「直接改meta 因為這是遊戲內功能 不影響雕刻作品本身」）：
    關聯的格子在 .vxk 裡跟船殼攤平成一份，遊戲分不出哪幾格是錨 ⇒ 把來源作品的格子（senate export format=list）照關聯的外框與 mirror 換好，
    寫進那條關聯的 cells（base64：每格 x、y、z 各一個位元組，相對外框的最小角）；遊戲開局照它把錨拆出船殼、當成模型錨（76_anchor.js anchorParts）。
    ⛔ turn 不是 0、mirror 不是空或 y、外框任一邊超過 256 格 ⇒ 不寫（遊戲照舊當船殼的一部分，匯入檢查會報）。
    回：None ＝ header 沒變；不然 ＝ 讀數（每條一行）。"""
    log, changed, src = [], False, {}
    senate = shutil.which('senate')
    for q in h.get('parts', []) or []:
        want = (q.get('meta') or {}).get('kind') == 'anchor'
        cells, why = None, ''
        b, w = q.get('box'), q.get('src')
        if want and not (b and len(b) == 6 and w):
            why = '檔頭沒有外框或來源作品'
        elif want and q.get('turn', 0) not in (0, None):
            why = 'turn=%s（只認 0）' % q.get('turn')
        elif want and q.get('mirror', '') not in ('', 'y'):
            why = 'mirror=%s（只認空或 y）' % q.get('mirror')
        elif want:
            sx, sy, sz = int(b[3] - b[0] + 1), int(b[4] - b[1] + 1), int(b[5] - b[2] + 1)
            if max(sx, sy, sz) > 256:
                why = '外框超過 256 格'
            elif not senate:
                why = '找不到 senate'
            else:
                if w not in src:
                    tmp = os.path.join(CACHE, '_cells_%s.txt' % hashlib.sha1(w.encode('utf-8')).hexdigest()[:10])
                    code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=list', '--arg', 'work=' + w, '--arg', 'out=' + os.path.abspath(tmp)])
                    L = []
                    if code == 0 and os.path.exists(tmp):
                        L = [tuple(int(v) for v in ln.split(',')[:3]) for ln in open(tmp, encoding='utf-8') if ln[:1].isdigit()]
                        os.remove(tmp)
                    src[w] = L
                L = src[w]
                if not L:
                    why = '來源作品 %s 匯不出格子清單' % w
                elif any(not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz) for x, y, z in L):
                    why = '來源作品的格子超出關聯的外框（%d×%d×%d）' % (sx, sy, sz)
                else:
                    flip = q.get('mirror') == 'y'
                    cells = base64.b64encode(bytes(v for x, y, z in L for v in (x, sy - 1 - y if flip else y, z))).decode('ascii')
        if why:
            log.append('⚠ 錨 %s：%s ⇒ 不拆（照舊是船殼）' % (q.get('path'), why))
        if q.get('cells') != cells:
            changed = True
            if cells is None:
                q.pop('cells', None)
            else:
                q['cells'] = cells
        if cells:
            log.append('錨 %s：%d 格（%s%s）' % (q.get('path'), len(base64.b64decode(cells)) // 3, w, '，mirror=y' if q.get('mirror') == 'y' else ''))
    return log if changed else None


META_P = os.path.join(HERE, 'config', 'meta_kinds.json')               # 雕刻 meta 的 kind 規格表（TASK-0672）：遊戲內嵌（#meta-kinds）、這裡照它的 drv 分動力件


def meta_kinds():
    """規格表的 kinds（kind ⇒ { name, on, keys, need, use, doc, game, mk, drv }）。"""
    return json.load(open(META_P, encoding='utf-8'))['kinds']


DRV_KINDS = tuple(k for k, v in meta_kinds().items() if v.get('drv') == 'part')
CELL_KINDS = DRV_KINDS + ('ladders', 'ladder', 'hoist', 'mast')   # 桅（TASK-1169：遊戲 10_ship.js findMasts 照它找桅的位置、桅身那一段，⛔ 不再在船殼裡掃）； 揚弾筒（TASK-0841：23_powder.js 照它數剩幾成、打壞了改人力）； 寫格子清單 parts[].cellRuns 的關聯：動力件＋梯子（TASK-0676：木匠照它把整件梯子還原，Tim「可以單純是還原該子模組(梯子)」）   # 動力件（TASK-0653；遊戲 31_drive.js 照格子算剩幾成、通不通）：規格表 drv=part（主機、鍋爐、軸、蒸汽管）


HPM_KINDS = tuple(k for k, v in meta_kinds().items() if v.get('drv') == 'hp')     # 整件一塊的動力件（規格表 drv=hp：槳）：不匯出格子，血量倍率 drvparts.<種類>.hpK（道具設定頁）
VOXM_KINDS = tuple(k for k, v in meta_kinds().items() if v.get('drv') == 'vox')   # 會轉的體素件（TASK-0653 第二段；遊戲 24_armor.js propSetup）：規格表 drv=vox（螺旋槳）；這幾種模型匯出時多帶來源作品的格子
HULLV_KINDS = tuple(k for k, v in meta_kinds().items() if v.get('vox') == 'hull')   # 自帶格子的模型（TASK-0793：主機、鍋爐；規格表 vox=hull）：匯出時一樣帶來源作品的格子（prop_vox），遊戲載入時放回船殼（38_fit.js fitHullVox）


def parts_models(work):
    """部件清單（senate export format=parts）的模型 ⇒ {路徑: 那一筆（work、box、meta、points）}；拿不到 ⇒ {}。"""
    senate = shutil.which('senate')
    if not senate or not work:
        return {}
    tmp = os.path.join(CACHE, '_pm_%s.json' % hashlib.sha1(work.encode('utf-8')).hexdigest()[:10])
    code, _ = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=parts', '--arg', 'work=' + work, '--arg', 'out=' + os.path.abspath(tmp)])
    if code != 0 or not os.path.exists(tmp):
        return {}
    try:
        return {q['path']: q for q in json.load(open(tmp, encoding='utf-8')).get('models', [])}
    finally:
        os.remove(tmp)


def prop_vox(h, PM):
    """會轉的體素件（Tim 2026-10-16：「鍋爐 & 軸 & 螺旋槳屬於這類 且可以根據剩餘體素去做運算」；TASK-0653 第二段）：
    meta kind ＝ VOXM_KINDS 的外部模型，在 .vxk 裡只有三角形網格 ⇒ 把來源作品的格子（senate export format=list，帶顏色）照模型的外框搬到船的格座標，
    寫進 rig.models[].vox ＝ { o: 外框最小角, s: 外框大小, runs: [跟上一段結尾差幾, 長度, …]（外框裡的線性編號 x＋sx·(y＋sy·z)）, c: 每格的顏色（base64，一格一個位元組） }。
    遊戲開局照它把螺旋槳變成自己一份格子（跟著軸轉、一格一格打掉、推力照剩幾成；24_armor.js propSetup）；沒有 vox ⇒ 照舊是模型（扣血）。
    ⛔ 只認平移（模型 rotate 0、scale 1：來源作品格子的外框大小要跟模型的外框一樣），不然不寫。
    自帶格子的模型（HULLV_KINDS：主機、鍋爐；TASK-0793）也走這裡；它們可以 mirror（一舷做好、另一舷鏡像）⇒ 部件清單不說有沒有翻 ⇒ 照模型的網格判（vox_flip）。
    回：None ＝ header 沒變；不然 ＝ 讀數。"""
    log, changed = [], False
    senate = shutil.which('senate')
    meshes = (h.get('rig') or {}).get('meshes') or []
    for m in (h.get('rig') or {}).get('models', []) or []:
        kind = (m.get('meta') or {}).get('kind')
        if kind not in VOXM_KINDS + HULLV_KINDS:
            continue
        q, why, vox = PM.get(m.get('name')) or {}, '', None
        w, b = q.get('work'), m.get('bbox')
        if not senate:
            why = '找不到 senate'
        elif not w or q.get('source') not in (None, 'work'):
            why = '部件清單裡找不到這個模型的來源作品（外部 obj 不帶格子）'
        elif not (b and len(b) == 6):
            why = '檔頭沒有模型的外框'
        else:
            tmp = os.path.join(CACHE, '_vox_%s.txt' % hashlib.sha1(w.encode('utf-8')).hexdigest()[:10])
            code, _ = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=list', '--arg', 'work=' + w, '--arg', 'out=' + os.path.abspath(tmp)])
            L = []
            if code == 0 and os.path.exists(tmp):
                L = [tuple(int(v) for v in ln.split(',')[:4]) for ln in open(tmp, encoding='utf-8') if ln[:1].isdigit()]
                os.remove(tmp)
            if not L:
                why = '來源作品 %s 匯不出格子清單' % w
            else:
                lo = [min(c[a] for c in L) for a in range(3)]
                hi = [max(c[a] for c in L) for a in range(3)]
                o = [int(math.floor(b[a] + 1e-6)) for a in range(3)]
                sz = [hi[a] - lo[a] + 1 for a in range(3)]
                ext = [int(round(b[a + 3] - b[a])) for a in range(3)]
                fl = None
                if sz != ext:
                    why = '來源作品的格子外框 %s 跟模型外框 %s 不一樣大（有旋轉、縮放？）' % ('×'.join(map(str, sz)), '×'.join(map(str, ext)))
                else:
                    fl, sc = vox_flip(L, lo, sz, o, m, meshes) if kind in HULLV_KINDS else ('', None)
                    if fl is None:
                        why = '照模型的網格判不出有沒有鏡像（%s）' % sc
                if not why:
                    L = [(sz[0] - 1 - (c[0] - lo[0]) + lo[0] if 'x' in fl else c[0], sz[1] - 1 - (c[1] - lo[1]) + lo[1] if 'y' in fl else c[1], c[2], c[3]) for c in L]
                    cells = sorted(((c[0] - lo[0]) + sz[0] * ((c[1] - lo[1]) + sz[1] * (c[2] - lo[2])), c[3]) for c in L)
                    runs, cols, end, i = [], bytearray(), 0, 0
                    while i < len(cells):
                        j = i
                        while j + 1 < len(cells) and cells[j + 1][0] == cells[j][0] + 1:
                            j += 1
                        runs += [cells[i][0] - end, j - i + 1]
                        end = cells[j][0] + 1
                        i = j + 1
                    for _, c in cells:
                        cols.append(c & 255)
                    vox = {'o': o, 's': sz, 'runs': runs, 'c': base64.b64encode(bytes(cols)).decode('ascii')}
        if vox is None:
            log.append('  ⚠ %s（%s）：沒有寫格子 —— %s ⇒ 遊戲照舊當模型（扣血）' % (m.get('name'), kind, why))
        else:
            log.append('  %s（%s）：%d 格（%s%s）寫進 vox' % (m.get('name'), kind, len(L), w, '，mirror ' + fl if fl else ''))
        if m.get('vox') != vox:
            if vox is None:
                m.pop('vox', None)
            else:
                m['vox'] = vox
            changed = True
    return log if changed else None


def vox_flip(L, lo, sz, o, m, meshes):
    """自帶格子的模型有沒有鏡像（TASK-0793）：來源作品的格子照「不翻／翻 y／翻 x」三種放到模型的外框，看模型網格的頂點（obj 匯出的方塊角）有幾成落在格子的角上。
    最高的那一種要 ≥ 98%、而且比第二高多 2 個百分點以上（或者只有它 100%），不然判不出來（回 None）。回 (''｜'y'｜'x', 讀數)。"""
    M = meshes[m['mesh']] if isinstance(m.get('mesh'), int) and m['mesh'] < len(meshes) else None
    V, og = (M or {}).get('verts') or [], m.get('origin') or [0, 0, 0]
    if not V:
        return None, '模型沒有網格'
    step = max(1, len(V) // 3 // 4000)
    P = [(V[i] + og[0], V[i + 1] + og[1], V[i + 2] + og[2]) for i in range(0, len(V) - 2, 3 * step)]
    score, sets = {}, {}
    for fl in ('', 'y', 'x'):
        S = set()
        for c in L:
            x, y, z = c[0] - lo[0], c[1] - lo[1], c[2] - lo[2]
            if 'x' in fl:
                x = sz[0] - 1 - x
            if 'y' in fl:
                y = sz[1] - 1 - y
            S.add((o[0] + x, o[1] + y, o[2] + z))
        hit = 0
        for v in P:
            b0 = [int(math.floor(t + 1e-6)) for t in v]
            if any((b0[0] - dx, b0[1] - dy, b0[2] - dz) in S for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)):
                hit += 1
        score[fl], sets[fl] = hit / len(P), S
    best = sorted(score, key=lambda k: -score[k])
    txt = '、'.join('%s %.1f%%' % (k or '不翻', 100 * score[k]) for k in best)
    if score[best[0]] >= 0.98 and all(sets[k] == sets[best[0]] for k in best if score[best[0]] - score[k] < 0.02):   # 對稱的件：翻不翻都一樣 ⇒ 照「不翻」那一種（一樣的格）
        return ('' if sets[''] == sets[best[0]] else best[0]), txt
    if score[best[0]] == 1 and score[best[1]] < 1:                       # 對的那一種每個頂點都落在格角上（網格就是那些格做的）⇒ 只有它 100% 就是它（松島號的主機前後幾乎對稱：不翻 100%、翻 x 99.8%）
        return best[0], txt
    if score[best[0]] < 0.98 or score[best[0]] - score[best[1]] < 0.02:
        return None, txt
    return best[0], txt


def drive_cells(h):
    """動力件（關聯 meta kind ＝ DRV_KINDS；TASK-0653，Tim 2026-10-16：「不是直接根據該子模組當前剩下多少voxel計算嗎」）：
    關聯的格子在 .vxk 裡跟船殼攤平成一份 ⇒ 把來源作品的格子（senate export format=list）照關聯的外框與 mirror 換成整艘船的格座標，
    照線性編號（x ＋ 寬 ×（y ＋ 深 × z））排好、寫成連續段 parts[].cellRuns ＝ [跟上一段結尾差幾, 長度, …]（同材質層的段落；⛔ 錨的 cells 一格一個位元組、外框不能超過 256 格，
    這幾件的外框常常是整艘船 ⇒ 不能用）。遊戲開局照它記哪幾格是那一件（31_drive.js）。
    ⛔ turn 不是 0、mirror 不是空或 y ⇒ 不寫（遊戲退回舊判法：固定點旁 ±8 格）。回：None ＝ header 沒變；不然 ＝ 讀數（每條一行）。"""
    log, changed, src = [], False, {}
    senate = shutil.which('senate')
    SX, SY, SZ = (h.get('size') or [0, 0, 0])[:3]
    for q in h.get('parts', []) or []:
        kind = (q.get('meta') or {}).get('kind')
        if kind not in CELL_KINDS:
            continue
        what = '動力件' if kind in DRV_KINDS else '揚弾筒' if kind == 'hoist' else '桅' if kind == 'mast' else '梯子'
        runs, why = None, ''
        b, w = q.get('box'), q.get('src')
        if not (b and len(b) == 6 and w):
            why = '檔頭沒有外框或來源作品'
        elif q.get('turn', 0) not in (0, None):
            why = 'turn=%s（只認 0）' % q.get('turn')
        elif q.get('mirror', '') not in ('', 'y'):
            why = 'mirror=%s（只認空或 y）' % q.get('mirror')
        elif not senate:
            why = '找不到 senate'
        else:
            if w not in src:
                tmp = os.path.join(CACHE, '_cells_%s.txt' % hashlib.sha1(w.encode('utf-8')).hexdigest()[:10])
                code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=list', '--arg', 'work=' + w, '--arg', 'out=' + os.path.abspath(tmp)])
                L = []
                if code == 0 and os.path.exists(tmp):
                    L = [tuple(int(v) for v in ln.split(',')[:3]) for ln in open(tmp, encoding='utf-8') if ln[:1].isdigit()]
                    os.remove(tmp)
                src[w] = L
            L = src[w]
            sy = int(b[4] - b[1] + 1)
            flip = q.get('mirror') == 'y'
            idx = sorted({(int(b[0]) + x) + SX * ((int(b[1]) + (sy - 1 - y if flip else y)) + SY * (int(b[2]) + z)) for x, y, z in L
                          if 0 <= int(b[0]) + x < SX and 0 <= int(b[1]) + (sy - 1 - y if flip else y) < SY and 0 <= int(b[2]) + z < SZ})
            if not idx:
                why = '來源作品 %s 匯不出格子清單（或全在船外）' % w
            else:
                runs, end, i = [], 0, 0
                while i < len(idx):
                    j = i
                    while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
                        j += 1
                    runs += [idx[i] - end, j - i + 1]
                    end = idx[j] + 1
                    i = j + 1
        if why:
            log.append('⚠ %s %s（%s）：%s ⇒ 不寫格子清單（%s）' % (what, q.get('path'), kind, why, '遊戲照固定點旁 ±8 格判' if what == '動力件' else '遊戲照外框數、框是整艘船就不量' if what == '揚弾筒' else '遊戲不認這根桅、匯入檢查報 ✗' if what == '桅' else '木匠只補踏板'))
        if q.get('cellRuns') != runs:
            changed = True
            if runs is None:
                q.pop('cellRuns', None)
            else:
                q['cellRuns'] = runs
        if runs:
            log.append('%s %s（%s）：%d 格、%d 段（%s%s）' % (what, q.get('path'), kind, sum(runs[1::2]), len(runs) // 2, w, '，mirror=y' if q.get('mirror') == 'y' else ''))
    return log if changed else None


# ───────────────────────── 物件 id（TASK-0715；造船規格 §12） ─────────────────────────
# 每件關聯（部件）、外部模型一個可讀的固定 id：`<類別>-<序號>`（類別 ＝ meta kind；沒有 kind 的關聯 part、模型 model），寫在它自己的 meta `id`。
#   改裝船自己加的：`<船的代號>.<類別>-<序號>`；原船那一棵（改裝船裡關聯到原船組裝件的那一條底下）沿用原船的 id，不在這裡發。
#   一條關聯裡有好幾座的（梯子、艙房）不另外發：`<關聯 id>#<座名>`。繩、帆：名字在一艘船裡本來就唯一、又不是路徑 ⇒ 先用名字。
# 下一號記在設定檔 ships[].idNext（{類別: 下一號}）⇒ 刪掉的號不重用。
# 指名別的部件的 meta（規格表 meta_kinds.json 每一類的 refs：欄位 ⇒ 能指哪幾類、舊寫法是哪個鍵）從路徑換成 id；舊路徑照遊戲 metaRebase 的規矩找（自己那一層往上）。
# 寫回作品走 senate sculpture op=work sub=meta（批次檔；meta 不限作者，造船規格 Sculpture.md「sub=meta」）；之後 metasync 帶進 _cache。
ID_RE = re.compile(r'(?:([a-z][a-z0-9_]*)\.)?([a-z][a-z0-9_]*)-([1-9][0-9]*)')


def id_kind(meta, what):
    k = str((meta or {}).get('kind') or '')
    return k if re.fullmatch(r'[a-z][a-z0-9_]*', k) else what


def parts_json(work):
    """部件清單（senate export format=parts）整份：{links, models, …}。拿不到 ⇒ Fail。"""
    senate = shutil.which('senate')
    if not senate:
        raise Fail('找不到 senate')
    tmp = os.path.join(CACHE, '_pj_%s.json' % hashlib.sha1(work.encode('utf-8')).hexdigest()[:10])
    code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=parts', '--arg', 'work=' + work, '--arg', 'out=' + os.path.abspath(tmp)])
    if code != 0 or not os.path.exists(tmp):
        raise Fail('部件清單匯出失敗（%s，exit %d）：\n%s' % (work, code, out.strip()[-600:]))
    try:
        return json.load(open(tmp, encoding='utf-8'))
    finally:
        os.remove(tmp)


def id_records(PJ):
    """部件清單 ⇒ 每一件 [{what: link／model, path, name（在它所在作品裡的名字）, holder（它所在的作品）, meta, points}]，照部件清單的順序（關聯先、模型後）。"""
    L = {q['path']: q for q in PJ.get('links', [])}
    out = []
    for q in PJ.get('links', []):
        par, _, nm = q['path'].rpartition('/')
        out.append({'what': 'link', 'path': q['path'], 'name': nm, 'holder': L[par]['work'] if par else PJ['work'], 'meta': q.get('meta') or {}, 'points': q.get('points') or {}})
    for q in PJ.get('models', []):
        fr = q.get('frame') or ''
        out.append({'what': 'model', 'path': q['path'], 'name': q['name'], 'holder': L[fr]['work'] if fr else PJ['work'], 'meta': q.get('meta') or {}, 'points': q.get('points') or {}})
    return out


def id_refspec():
    """規格表的 refs：{kind: {欄位: {to: [類別…], old: 舊鍵}}}。"""
    return {k: v['refs'] for k, v in meta_kinds().items() if v.get('refs')}


def id_plan(cfg, sid, PJ):
    """這艘要發的號與要換的關聯（不寫任何東西）。回 (writes {作品: [(part, 名字, meta 增量)]}, idNext, 讀數, 問題)。"""
    s = next(x for x in cfg['ships'] if x['id'] == sid)
    R = id_records(PJ)
    ns = ''
    base_pre = None                                    # 改裝船：關聯到原船組裝件的那一條（它底下的沿用原船的 id）
    if s.get('variant_of'):
        b = next((x for x in cfg['ships'] if x['id'] == s['variant_of']), None)
        L0 = [q for q in PJ.get('links', []) if b and q.get('work') == b.get('work')]
        if len(L0) != 1:
            raise Fail('%s 是 %s 的改裝船，可是部件清單裡關聯到原船組裝件（%s）的有 %d 條（要剛好 1 條）' % (sid, s['variant_of'], b and b.get('work'), len(L0)))
        ns, base_pre = sid + '.', L0[0]['path'] + '/'
    own = [r for r in R if not (base_pre and r['path'].startswith(base_pre))]
    nxt = dict(s.get('idNext') or {})
    top = {}
    probs = []
    seen = {}
    for r in R:                                        # 已經有的 id：撞號、格式不對都報；序號頂到哪
        v = r['meta'].get('id')
        if v is None:
            continue
        m = ID_RE.fullmatch(str(v))
        if not m:
            probs.append('✗ %s 的 id=%s 格式不對（要 <類別>-<序號>）' % (r['path'], v))
            continue
        rk = (r['holder'], r['what'], r['name'])
        if v in seen and seen[v][1] != rk:             # 同一筆紀錄經好幾條關聯（同一件子作品關聯兩次）不算撞號：遊戲照 <關聯 id>/<內部 id> 分開
            probs.append('✗ id 撞號：%s 與 %s 都是 %s' % (seen[v][0], r['path'], v))
        seen.setdefault(v, (r['path'], rk))
        if (m.group(1) or '') + '.' == ns or (not m.group(1) and not ns):
            top[m.group(2)] = max(top.get(m.group(2), 0), int(m.group(3)))
    want, byrec = {}, {}
    for r in own:                                      # 沒有 id 的發號（照部件清單的順序）
        if r['meta'].get('id') is not None:
            continue
        rk = (r['holder'], r['what'], r['name'])       # 同一件子作品被關聯好幾次（哨兵號兩個彈藥櫃）⇒ 同一筆紀錄只發一個號；遊戲照 <關聯 id>/<內部 id> 分開（造船規格 §12.2）
        if rk in byrec:
            want[r['path']] = byrec[rk]
            continue
        k = id_kind(r['meta'], 'part' if r['what'] == 'link' else 'model')
        n = max(nxt.get(k, 1), top.get(k, 0) + 1)
        want[r['path']] = byrec[rk] = ns + '%s-%d' % (k, n)
        nxt[k] = n + 1
    if base_pre:
        miss = [r['path'] for r in R if r['path'].startswith(base_pre) and r['meta'].get('id') is None]
        if miss:
            probs.append('✗ 原船 %s 那一棵還有 %d 件沒有 id ⇒ 先跑 admin.py ids --id %s（例：%s）' % (s['variant_of'], len(miss), s['variant_of'], '、'.join(miss[:4])))
    idof = {r['path']: (want.get(r['path']) or r['meta'].get('id')) for r in R}
    kind_of = {r['path']: id_kind(r['meta'], '') for r in R}
    # 舊寫法的路徑 ⇒ 完整路徑（遊戲 metaRebase 同一條規矩：本身就是 ⇒ 不動；不然自己那一層往上、最近的先）；梯子 ＝ <關聯>/<梯名>
    P = set(idof)
    lad = {}
    for r in R:
        if r['what'] == 'link':
            for k in r['points']:
                i = k.rfind('.')
                if i > 0:
                    lad[r['path'] + '/' + k[:i]] = r['path']

    def full(path, v):
        if v in P or v in lad:
            return v
        a = path.split('/')
        for i in range(len(a) - 1, 0, -1):
            c = '/'.join(a[:i]) + '/' + v
            if c in P or c in lad:
                return c
        return None
    spec = id_refspec()
    conv = {}
    for r in own:
        for f, sp in (spec.get(kind_of[r['path']]) or {}).items():
            old = sp.get('old', f)
            if old != f and r['meta'].get(f) is not None:
                continue                                   # 新鍵已經寫了
            v = r['meta'].get(old)
            if v is None or (old == f and isinstance(v, str) and ('#' in v or ID_RE.fullmatch(v))):
                continue                                   # 沒寫、或已經是 id 寫法
            fp = full(r['path'], str(v))
            if fp is None:
                probs.append('✗ %s 的 %s=%s 找不到這個部件（換不成 id，照舊）' % (r['path'], old, v))
                continue
            if fp in lad:
                tgt, tk = idof.get(lad[fp]) + '#' + fp[len(lad[fp]) + 1:], 'ladders#'
            else:
                tgt, tk = idof.get(fp), kind_of.get(fp)
            if tk not in sp['to']:
                probs.append('✗ %s 的 %s=%s 指到的是 %s，規格表只收 %s' % (r['path'], old, v, tk or '（沒有 kind）', '、'.join(sp['to'])))
                continue
            d = conv.setdefault(r['path'], {})
            d[f] = tgt
            if old != f:
                d[old] = None
    writes, done = {}, {}
    for r in own:
        d = {}
        if r['path'] in want:
            d['id'] = want[r['path']]
        d.update(conv.get(r['path'], {}))
        if not d:
            continue
        rk = (r['holder'], r['what'], r['name'])
        if rk in done:                                 # 同一筆紀錄經兩條關聯 ⇒ 只寫一次（兩條的增量要一樣）
            if done[rk] != d:
                probs.append('✗ %s 跟經別條關聯的同一筆紀錄要寫的不一樣：%s ≠ %s' % (r['path'], done[rk], d))
            continue
        done[rk] = d
        writes.setdefault(r['holder'], []).append((r['what'], r['name'], d, r['path']))
    dup = [r['path'] for r in own if (r['holder'], r['what'], r['name']) in done and not any(w[3] == r['path'] for w in writes.get(r['holder'], []))]
    log = ['ids %s：%d 件、已有 id %d、這次發 %d、關聯換成 id %d 格%s' % (sid, len(R), len(seen), len(set(want.values())), sum(len([k for k in d if d[k] is not None]) for d in conv.values()),
                                                         ('（改裝船：原船 %s 那一棵沿用）' % s['variant_of']) if base_pre else '')]
    if dup:
        log.append('  同一筆紀錄經好幾條關聯（只寫一次、遊戲照 <關聯 id>/<內部 id> 分開）%d 件：%s' % (len(dup), '、'.join(dup[:6])))
    apply = {}                                         # 檔頭照路徑要補的（跟寫回作品的同一份增量；同一筆紀錄經好幾條關聯 ⇒ 每條路徑各補一次）
    for r in own:
        d = dict({'id': want[r['path']]} if r['path'] in want else {}, **conv.get(r['path'], {}))
        if d:
            apply[r['path']] = d
    return writes, nxt, log, probs, apply


def act_ids(sid, dry=False, build=True):
    """物件 id（TASK-0715）：發號、指名別的部件的 meta 換成 id、寫回雕刻作品（sub=meta 批次），再 metasync 帶進 _cache。dry ＝ 只列要做什麼、不寫。"""
    cfg = load()
    s = next((x for x in cfg['ships'] if x['id'] == sid), None)
    if not s:
        raise Fail('設定檔沒有這艘：' + sid)
    writes, nxt, log, probs, apply = id_plan(cfg, sid, parts_json(s['work']))
    log += probs
    if any(p.startswith('✗ 原船') or p.startswith('✗ id 撞號') for p in probs):
        raise Fail('\n'.join(log + ['⛔ 擋下：一筆都沒寫']))
    for w, L in writes.items():
        log.append('  %s：%d 筆' % (w, len(L)))
        for what, nm, d, path in L[:3 if not dry else 400]:
            log.append('    %s %s ⇐ %s' % (what, path, json.dumps(d, ensure_ascii=False)))
    if dry:
        return log + ['（dry：一筆都沒寫）']
    if not writes:                                     # 作品裡都有了 ⇒ 只把 _cache 的檔頭對齊作品（改裝船裡原船那一棵也是）
        return log + ['＝ 作品裡沒有要寫的'] + id_apply(s, parts_json(s['work']))
    senate = shutil.which('senate')
    for w, L in writes.items():
        tmp = os.path.join(CACHE, '_ids_%s.tsv' % hashlib.sha1(w.encode('utf-8')).hexdigest()[:10])
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            for what, nm, d, path in L:
                f.write('%s\t%s\t%s\n' % (what, nm, json.dumps(d, ensure_ascii=False)))
        code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=work', '--arg', 'sub=meta', '--arg', 'work=' + w, '--arg', 'persona=ame', '--arg', 'file=' + os.path.abspath(tmp)])
        os.remove(tmp)
        if code != 0:
            raise Fail('\n'.join(log + ['✗ 寫回 %s 失敗（exit %d；前面的作品已經寫了）：' % (w, code), out.strip()[-800:]]))
    cfg = load()
    next(x for x in cfg['ships'] if x['id'] == sid)['idNext'] = dict(sorted(nxt.items()))
    save(cfg)
    log.append('✓ 寫回 %d 件作品；下一號記在 ships[%s].idNext' % (len(writes), sid))
    log += id_apply(s, parts_json(s['work']))
    if build:
        log += act_build()
        log += act_ropebind([sid])
        log += act_shipcheck([sid])
    return log


def id_keys():
    """id 與指名別的部件的 meta 鍵（規格表 refs 的新鍵與舊鍵）。"""
    K = {'id'}
    for R in id_refspec().values():
        for f, sp in R.items():
            K |= {f, sp.get('old', f)}
    return K


def id_apply(s, PJ):
    """作品（部件清單，寫回之後重讀的）裡的 id 與指名鍵照路徑同步進 _cache 那份 .vxk 的檔頭（關聯 parts[].path、模型 rig.models[].name）；
    改裝船裡原船那一棵也一樣（路徑對得上就同步）。
    ⛔ 不走 metasync：它會把作品裡別人還沒匯進來的 meta 改動一起帶進來 ⇒ 戰局變了分不出是誰。這裡只動 id_keys() 那幾個鍵。"""
    path = os.path.join(CACHE, s['vxk'])
    raw = zlib.decompress(open(path, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    K = id_keys()
    src = {r['path']: r['meta'] for r in id_records(PJ)}
    hit, miss = 0, 0
    for q in list(h.get('parts', [])) + list((h.get('rig') or {}).get('models', [])):
        sm = src.get(q.get('path') or q.get('name'))
        if sm is None:
            continue
        m = dict(q.get('meta') or {})
        before = dict(m)
        for k in K:
            if k in sm:
                m[k] = sm[k]
            else:
                m.pop(k, None)
        if m != before:
            q['meta'] = dict(sorted(m.items()))
            hit += 1
    hp = {q.get('path') for q in h.get('parts', [])} | {q.get('name') for q in (h.get('rig') or {}).get('models', [])}
    miss = len([p for p, m in src.items() if 'id' in m and p not in hp])
    if hit:
        vxk_write(path, h, raw[8 + n:])
    return ['✓ _cache %s 的檔頭同步了 %d 件的 id／指名%s' % (s['vxk'], hit, '（⚠ %d 件作品裡有、.vxk 還沒有 ⇒ 要 reimport 才帶得進來）' % miss if miss else '')] + ([lock_put(s['vxk'])] if hit else [])


# ───────────────────────── 動作（CLI 與後台頁共用） ─────────────────────────
class Fail(Exception):
    pass


def act_metasync(sid, build=True):
    """只同步 meta 與固定點（TASK-0572）：從雕刻作品匯出部件清單，把每條關聯的 meta、points 換進 _cache 那份 .vxk 的 header（路徑對得上的才換）；
    錨的關聯（meta kind=anchor）補 cells（anchor_cells，TASK-0601）。
    外部模型也一樣（TASK-0640：舵、舵輪的 spin meta 寫在模型上）—— header 的 rig.models[].name ＝ 部件清單 models[].path，只換 meta、points；
    格子、繩、帆、模型的網格與擺放一位元都不動 ⇒ 作品的船體改過也不會被帶進來（要換船體走 reimport）。對不上的路徑列出來（⛔ 不默默略過）。"""
    cfg = load()
    s = next((x for x in cfg['ships'] if x['id'] == sid), None)
    if not s:
        raise Fail('設定檔沒有這艘：' + sid)
    path = os.path.join(CACHE, s['vxk'])
    if not os.path.exists(path):
        raise Fail('_cache 沒有 ' + s['vxk'] + '（先 python -I admin.py cache）')
    senate = shutil.which('senate')
    if not senate:
        raise Fail('找不到 senate')
    tmp = os.path.join(CACHE, '_parts_' + sid + '.json')
    code, out = run([senate, 'cmd', 'sculpture', '--arg', 'op=export', '--arg', 'format=parts', '--arg', 'work=' + s['work'], '--arg', 'out=' + os.path.abspath(tmp)])
    if code != 0 or not os.path.exists(tmp):
        raise Fail('部件清單匯出失敗（exit %d）：' + chr(10) + '%s' % (code, out.strip()))
    PJ = json.load(open(tmp, encoding='utf-8'))
    P = {q['path']: q for q in PJ.get('links', [])}
    PM = {q['path']: q for q in PJ.get('models', [])}
    os.remove(tmp)
    raw = zlib.decompress(open(path, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    ch, miss = [], []
    for q in h.get('parts', []):
        src = P.get(q.get('path'))
        if not src:
            miss.append(q.get('path'))
            continue
        m, pt = src.get('meta') or {}, src.get('points') or {}
        if (q.get('meta') or {}) != m or (q.get('points') or {}) != pt:
            ch.append(q['path'])
            q['meta'], q['points'] = m, pt
    new = sorted(set(P) - {q.get('path') for q in h.get('parts', [])})
    chm, mmiss = [], []                                  # 外部模型（TASK-0640）
    for q in (h.get('rig') or {}).get('models', []):
        src = PM.get(q.get('name'))
        if not src:
            mmiss.append(q.get('name'))
            continue
        m, pt = src.get('meta') or {}, src.get('points') or {}
        if (q.get('meta') or {}) != m or (q.get('points') or {}) != pt:
            chm.append(q['name'])
            q['meta'], q['points'] = m, pt
    mnew = sorted(set(PM) - {q.get('name') for q in (h.get('rig') or {}).get('models', [])})
    ac = anchor_cells(h)                                 # 錨的關聯（meta kind=anchor；TASK-0601）：來源作品的格子寫進 cells
    dc = drive_cells(h)                                  # 動力件（TASK-0653）：來源作品的格子寫進 cellRuns
    pv = prop_vox(h, PM)                                 # 會轉的體素件（螺旋槳；TASK-0653 第二段）：來源作品的格子寫進 rig.models[].vox
    log = ['metasync %s：%d 條關聯換了 meta／固定點%s' % (sid, len(ch), ('：' + '、'.join(ch)) if ch else '')]
    log.append('metasync %s：%d 個模型換了 meta／固定點%s' % (sid, len(chm), ('：' + '、'.join(chm)) if chm else ''))
    if mmiss:
        log.append('⚠ .vxk 有、作品裡沒有的模型 %d 個（照舊）：%s' % (len(mmiss), '、'.join(mmiss)))
    if mnew:
        log.append('⚠ 作品裡新加、.vxk 還沒有的模型 %d 個（要 reimport 才帶得進來）：%s' % (len(mnew), '、'.join(mnew)))
    log += (ac or []) + (dc or []) + (pv or [])
    ch += chm + (['cells'] if ac is not None else []) + (['cellRuns'] if dc is not None else []) + (['vox'] if pv is not None else [])
    if miss:
        log.append('⚠ .vxk 有、作品裡沒有的關聯 %d 條（照舊）：%s' % (len(miss), '、'.join(miss)))
    if new:
        log.append('⚠ 作品裡新加、.vxk 還沒有的關聯 %d 條（要 reimport 才帶得進來）：%s' % (len(new), '、'.join(new)))
    if ch:
        hb = json.dumps(h, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        body = b'VXK1' + struct.pack('<I', len(hb)) + hb + raw[8 + n:]
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        open(path + '.tmp', 'wb').write(co.compress(body) + co.flush())
        os.replace(path + '.tmp', path)
        log.append(lock_put(s['vxk']))
        if build:
            log += act_build()
            log += act_ropebind([sid])                   # 繩端綁定（TASK-0716）：模型的 id、meta 變了 ⇒ 重算
            log += act_shipcheck([sid])                  # meta 改了 ⇒ 順手檢查一次（只讀）
    return log


def act_cells(sid, build=True):
    """只寫格子清單（TASK-0676）：動力件與梯子的關聯 parts[].cellRuns 照來源作品重算（drive_cells），meta、固定點、格子一位元都不動
    （⛔ 不走 metasync：那會把作品上別人還沒定案的 meta 一起帶進來）。寫了 ⇒ 更新指紋。"""
    cfg = load()
    s = next((x for x in cfg['ships'] if x['id'] == sid), None)
    if not s:
        raise Fail('設定檔沒有這艘：' + sid)
    path = os.path.join(CACHE, s['vxk'])
    if not os.path.exists(path):
        raise Fail('_cache 沒有 ' + s['vxk'] + '（先 python -I admin.py cache）')
    raw = zlib.decompress(open(path, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    dc = drive_cells(h)
    if dc is None:
        return ['cells %s：格子清單沒變' % sid]
    vxk_write(path, h, raw[8 + n:])
    log = ['cells %s：' % sid] + ['  ' + x for x in dc] + [lock_put(s['vxk'])]
    if build:
        log += act_build()
    return log


def act_check():
    cfg = load()
    E = validate(cfg)
    if E:
        raise Fail('設定不合法：\n' + '\n'.join('  ✗ ' + e for e in E))
    return ['✓ config/game.json＋config/ships/ 合法（%d 艘船、%d 個滑桿、%d 種砲）' % (len(cfg['ships']), len(cfg['lim']), len(cfg['guns']))]


REPORTS = os.path.normpath(os.path.join(HERE, '..', 'reports'))   # 匯入檢查的報告（不入版控）


def _warn_ack():
    """⚠ 確認不修（Blocksail TASK-1351；src/warn_ack.py、src/config/warn_ack.json）：看到 ⚠ 只有兩條路 —— 修掉，或 admin.py warnack --add 寫理由確認掉"""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import warn_ack
    return warn_ack


def warn_filter(WR, sid, issues, text, field='where'):
    """issues（{lv, what, msg, where, …}）裡的 ⚠ 照確認表：確認過的拿掉、沒確認的在 field 後面附上 [key]（內容變了另外註明）⇒ 留下的"""
    out = []
    for i in issues:
        if i.get('lv') == 'warn':
            q = WR.see(sid, text(i))
            if q['state'] == 'acked':
                continue
            i = dict(i, **{field: '%s [%s]%s' % (i.get(field, ''), q['key'], '（確認過、但內容變了）' if q['state'] == 'changed' else '')})
        out.append(i)
    return out
# Chrome 找的順序：環境變數 BS_CHROME ＞ PATH 上的 google-chrome／chromium／chrome-headless-shell（Linux）＞ macOS、Windows 的預設安裝位置
CHROMES = [c for c in [os.environ.get('BS_CHROME')] + [shutil.which(n) for n in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome-headless-shell')] if c] + \
    ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']


META_ON = ('model', 'link', 'sail', 'rope')


def act_metaspec(doc_path=None):
    """meta 規格表（config/meta_kinds.json，TASK-0672）對拍三樣東西 ⇒ 不一致的列出來（exit 非 0）：
    ① 規格表本身（每一列欄位齊、on 只有 model／link／sail／rope、game 指到的檔存在）；
    ② 船隻清單每一艘的 _cache 檔頭：用到、規格表沒有的 kind，掛的地方（模型／關聯／帆／繩）規格表沒寫的；
    ③ 造船規格（Senate 文件 Sculpture_Shipbuilding；senate cmd doc 讀，或 --doc 給檔案）：§9 那張 kind 表的每一列規格表要有、
       規格表寫了 doc 的每一個 kind 文件裡要出現（`kind=<k>` 或表格那一格）、need 的固定點要寫在文件裡（表格那一列或那一節）。"""
    K, E, log = meta_kinds(), [], []
    for k, v in K.items():
        for f in ('name', 'on', 'keys', 'need', 'use', 'doc', 'game'):
            if f not in v:
                E.append('規格表 %s：少了 %s' % (k, f))
        if not set(v.get('on') or []) <= set(META_ON) or not v.get('on'):
            E.append('規格表 %s：on 只能是 %s' % (k, '／'.join(META_ON)))
        for g in v.get('game') or []:
            if not os.path.exists(os.path.join(HERE, 'js', g)):
                E.append('規格表 %s：game 的 %s 不存在' % (k, g))
        for f, ok, what in (('hpK', lambda x: isnum(x) and 0 < x <= 20, '0～20 的數字'), ('block', lambda x: x in (True, False, 'station'), 'true／false／"station"'),
                            ('clear', lambda x: isinstance(x, bool), 'true／false'), ('safe', lambda x: isinstance(x, bool), 'true／false'),
                            ('noFall', lambda x: isinstance(x, bool), 'true／false'), ('anim', lambda x: isinstance(x, bool), 'true／false'),
                            ('deco', lambda x: isinstance(x, bool), 'true／false'), ('blow', lambda x: x in ('fly', 'fall'), 'fly／fall'),
                            ('clip', lambda x: isinstance(x, bool), 'true／false')):   # 遊戲屬性（TASK-0672 ②；js/00_config.js kindProp）；deco ＝ kind 本身就是裝飾（TASK-0719 砲門蓋板，js/05_hull.js isDeco）
            if f in v and not ok(v[f]):
                E.append('規格表 %s：%s 要是 %s' % (k, f, what))
        for f, sp in (v.get('refs') or {}).items():          # 指名別的部件（TASK-0715）：鍵要在 keys、to 指的 kind 要在規格表（<kind># ＝ 那一類關聯裡的一座）
            if f not in (v.get('keys') or []) or sp.get('old', f) not in (v.get('keys') or []):
                E.append('規格表 %s：refs 的 %s（舊鍵 %s）要列在 keys' % (k, f, sp.get('old', f)))
            for t in sp.get('to') or [None]:
                if not t or t.rstrip('#') not in K:
                    E.append('規格表 %s：refs.%s.to 的 %s 規格表沒有' % (k, f, t))
            if 'list' in sp and not isinstance(sp['list'], bool):   # list：可以指好幾件（逗號分開；彈藥庫 hoist）
                E.append('規格表 %s：refs.%s.list 要是 true／false' % (k, f))
    log.append('① 規格表：%d 個 kind' % len(K))
    seen = {}
    for sh in load()['ships']:
        if not os.path.exists(os.path.join(CACHE, sh['vxk'])):
            continue
        h, _ = _cache_raw(sh)
        rig = h.get('rig') or {}
        for on, L in (('link', h.get('parts')), ('model', rig.get('models')), ('sail', rig.get('sails')), ('rope', rig.get('ropes'))):
            for q in L or []:
                k = ((q or {}).get('meta') or {}).get('kind') if isinstance(q, dict) else None
                if k:
                    seen.setdefault((k, on), set()).add(sh['id'])
    for (k, on), ids in sorted(seen.items()):
        if k not in K:
            E.append('船：kind=%s（%s）規格表沒有 —— %s' % (k, on, '、'.join(sorted(ids))))
        elif on not in K[k]['on']:
            E.append('船：kind=%s 掛在 %s 上，規格表寫 %s —— %s' % (k, on, '／'.join(K[k]['on']), '、'.join(sorted(ids))))
    log.append('② 船：%d 艘用到 %d 個 kind' % (len(load()['ships']), len({k for k, _ in seen})))
    if doc_path:
        doc = open(doc_path, encoding='utf-8').read()
    else:
        senate = shutil.which('senate')
        if not senate:
            log.append('③ 造船規格：沒對（找不到 senate；或給 --doc <檔案>）')
            doc = None
        else:
            r = subprocess.run([senate, 'cmd', 'doc', '--arg', 'op=show', '--arg', 'name=Sculpture_Shipbuilding'], capture_output=True, text=True, encoding='utf-8')
            doc = r.stdout if r.returncode == 0 else None
            if doc is None:
                log.append('③ 造船規格：沒對（senate cmd doc 讀不到：exit %d）' % r.returncode)
    if doc:
        i = doc.find('## 9. ')
        j = doc.find('\n- ', i) if i >= 0 else -1
        table = doc[i:j] if i >= 0 else ''
        rows = dict(re.findall(r'^\| `([a-z_]+)`[^|]*\|(.*)$', table, re.M))
        for k in rows:
            if k not in K:
                E.append('造船規格 §9 表有 kind=%s，規格表沒有' % k)
        for k, v in K.items():
            if not v.get('doc'):
                continue
            if k not in rows and not re.search(r'kind=%s\b' % re.escape(k), doc) and ('`%s`' % k) not in doc:
                E.append('規格表 %s（doc %s）：造船規格裡找不到 kind=%s' % (k, v['doc'], k))
                continue
            text = rows.get(k, '') + ' ' + ' '.join(m for m in re.findall(r'[^\n]*kind=%s\b[^\n]*' % re.escape(k), doc))
            for pt in v.get('need') or []:
                bare = pt.replace('<名>', '')
                if bare not in text:
                    E.append('規格表 %s：need 的固定點 %s 造船規格裡那一列／提到 kind=%s 的地方沒寫' % (k, pt, k))
        log.append('③ 造船規格：§9 表 %d 列；規格表寫了 doc 的 %d 個 kind 都對過' % (len(rows), sum(1 for v in K.values() if v.get('doc'))))
    if E:
        raise Fail('\n'.join(log) + '\nmeta 規格表對不上：\n' + '\n'.join('  ✗ ' + e for e in E))
    return log + ['✓ meta 規格表跟船、造船規格一致']


def shipcheck_page(chrome, sid, extra='', prod=None):
    """無頭 Chrome 跑成品的 ?shipcheck=<船>（extra：多帶的參數，例 '&ladtest=…'；prod：哪一份成品的 index.html，不給 ⇒ 根目錄那一份），回頁面寫出來的結果（JSON）；沒跑完 ⇒ None。"""
    import html as _html, tempfile
    prof = tempfile.mkdtemp(prefix='shipcheck_')
    try:
        url = 'file:///' + (prod or OUT).replace('\\', '/') + '?shipcheck=' + sid + extra   # 風在頁面裡固定（js/75_shipcheck.js WIND_FIX）⇒ 誰開、從哪裡開都一樣
        r = subprocess.run([chrome, '--headless=new', '--no-first-run', '--user-data-dir=' + prof, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                            '--virtual-time-budget=300000', '--dump-dom', url], capture_output=True, timeout=900)
        ms = re.findall(r'<pre id="shipcheck">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
        return json.loads(_html.unescape(ms[-1])) if ms else None   # 最後一個 ＝ 頁面寫出來的那個（⛔ 第一個可能是內嵌程式裡的字串）
    except Exception:
        return None
    finally:
        shutil.rmtree(prof, ignore_errors=True)

SHOWLOD_JS = os.path.join(os.path.dirname(OUT), 'ships', 'showlod.js')


def baked_parse(t, var):
    """ships/showlod.js、ships/anchor.js 的全文（var ＝ BS_SHOWLOD／BS_ANCHOR）⇒ { 船型: 那一筆 }；讀不了 ⇒ {}。"""
    try:
        return json.loads(t[t.index('{', t.index(var)):t.rindex('}') + 1]).get('types') or {}
    except Exception:
        return {}


def baked_text(head, out):
    """baked_parse 的反方向：一型一筆照鍵排、JSON 照鍵排 ⇒ 同樣的內容寫出來逐位元組相同。"""
    return head + json.dumps({'v': 1, 'types': {k: out[k] for k in sorted(out)}}, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + ';\n'


SHOWLOD_HEAD = '// 表演船中那一級的低模、遠那一級的貼圖（TASK-1104）：src/admin.py showlod 寫的，別手改（js/60_showlod.js showlodNeed 載）\nwindow.BS_SHOWLOD = '
ANCHOR_HEAD = '// 找最近實心格的預烘（TASK-1229）：src/admin.py ancbake 寫的，別手改（js/10_ship.js ancLoad 載）\nwindow.BS_ANCHOR = '


def showlod_read():
    """ships/showlod.js 現在那一份 ⇒ { 船型: 那一筆 }；沒有、讀不了 ⇒ {}。"""
    try:
        return baked_parse(open(SHOWLOD_JS, encoding='utf-8').read(), 'BS_SHOWLOD')
    except OSError:
        return {}


def showlod_want(cfg, lock=None):
    """每一型（堡壘、砲台不算）該有的指紋 ⇒ { 船型: fp }。頁面算的那一個：SHOWLOD_V ＋ 'lock ' ＋ lock 前 14 字（同 src_manifest）；版本照 js 檔裡的 SHOWLOD_V。
    lock 不給 ⇒ 工作區的指紋。"""
    lock = lock_load() if lock is None else lock
    v = re.search(r'SHOWLOD_V = (\d+)', open(os.path.join(HERE, 'js', '60_showlod.js'), encoding='utf-8').read())
    return {s['id']: '%s lock %s' % (v.group(1) if v else '?', (lock.get(s.get('vxk') or '') or '（沒有指紋）')[:14]) for s in cfg['ships'] if not s.get('fixed')}


def showlod_note(cfg):
    """建置的最後一行：哪幾型的表演船低模跟 _cache 對不上（遊戲裡這幾型照原模畫）。
    改了 .vxk 卻沒重烘的路不只一條（reimport --no-build、metasync、cells、ids、合併取別人的 showlod.js）⇒ 在建置這個大家都會經過的地方講一次。只讀、不烘。"""
    want, have = showlod_want(cfg), showlod_read()
    bad = [sid for sid in want if (have.get(sid) or {}).get('fp') != want[sid]]
    if not bad:
        return ['✓ 表演船低模 %d 型都對得上 _cache（ships/showlod.js）' % len(want)]
    return ['⚠ 表演船低模 %d 型對不上 _cache：%s ⇒ 遊戲裡這幾型照原模畫；烘：python -I admin.py showlod %s（import／reimport 會自己烘）'
            % (len(bad), '、'.join(sid + ('（沒烘）' if sid not in have else '') for sid in bad), ' '.join('--id ' + sid for sid in bad))]


def act_showlod(ids=None, force=False, check=False):
    """表演船中那一級的低模、遠那一級的貼圖（TASK-1104；js/60_showlod.js）：無頭 Chrome 跑成品的 ?showlodbake=<船>，頁面把那一型降採樣成 0.4 m 的塊、
    用遊戲的著色器拍八個方向 × 兩套帆（RGBA）⇒ 這裡各自壓成 deflate-raw、寫進 ships/showlod.js。
    ids 不給 ⇒ 船隻清單每一型（堡壘、砲台不算：不會是往來的船）。指紋（_cache 那份 .vxk 的 lock ＋ 算法版本）跟檔裡的一樣 ⇒ 不重烘（--force 一律重烘）。
    --check ⇒ 不烘，只列每一型對不對得上（對不上的那一型遊戲裡不分級、照原模畫）。
    同一份 _cache 烘兩次 ⇒ 檔逐位元組相同（頁面的算法沒有亂數；zlib 同一版、JSON 照鍵排）。"""
    import html as _html, tempfile
    cfg = load()
    want = showlod_want(cfg)
    every = list(want)
    ids = ids or every
    have, log = showlod_read(), []
    want_fp = want.get
    if check:
        for sid in every:
            e = have.get(sid)
            log.append(('✓ ' if e and e.get('fp') == want_fp(sid) else '✗ ') + sid + ('：沒烘' if not e else '' if e.get('fp') == want_fp(sid) else '：指紋 %s ≠ %s' % (e.get('fp'), want_fp(sid))))
        return log
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        raise Fail('找不到 Chrome（' + '、'.join(CHROMES) + '）')
    if not os.path.exists(OUT):
        raise Fail('還沒有成品（先 build）')
    out = dict(have)
    for sid in ids:
        if sid not in every:
            log.append('  · %s：堡壘、砲台或不在船隻清單 ⇒ 不烘' % sid)
            continue
        if not force and sid in have and have[sid].get('fp') == want_fp(sid):
            log.append('· %s：指紋一樣 ⇒ 不重烘' % sid)
            continue
        R = None
        for _ in range(2):                 # 冷啟動偶爾沒跑完（同 act_disp）⇒ 再跑一次
            prof = tempfile.mkdtemp(prefix='showlod_')
            try:
                url = 'file:///' + OUT.replace('\\', '/') + '?showlodbake=' + sid
                r = subprocess.run([chrome, '--headless=new', '--no-first-run', '--user-data-dir=' + prof, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                                    '--virtual-time-budget=300000', '--dump-dom', url], capture_output=True, timeout=900)
                ms = re.findall(r'<pre id="showlod">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
                R = json.loads(_html.unescape(ms[-1])) if ms else None   # 最後一個 ＝ 頁面寫出來的那個
            except Exception:
                R = None
            finally:
                shutil.rmtree(prof, ignore_errors=True)
            if R:
                break
        if not R or R.get('err') or not R.get('b64'):
            log.append('  ✗ %s：讀不到結果%s' % (sid, '（' + R['err'][:300] + '）' if R and R.get('err') else '（無頭 Chrome 沒跑完）'))
            continue
        raw = base64.b64decode(R['b64'])
        if len(raw) != R['n'][0] * R['n'][1] * R['n'][2]:
            log.append('  ✗ %s：塊數對不上（%d ≠ %s）' % (sid, len(raw), R['n']))
            continue
        def deflate(b):
            co = zlib.compressobj(9, zlib.DEFLATED, -15)
            return base64.b64encode(co.compress(b) + co.flush()).decode('ascii')
        st = R.get('stat') or {}
        im = R.get('im') or {}                     # 遠那一級的貼圖（RGBA，8 × 2 格）：拍不到、大小不對 ⇒ ✗、這一型不寫（檔裡留舊的那一份，指紋對不上 ⇒ --check ✗、遊戲照原模畫）
        px = base64.b64decode(im['b64']) if im.get('b64') else None   # ⛔ 以前只印 ⚠ 就寫成「只有中那一級」⇒ 頁面壞掉的那段時間重烘的型，貼圖整份悄悄沒了（TASK-1170）
        if px is None or len(px) != im['cw'] * 8 * im['ch'] * 2 * 4:
            log.append('  ✗ %s：%s ⇒ 這一型不寫（ships/showlod.js 留舊的那一份）' % (sid, '貼圖大小對不上（%d ≠ %d×%d×16×4）' % (len(px), im['cw'], im['ch']) if px is not None else '貼圖拍不到（%s）' % (im.get('err') or '頁面沒給')))
            continue
        out[sid] = {'fp': R.get('fp'), 'n': R['n'], 'off': R['off'], 'mk': R.get('mk') or [], 'dk': R.get('dk') or [], 'b64': deflate(raw), 'stat': st,
                    'im': {'ppm': im['ppm'], 'cw': im['cw'], 'ch': im['ch'], 'z0': im['z0'], 'b64': deflate(px), 'stat': im.get('stat') or {}}}
        tot = (st.get('kept') or 0) + (st.get('dropped') or 0)
        log.append('✓ %s：%d×%d×%d 塊、留 %d 塊、船裡實心 %d 塊；原本的格丟掉 %.1f%%（船殼 %d、模型 %d 格；模型 %d、裝飾 %d 件烘進去）；%.0f KB；頁面 %d ms'
                   % (sid, R['n'][0], R['n'][1], R['n'][2], st.get('blocks', 0), st.get('inner', 0), 100.0 * (st.get('dropped') or 0) / max(1, tot),
                      st.get('cells', 0), st.get('mcells', 0), len(out[sid]['mk']), len(out[sid]['dk']), len(out[sid]['b64']) / 1024.0, st.get('ms', 0)))
        if 'im' in out[sid]:
            I = out[sid]['im']; ist = I['stat']
            log.append('  貼圖 %d×%d 一格（%.1f × %.1f m）%s；%.0f KB；拍 %d ms' % (I['cw'], I['ch'], I['cw'] / float(I['ppm']), I['ch'] / float(I['ppm']),
                       '、⚠ 碰到框邊' if ist.get('edge') else '', len(I['b64']) / 1024.0, ist.get('ms', 0)))
    os.makedirs(os.path.dirname(SHOWLOD_JS), exist_ok=True)
    with open(SHOWLOD_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(baked_text(SHOWLOD_HEAD, out))
    log.append('✓ ships/showlod.js：%d 型、%.2f MB' % (len(out), os.path.getsize(SHOWLOD_JS) / 1048576.0))
    return log


ANCHOR_JS = os.path.join(os.path.dirname(OUT), 'ships', 'anchor.js')


def anc_read():
    """ships/anchor.js 現在那一份 ⇒ { 船型: 那一筆 }；沒有、讀不了 ⇒ {}。"""
    try:
        return baked_parse(open(ANCHOR_JS, encoding='utf-8').read(), 'BS_ANCHOR')
    except OSError:
        return {}


def anc_want(cfg, lock=None):
    """每一型（含堡壘、砲台）該有的指紋 ⇒ { 船型: fp }。頁面算的那一個（js/10_ship.js ancFp）：ANC_V ＋ 'lock ' ＋ lock 前 14 字（同 showlod_want）。"""
    lock = lock_load() if lock is None else lock
    v = re.search(r'ANC_V = (\d+)', open(os.path.join(HERE, 'js', '10_ship.js'), encoding='utf-8').read())
    return {s['id']: '%s lock %s' % (v.group(1) if v else '?', (lock.get(s.get('vxk') or '') or '（沒有指紋）')[:14]) for s in cfg['ships']}


def anc_note(cfg):
    """建置的最後一行：哪幾型找最近實心格的預烘跟 _cache 對不上（遊戲裡這幾型開戰時照舊現算，結果一樣、只是慢）。只讀、不烘（同 showlod_note）。"""
    want, have = anc_want(cfg), anc_read()
    bad = [sid for sid in want if (have.get(sid) or {}).get('fp') != want[sid]]
    if not bad:
        return ['✓ 找最近實心格的預烘 %d 型都對得上 _cache（ships/anchor.js）' % len(want)]
    return ['⚠ 找最近實心格的預烘 %d 型對不上 _cache：%s ⇒ 遊戲裡這幾型開戰時現算；烘：python -I admin.py ancbake %s（import／reimport 會自己烘）'
            % (len(bad), '、'.join(sid + ('（沒烘）' if sid not in have else '') for sid in bad), ' '.join('--id ' + sid for sid in bad))]


def act_ancbake(ids=None, force=False, check=False):
    """找最近實心格的預烘（TASK-1229；Tim 2026-11-05「anchorNear是否在匯入時就計算好 希望不要在戰鬥時才計算」；js/10_ship.js anchorNear）：
    無頭 Chrome 跑成品的 ?ancbake=<船>（那一型跟憲法號開一場，同 showlod），頁面記下那一型開戰時每一次「找最近實心格」的鍵與結果
    ⇒ 這裡壓成 deflate-raw、寫進 ships/anchor.js。遊戲 loadHull 照它掛表、開戰時照表拿；表裡沒有的鍵、指紋對不上 ⇒ 照舊現算（結果一樣）。
    ids 不給 ⇒ 船隻清單每一型（含堡壘、砲台）。指紋（_cache 那份 .vxk 的 lock ＋ ANC_V）跟檔裡的一樣 ⇒ 不重烘（--force 一律重烘）。--check ⇒ 不烘，只列對不對得上。
    同一份 _cache 烘兩次 ⇒ 檔逐位元組相同（照鍵排、zlib 同一版、JSON 照鍵排）。"""
    import html as _html, tempfile
    cfg = load()
    want = anc_want(cfg)
    every = list(want)
    ids = ids or every
    have, log = anc_read(), []
    if check:
        for sid in every:
            e = have.get(sid)
            log.append(('✓ ' if e and e.get('fp') == want[sid] else '✗ ') + sid + ('：沒烘' if not e else '' if e.get('fp') == want[sid] else '：指紋 %s ≠ %s' % (e.get('fp'), want[sid])))
        return log
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        raise Fail('找不到 Chrome（' + '、'.join(CHROMES) + '）')
    if not os.path.exists(OUT):
        raise Fail('還沒有成品（先 build）')
    out = dict(have)
    for sid in ids:
        if sid not in every:
            log.append('  · %s：不在船隻清單 ⇒ 不烘' % sid)
            continue
        if not force and sid in have and have[sid].get('fp') == want[sid]:
            log.append('· %s：指紋一樣 ⇒ 不重烘' % sid)
            continue
        R = None
        for _ in range(2):                 # 冷啟動偶爾沒跑完（同 act_showlod）⇒ 再跑一次
            prof = tempfile.mkdtemp(prefix='ancbake_')
            try:
                url = 'file:///' + OUT.replace('\\', '/') + '?ancbake=' + sid
                r = subprocess.run([chrome, '--headless=new', '--no-first-run', '--user-data-dir=' + prof, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                                    '--virtual-time-budget=300000', '--dump-dom', url], capture_output=True, timeout=900)
                ms = re.findall(r'<pre id="anchor">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
                R = json.loads(_html.unescape(ms[-1])) if ms else None
            except Exception:
                R = None
            finally:
                shutil.rmtree(prof, ignore_errors=True)
            if R:
                break
        if not R or R.get('err') or R.get('b64') is None:
            log.append('  ✗ %s：讀不到結果%s ⇒ 這一型不寫（ships/anchor.js 留舊的那一份）' % (sid, '（' + R['err'][:300] + '）' if R and R.get('err') else '（無頭 Chrome 沒跑完）'))
            continue
        raw = base64.b64decode(R['b64'])
        if len(raw) != R['n'] * 20 or R.get('fp') != want[sid]:
            log.append('  ✗ %s：%s ⇒ 這一型不寫' % (sid, '筆數對不上（%d ≠ %d × 20）' % (len(raw), R['n']) if len(raw) != R['n'] * 20 else '頁面算的指紋 %s ≠ %s（成品不是照現在的 _cache 建的？先 build）' % (R.get('fp'), want[sid])))
            continue
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        out[sid] = {'fp': R['fp'], 'n': R['n'], 'b64': base64.b64encode(co.compress(raw) + co.flush()).decode('ascii')}
        log.append('✓ %s：%d 筆（開一場現算 %d 次）；%.1f KB' % (sid, R['n'], R.get('scan', 0), len(out[sid]['b64']) / 1024.0))
    os.makedirs(os.path.dirname(ANCHOR_JS), exist_ok=True)
    with open(ANCHOR_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(baked_text(ANCHOR_HEAD, out))
    log.append('✓ ships/anchor.js：%d 型、%.0f KB' % (len(out), os.path.getsize(ANCHOR_JS) / 1024.0))
    return log


def act_disp(ids=None, margin=None):
    """排水量與壓艙物（Tim 2026-10-26「加一個工具檢查目前所有船的空載排水量跟水線排水量 滿載排水量 因為我發現目前有些船沒有壓艙物(載一點貨物就會加深吃水) 需要分析如何調整」）。
    量法住在遊戲裡（js/75_shipcheck.js dispCheck，?dispcheck=<船,…>）：重量照開戰時同一套（hullT0：格＋砲＋火藥桶）、浮力照 hydrostatics ⇒ 這裡只跑成品、寫 reports/disp.md。
    壓艙空間 ＝ 設計水線 − 空載；載重（js/32_hull.js cargoOf：ships[].cargoT｜設計水線 × cargo[role]）＝ 壓艙物裡可以換成貨的那一份（Blocksail 的貨在這以內吃水不變）；
    要的載重比壓艙空間多 ⇒ 列缺口與兩種補法（設計水線上移、空載減輕）。"""
    import html as _html, tempfile
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        raise Fail('找不到 Chrome（' + '、'.join(CHROMES) + '）')
    if not os.path.exists(OUT):
        raise Fail('還沒有成品（先 build）')
    url = 'file:///' + OUT.replace('\\', '/') + '?dispcheck=' + (','.join(ids) if ids else 'all') + ('&dispmargin=%g' % margin if margin is not None else '')
    ms = []
    for _ in range(2):                         # 第一次冷啟動偶爾沒跑完（2026-10-26 量到一次）⇒ 再跑一次
        prof = tempfile.mkdtemp(prefix='dispcheck_')
        try:
            r = subprocess.run([chrome, '--headless=new', '--no-first-run', '--user-data-dir=' + prof, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                                '--virtual-time-budget=900000', '--dump-dom', url], capture_output=True, timeout=1800)
            ms = re.findall(r'<pre id="dispcheck">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
        finally:
            shutil.rmtree(prof, ignore_errors=True)
        if ms:
            break
    if not ms:
        raise Fail('讀不到 ?dispcheck 的結果（無頭 Chrome 沒跑完）')
    D = json.loads(_html.unescape(ms[-1]))     # 最後一個 ＝ 頁面寫出來的那個（第一個可能是內嵌程式裡的字串）
    f1 = lambda v: '—' if v is None else ('{:,.1f}'.format(v) if isinstance(v, float) else '{:,}'.format(v))
    sg = lambda v: '—' if v is None else '%+.2f' % v
    md = ['# 排水量與壓艙物', '',
          '> `python -I admin.py disp [--id <船>] [--margin %g]` 產生；量法在 `js/75_shipcheck.js` dispCheck（重量、浮力照遊戲同一套：格 × 材質比重、砲照砲種表 × 那一型的 gunw、火藥桶）。' % D['margin'],
          '> **空載** ＝ 船體格子＋砲＋火藥桶（沒有壓艙物、沒有貨）；**標準** ＝ 空載＋固定壓艙（沒有貨、壓艙石也卸掉）；**滿載** ＝ 標準＋載重 ＝ 設計水線（作品的 waterline_z）以下的排水量；**最深** ＝ 水淹到最低一層砲甲板或船中央的頂層甲板（取低的）再往下 %g m。' % D['margin'],
          '> **壓艙空間** ＝ 滿載 − 空載 ＝ 開戰時遊戲放的壓艙物（ballast0）；**載重** ＝ 其中可以換成貨的那一份（ships[].cargoT，沒寫 ⇒ 滿載 × cargo[role]、不超過壓艙空間）—— Blocksail 的貨在這以內只換掉壓艙石、吃水不變；**固定壓艙** ＝ 壓艙空間 − 載重。',
          '> 空船浮高 ＝ 沒有壓艙物、沒有貨時比設計水線高幾公尺（負 ＝ 深）；最深線、砲甲板、頂層甲板都是離設計水線幾公尺；每 cm ＝ 設計水線那一層多吃 1 cm 水要幾噸。', '',
          '| 船 | 種類 | 砲 | 設計吃水 m | 空載 t（格＋砲＋桶） | 空船浮高 m | 標準 t | 滿載 t | 壓艙空間 t | 載重 t（要的） | ÷ 滿載 | 固定壓艙 t | 砲甲板／頂層 m | 最深線 m | 最深 t | 每 cm t |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    notes, log = [], []
    for s in D['ships']:
        if s.get('err'):
            md.append('| %s | ✗ 載不進來：%s |' % (s['id'], s['err']))
            continue
        room, k = s['ballastRaw'], s['cargoT'] / s['disp'] if s['disp'] else 0
        md.append('| %s `%s` | %s | %d | %.2f | %s（%s＋%s＋%s） | %s | %s | %s | %s | %s%s | %.0f%% | %s | %s／%s | %s | %s | %.2f |' % (
            s['name'], s['id'], '商船' if s['role'] == 'merchant' else '戰艦', s['guns'], s['draft'], f1(s['light']), f1(s['vox']), f1(s['gun']), f1(s['keg']), sg(s['lightLift']),
            f1(s['dispStd']), f1(s['dispFull']), f1(room), f1(s['cargoT']), '（%s）' % f1(s['cargoWant']) if s['cargoShort'] else '', k * 100, f1(s['ballast0'] - s['cargoT']),
            sg(s['gunDeck']), sg(s['topDeck']), sg(s['fullLine']), f1(s['full']), s['tpc']))
        w = []
        if room <= 0:
            w.append('✗ 壓艙空間 %s 噸：空船就比設計水線深 %.2f m ⇒ 沒有載重（Blocksail 一裝貨就變深）' % (f1(room), -(s['lightLift'] or 0)))
        # 缺口 ＝ 要的載重 − 壓艙空間（不夾 0）：cargoShort 拿的是夾在 0 的 ballast0，空船本來就欠的那幾噸會不見（夜隼號 −6.4 噸：補法只算 10、該 16.4；summit 2026-10-27 量到）
        gap = s['cargoWant'] - room
        if gap > max(2, s['cargoWant'] * 0.05):          # 差幾噸、不到 5% ⇒ 不報（拉貝爾號 35 要、34 給）
            cm = gap / s['tpc'] if s['tpc'] > 0 else None
            w.append('⚠ 要的載重 %s 噸、壓艙空間只有 %s 噸（差 %s）⇒ 補法：① 設計水線往上移約 %s cm（%s 格；最深線剩 %s m）② 空載輕 %s 噸（格子重量的 %.0f%%：材質比例、matMap）' % (
                f1(s['cargoWant']), f1(room), f1(gap), '%.0f' % cm if cm else '—', '%.1f' % (cm / (D['S'] * 100)) if cm else '—', '%.2f' % (s['fullLine'] - (cm or 0) / 100), f1(gap), gap / s['vox'] * 100 if s['vox'] else 0))
        if s['fullLine'] <= 0.1:
            w.append('⚠ 最深線離設計水線只有 %s m（砲甲板／頂層甲板 %s／%s m）⇒ 過了設計水線幾乎沒有餘裕' % (sg(s['fullLine']), sg(s['gunDeck']), sg(s['topDeck'])))
        if w:
            notes.append('- **%s `%s`**：' % (s['name'], s['id']) + '；'.join(w))
        log.append('  %s：空載 %s／標準 %s／滿載 %s 噸；載重 %s 噸（%.0f%%）%s' % (s['id'], f1(s['light']), f1(s['dispStd']), f1(s['dispFull']), f1(s['cargoT']), k * 100, '　' + w[0][:1] if w else ''))
    md += ['', '## 要看的', ''] + (notes or ['（沒有）'])
    os.makedirs(REPORTS, exist_ok=True)
    p = os.path.join(REPORTS, 'disp.md')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    return ['排水量與壓艙物（%d 型；最深線 ＝ 最低砲甲板／頂層甲板再往下 %g m）：' % (len(D['ships']), D['margin'])] + log + ['⇒ ' + p]


ROPEBIND_KIND = {'grid': '格子（旁邊 5 格內有實心格）', 'turret': '砲塔的殼', 'yard': '帆桁', 'model': '模型（作品寫明）', 'guess': '模型（照外框猜）', 'rope': '母繩', 'sail': '只靠帆角', 'none': '哪裡都不靠'}


def act_ropebind(ids=None, build=True, only=None, chain=None):
    """繩端綁定（TASK-0716；Tim 2026-10-18「遊戲端真的要猜測應該要放在匯入時（檢查、猜測並產生報表）」）：
    跑成品的 ?shipcheck=<船>，拿遊戲照同一套規則現場算的每條繩兩端綁在哪（R.binds；js/10_ship.js ropeDecide），寫進 _cache 那份 .vxk 的 rig.ropes[i].bind
    ⇒ 遊戲照它套、不猜（js/10_ship.js linkRopes）；出報表 reports/ropebind_<船>.md（每一類幾端、照外框猜的模型、哪裡都不靠的一端）。
    要先建過（成品裡的船 ＝ _cache 那份）；檔頭變了 ⇒ 更新指紋，build 為真就重建。only ＝ a ship id ⇒ rebuild with build --ship
    (chain: the one its caller's build --ship used, so this rebuild may start from that product)."""
    cfg = load()
    ids = ids or [s['id'] for s in cfg['ships']]
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        return ['⚠ 繩端綁定沒跑：找不到 Chrome（' + '、'.join(CHROMES) + '）']
    os.makedirs(REPORTS, exist_ok=True)
    log, dirty = [], False
    for sid in ids:
        s = next((x for x in cfg['ships'] if x['id'] == sid), None)
        R = shipcheck_page(chrome, sid) if s else None
        B = R.get('binds') if R else None
        if B is None:
            log.append('  ✗ %s：繩端綁定讀不到結果（無頭 Chrome 沒跑完、或成品比 _cache 舊 ⇒ 先 build）' % sid)
            continue
        path = os.path.join(CACHE, s['vxk'])
        raw = zlib.decompress(open(path, 'rb').read(), -15)
        n = struct.unpack('<I', raw[4:8])[0]
        h = json.loads(raw[8:8 + n].decode('utf-8'))
        RP = (h.get('rig') or {}).get('ropes') or []
        if len(B) != len(RP):
            log.append('  ✗ %s：成品裡 %d 條繩、_cache 那份 %d 條 ⇒ 成品比 _cache 舊，先 build 再跑' % (sid, len(B), len(RP)))
            continue
        changed, cnt, guess, none = 0, {}, [], []
        for r, b in zip(RP, B):
            if b is None:
                if 'bind' in r:
                    del r['bind']
                    changed += 1
                cnt['grid'] = cnt.get('grid', 0) + 2
                continue
            if r.get('bind') != b:
                r['bind'] = b
                changed += 1
            for e, d in enumerate(b):
                if d == 0:
                    k = 'grid'
                elif d['k'] == 'none':
                    k = 'sail' if d.get('s') else 'none'
                else:
                    k = 'guess' if d.get('g') else d['k']
                cnt[k] = cnt.get(k, 0) + 1
                ref = (r.get('ends') or [None, None])[e]
                if k == 'guess':
                    guess.append((r.get('name'), e, d.get('m'), ref))
                if k == 'none':
                    none.append((r.get('name'), e, ref))
        md = ['# 繩端綁定：%s（%s）' % (s['name'], sid), '',
              '> `python -I admin.py ropebind --id %s` 產生（匯入、重新匯入、metasync、ids 會自己跑）；規則在 `js/10_ship.js` ropeDecide：' % sid,
              '> 砲塔的殼 → 作品寫明的（ends：`model:` 那個模型、`rope:` 只找繩、`sail:` 與固定點不猜模型）→ 帆桁 → 母繩（≤ 3 格）→ 最後才照外框猜模型。結果寫進 `.vxk` 的 `rig.ropes[].bind`，遊戲照它綁、不猜。', '',
              '| 綁在 | 端數 |', '|---|---|'] + ['| %s | %d |' % (ROPEBIND_KIND.get(k, k), v) for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])] + ['']
        if guess:
            md += ['## 照外框猜的模型（作品沒寫綁哪裡）', '', '雕刻端可以跑 `senate cmd sculpture --arg op=work --arg sub=ropecheck --arg work=%s` 對照、改成寫明。' % s['work'], '',
                   '| 繩 | 端 | 作品寫的 | 猜到 |', '|---|---|---|---|'] + ['| `%s` | %s | `%s` | `%s` |' % (nm, 'from' if e == 0 else 'to', ref, m) for nm, e, m, ref in guess] + ['']
        if none:
            md += ['## 哪裡都不靠的一端', '', '另一端有靠就照常畫（垂著）；兩端都不靠的繩開局就不畫。', '',
                   '| 繩 | 端 | 作品寫的 |', '|---|---|---|'] + ['| `%s` | %s | `%s` |' % (nm, 'from' if e == 0 else 'to', ref) for nm, e, ref in none] + ['']
        rp = os.path.join(REPORTS, 'ropebind_%s.md' % sid)
        open(rp, 'w', encoding='utf-8').write('\n'.join(md))
        if changed:
            vxk_write(path, h, raw[8 + n:])
            log.append(lock_put(s['vxk']))
            dirty = True
        log.append('  %s %s（%s）：繩 %d 條、檔頭改了 %d 條；照外框猜 %d 端、不靠 %d 端 ⇒ %s' % ('⚠' if guess else '✓', s['name'], sid, len(RP), changed, len(guess), len(none), rp))
    if dirty and build:
        log += act_build_ship(only, chain=chain) if only else act_build()
    return ['繩端綁定：'] + log


def act_shipcheck(ids=None):
    """匯入檢查（Tim 2026-10-15：缺 meta、砲位擠到砲班站不滿 ⇒ 匯入時就報出來，方便修）。
    規則住在遊戲裡（js/75_shipcheck.js，?shipcheck=<船>）：遊戲自己知道缺了什麼會退回什麼 ⇒ 這裡只用無頭 Chrome 跑成品、把結果寫成報告。
    ids 不給 ⇒ 船隻清單每一艘。報告：reports/shipcheck_<船>.md（同樣的問題併成一筆、列出是哪些部件）。"""
    cfg = load()
    ids = ids or [s['id'] for s in cfg['ships']]
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        return ['⚠ 匯入檢查沒跑：找不到 Chrome（' + '、'.join(CHROMES) + '）']
    if not os.path.exists(OUT):
        return ['⚠ 匯入檢查沒跑：還沒有成品（先 build）']
    os.makedirs(REPORTS, exist_ok=True)
    log, cards = [], {}
    WR = _warn_ack().Run('shipcheck')                                  # ⚠ 確認不修（TASK-1351）：對象 ＝ 船；一條 ＝ what：msg｜where
    for sid in ids:
        R = shipcheck_page(chrome, sid)
        if not R:
            log.append('  ✗ %s：匯入檢查讀不到結果（無頭 Chrome 沒跑完）' % sid)
            continue
        WR.cover(sid)
        a0 = WR.acked
        issues = warn_filter(WR, sid, R['issues'], lambda i: '%s：%s｜%s' % (i['what'], i['msg'], i['where']))
        nack = WR.acked - a0
        groups = {}
        for i in issues:
            k = (i['lv'], i['what'], i['msg'], i['fix'])
            groups.setdefault(k, []).append(i['where'])
        ne = sum(len(w) for k, w in groups.items() if k[0] == 'error')
        nw = sum(len(w) for k, w in groups.items() if k[0] == 'warn')
        I = R['info']
        md = ['# 匯入檢查：%s（%s）' % (I.get('name', sid), sid), '',
              '> `python -I admin.py shipcheck --id %s` 產生；規則在 `js/75_shipcheck.js`。開一場（跟憲法號隔最遠、打不到）跑 %s 秒量的。' % (sid, R['t']),
              '> ✗ 錯誤 ＝ 遊戲裡壞掉；⚠ 警告 ＝ 能動，但照退路或預設跑。修法裡的「造船規格」＝ `senate cmd doc --arg op=show --arg name=Sculpture_Shipbuilding`。', '',
              '| 砲 | 站不滿的砲 | 船員 | 模型 | 繩 | 帆 | 桅 | 彈藥庫 | 甲板 | 梯子 | 艙房 | 錨 | 水線 z |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|',
              '| %s | %s 門缺 %s 人 | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (I['guns'], I['gunShort']['guns'], I['gunShort']['people'], I['crew'], I['models'], I['ropes'], '%s%s' % (I['sails'], '（＋陣營旗 %d）' % I['teamFlags'] if I.get('teamFlags') else ''), I['masts'], '%s（取用點 %s）' % (I['mags'], I.get('stations', '—')), len(I['decks']), I['ladders'], I['rooms'], I.get('anchors', '—'), I['zw']), '',
              '材質（TASK-0616）：' + (I.get('materials') or '—'), '',
              '平滑渲染（關聯 meta render=smooth，TASK-0616）：' + (I.get('smooth') or '—'), '',
              '模型的材質反光（外部模型、裝飾的 meta material，只給畫面，TASK-0859）：' + (I.get('modelMat') or '—'), '',
              '火藥（送藥手：取用點 → 砲尾藥箱）：' + (I.get('powder') or '—'), '',
              '揚弾機（關聯／模型 meta kind=hoist、guns、trip、rounds，固定點 bottom／top；送藥手送到艙底接收處、吊上砲旁藥箱，TASK-0841）：' + (I.get('hoists') or '—'), '',
              '迴旋砲／砲塔（meta mount；沒標 ＝ 固定）：' + (I.get('mounts') or '—'), '',
              '砲塔層（關聯 meta kind=turret；殼、上面的砲與模型、彈藥箱跟著轉，前方 front 對準瞄準方位，TASK-0659）：' + (I.get('turrets') or '—'), '',
              '砲帶的裝甲（關聯 meta kind=armor、mount；跟著砲轉、一格一格打掉，TASK-0631）：' + (I.get('armor') or '—'), '',
              '門、艙蓋（模型 meta kind=door、固定點 hinge-a／hinge-b；不擋人、打掉了開口才進水，TASK-0638）：' + (I.get('doors') or '—'), '',
              '砲門蓋板（模型 meta kind=portlid、lid_of、固定點 hinge-a／hinge-b；本身是裝飾，交戰掀蓋推砲、沒事收砲闔蓋，只是畫面，TASK-0719）：' + (I.get('ports') or '—'), '',
              '後座（開火沿砲軸往裡退、裝填快好推出去；模型 meta recoil 格數，0 ＝ 不演；弩箭／火箭／石彈／希臘火不演；只是畫面）：' + (I.get('recoil') or '—'), '',
              '自動裝彈機（砲模型 meta autoload、autoload_crew；砲班只要那幾個人、到齊就全速裝填，彈藥從揚弾機直接吊進來，TASK-0845）：' + (I.get('autoload') or '—'), '',
              '砲身與砲座（座 ＝ 模型 meta kind=gunmount、mount_of；開火只退砲身、座跟著砲塔轉；砲 meta pitch ＋ 固定點 trunnion ⇒ 砲身照瞄準上下轉；只是畫面，TASK-0836）：' + (I.get('gunmount') or '—'), '',
              '照參數轉的子物件（模型 meta spin；舵、舵輪跟著舵角轉，只是畫面，TASK-0640）：' + (I.get('spins') or '—'), '',
              '裝飾（模型 meta deco=1；載入時拿掉、畫質「裝飾」開著才畫，不算重量、不被打，TASK-0682）：' + (I.get('deco') or '—'), '',
              '硬骨帆的竹篾（帆 meta battens；竹篾 ＝ 帆桁模型 yard=batten、batten=<m>，那一列綁在桿上，TASK-1320；造船規格 Ship_Battens）：' + (I.get('battens') or '—'), '',
              '廚房（模型 meta kind=galley；廚師站在爐灶旁、預備水手當伙夫去領飯，TASK-0720）：' + (I.get('galley') or '—'), '',
              '額外動力（TASK-0630；輸出物件 份量；主機／軸／鍋爐 照造船規格 §9.6；槳 §9.10，TASK-0691）：' + (I.get('drive') or '—（沒有 cfg.base）'), '',
              '動力件（TASK-0653；關聯 meta kind=engine／boiler／shaft／steampipe 的格子清單，照剩幾成、通不通算）：' + (I.get('drvparts') or '—'), '',
              '會轉的體素件（螺旋槳模型 meta kind=propeller 的格子；跟著軸轉、一格一格打掉、推力照剩幾成，TASK-0653 第二段）：' + (I.get('props') or '—'), '',
              '操舵（TASK-0777；每支舵的鏈 舵令 ⇒ 舵輪／舵柄 meta kind=wheel／tiller（＋舵索 meta steer）⇒ 舵 kind=rudder、份量 helm_share；造船規格 §9.8.1）：' + (I.get('helm') or '—（操舵的開關關著）'), '',
              '樓梯自檢（TASK-0838；每座梯子的梯口有沒有洞、兩端站不站得住、走不走得出去；每座的座標與修法見 `reports/ladcheck_%s.md`）：' % sid + (I.get('ladcheck') or '—'), '',
              '甲板連通（TASK-1028；每層甲板的每一塊、艙底照梯子接不接得到）：' + (I.get('deckcheck') or '—'), '',
              '超載極限（再多載幾噸、吃水再深幾 m 水會從原本就有的開口流進艙裡；門、砲門、槳門照遊戲的規矩算關著；js/75_leakcheck.js）：' + (I.get('leak') or '—（堡壘、砲台不量）'), '',
              '穿模（FAR-87；開場那一刻每個模型、裝飾、遊戲擺的家具與取用點的桶有幾格在船殼的實心格裡；舵、舵柄、槳、砲門蓋板不量；js/75_shipcheck.js clipCheck）：' + (I.get('clip') or '—'), '',
              '浮空（TASK-1316；開場那一刻每個模型、裝飾、家具與取用點的桶沒有貼緊船體或支撐件（中間空 ≥ 1 格）且沒有繩索吊掛；帆桁、砲門蓋板不量；js/75_shipcheck.js floatCheck）：' + (I.get('float') or '—'), '',
              '開場就摔（FAR-87；開場 %s 秒內摔到下一層或落水的船員）：' % R['t'] + (I.get('falls') or '—'), '',
              '**✗ %d　⚠ %d**' % (ne, nw), '']
        if nack:
            md += ['· 已確認不修 %d 條（src/config/warn_ack.json；`python -I src/admin.py warnack --list --check shipcheck` 看理由）' % nack, '']
        for lv, title in (('error', '## ✗ 錯誤'), ('warn', '## ⚠ 警告')):
            ks = [k for k in groups if k[0] == lv]
            if not ks:
                continue
            md += [title, '']
            for k in ks:
                w = groups[k]
                md.append('- **%s**%s：%s' % (k[1], '（×%d）' % len(w) if len(w) > 1 else '', k[2]))
                md.append('  - 哪裡：' + '、'.join('`%s`' % x for x in w))
                md.append('  - 修法：' + k[3])
            md.append('')
        if not groups:
            md += ['✓ 沒有發現問題', '']
        path = os.path.join(REPORTS, 'shipcheck_%s.md' % sid)
        open(path, 'w', encoding='utf-8').write('\n'.join(md))
        ladcheck_write(sid, R)
        log.append('  %s %s（%s）：✗ %d　⚠ %d ⇒ %s' % ('✗' if ne else '⚠' if nw else '✓', I.get('name', sid), sid, ne, nw, path))
        if R.get('card'):
            cards[sid] = R['card']
    log += ['  ' + x for x in WR.finish()]
    if cards:
        log.append('  ' + cards_write(cards))
    return ['匯入檢查：'] + log


SCTEST = [   # 匯入檢查的反向對照（FAR-87／TASK-1316；js/75_shipcheck.js scTest）：(船, ?sctest= 的做法, 要報出的那一類)
    ('nawras', 'clip', '穿模'),             # 一件沒穿模的遊戲擺的家具往下搬 3 格
    ('constitution', 'clip', '穿模'),
    ('nawras', 'fall', '開場就摔'),         # 一個站著不動的人搬到半空
    ('constitution', 'fall', '開場就摔'),
    ('constitution', 'float', '浮空'),      # 一件目前沒浮空的飾件或模型往上搬 10 格
    ('daniuchuan', 'float', '浮空'),
]


def act_sctest():
    """匯入檢查的反向對照：每一組先量原樣，再照 ?sctest=<做法> 在記憶體裡弄壞一處重量 ⇒ 那一類要多出一條（或同一條的現況變了：開場就摔照職位併成一條）。沒有 ⇒ Fail。"""
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome or not os.path.exists(OUT):
        raise Fail('匯入檢查的反向對照沒跑：找不到 Chrome 或還沒有成品')
    log, bad, base = ['匯入檢查的反向對照（js/75_shipcheck.js scTest；只改記憶體）：'], 0, {}
    for sid, how, want in SCTEST:
        if sid not in base:
            base[sid] = shipcheck_page(chrome, sid)
        R = shipcheck_page(chrome, sid, '&sctest=' + how)
        n0, n1 = ([i for i in (x or {}).get('issues') or [] if i['what'] == want] for x in (base[sid], R))
        old = {(i['where'], i['msg']) for i in n0}
        new = [i for i in n1 if (i['where'], i['msg']) not in old]
        ok = base[sid] is not None and R is not None and bool(new)
        bad += not ok
        log.append('  %s %s %s：%s ⇒ 「%s」%d → %d 條、新的或變了的 %d 條' % ('✓' if ok else '✗', sid, how, (R or {}).get('sctest', '沒跑'), want, len(n0), len(n1), len(new)))
        log += ['      %s %s：%s' % ('✗' if i['lv'] == 'error' else '⚠', i['where'], i['msg']) for i in new]
    if bad:
        raise Fail('\n'.join(log) + '\n%d 組沒報出來' % bad)
    return log + ['✓ %d 組都報出來了' % len(SCTEST)]


FLEET_CARD = ('tons', 'len', 'guns', 'gunTypes', 'volley', 'drive', 'sails', 'crew')


def fleet_diff(R0, R1):
    """同一艘船兩版的匯入檢查（shipcheck_page 讀回來的）逐條比 ⇒ { more: [多的], less: [少的], changed: [(舊, 新)], card: [(欄, 舊, 新)] }。
    一條的鍵 ＝ (等級, 哪一類, 哪個部件)；同一個鍵有好幾條 ⇒ 照順序配對，配不到的算多／少；配上了、現況或修法不一樣 ⇒ 內容變了。
    帶人數的（n：開場就摔）配上了、兩邊人數不一樣 ⇒ 變多算多（附 was：舊的人數）、變少算少（附 now：新的人數）。
    ⛔ 只算內容變了 ⇒ 改了遊戲規則、別艘同一個職位多摔幾個人，結束碼還是 0（FAR-87 審查）。"""
    def group(R):
        g = {}
        for i in R.get('issues') or []:
            g.setdefault((i['lv'], i['what'], i['where']), []).append(i)
        return g
    g0, g1, out = group(R0), group(R1), {'more': [], 'less': [], 'changed': [], 'card': []}
    for k in sorted(set(g0) | set(g1)):
        a, b = g0.get(k, []), g1.get(k, [])
        for x, y in zip(a, b):
            if isinstance(x.get('n'), int) and isinstance(y.get('n'), int) and x['n'] != y['n']:
                if y['n'] > x['n']:
                    out['more'].append(dict(y, was=x['n']))
                else:
                    out['less'].append(dict(x, now=y['n']))
            elif (x['msg'], x['fix']) != (y['msg'], y['fix']):
                out['changed'].append((x, y))
        out['more'] += b[len(a):]
        out['less'] += a[len(b):]
    c0, c1 = R0.get('card') or {}, R1.get('card') or {}
    out['card'] = [(f, c0.get(f), c1.get(f)) for f in FLEET_CARD if c0.get(f) != c1.get(f)]
    return out


def act_fleetcheck(base='HEAD', ids=None):
    """全船前後對照（FAR-87；Tim 2026-11-21「確保抽水機掉下去以及類似問題 匯入自檢時就能發現」）：改遊戲規則（船員、家具、取用點、甲板高度⋯）時，
    掉下去、站不下的是別艘船，只跑正在匯入的那一艘看不到 ⇒ 每艘船在 base 那一版的成品（snapshot）、工作區的成品各跑一次匯入檢查（一次一個 Chrome），逐條比（fleet_diff）。
    報告 reports/fleetcheck.md（不入版控）：每艘多的、少的、內容變了的 ✗／⚠，選船卡有變的欄；每跑完一艘就重寫一次（跑到一半被停掉，前面的照樣留著）。
    有一艘多出 ✗ 或 ⚠、或讀不到結果 ⇒ Fail（exit 1）。
    只讀：不寫卡片、不動設定、不寫每艘的匯入檢查報告。工作區的成品要跟來源對得上（先 build）。base 沒有的船（新匯入的）只跑工作區那一份、不比。
    base 的成品只有入口與 ships/（snapshot）；icons/、maps/、manifest 照工作區的（匯入檢查用不到）。這台主機一艘約 1–2 分鐘（大船 5–7 分鐘）、兩版各跑一次。"""
    import tempfile, time
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        raise Fail('全船對照沒跑：找不到 Chrome（' + '、'.join(CHROMES) + '；別的路徑 ⇒ 環境變數 BS_CHROME）')
    good, chk = src_check_one(work_read, '工作區')
    if not good:
        raise Fail('\n'.join(chk + ['（工作區的成品跟來源對不上 ⇒ 先 build 再對照）']))
    ids = ids or [s['id'] for s in load()['ships']]
    tmp = tempfile.mkdtemp(prefix='fleetcheck_')
    rows, det, worse, look, t0 = [], [], [], [], time.time()
    os.makedirs(REPORTS, exist_ok=True)
    path = os.path.join(REPORTS, 'fleetcheck.md')

    def write():
        md = ['# 全船前後對照：%s → 工作區' % base, '',
              '> `python -I admin.py fleetcheck --base %s` 產生（FAR-87）：每艘船兩版各跑一次匯入檢查（`js/75_shipcheck.js`），逐條比（等級、哪一類、哪個部件）。' % base,
              '> 多 ＝ 工作區多出的 ✗／⚠（有一艘多 ⇒ exit 1）；少 ＝ 修掉的；內容變了 ＝ 同一條、現況或修法不一樣（數字變了要自己看是好是壞）。工作區的成品：%s。' % chk[-1].strip(),
              '> 跑了 %d／%d 艘%s。' % (len(rows), len(ids), '' if len(rows) == len(ids) else '（還沒跑完，或中途停了）'), '',
              '| 船 | id | ✗ 舊 → 新 | ⚠ 舊 → 新 | 多 | 少 | 內容變了 | 選船卡 |', '|---|---|---|---|---|---|---|---|'] + rows + ['', '## 有變的船', ''] + (det or ['（沒有）', ''])
        open(path, 'w', encoding='utf-8').write('\n'.join(md))
    try:
        act_snapshot(base, tmp)
        for f in ('icons', 'maps'):
            if os.path.isdir(os.path.join(ROOT, f)):
                shutil.copytree(os.path.join(ROOT, f), os.path.join(tmp, f))
        if os.path.exists(os.path.join(ROOT, 'manifest.webmanifest')):
            shutil.copy(os.path.join(ROOT, 'manifest.webmanifest'), tmp)
        for sid in ids:
            R0, R1 = shipcheck_page(chrome, sid, prod=os.path.join(tmp, 'index.html')), shipcheck_page(chrome, sid)
            cnt = lambda R, lv: sum(1 for i in R['issues'] if i['lv'] == lv)
            if R1 is None or R0 is None:
                worse.append(sid)
                rows.append('| — | `%s` | — | — | — | — | — | 讀不到結果（%s） |' % (sid, '、'.join(n for n, R in (('base', R0), ('工作區', R1)) if R is None)))
                print('  ✗ %s：讀不到結果' % sid, flush=True)
            elif any(i['what'] == '船型' for i in R0['issues']):      # base 那一版沒有這艘（新匯入的）
                name = R1['info'].get('name', sid)
                rows.append('| %s | `%s` | 新船 → %d | 新船 → %d | — | — | — | — |' % (name, sid, cnt(R1, 'error'), cnt(R1, 'warn')))
                print('  · %s（%s）：base 沒有這艘，只跑工作區（✗ %d ⚠ %d）' % (name, sid, cnt(R1, 'error'), cnt(R1, 'warn')), flush=True)
            else:
                name, D = R1['info'].get('name', sid), fleet_diff(R0, R1)
                if D['more']:
                    worse.append(sid)
                card = '、'.join('%s %s → %s' % c for c in D['card'])
                rows.append('| %s | `%s` | %d → %d | %d → %d | %d | %d | %d | %s |' % (name, sid, cnt(R0, 'error'), cnt(R1, 'error'), cnt(R0, 'warn'), cnt(R1, 'warn'),
                                                                         len(D['more']), len(D['less']), len(D['changed']), card or '—'))
                print('  %s %s（%s）：多 %d、少 %d、內容變了 %d%s' % ('✗' if D['more'] else '✓', name, sid, len(D['more']), len(D['less']), len(D['changed']), '；選船卡 ' + card if card else ''), flush=True)
                if D['more'] or D['less'] or D['changed'] or D['card']:
                    det += ['### %s（%s）' % (name, sid), ''] + fleet_lines(D)
                if (D['changed'] or D['card']) and not D['more']:
                    look.append(sid)
            write()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    log = ['全船對照（%s → 工作區）：%d 艘、%.0f 分鐘 ⇒ %s' % (base, len(ids), (time.time() - t0) / 60, path)]
    if worse:
        raise Fail('\n'.join(log + ['✗ %d 艘多出 ✗／⚠ 或讀不到結果：%s' % (len(worse), '、'.join(worse))]))
    return log + ['✓ 沒有一艘多出 ✗ 或 ⚠' + ('；內容變了、選船卡變了的 %d 艘要自己看是好是壞（報告「有變的船」）：%s' % (len(look), '、'.join(look)) if look else '')]   # ⛔ 只寫「✓ 沒有一艘多出」⇒ 數字變差（缺 N 人、站得到 59／71）容易看成沒事（FAR-87 審查）


def fleet_lines(D):
    """fleet_diff 的結果 ⇒ 報告的幾行：➕ 多的（附修法）、➖ 少的、✎ 內容變了、選船卡。同一條人數變了 ⇒ 多／少那一行前面寫「人數 舊 → 新」。"""
    cnt = lambda i: '人數 %d → %d：' % (i['was'], i['n']) if 'was' in i else '人數 %d → %d：' % (i['n'], i['now']) if 'now' in i else ''
    mk = lambda i: '%s %s · `%s`：%s%s' % ('✗' if i['lv'] == 'error' else '⚠', i['what'], i['where'], cnt(i), i['msg'])
    return (['- ➕ ' + mk(i) + '\n  - 修法：' + i['fix'] for i in D['more']] + ['- ➖ ' + mk(i) for i in D['less']] +
            ['- ✎ %s · `%s`：%s\n  - ⇒ %s%s' % (y['what'], y['where'], x['msg'], y['msg'], '\n  - 修法 ⇒ ' + y['fix'] if x['fix'] != y['fix'] else '') for x, y in D['changed']] +
            ['- 選船卡 %s：%s → %s' % c for c in D['card']] + [''])


def ladcheck_write(sid, R):
    """樓梯自檢（TASK-0838；js/75_ladcheck.js）的報告 reports/ladcheck_<船>.md：每一座的兩層、走向、開口、每條問題（現況＋修法）、有問題的那幾座附梯口那一層的平面圖；
    最後一節 ⑤ ⑥ 甲板連通（TASK-1028；deckLink：每層甲板的每一塊、艙底照梯子接不接得到）。
    回 (量了幾座, ✗ 幾座, ⚠ 幾座, 甲板連通 ✗ 幾條, ⚠ 幾條)；頁面沒有 ladcheck（舊成品）⇒ None。"""
    L = R.get('ladcheck')
    if L is None:
        return None
    WL = _warn_ack().Run('ladcheck')                                   # ⚠ 確認不修（TASK-1351）：對象 ＝ 船；梯子 ＝ 名字：what：msg、甲板連通 ＝ what（where）：msg
    WL.cover(sid)
    L = [dict(x, issues=warn_filter(WL, sid, x['issues'], lambda i, x=x: '%s：%s：%s' % (x['name'], i['what'], i['msg']), 'msg')) for x in L]
    I = R['info']
    ne = sum(1 for x in L if any(i['lv'] == 'error' for i in x['issues']))
    nw = sum(1 for x in L if x['issues'] and not any(i['lv'] == 'error' for i in x['issues']))
    D = R.get('deckcheck') or {}
    if D.get('issues'):
        D = dict(D, issues=warn_filter(WL, sid, D['issues'], lambda i: '%s（%s）：%s' % (i['what'], i['where'], i['msg'])))
    de = sum(1 for i in D.get('issues', []) if i['lv'] == 'error')
    dw = len(D.get('issues', [])) - de
    md = ['# 樓梯自檢：%s（%s）' % (I.get('name', sid), sid), '',
          '> `python -I admin.py ladcheck --id %s`（或 `shipcheck`）產生；規則在 `js/75_ladcheck.js`（TASK-0838）。座標是整艘船的格座標（x 船尾 → 船頭、y 左舷 → 右舷、z 由下往上）。' % sid,
          '> ① 梯口的洞：head 腳下那一層裡、梯子頂上那一塊封閉的開口，梯子沒蓋到、會掉下去的格。② 兩端：foot／head 腳下是不是實心、離甲板面差幾格。'
          '③ 出口：每一座的洞都當成補好之後，從 foot／head 照走路格的規則（頭上 1.2 m 空、一步高低差 ≤ 0.3 m、不踩梯子、不穿砲與家具）走不走得到那一層的走路格。',
          '> 平面圖：`#` 實心　`L` 底下有這座梯子　`l` 別座梯子　`_` 洞　`.` 空　`H` head　`X` 出口擋住的那幾柱；上面是 +y、右邊是 +x。', '',
          '**%d 座：✗ %d 座、⚠ %d 座、✓ %d 座**（繩梯不量）' % (len(L), ne, nw, len(L) - ne - nw), '',
          '| 梯子 | 兩層（foot → head） | 走向 | 開口 | 結果 |', '|---|---|---|---|---|']
    for x in L:
        e = sum(1 for i in x['issues'] if i['lv'] == 'error')
        w = len(x['issues']) - e
        md.append('| `%s` | %s | %s | %s | %s |' % (x['name'], ' → '.join(x['decks']) if x.get('decks') else '—', x.get('axis', ''), x.get('open', ''),
                                                 ('✗ %d%s' % (e, '　⚠ %d' % w if w else '')) if e else ('⚠ %d' % w if w else '✓')))
    md.append('')
    for x in L:
        if not x['issues']:
            continue
        md += ['## %s `%s`' % ('✗' if any(i['lv'] == 'error' for i in x['issues']) else '⚠', x['name']), '']
        for i in x['issues']:
            md.append('- %s **%s**：%s' % ('✗' if i['lv'] == 'error' else '⚠', i['what'], i['msg']))
            md.append('  - 修法：' + i['fix'])
        if x.get('map'):
            md += ['', '```'] + x['map'] + ['```']
        md.append('')
    md += ['## ⑤ ⑥ 甲板連通', '',
           '> 照尋路的走路格（頭上 1.2 m 空、一步高低差 ≤ 0.3 m；js/42_hands.js navBuild）把每層甲板切成一塊一塊，用梯子接起來（尋路收了的梯子＋一頭在艙底的貨艙梯子）；'
           '點最多的那一群 ＝ 主幹。⑤ 整層接不到主幹 ✗、層裡一塊 10 m² 以上接不到 ⚠（表裡列 2 m² 以上的）；'
           '⑥ 最下層甲板以下、船殼裡站得住的地方（艙底；相鄰高低差 ≤ 0.6 m 的併成一個艙）10 m² 以上接不到 ⚠（艙底不在尋路裡、只有第一人稱下得去；表裡列 4 m² 以上的）（TASK-1028）。堡壘、砲台不量。', '']
    if D.get('skip'):
        md += ['—（' + D['skip'] + '）', '']
    elif D:
        md += ['**%s**' % (I.get('deckcheck') or ''), '', '| 層 | 走路格 | 接得到主幹 | 接不到的塊（≥ 2 m²） |', '|---|---|---|---|']
        for v in D.get('levels', []):
            md.append('| %s %s | %s m² | %s m² | %s |' % (v['key'], v['name'], v['m2'], v['main'],
                                                        '；'.join('x %s、y %s、z %s（%s m²）' % tuple(['–'.join(map(str, sorted(set(b[k])))) for k in 'xyz'] + [b['m2']]) for b in v['lost']) or '—'))
        for b in D.get('hold', []):
            md.append('| 艙底 | %s m² | %s | x %s、y %s、z %s%s |' % (b['m2'], '✓' if b['ok'] else '接不到', '–'.join(map(str, sorted(set(b['x'])))), '–'.join(map(str, sorted(set(b['y'])))),
                                                             '–'.join(map(str, sorted(set(b['z'])))), '；梯子 ' + '、'.join('`%s`' % n for n in b['via']) if b['via'] else ''))
        md.append('')
        for i in D.get('issues', []):
            md.append('- %s **%s**（%s）：%s' % ('✗' if i['lv'] == 'error' else '⚠', i['what'], i['where'], i['msg']))
            md.append('  - 修法：' + i['fix'])
        md.append('')
    wsum = WL.finish()
    if wsum:
        md += wsum + ['']
    os.makedirs(REPORTS, exist_ok=True)
    open(os.path.join(REPORTS, 'ladcheck_%s.md' % sid), 'w', encoding='utf-8').write('\n'.join(md))
    return len(L), ne, nw, de, dw


LADTEST = [   # 反向對照（ladcheck --selftest）：(船, 梯子, 做法, 要報出來的那一類) —— 梯子挑量起來 ✓、梯口是封閉開口的那幾座
    ('matsushima', '梯子/break-P', 'box', '梯頂出口堵住'),
    ('matsushima', '梯子/break-P', 'cut:4', '梯頂接不上甲板'),
    ('phoenix', '梯子/fore', 'shift:0,2', '梯口有洞'),
    ('phoenix', '梯子/fore', 'pillar', '梯頂正前方擋住'),
    ('phoenix', '梯子/fore', 'box', '梯頂出口堵住'),
    ('phoenix', '梯子/fore', 'side:5', '梯頂跟出口錯開'),   # ⑦（Tim 2026-11-13 風暴角號彈藥庫：head 偏在梯子旁邊、梯頂正前方是牆）
    ('concepcion', '梯子/orlop', 'drop', '甲板走不到'),        # ⑤ ⑥ 甲板連通（TASK-1028）：底艙甲板只有這一座下得去
    ('concepcion', '梯子/hold', 'drop', '艙底下不去'),         # 貨艙只有這一座下得去
    ('nightlamp', '梯子/hold-P+梯子/hold-S', 'drop', '艙底下不去'),   # 兩座貨艙梯子互為備援（TASK-1137）⇒ 一起拿掉
]


def act_ladtest():
    """樓梯自檢的反向對照：每一組先量原樣（那一座要 ✓），再照 ?ladtest=<梯子>:<做法> 在記憶體裡改那一座（js/75_ladcheck.js ladTest）重量 ⇒ 那一座要報出那一類。有一組沒報出來 ⇒ Fail。"""
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome or not os.path.exists(OUT):
        raise Fail('樓梯自檢的反向對照沒跑：找不到 Chrome 或還沒有成品')
    log, bad, base = ['樓梯自檢的反向對照（js/75_ladcheck.js ladTest；只改記憶體）：'], 0, {}

    def issues(R, lad, how):   # 那一座的問題；drop（⑤ ⑥ 甲板連通當成沒有這一座，TASK-1028）⇒ 甲板連通的問題；讀不到 ⇒ None
        if how == 'drop':
            return (R or {}).get('deckcheck', {}).get('issues') if R and 'deckcheck' in R else None
        x = next((x for x in (R or {}).get('ladcheck') or [] if x['name'] == lad), None)
        return x['issues'] if x else None
    for sid, lad, how, want in LADTEST:
        if sid not in base:
            base[sid] = shipcheck_page(chrome, sid)
        i0 = issues(base[sid], lad, how)
        R = shipcheck_page(chrome, sid, '&ladtest=' + urllib.parse.quote(lad + ':' + how))
        i1 = issues(R, lad, how)
        got = [i['what'] for i in i1] if i1 else None
        b0 = i0 is not None and (all(i['what'] != want for i in i0) if how == 'drop' else not i0)   # drop：原樣沒報這一類（甲板連通別的 ⚠ 不算）
        ok = b0 and got is not None and want in got
        bad += not ok
        log.append('  %s %s %s %s：原樣 %s ⇒ 改了（%s）%s' % ('✓' if ok else '✗', sid, lad, how, '✓' if b0 else '不是 ✓（%s）' % ('、'.join(i['what'] for i in i0) if i0 else '找不到'),
                                                         (R or {}).get('ladtest', '沒跑'), '報出 ' + '、'.join(got) if got else '沒報出來'))
        if i1:
            log += ['      ' + ('✗' if i['lv'] == 'error' else '⚠') + ' ' + i['what'] + '：' + i['msg'] for i in i1 if i['what'] == want]
    if bad:
        raise Fail('\n'.join(log) + '\n%d 組沒報出來' % bad)
    return log + ['✓ %d 組都報出來了' % len(LADTEST)]


def act_ladcheck(ids=None):
    """樓梯自檢（TASK-0838；Tim 2026-10-23：松島號甲板下的樓梯偏移、梯口有洞、樓梯口被堵死）：跑成品的 ?shipcheck=<船>（同一頁，量完的 R.ladcheck），
    每艘寫 reports/ladcheck_<船>.md；不給 --id（船隻清單每一艘）另寫 reports/ladcheck.md（各船幾座有問題）。只讀：不寫卡片、不動設定。"""
    cfg = load()
    every = not ids
    ids = ids or [s['id'] for s in cfg['ships']]
    chrome = next((c for c in CHROMES if os.path.exists(c)), None)
    if not chrome:
        return ['⚠ 樓梯自檢沒跑：找不到 Chrome（' + '、'.join(CHROMES) + '）']
    if not os.path.exists(OUT):
        return ['⚠ 樓梯自檢沒跑：還沒有成品（先 build）']
    log, rows, tot = [], [], [0, 0, 0, 0, 0]
    for sid in ids:
        R = shipcheck_page(chrome, sid)
        r = ladcheck_write(sid, R) if R else None
        if not r:
            log.append('  ✗ %s：讀不到結果（無頭 Chrome 沒跑完，或成品太舊、沒有樓梯自檢）' % sid)
            rows.append('| — | `%s` | — | — | — | 讀不到結果 | — | — |' % sid)
            continue
        n, ne, nw, de, dw = r
        tot = [tot[0] + n, tot[1] + ne, tot[2] + nw, tot[3] + de, tot[4] + dw]
        name = R['info'].get('name', sid)
        log.append('  %s %s（%s）：%d 座，✗ %d、⚠ %d；甲板連通 ✗ %d、⚠ %d ⇒ %s' % ('✗' if ne or de else '⚠' if nw or dw else '✓', name, sid, n, ne, nw, de, dw, os.path.join(REPORTS, 'ladcheck_%s.md' % sid)))
        rows.append('| %s | `%s` | %d | %d | %d | %d | %d | %d |' % (name, sid, n, ne, nw, n - ne - nw, de, dw))
    if every:
        md = ['# 樓梯自檢：各船', '', '> `python -I admin.py ladcheck` 產生（規則 `js/75_ladcheck.js`，TASK-0838；甲板連通 TASK-1028）；每艘的座標與修法見 `ladcheck_<船>.md`。', '',
              '| 船 | id | 梯子 | ✗ | ⚠ | ✓ | 甲板連通 ✗ | 甲板連通 ⚠ |', '|---|---|---|---|---|---|---|---|'] + rows + [
              '', '合計 %d 座：✗ %d、⚠ %d、✓ %d；甲板連通 ✗ %d、⚠ %d' % (tot[0], tot[1], tot[2], tot[0] - tot[1] - tot[2], tot[3], tot[4]), '']
        open(os.path.join(REPORTS, 'ladcheck.md'), 'w', encoding='utf-8').write('\n'.join(md))
        log.append('  ⇒ ' + os.path.join(REPORTS, 'ladcheck.md'))
    return ['樓梯自檢（%d 艘；合計 %d 座：✗ %d、⚠ %d；甲板連通 ✗ %d、⚠ %d）：' % (len(ids), tot[0], tot[1], tot[2], tot[3], tot[4])] + log


def cards_write(new):
    """shipcheck 量到的卡片（js/72_shippick.js 選船彈窗；建置時組成 #ship-cards 內嵌）寫進每艘的 config/ships/<代號>.json 的 card（量到哪幾艘換哪幾艘）。
    內容沒變 ⇒ 不寫（免得每次 shipcheck 都多一筆 diff）。⛔ 不手改。"""
    old_layout_guard()
    R = recs_read(work_read)
    hit = [k for k, v in new.items() if k in R and R[k].get('card') != v]
    for k in hit:
        R[k]['card'] = new[k]
    ids = recs_order(R)
    miss = [k for k in ids if 'card' not in R[k]]
    if not hit:
        return '卡片沒變（config/ships 的 card）'
    recs_write(R)
    return '卡片寫進 config/ships 的 card（換了 %s；共 %d 艘%s；重建之後選船彈窗才看得到）' % ('、'.join(hit), len(ids) - len(miss), '；還沒量：' + '、'.join(miss) if miss else '')


# 頂層短名（TASK-0671）：4 字以內的小寫頂層名字（step、last、hurt…）⇒ 區域變數忘了 var 就蓋到它、讀的人也猜不到是哪支檔的 ⇒ 加模組字首。
#   留著的（大家共用的詞彙，改了會跟每一條分支撞）照類列在 SHORT_OK；新加的短名不在裡面 ⇒ 不建置（加字首，或真的是共用詞彙就寫進來）。
SHORT_OK = {
    'add', 'sub', 'mul', 'dot', 'len', 'norm', 'fwd', 'rotM', 'rotZ',                      # 向量數學（00_core、31_sailing、21_gunnery）
    'gl', 'cv',                                                                             # WebGL 的 context 與畫布（01_gl）
    'rnd', 'rr', 'rD', 'rndD', 'rndX', 'rrX', 'rndW', 'rgW', 'gsW', 'rndR', 'rndF', 'rgF',  # 亂數工廠的別名（00_core rngMake；每條一個字母）
    'rndC', 'rgC', 'gsC', 'rgFn',
    'note', 'sfx', 'evOn',                                                                  # 事件（00_events）
    'seaH', 'matK', 'lvAt', 'lvOf', 'navG', 'navZ', 'ndIn', 'armM', 'fpG', 'fpUI', 'fpsT',  # 已經帶模組字首的（sea、mat、lv、nav、nd、arm、fp、fps…）
    'fsOn', 'fxPt', 'flGL', 'flPd', 'rdGL', 'wpGL', 'wpLv', 'smRk', 'mkFB', 'mkRB', 'penP',
    'ramK', 'wlZ', 'deg3', 'fGet', 'fPut', 'vxH',
}
SHORT_RX = re.compile(r'[a-z][a-zA-Z0-9]{0,3}$')
# 改過名的（TASK-0671，2026-10-17）：舊名 ⇒ 新名。別人的分支合進來還在用舊名（沒被區域宣告遮住）⇒ 不建置、告訴他新名字（⛔ 不擋 ⇒ 執行到才 ReferenceError）。
RENAMED = {'last': 'loopLast', 'acc': 'loopAcc', 't0': 'loadT0', 'say': 'loadSay', 'drag': 'inDrag', 'pick': 'inPick', 'deg': 'fuDeg', 'hud': 'hudFrame',
           'step': 'simStep', 'ai': 'simAi', 'gp': 'hullGp', 'slab': 'gunSlab', 'fnv': 'cacheFnv', 'qnum': 'stateQnum', 'fail': 'glFail', 'kill': 'fxKill',
           'fall': 'crewFall', 'hurt': 'crewHurt', 'able': 'crewAble', 'sail': 'sailShip',
           'rs': 'RNG.battle（00_core 亂數工廠）', 'rsD': 'RNG.debris', 'rsX': 'RNG.fx', 'rsW': 'RNG.water', 'rsR': 'RNG.rain', 'rsF': 'RNG.flood', 'rsC': 'RNG.cloth',
           'rsFn': 'RNG.funnel', 'RSD0': 'RNG.debris.salt', 'RSX0': 'RNG.fx.salt', 'RSW0': 'RNG.water.salt', 'RSF0': 'RNG.flood.salt', 'RSC0': 'RNG.cloth.salt',
           'RSFN0': 'RNG.funnel.salt'}


def bundle_names_check():
    """TASK-0671：同一個包（data-bundle）裡兩個地方定義同一個頂層名字 ⇒ 擋下、不建置（後面的會靜悄悄蓋掉前面的；10-15 的 rndF）。
    頂層宣告照 node 內建的 acorn 讀（src/js_globals.cjs：function、var／let／const、class，解構也拆開）；同一支檔裡定義兩次也算。
    頁面：template.html（遊戲）＋ sandbox.html（指揮官沙盒，有的話）；不同包的同名不算（各自一個閉包）。沒有 node ⇒ 讀數寫「沒驗」，照建。"""
    node = shutil.which('node')
    if not node:
        return ['⚠ 頂層同名：沒驗（找不到 node）']
    pages = [TPL] + [x for x in [os.path.join(HERE, 'sandbox.html')] if os.path.exists(x)]
    bundles = {}
    for pg in pages:
        for rel, name in re.findall(r'<script\s+src="([^"]+)"\s+data-bundle="([^"]+)"', open(pg, encoding='utf-8').read()):
            L = bundles.setdefault((os.path.basename(pg), name), [])
            if rel not in L:
                L.append(rel)
    files = sorted({rel for L in bundles.values() for rel in L})
    r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_globals.cjs')] + [os.path.join(HERE, f) for f in files],
                       capture_output=True, text=True, encoding='utf-8', cwd=HERE)
    try:
        G = {os.path.relpath(k, HERE).replace(os.sep, '/'): v for k, v in json.loads(r.stdout.strip().splitlines()[-1]).items()}
    except Exception:
        raise Fail('頂層同名檢查讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
    bad = [f for f in files if isinstance(G.get(f), dict)]
    if bad:
        raise Fail('頂層同名檢查：解析失敗（不建置）：\n' + '\n'.join('  ✗ %s：%s' % (f, G[f]['err']) for f in bad))
    E, n = [], 0
    for (pg, name), L in bundles.items():
        seen = {}
        for f in L:
            for nm, line in G[f]:
                n += 1
                if nm in seen:
                    E.append('%s 包「%s」：%s 在 %s:%d 跟 %s:%d 都有定義' % (pg, name, nm, seen[nm][0], seen[nm][1], f, line))
                else:
                    seen[nm] = (f, line)
    if E:
        raise Fail('頂層同名（同一個包裡後面的會蓋掉前面的，不建置；改名或加模組字首）：\n' + '\n'.join('  ✗ ' + e for e in E))
    S = sorted({(nm, f, line) for f in files for nm, line in G[f] if SHORT_RX.match(nm) and nm not in SHORT_OK})
    if S:
        raise Fail('頂層短名（4 字以內的小寫；加模組字首，或真的是共用詞彙就寫進 admin.py SHORT_OK）：\n' + '\n'.join('  ✗ %s（%s:%d）' % x for x in S))
    O = []
    for (pg, name), L in bundles.items():
        r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_globals.cjs'), '--retired', ','.join(RENAMED)] + [os.path.join(HERE, f) for f in L],
                           capture_output=True, text=True, encoding='utf-8', cwd=HERE)
        try:
            old = json.loads(r.stdout.strip().splitlines()[-1])['old']
        except Exception:
            raise Fail('舊名字的檢查讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
        O += ['%s:%d 還在用 %s ⇒ 改名叫 %s' % (os.path.relpath(f, HERE).replace(os.sep, '/'), line, nm, RENAMED[nm]) for f, line, nm in old]
    if O:
        raise Fail('用到改過名的頂層名字（TASK-0671；不建置）：\n' + '\n'.join('  ✗ ' + o for o in sorted(set(O))))
    # 沒宣告就寫入：區域變數忘了 var ⇒ 嚴格模式下執行到才報錯；剛好跟 window 上的名字（name、status…）同名 ⇒ 連錯都不報、寫到 window 上
    W = []
    for (pg, name), L in bundles.items():
        r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_globals.cjs'), '--writes'] + [os.path.join(HERE, f) for f in L],
                           capture_output=True, text=True, encoding='utf-8', cwd=HERE)
        try:
            bad = json.loads(r.stdout.strip().splitlines()[-1])['bad']
        except Exception:
            raise Fail('沒宣告就寫入的檢查讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
        W += ['%s 包「%s」：%s:%d 寫入 %s，可是哪裡都沒宣告' % (pg, name, os.path.relpath(f, HERE).replace(os.sep, '/'), line, nm) for f, line, nm in bad]
    if W:
        raise Fail('沒宣告就寫入（多半是忘了 var；不建置）：\n' + '\n'.join('  ✗ ' + w for w in W))
    return ['✓ 頂層同名：%d 個包、%d 支檔、%d 個頂層名字，沒有重複；沒宣告就寫入：0；新的短名：0；用到改過名的：0（acorn）' % (len(bundles), len(files), n)]


# ───────────────────────── 共用狀態只由擁有者寫（TASK-0669 ③） ─────────────────────────
# 鏡頭 CAM 只由 03_camera.js 寫（其他檔叫 camStart／camPanBy／camOrbit／camCycle／camSee／camSize／camSet）；
# 在跑 RUNNING、停格 PAUSED、玩法 MODE 只由 70_flow.js 寫（其他檔叫 flowRun／flowPause／flowMode）。
# 寫 ＝ 直接指派（MODE = …、RUNNING++）或寫它的欄位（CAM.yaw = …、CAM.pan[0] += …、CAM[k] = …）；照作用域判（src/js_refs.cjs），區域同名的不算。
OWNED = {'CAM': '03_camera.js', 'RUNNING': '70_flow.js', 'PAUSED': '70_flow.js', 'MODE': '70_flow.js'}


def owner_check():
    """別的檔直接寫 OWNED 裡的共用狀態 ⇒ 不建置（印出哪一行、該叫誰）。沒有 node ⇒ 讀數寫「沒驗」。"""
    node = shutil.which('node')
    if not node:
        return ['⚠ 共用狀態的擁有者：沒驗（找不到 node）']
    files = re.findall(r'<script\s+src="(js/[^"]+)"\s+data-bundle="game"', open(TPL, encoding='utf-8').read())
    r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_refs.cjs')] + [os.path.join(HERE, f) for f in files],
                       capture_output=True, text=True, encoding='utf-8', cwd=HERE)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        raise Fail('共用狀態的擁有者檢查讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
    E = sorted({'%s:%d 寫了 %s ⇒ 只有 %s 能寫（叫它的函式）' % (os.path.relpath(f, HERE).replace(os.sep, '/'), line, nm, OWNED[nm])
                for f, nm, line, how in d['refs'] if nm in OWNED and how in ('w', 'm') and os.path.basename(f) != OWNED[nm]})
    if E:
        raise Fail('共用狀態只由擁有者寫（TASK-0669；不建置）：\n' + '\n'.join('  ✗ ' + e for e in E))
    return ['✓ 共用狀態的擁有者：%s 只有擁有者寫' % '、'.join('%s（%s）' % (k, v) for k, v in OWNED.items())]


# ───────────────────────── 原生計算（TASK-1377：帆布的解算 C++ ⇒ WebAssembly） ─────────────────────────
# src/native/build.sh 編好 rig_cloth.wasm（進版控：沒有 Emscripten 的人照樣建得了成品）、在 rig_cloth.json 寫下來源指紋（.cpp、.h、build.sh 的 sha1，換行統一成 LF）。
# 建置重算一次來源指紋、跟 rig_cloth.json 比；也比 wasm 本身的 sha1 ⇒ 改了 C++ 沒重編、或 wasm 被換掉 ⇒ 不建置。
NATIVE_DIR = os.path.join(HERE, 'native')


def native_check():
    j = os.path.join(NATIVE_DIR, 'rig_cloth.json')
    if not os.path.exists(j):
        raise Fail('找不到 src/native/rig_cloth.json ⇒ 先 bash src/native/build.sh（要 emsdk）')
    st = json.load(open(j, encoding='utf-8'))
    src = sorted(f for f in os.listdir(NATIVE_DIR) if f.endswith(('.cpp', '.h')) or f == 'build.sh')
    h = hashlib.sha1()
    for f in src:
        h.update(f.encode() + b'\0' + open(os.path.join(NATIVE_DIR, f), 'rb').read().replace(b'\r\n', b'\n') + b'\0')
    w = open(os.path.join(NATIVE_DIR, 'rig_cloth.wasm'), 'rb').read()
    why = []
    if src != st.get('files'):
        why.append('來源檔清單換了（%s ⇒ %s）' % ('、'.join(st.get('files') or []), '、'.join(src)))
    if h.hexdigest() != st.get('src'):
        why.append('C++ 改了沒重編（來源 %s，編的時候是 %s）' % (h.hexdigest()[:12], (st.get('src') or '')[:12]))
    if hashlib.sha1(w).hexdigest() != st.get('wasm'):
        why.append('rig_cloth.wasm 不是 build.sh 編出來的那一份')
    if why:
        raise Fail('帆布解算的 wasm 過期（TASK-1377）：%s ⇒ bash src/native/build.sh（要 emsdk），編好的 wasm 跟 rig_cloth.json 一起提交' % '；'.join(why))
    return ['✓ 帆布解算的 wasm：來源 %s、%d bytes（src/native/rig_cloth.json）' % (st['src'][:12], len(w))]


# ───────────────────────── 分層讀數（TASK-0669：模擬與畫面解耦） ─────────────────────────
# 模擬層 ＝ 20–54 號檔（船體、物理、船員、模擬與 AI；41_crew_art 是畫船員貼圖 ⇒ 算畫面）；上層 ＝ 60 號以後＋下面那幾支畫面、聲音、鏡頭的檔。
# 76_anchor、78_funnel 編號在後面、職責是模擬（拋錨、煙囪通不通）⇒ 不算上層（不改檔名：會跟大家的分支撞）。
# 模擬層要叫上層 ⇒ 00_events.js 加一個發事件的名字、讓上層訂閱（README 00_events.js 那一列）；這裡列出還沒拆的。
LAYER_VIEW = ('02_audio.js', '02_ambient.js', '02_music.js', '03_camera.js', '11_rig_gpu.js', '11_rig_loop.js', '12_effects.js', '13_water.js', '14_rain.js', '15_smooth.js', '41_crew_art.js')
LAYER_SIMX = ('76_anchor.js', '78_funnel.js')


def act_layers(src=None):
    """模擬層直接用到上層的名字（照作用域判：src/js_refs.cjs）⇒ 每個名字：定義在哪、誰用了幾次。src ＝ 另一份 src 目錄（量別的版本）。"""
    node = shutil.which('node')
    if not node:
        raise Fail('找不到 node（src/js_refs.cjs 要它）')
    root = os.path.abspath(src) if src else HERE
    files = re.findall(r'<script\s+src="(js/[^"]+)"\s+data-bundle="game"', open(os.path.join(root, 'template.html'), encoding='utf-8').read())
    r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_refs.cjs')] + [os.path.join(root, f) for f in files],
                       capture_output=True, text=True, encoding='utf-8', cwd=root)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        raise Fail('js_refs.cjs 讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
    b = os.path.basename
    sim = lambda f: 20 <= int(b(f)[:2]) <= 54 and b(f) not in LAYER_VIEW
    up = lambda f: (int(b(f)[:2]) >= 60 and b(f) not in LAYER_SIMX) or b(f) in LAYER_VIEW
    res = {}
    for f, nm, line, how in d['refs']:
        df = d['defs'][nm]
        if sim(f) and up(df) and df != f:
            res.setdefault((b(df), nm), {}).setdefault(b(f)[:-3], []).append(line)
    log = ['模擬層（20–54 號檔）直接用到上層的名字（%s）：' % (src or 'src')]
    for (df, nm), U in sorted(res.items()):
        log.append('  %-15s %-16s %s' % (df, nm, '  '.join('%s:%s' % (u, ','.join(map(str, L))) for u, L in sorted(U.items()))))
    n, e = sum(len(L) for U in res.values() for L in U.values()), len({(u, df) for (df, nm), U in res.items() for u in U})
    return log + ['名字 %d 個、引用 %d 次、檔對檔 %d 條' % (len(res), n, e)]


# ───────────────────────── 核心與外殼（主選單、設定頁）的讀數（2026-10-21：核心與外殼拆兩包的第 0 步） ─────────────────────────
# 外殼 ＝ Blockside 自己的主選單、設定頁、開發後台頁（#cover 裡的那些卡）；核心 ＝ 其他（海戰：船、海、陰影、物理、HUD、遊戲中的面板、選船彈窗 72_shippick）。
# 目標：依賴只往下 —— 外殼叫核心 OK；核心叫外殼的名字、核心碰 #cover 裡的 DOM ⇒ 都要拆成事件（00_events.js）或外殼自己掛，拆完這兩個數字是 0。
# SHELL_UI：整支是外殼的檔 ⇒ None；一支檔裡的幾段 ⇒ [(起, 迄), …]（第 3 步搬檔之前用過；現在外殼都是整支的檔）：
#   起 ＝ 那一段第一行裡的一段字（含這一行）、迄 ＝ 下一段（核心）第一行裡的一段字（不含；None ＝ 到檔尾）。用字不用行號 ⇒ 別人改了前面，行號跑掉照樣量得準；
#   字找不到或不只一行 ⇒ 讀數停下來說哪一個（改 SHELL_UI，不要猜）。
# 拆完了（TASK-0774 第 6 步）⇒ 建置前的閘門：act_shell_layers(gate=True)（build、build --code 都跑，跟 owner_check 一樣）；layers --shell 照舊印讀數。量法：頂層名字照作用域判（src/js_refs.cjs）；DOM 照字面掃 $('id')、getElementById('id')、querySelector(All)('…#id…')。
SHELL_UI = {
    '64_cfgkit.js': None,                                                      # 設定頁的共用框架（cfgSnap／cfgSliders／cfgShown 已搬進 00_core.js，TASK-0774 第 2 步）
    '65_ask.js': None,                                                         # 確認彈窗（只有設定頁在用）
    '71_cfgpages.js': None,                                                    # 鍵位、道具、砲、出廠預設值、聲音（BGM）的設定頁（TASK-0774 第 3 步從 66／67／68／69／02 搬來）
    '71_pages.js': None,                                                       # sliders()（細節、船隻配置、艙房、船員、天氣…）、物理設定頁
    '71_menu.js': None,                                                        # 主選單（玩法、編成、同時在場、指揮官、搶上風、候補、距離、開戰鈕、Discord、回主選單 coverShow）
}


def shell_ranges(root, files):
    """SHELL_UI ⇒ { 檔名: [(第一行, 最後一行), …] }（1 起算、含兩端）。"""
    out = {}
    for f in files:
        k = os.path.basename(f)
        if k not in SHELL_UI:
            continue
        L = open(os.path.join(root, f), encoding='utf-8').read().rstrip('\n').split('\n')
        if SHELL_UI[k] is None:
            out[k] = [(1, len(L))]
            continue

        def at(s):
            hit = [i + 1 for i, t in enumerate(L) if s in t]
            if len(hit) != 1:
                raise Fail('SHELL_UI：%s 裡「%s」%s ⇒ 改 admin.py 的 SHELL_UI' % (k, s, '找不到' if not hit else '有 %d 行（%s）' % (len(hit), ','.join(map(str, hit)))))
            return hit[0]
        out[k] = [(at(a), at(z) - 1 if z else len(L)) for a, z in SHELL_UI[k]]
    return out


def cover_ids(html):
    """template.html 裡 <div id="cover"> 那一整塊（含它自己）的每個 id。"""
    i = html.index('<div id="cover">')
    depth, ids = 0, []
    for m in re.finditer(r'<(/?)(\w+)\b[^>]*>', html[i:]):         # 每個標籤（id 照收）；div 照開關數層數，數回 0 ＝ #cover 關了
        ids += re.findall(r'\bid="([^"]+)"', m.group(0))
        if m.group(2) == 'div':
            depth += -1 if m.group(1) else 1
            if not depth:
                break
    return set(ids)


DOM_RX = re.compile(r"""\$\('([\w-]+)'\)|getElementById\('([\w-]+)'\)|querySelector(?:All)?\('([^']+)'\)""")


def act_shell_layers(src=None, gate=False):
    """核心直接叫外殼的名字、核心直接碰 #cover 裡的 DOM（照 SHELL_UI 分）⇒ 每一個：定義／元素、誰用在哪幾行。src ＝ 另一份 src 目錄（量別的版本）。
    gate ＝ 建置前的閘門（TASK-0774 第 6 步）：有一個 ⇒ Fail（不建置）；都是 0 ⇒ 一行 ✓。"""
    node = shutil.which('node')
    if not node:
        raise Fail('找不到 node（src/js_refs.cjs、js_globals.cjs 要它）')
    root = os.path.abspath(src) if src else HERE
    tpl = open(os.path.join(root, 'template.html'), encoding='utf-8').read()
    files = re.findall(r'<script\s+src="(js/[^"]+)"\s+data-bundle="game"', tpl)
    paths = [os.path.join(root, f) for f in files]
    got = []
    for tool in ('js_refs.cjs', 'js_globals.cjs'):
        r = subprocess.run([node, '--expose-internals', os.path.join(HERE, tool)] + paths, capture_output=True, text=True, encoding='utf-8', cwd=root)
        try:
            got.append(json.loads(r.stdout.strip().splitlines()[-1]))
        except Exception:
            raise Fail('%s 讀不到結果：%s' % (tool, (r.stdout + r.stderr).strip()[-300:]))
    d, g = got
    b = os.path.basename
    R = shell_ranges(root, files)
    shell = lambda f, line: any(a <= line <= z for a, z in R.get(b(f), ()))
    defl = {(b(f), nm): line for f, L in g.items() if isinstance(L, list) for nm, line in L}
    names = {}
    for f, nm, line, how in d['refs']:
        df = d['defs'].get(nm)
        if df and shell(df, defl.get((b(df), nm), 0)) and not shell(f, line):
            names.setdefault((b(df), nm, defl.get((b(df), nm))), {}).setdefault(b(f)[:-3], set()).add(line)
    ids, dom = cover_ids(tpl), {}
    for f in files:
        for n, t in enumerate(open(os.path.join(root, f), encoding='utf-8'), 1):
            if shell(f, n):
                continue
            for m in DOM_RX.finditer(t):
                for k in ([m.group(1) or m.group(2)] if not m.group(3) else re.findall(r'#([\w-]+)', m.group(3))):
                    if k in ids:
                        dom.setdefault((b(f), k), []).append(n)
    log = ['外殼（SHELL_UI；%s）：%s' % (src or 'src', '、'.join('%s %s' % (k, '整支' if SHELL_UI[k] is None else ','.join('%d–%d' % ab for ab in v)) for k, v in sorted(R.items()))),
           '核心直接叫外殼的名字（定義 ⇐ 核心的檔:行）：']
    for (df, nm, dl), U in sorted(names.items()):
        log.append('  %-15s %-16s @%-5s ⇐ %s' % (df, nm, dl, '  '.join('%s:%s' % (u, ','.join(map(str, sorted(L)))) for u, L in sorted(U.items()))))
    log.append('核心直接碰 #cover 裡的 DOM（#cover 共 %d 個 id；檔 元素 ⇐ 行）：' % len(ids))
    for (f, k), L in sorted(dom.items()):
        log.append('  %-15s #%-12s ⇐ %s' % (f, k, ','.join(map(str, L))))
    nn = sum(len(L) for U in names.values() for L in U.values())
    tail = '核心 → 外殼：名字 %d 個、引用 %d 次；碰 #cover 的 DOM：%d 處（%d 個 id、%d 支檔）' % (len(names), nn, sum(len(L) for L in dom.values()), len({k for f, k in dom}), len({f for f, k in dom}))
    if gate:
        if names or dom:
            raise Fail('核心不能叫外殼（TASK-0774；不建置）—— 改發事件（00_events.js）或讓外殼自己掛：\n' + '\n'.join(log[1:]) + '\n' + tail)
        return ['✓ 核心 → 外殼：0（外殼 %s；核心不叫它們的名字、不碰 #cover 的 DOM）' % '、'.join(sorted(R))]
    return log + [tail + '（兩個都要是 0：建置前會擋）']


# ───────────────────────── 核心綁在「這一頁」上的地方（TASK-1271 函式庫化①） ─────────────────────────
# 核心要能掛進別人的頁面（BS.mount(容器, 選項)、shadow root）⇒ 直接查 document、往 body／head 掛東西、window／document 的監聽、讀網址、
#   視窗大小、跟 parent／opener 講話、往 window 寫名字 —— 每一處都得改成經過掛載點。量法：src/js_page.cjs（照作用域判，區域同名的不算）。
# PAGE_MAX：每一類現在的處數（棘輪）⇒ 建置前的閘門只擋「變多」；變少了照建、印一行提醒把這裡調低（不調低，下一個人加回去不會被擋）。
PAGE_MAX = {'query': 0, 'mount': 4, 'global': 49, 'listen': 0, 'host': 12, 'url': 14, 'view': 5, 'focus': 0}
PAGE_CLS = (('query', 'document 查元素'), ('mount', '往 body／head／html 掛'), ('listen', 'window／document 的監聽'), ('url', '讀網址、history'),
            ('view', '視窗大小'), ('focus', '焦點、全螢幕、pointer lock、hidden'), ('host', 'parent／opener'), ('global', 'window.<名字>'))


def act_page_layers(src=None, gate=False, every=False):
    """game 包直接綁在這一頁上的處數（每一類）；every ＝ 逐處列出（檔:行 字）。gate ＝ 建置前的閘門：哪一類比 PAGE_MAX 多 ⇒ Fail。"""
    node = shutil.which('node')
    if not node:
        if gate:
            return ['· 綁在頁面上的處數：沒驗（找不到 node）']
        raise Fail('找不到 node（src/js_page.cjs 要它）')
    root = os.path.abspath(src) if src else HERE
    files = re.findall(r'<script\s+src="(js/[^"]+)"\s+data-bundle="game"', open(os.path.join(root, 'template.html'), encoding='utf-8').read())
    r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_page.cjs')] + [os.path.join(root, f) for f in files],
                       capture_output=True, text=True, encoding='utf-8', cwd=root)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        raise Fail('js_page.cjs 讀不到結果：%s' % (r.stdout + r.stderr).strip()[-300:])
    b = os.path.basename
    by = {}
    for f, line, cls, word in d:
        by.setdefault(cls, []).append((b(f), line, word))
    def where(cls):
        F = {}
        for f, line, word in by.get(cls, ()):
            F.setdefault(f, []).append('%d %s' % (line, word))
        return ['    %-16s %s' % (f, '、'.join(L)) for f, L in sorted(F.items())]
    over = [k for k, _ in PAGE_CLS if len(by.get(k, ())) > PAGE_MAX.get(k, 0)]
    under = ['%s %d → %d' % (k, PAGE_MAX.get(k, 0), len(by.get(k, ()))) for k, _ in PAGE_CLS if len(by.get(k, ())) < PAGE_MAX.get(k, 0)]
    tail = '綁在頁面上：%d 處（%s）' % (len(d), '、'.join('%s %d' % (k, len(by.get(k, ()))) for k, _ in PAGE_CLS))
    if gate:
        if over:
            lines = []
            for k in over:
                lines += ['  %s（%s）%d 處，上限 %d：' % (k, dict(PAGE_CLS)[k], len(by[k]), PAGE_MAX.get(k, 0))] + where(k)
            raise Fail('核心綁在頁面上的地方變多了（TASK-1271 函式庫化；不建置）—— 經過掛載點（根、容器、輸入總管、選項），別直接碰 document／window：\n' + '\n'.join(lines))
        return ['✓ ' + tail + ('；比上限少 ⇒ 把 admin.py 的 PAGE_MAX 調低：' + '、'.join(under) if under else '')]
    log = ['game 包直接綁在這一頁上的地方（%s；src/js_page.cjs 照作用域判）：' % (src or 'src')]
    for k, say in PAGE_CLS:
        log.append('  %-7s %-30s %3d（上限 %d）' % (k, say, len(by.get(k, ())), PAGE_MAX.get(k, 0)))
        if every:
            log += where(k)
    return log + [tail]


# ───────────────────────── 核心掛進別人的頁面：blockside.js（TASK-1271 函式庫化⑤） ─────────────────────────
# 成品 index.html ⇒ 一支 JS：window.BS.mount(容器, 選項) 在容器開 shadow root，放進樣式（:root ⇒ :host、html ⇒ .bs-html、body ⇒ .bs-body）、
#   畫面的 HTML、內嵌素材（來源清單、船的索引、x-asset）⇒ 載 ships/ships_cfg.js ⇒ 跑 VoxelKit（全域，一頁一份）⇒ 跑同一個遊戲閉包。
#   ⛔ 從成品組、不從原始碼組：跑的是跟 index.html 同一份程式（成品去過註解、語法樹驗過）。
#   遊戲閉包的第一行排在跟 index.html 同一個行號（前面補空行）⇒ 這支檔從一頁的第 1 行起放，報錯的行號就是 index.html 的行號。
#   選項：{ query: '?…'（＝ 網址參數）, hash: '#pre=…', host（@host 要講話的那一頁：有 postMessage 的物件）, own（網址列是核心的：換場時跟著換）, framed（開在 iframe 裡）,
#          shadow: false（反向對照用：不開 shadow root，直接放進容器、查元素查整頁）, css: [字串]（外殼的樣式，照同一套換 html／body）,
#          inbox（EventTarget：同一頁的宿主往這裡 dispatch MessageEvent、source ＝ host；給了 ⇒ 核心的 'message' 聽它，⑦）, input: false（開機時鍵盤滑鼠先不給核心；之後 BS.mounted().input(true)）,
#          audio（函式、回宿主的 AudioContext 或 null：給了 ⇒ 音效借它，拿下時不關、把自己的聲音停乾淨；02_audio.js acBorrow，TASK-1271 #39）}
#   一頁同時只掛一份（第二次 mount ⇒ 回失敗的 Promise）；回 Promise<掛好的那一份>。BS.unmount() 拿下（⑥：收掉頁面資源、清空容器）⇒ 之後可以再掛。
CSS_SEL_RX = re.compile(r'(?<![\w#.\-:])(:root|html|body)(?![\w\-])')


def css_scope(css):
    """樣式搬進 shadow root：選擇器裡的 :root ⇒ :host、html ⇒ .bs-html、body ⇒ .bs-body；宣告與註解不動。回 (新的樣式, 改了幾個選擇器)。"""
    out, buf, stack, i, n, hits = [], [], [], 0, len(css), [0]

    def sel(head):
        parts = re.split(r'(/\*.*?\*/)', head, flags=re.S)       # 註解原樣
        new = ''.join(p if p.startswith('/*') else CSS_SEL_RX.sub(lambda m: {':root': ':host', 'html': '.bs-html', 'body': '.bs-body'}[m.group(1)], p) for p in parts)
        if new != head:
            hits[0] += 1
        return new
    while i < n:
        if css.startswith('/*', i):
            j = css.find('*/', i + 2); j = n if j < 0 else j + 2
            buf.append(css[i:j]); i = j; continue
        c = css[i]
        if c == '{':
            head = ''.join(buf); buf = []
            if re.sub(r'/\*.*?\*/', '', head, flags=re.S).lstrip().startswith('@'):
                out.append(head + c); stack.append('block')
            elif stack and stack[-1] == 'decl':
                out.append(head + c); stack.append('decl')
            else:
                out.append(sel(head) + c); stack.append('decl')
            i += 1; continue
        if c == '}':
            out.append(''.join(buf) + c); buf = []
            if stack:
                stack.pop()
            i += 1; continue
        buf.append(c); i += 1
    out.append(''.join(buf))
    return ''.join(out), hits[0]


CORE_MOUNT_JS = r'''var MOUNTED = null;
function scope(s) { return s.replace(/(^|[^\w#.\-:])(:root|html|body)(?![\w\-])/g, function (m, a, b) { return a + (b === ':root' ? ':host' : b === 'html' ? '.bs-html' : '.bs-body'); }); }
function cfg() {
  if (G.BS_SHIPS_CFG) return Promise.resolve();
  return new Promise(function (ok, bad) { var s = document.createElement('script'); s.src = ((G.BS_SHELL && G.BS_SHELL.ships) || '') + 'ships/ships_cfg.js'; s.onload = ok; s.onerror = function () { bad(new Error('載不到 ' + s.src)); }; document.head.appendChild(s); });
}
function mount(el, o) {
  if (MOUNTED) return Promise.reject(new Error('BS.mount：這一頁已經掛了一份（一頁同時一份；先 BS.unmount）'));
  o = o || {}; var shadow = o.shadow !== false, root = shadow ? (el.shadowRoot || el.attachShadow({ mode: 'open' })) : null, box = shadow ? root : el;
  box.innerHTML = '<style>' + CSS + (o.css || []).map(scope).join('\n') + '</style><div class="bs-html"><div class="bs-body">' + HTML + DATA + '</div></div>';
  var h = box.querySelector('.bs-html'), b = box.querySelector('.bs-body'), q = new URLSearchParams(o.query || '');
  if (q.get('tui') === '@host') h.classList.add('tuionly'); if (q.get('pick') === '@host') h.classList.add('pickonly');   // = index.html 檔頭那一段：載程式之前先藏主選單
  MOUNTED = { el: el, root: shadow ? root : document, head: shadow ? root : document.head, body: b, html: h,
    opt: { query: o.query || '', hash: o.hash || '', own: !!o.own, framed: !!o.framed, host: o.host || null, inbox: o.inbox || null, input: o.input !== false, audio: typeof o.audio === 'function' ? o.audio : null } };
  var M = MOUNTED;
  return cfg().then(function () {
    if (M.gone) throw new Error('BS.mount：還沒掛好就被拿下了');
    if (!G.VoxelKit) vk();
    G.VoxelKit.setRoot(M.root);
    G.BS_MOUNT_NOW = M;
    try { game(); } finally { G.BS_MOUNT_NOW = null; }
    return M;
  });
}
// 拿下（TASK-1271 函式庫化⑥）：收掉這一份核心拿的頁面資源（js/00_mount.js bsDispose：計時器、畫面迴圈、Worker、監聽、WebGL、聲音、資料庫）、清空容器 ⇒ 之後可以再 mount（再跑一次遊戲閉包 ＝ 全新的一份）。
//   回 Promise<收之前的讀數 { timeout, interval, frame, worker, listen } | null（沒掛）>；之後 M.live() 要全是 0。
function unmount() {
  var M = MOUNTED; if (!M) return Promise.resolve(null);
  M.gone = true; MOUNTED = null;
  var n = M.dispose ? M.dispose() : null;
  (M.root === document ? M.el : M.root).innerHTML = '';
  if (G.VoxelKit) G.VoxelKit.setRoot(null);
  return Promise.resolve(n);
}'''


def core_js(html):
    """成品 index.html 的全文 ⇒ (blockside.js 的全文, 讀數 dict)。成品的樣子跟預期的不一樣 ⇒ Fail（不猜）。"""
    def need(cond, what):
        if not cond:
            raise Fail('blockside.js：成品的樣子跟預期的不一樣 —— %s（admin.py core_js）' % what)
    hb, he = html.find('<head>'), html.find('</head>')
    bo, bc = html.find('<body>'), html.rfind('</body>')
    need(0 <= hb < he < bo < bc, '找不到 <head>…</head><body>…</body>')
    m = re.search(r'<script type="application/json" id="blockside-src">(.*?)</script>', html[hb:he], re.S)
    need(m, '<head> 裡沒有來源清單 #blockside-src')
    src_tag, fp = m.group(0), json.loads(m.group(1)).get('fp')
    sa, sb = html.find('<style>', hb), html.find('</style>', hb)
    need(hb < sa < sb < he, '<head> 裡沒有 <style>')
    css, nsel = css_scope(html[sa + 7:sb])
    body = html[bo + 6:bc]
    plain = list(re.finditer(r'<script>', body))
    need(len(plain) == 2, 'body 裡沒有屬性的 <script> 要剛好兩段：VoxelKit、遊戲閉包（現在 %d 段）' % len(plain))
    vk0 = plain[0].start(); vk1 = body.find('</script>', vk0); g0 = plain[1].start(); g1 = body.find('</script>', g0)
    need(vk0 < vk1 < g0 < g1, 'VoxelKit 要在遊戲閉包前面')
    need(not body[g1 + 9:].strip(), '遊戲閉包後面還有東西')
    markup = body[:vk0]
    need('<script' not in markup, '畫面的 HTML 裡有 <script>')
    data = body[vk1 + 9:g0]
    ext = re.findall(r'<script[^>]*\ssrc="([^"]+)"[^>]*></script>', data)
    need(ext == ['ships/ships_cfg.js'], '素材那一段的外部 script 要剛好是 ships/ships_cfg.js（現在 %s）' % ext)
    data = re.sub(r'<script[^>]*\ssrc="ships/ships_cfg\.js"[^>]*></script>', '', data)
    need(not re.search(r'<script(?![^>]*type="application/(?:json|x-asset|x-vxk)")', data), '素材那一段有會執行的 <script>')
    vk, game = body[vk0 + 8:vk1], body[g0 + 8:g1]
    js = lambda s: json.dumps(s, ensure_ascii=False).replace('</', '<\\/')
    head = '\n'.join(['/* Blockside 核心（TASK-1271 函式庫化⑤）：src/admin.py corejs 從成品 index.html 組出來 —— ⛔ 別手改。用法見 admin.py core_js 上面的說明。 */',
                      '(function (G) {', "'use strict';",
                      # :host 的 all:initial：宿主頁會繼承下來的（字型大小、顏色…）歸零 ⇒ 跟獨立版一樣從瀏覽器預設起算（宿主頁 body 字 40px ⇒ 主選單跟著 40px，量過）
                      'var CSS = ' + js(':host{all:initial;display:block;position:relative;overflow:hidden}\n' + css) + ';',
                      'var HTML = ' + js(markup) + ';',
                      'var DATA = ' + js(src_tag + data) + ';',
                      CORE_MOUNT_JS,
                      'function vk() {' + vk + '}'])
    want = html[:bo + 6 + g0 + 8].count('\n') + 1                  # index.html 裡遊戲閉包第一行（<script> 後面那一行）
    have = head.count('\n') + 2                                     # 'function game() {' 那一行的下一行
    pad = max(0, want - have)
    out = head + '\n' + '\n' * pad + 'function game() {' + game + '}\n' + 'G.BS = { mount: mount, unmount: unmount, mounted: function () { return MOUNTED; }, stamp: ' + json.dumps(fp) + ' };\n})(window);\n'
    return out, {'sel': nsel, 'pad': pad, 'line': want, 'aligned': want >= have, 'size': len(out.encode('utf-8')), 'fp': fp}


def act_corejs(out=None, page=None):
    """成品 ⇒ blockside.js（out；不給 ⇒ 只印讀數）；page ⇒ 另外寫一頁掛載測試頁（blockside.js 放同一個資料夾；量測用，不提交）。"""
    js, r = core_js(open(OUT, encoding='utf-8').read())
    log = ['blockside.js：%.2f MB；核心 %s；樣式換了 %d 個選擇器；遊戲閉包從第 %d 行起（%s）' % (r['size'] / 1e6, r['fp'], r['sel'], r['line'], '跟 index.html 同一行' if r['aligned'] else '⚠ 前面太長、對不上 index.html 的行號')]
    if page and not out:
        out = os.path.join(os.path.dirname(os.path.abspath(page)), 'blockside.js')
    if out:
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(js)
        log.append('✓ 寫了 %s' % out)
    if page:
        rel = os.path.relpath(os.path.abspath(out), os.path.dirname(os.path.abspath(page))).replace('\\', '/')
        with open(page, 'w', encoding='utf-8', newline='\n') as f:
            f.write(MOUNT_PAGE.replace('__JS__', rel))
        log.append('✓ 寫了 %s（掛載測試頁）' % page)
    return log


# 掛載測試頁（act_corejs page）：跟 index.html 同一份網址參數；?collide=1 ⇒ 宿主頁先放一個同名的 #cv 與會撞的樣式；?shadow=0 ⇒ 不開 shadow root（反向對照）。
#   shadow root 裡的 <pre id="dump">／#core 抄一份到這一頁（無頭 Chrome 的 --dump-dom 看不到 shadow root 裡面）。
MOUNT_PAGE = r'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Blockside 掛載測試</title>
<style>html,body{margin:0;height:100%;background:#123}#bs{position:fixed;inset:0}</style>
<script>if (/[?&]collide=1/.test(location.search)) document.write('<style>#cv{display:none!important}canvas{outline:4px solid red}body{font-size:40px}.row{display:none}</style><canvas id="cv" width="8" height="8"></canvas>');</script>
</head><body><div id="bs"></div>
<script src="__JS__"></script>
<script>
var sh = !/[?&]shadow=0/.test(location.search), el = document.getElementById('bs');
window.__mounted = BS.mount(el, { query: location.search, hash: location.hash, own: true, framed: window.parent !== window, host: window.parent !== window ? window.parent : window.opener, shadow: sh })
  .catch(function (e) { var p = document.createElement('pre'); p.id = 'mountErr'; p.textContent = String(e && e.stack || e); document.body.appendChild(p); });
var copied = {};
(function copy() {
  var R = sh ? el.shadowRoot : document;
  ['dump', 'core'].forEach(function (k) { var x = R && R.getElementById(k); if (x && !copied[k] && x.textContent) { copied[k] = 1; if (sh) { var p = document.createElement('pre'); p.id = k; p.textContent = x.textContent; document.body.appendChild(p); } } });
  if (!copied.dump) setTimeout(copy, 200);
})();
</script>
</body></html>
'''


# ───────────────────────── 成品記住來源（TASK-0674） ─────────────────────────
# 10-16 出過事：共用工作區建成品時包進別人改到一半的 js ⇒ 成品跟任何一版提交的來源都對不上，可是看不出來。
# ⇒ 成品裡放一份來源清單（<script type="application/json" id="blockside-src">）：template.html 與它引用的每一支檔各記一個指紋；
#   .vxk 不入版控 ⇒ 改記那艘的指紋（config/ships/<代號>.json 的 lock；_cache 跟指紋不同時 cache_guard 已經擋了）；文字檔照 LF 算 ⇒ 跟 checkout 的換行無關。
#   FAR-85：引用的船標籤照 ships 填好再找（tpl_fill）；ship_cards.json 是組出來的、不列，改列每艘一個檔（config/ships/*.json）。FAR-85 以前的版本照原樣算（build --code 認得舊成品）。
# srccheck 照同一套從工作區／暫存區（--staged）／某一版（--rev）重算、跟那一份成品比 ⇒ 對不上就列出哪幾支檔不同。
# 只管「成品是不是照這些來源建的」：建置程式（admin.py、vxk_inline.py）不算來源 —— 它們改了、成品沒重建，成品仍是照這些來源建的（只是舊做法）。
SRC_EL = 'blockside-src'
SRC_RE = re.compile(r'<script type="application/json" id="%s">([^<]*)</script>' % SRC_EL)
SRC_TEXT = ('.js', '.cjs', '.json', '.html', '.css', '.glsl', '.md', '.txt')
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SHIPS_CFG_EL = 'bs-ships-cfg'
SHIPS_CFG_REL = 'ships/ships_cfg.js'
SHIPS_CFG_JS = os.path.join(os.path.dirname(OUT), 'ships', 'ships_cfg.js')
SHIPS_CFG_TAG = '<script id="%s" src="%s"></script>' % (SHIPS_CFG_EL, SHIPS_CFG_REL)
SHIPS_CFG_HEAD = '// 船隻設定與選船卡片（拆檔）：src/admin.py 照 src/config/ships/*.json 產生，別手改（js/00_config.js、js/72_shippick.js 讀）\nwindow.BS_SHIPS_CFG = '
MERGE_DRV_NAME = 'blockside-shipcfg'
MERGE_DRV_CMD = 'python -I src/admin.py merge-driver-shipcfg %O %A %B'


def has_split_cfg(html):
    """成品是否已將船隻設定拆到外部 ships/ships_cfg.js（有 #bs-ships-cfg 標籤）。"""
    return bool(html and ('id="%s"' % SHIPS_CFG_EL) in html)


def ships_cfg_manifest(read):
    """config/ships/*.json 的來源清單 {'fp': 總指紋, 'files': {相對路徑: sha1 前 12 碼}}（文字照 LF 算）。"""
    files = {}
    for f in ls_of(read, SHIPS_REL):
        if not f.endswith('.json'):
            continue
        p = '%s/%s' % (SHIPS_REL, f)
        b = read(p)
        files[p] = '（不存在）' if b is None else sha1_bytes(b.replace(b'\r\n', b'\n'))[:12]
    fp = sha1_bytes('\n'.join('%s %s' % (k, files[k]) for k in sorted(files)).encode('utf-8'))[:16]
    return {'fp': fp, 'files': files}


def ships_cfg_records(read):
    """從 config/ships/*.json 組出寫進 ships/ships_cfg.js 的 { sid: {order, ship, [card]} }（不含 .vxk lock）。"""
    R = recs_read(read)
    out = {}
    for sid, r in R.items():
        rec = {'order': r['order'], 'ship': r['ship']}
        if 'card' in r:
            rec['card'] = r['card']
        out[sid] = rec
    return out


def ships_cfg_render(records, src):
    """渲染 ships/ships_cfg.js（一艘一行、鍵與船皆照字母排 ⇒ 決定性且方便逐船三路合併）。"""
    rows = ',\n'.join('  %s:%s' % (json.dumps(k, ensure_ascii=False),
                       json.dumps(records[k], ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                      for k in sorted(records))
    head = '%s{"v":1,"src":%s,"records":{\n' % (
        SHIPS_CFG_HEAD, json.dumps(src, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
    return head + rows + ('\n' if rows else '') + '}};\n'


def ships_cfg_text(read=None):
    """由 read 看得到的 config/ships/*.json 產生完整的 ships/ships_cfg.js 原文。"""
    read = read or work_read
    if src_cfg(read)[2] is None:
        raise Fail('FAR-85 以前的格式沒有 config/ships/*.json，無法產生 ' + SHIPS_CFG_REL)
    return ships_cfg_render(ships_cfg_records(read), ships_cfg_manifest(read))


def ships_cfg_parse(raw):
    """解析 ships/ships_cfg.js 原文（str 或 bytes）⇒ {'v':1, 'src':{'fp':..,'files':{..}}, 'records':{..}}；失敗回 None。"""
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8', 'replace')
    try:
        i = raw.index('{', raw.index('BS_SHIPS_CFG'))
        j = raw.rindex('}') + 1
        o = json.loads(raw[i:j])
    except Exception:
        return None
    if not (isinstance(o, dict) and o.get('v') == 1 and isinstance(o.get('src'), dict)
            and isinstance(o['src'].get('files'), dict) and isinstance(o.get('records'), dict)):
        return None
    return o


def ships_cfg_write(read=None):
    """比對工作區的 ships/ships_cfg.js；不同或不存在才寫回，回 (changed, fp)。"""
    read = read or work_read
    text = ships_cfg_text(read)
    fp = ships_cfg_parse(text)['src']['fp']
    raw = text.encode('utf-8')
    if work_read(SHIPS_CFG_REL) == raw:
        return False, fp
    os.makedirs(os.path.dirname(SHIPS_CFG_JS), exist_ok=True)
    with open(SHIPS_CFG_JS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return True, fp


def src_manifest(read, split_cfg=False):
    """來源清單 {'fp': 總指紋, 'files': {根目錄的相對路徑: 指紋前 12 碼}}。read(相對路徑) ⇒ bytes；不存在 ⇒ None。
    split_cfg=True 且為每艘一檔配置時，config/ships/*.json 改由 ships/ships_cfg.js 追蹤，不計入 index.html 指紋。"""
    tpl = read('src/template.html')
    if tpl is None:
        raise Fail('讀不到 src/template.html')
    cfg, lock, R = src_cfg(read)
    full = tpl.decode('utf-8') if R is None else tpl_fill(tpl.decode('utf-8'), cfg)
    files = {}

    def put(p, b):
        if b is None:
            files[p] = '（不存在）'
            return
        if p.endswith(SRC_TEXT):
            b = b.replace(b'\r\n', b'\n')
        files[p] = sha1_bytes(b)[:12]
    put('src/template.html', tpl)
    for rel in re.findall(r'<script\b[^>]*\ssrc="([^"]+)"', full):
        p = posixpath.normpath(posixpath.join('src', rel))
        if p in files or (R is not None and p == CARDS_REL):
            continue
        if p.endswith('.vxk'):
            files[p] = 'lock ' + (lock.get(posixpath.basename(p)) or '（沒有指紋）')[:14]
        else:
            put(p, read(p))
    if not (split_cfg and R is not None):
        for k in sorted(R or {}):
            p = '%s/%s.json' % (SHIPS_REL, k)
            put(p, read(p))
    fp = sha1_bytes('\n'.join('%s %s' % (k, files[k]) for k in sorted(files)).encode('utf-8'))[:16]
    return {'fp': fp, 'files': files}


def work_read(p):
    f = os.path.join(ROOT, *p.split('/'))
    return open(f, 'rb').read() if os.path.isfile(f) else None


class GitRead:
    """git cat-file --batch 讀某一版（pre ＝ '<rev>:'）或暫存區（pre ＝ ':'）的檔；不存在 ⇒ None。"""
    def __init__(self, pre):
        self.pre = pre
        self.p = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def __call__(self, path):
        self.p.stdin.write((self.pre + path + '\n').encode('utf-8'))
        self.p.stdin.flush()
        head = self.p.stdout.readline().decode('utf-8', 'replace').split()
        if len(head) != 3 or head[1] != 'blob':
            return None
        b = self.p.stdout.read(int(head[2]))
        self.p.stdout.read(1)
        return b

    def ls(self, d):
        """資料夾 d 裡的檔名（那一版的樹；暫存區 ⇒ git ls-files，合併中同一個檔的幾個 stage 算一個）。"""
        cmd = ['git', 'ls-files', '-z', '--', d + '/'] if self.pre == ':' else ['git', 'ls-tree', '-r', '-z', '--name-only', self.pre[:-1], '--', d + '/']
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True)
        if p.returncode:
            raise Fail('%s 失敗：%s' % (' '.join(cmd[:3]), p.stderr.decode('utf-8', 'replace').strip()))
        return sorted({posixpath.basename(f) for f in p.stdout.decode('utf-8').split('\0') if f and posixpath.dirname(f) == d})

    def close(self):
        self.p.stdin.close()
        self.p.wait()


class Overlay:
    """read 讀得到的那一份，有幾個檔換掉：over ＝ { 根目錄的相對路徑: bytes｜None（沒有這個檔） }（remerge 寫檔前先照它驗）。"""
    def __init__(self, read, over):
        self.read, self.over = read, over

    def __call__(self, path):
        return self.over[path] if path in self.over else self.read(path)

    def ls(self, d):
        names = set(ls_of(self.read, d))
        for p, b in self.over.items():
            if posixpath.dirname(p) == d:
                (names.add if b is not None else names.discard)(posixpath.basename(p))
        return sorted(names)


def src_of(html):
    """成品裡的來源清單；舊版建的（沒有）⇒ None。"""
    m = SRC_RE.search(html)
    return json.loads(m.group(1)) if m else None


def src_stamp_html(html, M):
    """來源清單 M 接在成品的 <meta charset> 同一行後面（舊的先拿掉；不多一行 ⇒ 錯誤訊息的行號照舊；charset 仍在前 1024 位元組）。"""
    html = SRC_RE.sub('', html)
    at = html.index('<meta charset="utf-8">') + len('<meta charset="utf-8">')
    tag = '<script type="application/json" id="%s">%s</script>' % (SRC_EL, json.dumps(M, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
    return html[:at] + tag + html[at:]


def src_stamp(split_cfg=True):
    """建置最後一步：照工作區算來源清單、記進成品（src_stamp_html）。"""
    html0 = open(OUT, encoding='utf-8').read()
    sc = bool(split_cfg and has_split_cfg(html0) and src_cfg(work_read)[2] is not None)
    M = src_manifest(work_read, split_cfg=sc)
    html = src_stamp_html(html0, M)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    return ['✓ 成品記下來源：指紋 %s（%d 支檔；python -I src/admin.py srccheck 對得回來）' % (M['fp'], len(M['files']))]


def src_diff(have, want):
    """兩份來源清單差在哪幾支檔。"""
    a, b = (have or {}).get('files', {}), want['files']
    return ['%s：成品 %s ／ 來源 %s' % (k, a.get(k, '（沒有）'), b.get(k, '（沒有）')) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]


def src_check_one(read, what):
    """read 讀得到的那一份成品跟同一份來源比。回傳 (對不對得上, 讀數)。"""
    prod = read('index.html')
    html = prod.decode('utf-8') if prod is not None else ''
    have = src_of(html) if prod is not None else None
    sc = has_split_cfg(html)
    want = src_manifest(read, split_cfg=sc)
    if have is None:
        return False, ['✗ %s：成品沒有來源清單（舊版 admin.py 建的，或沒有成品）⇒ python -I src/admin.py build' % what]
    if have.get('fp') != want['fp']:
        return False, ['✗ %s：成品跟來源對不上（成品 %s ／ 來源 %s）⇒ python -I src/admin.py build 重建再提交：' % (what, have.get('fp'), want['fp'])] + \
            ['    ' + x for x in src_diff(have, want)]
    bad = []                                                     # 拆檔的成品：清單上的船檔都要在、內容要跟檔名的雜湊對得上
    idx = ships_index(html)
    for el in idx:
        try:
            ship_data(html, el, read)
        except Fail as e:
            bad.append(str(e))
    if bad:
        return False, ['✗ %s：成品的船檔對不上 ⇒ python -I src/admin.py build、ships/ 跟 index.html 一起提交（git add -A ships index.html）：' % what] + ['    ' + x for x in bad]
    sc_note = ''
    if sc:
        if src_cfg(read)[2] is None:
            return False, ['✗ %s：入口含 #%s，但來源還是 FAR-85 以前格式' % (what, SHIPS_CFG_EL)]
        cfg_b = read(SHIPS_CFG_REL)
        if cfg_b is None:
            return False, ['✗ %s：缺少 %s ⇒ python -I src/admin.py build --code' % (what, SHIPS_CFG_REL)]
        want_t = ships_cfg_text(read)
        if cfg_b.replace(b'\r\n', b'\n') != want_t.encode('utf-8'):
            have_sc = ships_cfg_parse(cfg_b)
            want_sc = ships_cfg_parse(want_t)
            diffs = src_diff((have_sc or {}).get('src'), want_sc['src']) if have_sc else ['格式無效或有合併衝突']
            return False, ['✗ %s：%s 跟 %s/*.json 對不上 ⇒ python -I src/admin.py build --code：' % (what, SHIPS_CFG_REL, SHIPS_REL)] + ['    ' + x for x in diffs]
        sc_note = '；%s 指紋 %s' % (SHIPS_CFG_REL, ships_cfg_manifest(read)['fp'])
    return True, ['✓ %s：成品照這份來源建的（指紋 %s、%d 支檔%s%s）' % (what, want['fp'], len(want['files']), '；船檔 %d 個都在、雜湊對得上' % len(idx) if idx else '', sc_note)]


def act_snapshot(rev, to):
    """某一版的成品 ⇒ 資料夾：index.html ＋ 它清單上的船檔 ＋ ships/ 裡其他的檔（預烘的 anchor.js、showlod.js、flagloop.js；拆檔之前的版本只有 index.html）。
    ⛔ 只拿清單上的船檔（FAR-87 以前）⇒ 那一份成品沒有預烘表：匯入檢查每艘多報一條「預烘」⚠，fleetcheck 的舊版每艘都多一條。"""
    r = GitRead(rev + ':')
    try:
        prod = r('index.html')
        if prod is None:
            raise Fail('%s 沒有 index.html' % rev)
        idx = ships_index(prod.decode('utf-8'))
        got = {}
        for el, h in idx.items():
            b = r(ship_file(el))
            if b is None:
                raise Fail('%s 的清單上有 %s，那一版沒有這個檔' % (rev, ship_file(el)))
            got[ship_file(el)] = b
        for f in r.ls('ships') if idx else []:
            if 'ships/' + f not in got:
                got['ships/' + f] = r('ships/' + f)
    finally:
        r.close()
    os.makedirs(to, exist_ok=True)
    open(os.path.join(to, 'index.html'), 'wb').write(prod)
    for rel, b in got.items():
        os.makedirs(os.path.join(to, 'ships'), exist_ok=True)
        open(os.path.join(to, *rel.split('/')), 'wb').write(b)
    return ['✓ %s 的成品 ⇒ %s（index.html%s）' % (rev, to, '＋ships/ %d 個檔' % len(got) if got else '，一個檔')]


def act_srccheck(staged=False, rev=None, hook=None):
    """TASK-0674：成品跟來源對不對得上。
    沒給 ⇒ 工作區；--staged ⇒ 暫存區（提交前）；--rev ⇒ 那一版。
    --hook pre-commit：提交裡有成品 ⇒ 任何分支都要對得上；只動來源 ⇒ dev、main 上要對得上，其他分支照慣例可以（合進 dev 前照合併後的來源重建）。
    --hook pre-push：推到 dev、main 的那一版要對得上（fast-forward 合併不經過 pre-commit，擋在這裡）。"""
    if hook == 'pre-push':
        log, ok = [], True
        for line in sys.stdin.read().splitlines():
            f = line.split()
            if len(f) != 4 or f[2] not in ('refs/heads/dev', 'refs/heads/main') or set(f[1]) == {'0'}:
                continue
            r = GitRead(f[1] + ':')
            try:
                good, out = src_check_one(r, '推到 %s 的 %s' % (f[2][11:], f[1][:7]))
            finally:
                r.close()
            ok, log = ok and good, log + out
        if not ok:
            raise Fail('\n'.join(log + ['（推送擋下了；成品重建、提交之後再推）']))
        return log or ['（這次沒有推到 dev、main，不檢查成品）']
    if rev or staged:
        r = GitRead((rev + ':') if rev else ':')
        try:
            if hook == 'pre-commit':
                return src_hook_commit(r)
            good, out = src_check_one(r, '%s' % (rev or '暫存區'))
        finally:
            r.close()
    else:
        good, out = src_check_one(work_read, '工作區')
    if not good:
        raise Fail('\n'.join(out))
    return out


def act_hooks():
    """裝鉤子與 merge driver：core.hooksPath ＝ .githooks（每個 worktree 共用）＋ merge.blockside-shipcfg.driver（逐船合併 ships/ships_cfg.js）。"""
    log = []
    code, cur = run(['git', 'config', '--get', 'core.hooksPath'], cwd=ROOT)
    cur = cur.strip()
    if cur == '.githooks':
        log.append('✓ core.hooksPath 已經是 .githooks')
    elif cur:
        raise Fail('core.hooksPath 已經是 %s ⇒ 不蓋掉（要換自己改）' % cur)
    else:
        code, common = run(['git', 'rev-parse', '--git-common-dir'], cwd=ROOT)
        hd = os.path.join(ROOT, common.strip(), 'hooks')
        old = [f for f in (os.listdir(hd) if os.path.isdir(hd) else []) if not f.endswith('.sample')]
        if old:
            raise Fail('%s 裡已經有鉤子（%s）⇒ 改 core.hooksPath 會讓它們失效，不裝' % (hd, '、'.join(old)))
        code, out = run(['git', 'config', 'core.hooksPath', '.githooks'], cwd=ROOT)
        if code != 0:
            raise Fail('git config 失敗：' + out.strip())
        log.append('✓ 已設定 core.hooksPath ＝ .githooks（pre-commit／pre-push srccheck＋shellsync）')
    for k, v in (('merge.%s.name' % MERGE_DRV_NAME, 'Blockside ships_cfg.js 3-way per-ship merge'),
                 ('merge.%s.driver' % MERGE_DRV_NAME, MERGE_DRV_CMD)):
        code, out = run(['git', 'config', k, v], cwd=ROOT)
        if code != 0:
            raise Fail('git config %s 失敗：%s' % (k, out.strip()))
    log.append('✓ 已設定 merge.%s.driver（ships/ships_cfg.js 逐船三路合併）' % MERGE_DRV_NAME)
    return log


def src_hook_commit(r):
    code, names = run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT)
    names = set(names.split())
    want = src_manifest(r, split_cfg=False)
    srcs = names & (set(want['files']) | {LOCK_REL, CARDS_REL})
    prod = 'index.html' in names or any(n.startswith('ships/') for n in names)
    if not prod and not srcs:
        return []
    code, br = run(['git', 'symbolic-ref', '--short', '-q', 'HEAD'], cwd=ROOT)
    br = br.strip()
    if not prod and br not in ('dev', 'main'):
        return ['· 成品檢查：這次只動了來源（%d 支）、成品沒重建 —— 分支 %s 上可以；合進 dev 之前要照合併後的來源重建' % (len(srcs), br or '（沒有）')]
    good, out = src_check_one(r, '這次提交（分支 %s）' % (br or '（沒有）'))
    if not good:
        raise Fail('\n'.join(out + ['（提交擋下了）']))
    return out


# ───────────────────────── 海戰圖示的圖集（Tim 2026-11-06：「打包成圖集」「實際顯示為 Icon 很小 可以直接縮成低解析度」） ─────────────────────────
# 原圖 src/art/battle/<key>.png（128 px）照舊是語意來源（Blocksail tools/ui_icons_check.cjs 逐位元組對帳，⛔ 不改）；
# 成品只嵌一張圖集 atlas.png（每格 ATLAS_CELL px、內容縮到 ATLAS_CELL − 2 置中，四周留 1 px 透明 ⇒ 縮放取樣不吃到隔壁格）＋ atlas.json（格位、每張原圖的雜湊）。
# js/61_icons.js 照 atlas.json 寫一份 CSS：圖示是 <span> 的背景 ⇒ HUD 每次改寫 innerHTML 不再帶整段 base64、不再新建 <img> 重新解碼（手機玩久閃退，同日）。
# SVG（方向、播放這些）是向量、本來就小 ⇒ 不進圖集，照舊各自內嵌。原圖改了 ⇒ build 擋下來：python -I admin.py atlas。
ATLAS_DIR = os.path.join(HERE, 'art', 'battle')
ATLAS_CELL, ATLAS_COLS, ATLAS_V = 48, 8, 1


def atlas_want():
    """icons.json 的 PNG 圖示 ⇒ [(key, 原圖路徑, sha1 前 12 碼)]（照 key 排序 ⇒ 格位穩定）。"""
    M = json.load(open(os.path.join(ATLAS_DIR, 'icons.json'), encoding='utf-8'))
    out = []
    for k in sorted(M['icons']):
        f = M['icons'][k]['file']
        if not f.endswith('.png'):
            continue
        p = os.path.join(ATLAS_DIR, f)
        out.append((k, p, hashlib.sha1(open(p, 'rb').read()).hexdigest()[:12]))
    return out


def atlas_stale():
    """圖集跟原圖對不對得上 ⇒ 對不上的原因（空 ＝ 對得上）。"""
    p = os.path.join(ATLAS_DIR, 'atlas.json')
    if not os.path.exists(p) or not os.path.exists(os.path.join(ATLAS_DIR, 'atlas.png')):
        return ['沒有 atlas.png／atlas.json']
    A = json.load(open(p, encoding='utf-8'))
    if A.get('v') != ATLAS_V or A.get('cell') != ATLAS_CELL:
        return ['圖集是舊格式（v%s、%s px）' % (A.get('v'), A.get('cell'))]
    want = {k: h for k, _, h in atlas_want()}
    have = A.get('src') or {}
    bad = sorted(set(want) ^ set(have)) + sorted(k for k in want if k in have and have[k] != want[k])
    return ['原圖跟圖集對不上：' + '、'.join(bad)] if bad else []


def act_atlas(check=False):
    if check:
        why = atlas_stale()
        return ['✗ 海戰圖示的圖集過期（%s）⇒ python -I admin.py atlas' % '；'.join(why)] if why else ['✓ 海戰圖示的圖集跟原圖對得上']
    from PIL import Image
    W = atlas_want()
    rows = (len(W) + ATLAS_COLS - 1) // ATLAS_COLS
    C, inner = ATLAS_CELL, ATLAS_CELL - 2
    sheet = Image.new('RGBA', (C * ATLAS_COLS, C * rows), (0, 0, 0, 0))
    icons, src = {}, {}
    for i, (k, p, h) in enumerate(W):
        im = Image.open(p).convert('RGBA')
        s = inner / max(im.size)                                    # 不是正方形（autopilot、breach…）⇒ 照長邊縮、置中（同以前 <img> 的 object-fit:contain）
        w, hh = max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))
        im = im.convert('RGBa').resize((w, hh), Image.LANCZOS).convert('RGBA')   # 先乘 alpha 再縮 ⇒ 透明邊不會滲出黑邊
        c, r = i % ATLAS_COLS, i // ATLAS_COLS
        sheet.paste(im, (c * C + (C - w) // 2, r * C + (C - hh) // 2))
        icons[k] = [c, r]
        src[k] = h
    sheet.save(os.path.join(ATLAS_DIR, 'atlas.png'), optimize=True)
    with open(os.path.join(ATLAS_DIR, 'atlas.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': ATLAS_V, 'cell': C, 'cols': ATLAS_COLS, 'rows': rows, 'icons': icons, 'src': src}, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    n = os.path.getsize(os.path.join(ATLAS_DIR, 'atlas.png'))
    return ['✓ 海戰圖示的圖集：%d 張、每格 %d px、%d×%d ⇒ art/battle/atlas.png（%.1f KB）' % (len(W), C, C * ATLAS_COLS, C * rows, n / 1024)]


def act_thumbs(check=False, force=False):
    args = [sys.executable, '-I', os.path.join(HERE, 'shipthumbs.py')]
    if check:
        args.append('--check')
    if force:
        args.append('--force')
    code, out = run(args)
    if code:
        raise Fail(out.strip() + '\n⇒ python -I src/admin.py thumbs')
    return [out.strip()]


def thumbs_note():
    # Full builds can change ships/*.js: capture must run AFTER those new files exist.
    code, out = run([sys.executable, '-I', os.path.join(HERE, 'shipthumbs.py'), '--check'])
    return ['⚠ ' + out.strip() + ' ⇒ python -I src/admin.py thumbs，再 build 把新縮圖嵌回入口'] if code else [out.strip()]


def thumbs_finish():
    """After a split build, capture changed/new hulls and embed the updated atlas.
    Import, reimport and deferred --no-build imports all use this same build path.
    """
    code, out = run([sys.executable, '-I', os.path.join(HERE, 'shipthumbs.py'), '--check'])
    if not code:
        return [out.strip()]
    log = act_thumbs()
    html = open(OUT, encoding='utf-8').read()
    match = SHIPS_TAG_RX.search(html)
    if not match:
        raise Fail('自動縮圖需要拆檔成品；請先正常 build')
    html, manifest = code_html(work_read, match.group(0) + '\n', log, split_cfg=has_split_cfg(html))
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        f.write(html)
    return log + ['✓ 新縮圖已嵌回入口（來源 %s）' % manifest['fp']] + act_srccheck()


def inline_build(out, split_cfg=False):
    """vxk_inline.py 照工作區的來源內嵌成 out。FAR-85：內嵌的 template、game.json、ship_cards.json 是組出來的（build_srcs）
    ⇒ 組好的 template 暫時寫在 template.html 旁邊（其他檔照原本的相對路徑找），game.json、卡片指到暫存資料夾。回 (exit code, 輸出)。"""
    import tempfile
    over = build_srcs(work_read, split_cfg=split_cfg)
    if not over:
        return run([sys.executable, '-I', INLINE, TPL, out])
    tpl = over['src/template.html'].decode('utf-8')
    with tempfile.TemporaryDirectory() as td:
        for p in (CFG_REL, CARDS_REL):
            f = os.path.join(td, posixpath.basename(p))
            if over[p] is not None:
                open(f, 'wb').write(over[p])
            rel = posixpath.relpath(p, 'src')
            if tpl.count('src="%s"' % rel) != 1:
                raise Fail('template.html 引用 %s 要剛好一次' % rel)
            tpl = tpl.replace('src="%s"' % rel, 'src="%s"' % f.replace('\\', '/'))
        fd, tf = tempfile.mkstemp(prefix='.build-', suffix='.html', dir=HERE)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8', newline='') as fh:
                fh.write(tpl)
            return run([sys.executable, '-I', INLINE, tf, out])
        finally:
            os.remove(tf)


def act_build(pack=True, single=False):   # pack：壓縮版（預設，TASK-0583）；False ＝ 原格式（build --raw）；single：壓縮版但不拆檔（build --single）
    cfg = load()
    E = validate(cfg)
    if E:
        raise Fail('設定不合法，不建置：\n' + '\n'.join('  ✗ ' + e for e in E))
    log = cache_guard()
    miss = [s['vxk'] for s in cfg['ships'] if not os.path.exists(os.path.join(CACHE, s['vxk']))]
    if miss:
        raise Fail('VoxelKit/_cache/ 少了 %s ⇒ 先 python -I admin.py cache（從成品解回）或 reimport' % '、'.join(miss))
    log += bundle_names_check()
    log += owner_check()
    log += native_check()
    log += act_shell_layers(gate=True) + act_page_layers(gate=True)
    why = atlas_stale()
    if why:
        raise Fail('\n'.join(log) + '\n✗ 海戰圖示的圖集過期（%s）⇒ 先 python -I admin.py atlas，再建置' % '；'.join(why))
    split_cfg = bool(pack and not single and src_cfg(work_read)[2] is not None)
    code, out = inline_build(OUT, split_cfg=split_cfg)
    log.append(out.strip())
    if code != 0:
        raise Fail('\n'.join(log) + '\n✗ 建置失敗（exit %d）' % code)
    if pack:
        log += pack_html(OUT, not single)
        log += js_strip_html(OUT)
    else:
        ships_sync(os.path.dirname(OUT), {})                 # 原格式（船內嵌）⇒ ships/ 裡的船檔都是舊的
    log += flagloop_ensure() + src_stamp(split_cfg=split_cfg)
    log += thumbs_finish() if pack and not single else thumbs_note()
    return log + showlod_note(cfg) + anc_note(cfg)


# ───────────────────────── 外掛外殼（shell：別的遊戲拿這份成品套自己的外殼；2026-10-21） ─────────────────────────
# 核心只有一份（ROADMAP：Blockside 是核心，別的遊戲把它當 submodule 引用）⇒ 不重走建置：拿建好的拆檔成品（入口；船檔 ships/ 共用、不複製）套外殼寫成另一頁。
# 外殼設定（JSON，路徑都相對於這個檔）：
#   out    寫到哪（必填）            core   哪一份成品（不給 ⇒ 這個 repo 的 index.html）
#   mount  true ⇒ 掛載版（TASK-1271）：核心 blockside.js 掛在 shadow root 裡、外殼的 js 掛好才跑（shell_mount_html）；不寫 ⇒ 下面這一套
#   title  <title> 與主畫面的名字      ships  船檔的網址前綴（out 那一頁看到的 Blockside 根目錄，例 "external/Blockside/"；船檔 ＝ 前綴 + ships/<標籤>.js）
#   icon   主畫面圖示的網址（不給 ⇒ 前綴 + Blockside 的）  js、css  外殼的檔（清單；照順序）
# 怎麼套（⛔ 核心的行號一行都不動：錯誤回報、srccheck 照成品的行號）：
#   · <title>、主畫面名字換掉；Blockside 的 manifest 拿掉（換成空字串，行還在）；圖示換網址。
#   · </head> 前面同一行加 <script id="bs-shell">window.BS_SHELL={ships, name, stamp}</script> —— 核心開機就要（voxelkit.js 載船檔照 ships）⇒ 放在核心前面、一行。
#   · 外殼的 css、js 接在 </body> 前面（核心後面 ⇒ 前面的行號不變；掛鉤是用到的那一刻才讀 window.BS_SHELL，見 js/71_input.js shellCall）。
#   · stamp ＝ { core: 成品的來源指紋, shell: 外殼設定與 js、css 的 sha1 前 12 碼 } ⇒ --check 照同一條路重做一次、跟 out 比（核心換了、外殼改了 ⇒ 舊了）。
SHELL_ID = 'bs-shell'


def shell_html(path):
    """外殼設定 path ⇒ (那一頁的全文, out 的路徑, stamp)。"""
    p = os.path.abspath(path)
    d = os.path.dirname(p)
    raw = open(p, 'rb').read()
    try:
        S = json.loads(raw.decode('utf-8'))
    except ValueError as e:
        raise Fail('外殼設定不是 JSON：%s（%s）' % (path, e))
    if not isinstance(S, dict) or not isinstance(S.get('out'), str) or not S['out']:
        raise Fail('外殼設定要有 out（寫到哪）：%s' % path)
    at = lambda q: os.path.normpath(os.path.join(d, q))
    core = at(S['core']) if S.get('core') else OUT
    html = open(core, encoding='utf-8', newline='').read()
    have = src_of(html)
    if not have or not SHIPS_TAG_RX.search(html):
        raise Fail('%s 不是拆檔的成品（沒有來源清單或船清單）⇒ 先 python -I src/admin.py build' % core)
    h = hashlib.sha1(raw)
    parts = []
    for kind in ('css', 'js'):
        for q in S.get(kind) or []:
            b = open(at(q), 'rb').read()
            h.update(b'\0' + q.encode('utf-8') + b'\0' + b)
            t = b.decode('utf-8').replace('</', '<\\/')            # 外殼的內容不能提早關掉標籤
            parts.append(('<style data-shell="%s">%s</style>' if kind == 'css' else '<script data-shell="%s">%s</script>') % (q, t))
    pre, ships = S.get('ships') or '', S.get('ships') or ''
    stamp = {'core': have['fp'], 'shell': h.hexdigest()[:12]}
    cfg = {'ships': ships, 'name': S.get('title') or '', 'stamp': stamp}
    esc = lambda v: v.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
    if S.get('mount'):                                         # 掛載版（TASK-1271 函式庫化⑤）：核心 blockside.js 掛在 shadow root 裡
        return shell_mount_html(S, at, html, stamp, cfg, esc), at(S['out']), stamp
    if pre and SHIPS_CFG_TAG in html:
        html = html.replace(SHIPS_CFG_TAG, '<script id="%s" src="%s%s"></script>' % (SHIPS_CFG_EL, esc(pre), SHIPS_CFG_REL), 1)
    if S.get('title'):
        html = re.sub(r'<title>[^<]*</title>', lambda m: '<title>%s</title>' % esc(S['title']), html, count=1)
        html = re.sub(r'(<meta name="apple-mobile-web-app-title" content=")[^"]*(")', lambda m: m.group(1) + esc(S['title']) + m.group(2), html, count=1)
    html = html.replace('<link rel="manifest" href="manifest.webmanifest">', '', 1)
    html = html.replace('href="icons/apple-touch-icon.png"', 'href="%s"' % esc(S.get('icon') or pre + 'icons/apple-touch-icon.png'), 1)
    i = html.index('</head>')
    html = html[:i] + '<script id="%s">window.BS_SHELL=%s;</script>' % (SHELL_ID, json.dumps(cfg, ensure_ascii=False, sort_keys=True).replace('</', '<\\/')) + html[i:]
    j = html.rindex('</body>')
    html = html[:j] + ''.join(parts) + html[j:]
    return html, at(S['out']), stamp


def shell_mount_html(S, at, core_html, stamp, cfg, esc):
    """外殼設定寫了 "mount": true ⇒ 掛載版的外殼頁（TASK-1271 函式庫化⑤）：核心是 blockside.js（core_js 從成品組的），掛在 #bs 的 shadow root 裡。
    · 第 1 行就放核心（<script id="bs-core">）⇒ 遊戲閉包的行號跟 index.html 一樣（core_js 前面補了空行）。
    · window.BS_SHELL 一行放在核心後面、掛之前（船檔前綴、名字、stamp；核心開機就讀）。
    · 外殼的 css ⇒ 交給 BS.mount 的 css 選項（進 shadow root、html／body 照同一套換）；外殼的 js ⇒ 掛好之後照順序一支一支插進頁面跑（照舊是全域；
      要碰核心的 DOM ⇒ BS.mounted().root／.html／.body —— 外面的 document 找不到 shadow root 裡的東西）。"""
    js, r = core_js(core_html)
    if not r['aligned']:
        raise Fail('掛載版外殼頁：blockside.js 前面太長、遊戲閉包對不上 index.html 的行號（core_js）')
    css, sjs = [], []
    for kind in ('css', 'js'):
        for q in S.get(kind) or []:
            (css if kind == 'css' else sjs).append(open(at(q), encoding='utf-8').read())
    J = lambda v: json.dumps(v, ensure_ascii=False).replace('</', '<\\/')
    title = esc(S.get('title') or 'Blockside')
    return ('<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><script id="bs-core">' + js.replace('</script', '<\\/script') + '</script>\n'
            '<script id="%s">window.BS_SHELL=%s;</script>\n' % (SHELL_ID, json.dumps(cfg, ensure_ascii=False, sort_keys=True).replace('</', '<\\/')) +
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
            '<meta name="theme-color" content="#0d1218"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">\n'
            '<meta name="apple-mobile-web-app-title" content="%s"><meta name="apple-mobile-web-app-status-bar-style" content="black">\n' % title +
            '<link rel="apple-touch-icon" sizes="180x180" href="%s">\n' % esc(S.get('icon') or (S.get('ships') or '') + 'icons/apple-touch-icon.png') +
            '<title>%s</title>\n' % title +
            '<style>html,body{margin:0;height:100%;background:#0d1218;overflow:hidden}#bs{position:fixed;inset:0}</style>\n'
            '</head><body><div id="bs"></div>\n'
            '<script id="bs-mount">\n'
            '(function () {\n'
            '  var CSS = ' + J(css) + ', JS = ' + J(sjs) + ';\n'
            '  var o = { query: location.search, hash: location.hash, own: true, framed: window.parent !== window, host: window.parent !== window ? window.parent : window.opener, css: CSS };\n'
            '  BS.mount(document.getElementById("bs"), o).then(function () {\n'
            '    JS.forEach(function (t) { var s = document.createElement("script"); s.textContent = t; document.body.appendChild(s); });\n'
            '  }, function (e) { console.error(e); var p = document.createElement("pre"); p.id = "mountErr"; p.style.cssText = "color:#fff;padding:16px"; p.textContent = "Blockside 掛不起來：" + (e && e.message || e); document.body.appendChild(p); });\n'
            '})();\n'
            '</script>\n'
            '</body></html>\n')


def shell_pack(path):
    """外殼設定寫了 "pack": <檔> ⇒ (那一支 JS 的全文, 路徑)；沒寫 ⇒ None（TASK-1271 函式庫化⑦：地球儀不開 iframe、在自己那一頁掛核心）。
    內容 ＝ blockside.js（core_js；第 1 行起，遊戲閉包的行號跟 index.html 一樣）＋ 一段：window.BS_SHELL（沒有才設）、BS.shell ＝ { cfg, css: [字串], js: [{ name, text }] }。
    外殼的 js 不在這裡跑：掛的那一頁每次 BS.mount 之後自己挑要跑的（它自己已經載過的不用再跑）。"""
    p = os.path.abspath(path)
    d = os.path.dirname(p)
    raw = open(p, 'rb').read()
    S = json.loads(raw.decode('utf-8'))
    if not S.get('pack'):
        return None
    if not S.get('mount'):
        raise Fail('外殼設定寫了 pack 卻沒寫 "mount": true（pack 是掛載版的核心）：%s' % path)
    at = lambda q: os.path.normpath(os.path.join(d, q))
    core = at(S['core']) if S.get('core') else OUT
    _, _, stamp = shell_html(path)
    js, r = core_js(open(core, encoding='utf-8', newline='').read())
    if not r['aligned']:
        raise Fail('外殼的 pack：blockside.js 前面太長、遊戲閉包對不上 index.html 的行號（core_js）')
    P = {'cfg': {'ships': S.get('ships') or '', 'name': S.get('title') or '', 'stamp': stamp},
         'css': [open(at(q), encoding='utf-8').read() for q in S.get('css') or []],
         'js': [{'name': q, 'text': open(at(q), encoding='utf-8').read()} for q in S.get('js') or []]}
    tail = '(function (G) { var P = %s; if (!G.BS_SHELL) G.BS_SHELL = P.cfg; G.BS.shell = P; })(window);\n' % json.dumps(P, ensure_ascii=False, sort_keys=True).replace('</', '<\\/')
    return js + tail, at(S['pack'])


def act_shell(path, check=False):
    """shell：套外殼寫成另一頁（設定寫了 pack ⇒ 另外寫那一支 JS）；check ⇒ 只比（舊了 ⇒ Fail，寫出來的不動）。"""
    pk = shell_pack(path)
    if pk:
        cur = open(pk[1], encoding='utf-8', newline='').read() if os.path.isfile(pk[1]) else None
        if check and cur != pk[0]:
            raise Fail('%s 舊了 ⇒ python -I <Blockside>/src/admin.py shell %s' % (pk[1], path))
        if not check and cur != pk[0]:
            with open(pk[1], 'w', encoding='utf-8', newline='') as f:
                f.write(pk[0])
        pre = ['%s %s（%.2f MB；掛載用的核心）' % ('✓ 是最新的' if check else ('· 本來就是最新的' if cur == pk[0] else '✓ 寫了'), pk[1], len(pk[0].encode('utf-8')) / 1048576)]
    else:
        pre = []
    return pre + act_shell_page(path, check)


def act_shell_page(path, check=False):
    html, out, stamp = shell_html(path)
    cur = open(out, encoding='utf-8', newline='').read() if os.path.isfile(out) else None
    if check:
        if cur != html:
            raise Fail('%s 舊了（核心 %s、外殼 %s）⇒ python -I <Blockside>/src/admin.py shell %s' % (out, stamp['core'], stamp['shell'], path))
        return ['✓ %s 是最新的（核心 %s、外殼 %s）' % (out, stamp['core'], stamp['shell'])]
    if cur == html:
        return ['· %s 本來就是最新的（核心 %s、外殼 %s）' % (out, stamp['core'], stamp['shell'])]
    with open(out, 'w', encoding='utf-8', newline='') as f:
        f.write(html)
    return ['✓ 寫了 %s（%.2f MB；核心 %s、外殼 %s）' % (out, len(html.encode('utf-8')) / 1048576, stamp['core'], stamp['shell'])]


# ───────────────────────── 外殼頁跟著核心（shellsync：外層專案拿這份成品套的頁，子模組一動就重套；2026-10-28） ─────────────────────────
# 這份 Blockside 是別的遊戲的 submodule 時（例：Blocksail 的 external/Blockside），外層的外殼頁（Blocksail 的 battle.html）是拿這份成品套的 ⇒
#   子模組一動（合併、切換、改寫、提交）成品就可能換了、那一頁的船檔清單就舊了 ⇒ 遊戲報船的版本不同（2026-10-28：快轉 submodule 沒重套 ⇒ 拉貝爾號）。
#   ⇒ .githooks 的 post-merge／post-checkout／post-rewrite／post-commit 呼叫 shellsync 自動重套；外層的檢查呼叫 shellsync --check（Blocksail tools/check_core.py ④）。
# 找法：git rev-parse --show-superproject-working-tree ⇒ 外層的根目錄；那裡的 shell.json 與底下一層的 */shell.json，照外殼設定的規矩（相對於它）
#   算出來的 core 是這份的 index.html 才算 —— 沒寫 core 的不算（那是「誰跑就套誰」，認不出是不是這一份）。
#   沒有外層、外層沒有指到這份的外殼 ⇒ 什麼都不做、不印（Blockside 自己的 worktree 天天在切，不吵）。
def shell_cfgs():
    """外層專案裡、用這份成品套的外殼設定（絕對路徑，照名字排）。"""
    p = subprocess.run(['git', 'rev-parse', '--show-superproject-working-tree'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    sup = (p.stdout or '').strip()
    if p.returncode != 0 or not sup:
        return []
    sup = os.path.normpath(sup)
    me = os.path.normcase(os.path.realpath(OUT))
    cands = [os.path.join(sup, 'shell.json')] + [os.path.join(sup, d, 'shell.json') for d in sorted(os.listdir(sup)) if os.path.isdir(os.path.join(sup, d))]
    found = []
    for c in cands:
        if not os.path.isfile(c):
            continue
        try:
            S = json.loads(open(c, 'rb').read().decode('utf-8'))
        except ValueError:
            continue
        core = S.get('core') if isinstance(S, dict) else None
        if isinstance(core, str) and core and os.path.normcase(os.path.realpath(os.path.join(os.path.dirname(c), core))) == me:
            found.append(c)
    return found


def act_shellsync(check=False, hook=None):
    """shellsync：外層專案用這份成品套的每一頁都重套（check ⇒ 只比，有一頁舊了 ⇒ Fail）。沒有 ⇒ 回空清單。"""
    cfgs = shell_cfgs()
    if not cfgs:
        return []
    log, stale = ['外殼頁（%s；外層 %d 頁用這份成品）：' % ('掛鉤 ' + hook if hook else ('只比' if check else '重套'), len(cfgs))], []
    for c in cfgs:
        try:
            log += ['  ' + l for l in act_shell(c, check)]
        except Fail as e:
            log.append('  ✗ ' + str(e))
            stale.append(c)
    if stale:
        raise Fail('\n'.join(log))
    return log


# ───────────────────────── 只重建程式（build --code：沒有 VoxelKit/_cache 的機器；2026-10-20） ─────────────────────────
# 拆檔之後船檔 ships/ 只跟船有關：程式、版面、設定、素材改了，船檔一個位元組都不用變 ⇒ 沒有 _cache（cache_guard 擋下、整份建置跑不了）的機器
#   也照正式建置的同一條路重建入口：vxk_inline.py 內嵌 ⇒ js_strip_html 去註解（語法樹驗算）⇒ 記來源指紋；
#   只差在船標籤先換掉 —— 第一艘換成成品裡現在那份船清單、其他拿掉（換行留著），跟 pack_html 拆檔寫出來的一樣（清單在第一艘前面、船標籤拿掉）。
# 兩道關，過不了就擋（成品不動）：
#   ① 船沒變：船隻清單（代號、標籤、.vxk、改裝船的原船）跟成品是照它建的那一版一樣、順序跟成品的船清單一樣；
#      每艘 .vxk 的指紋跟成品記的一樣；清單上的船檔都在、雜湊對得上 ⇒ 船檔照舊就是對的。
#   ② 這個做法 ＝ 正式建置：成品是照它建的那一版（成品記的來源指紋 ＝ 那一版的來源；預設試 HEAD、合併中再試 MERGE_HEAD，或 --base 指定）的來源
#      照同一條路重做一次，要跟現在的成品逐位元組相同 —— 建置程式（vxk_inline.py、去註解、拆檔）改過、或成品不是這樣建的 ⇒ 對不上 ⇒ 要在有 _cache 的機器整份建置。
#   都過了才照工作區的來源寫 index.html（跟現在一樣 ⇒ 不寫），最後 srccheck。
CODE_VXK_RX = re.compile(r'<script\s+type="application/x-vxk"\s+id="([^"]+)"\s+src="([^"]+)"\s*>\s*</script>')   # 同 vxk_inline.py 的 VXK_RE


def code_html(read, ships_tag, log=None, split_cfg=True):
    """read（根目錄的相對路徑 ⇒ bytes｜None）讀得到的那一份來源，走正式建置同一條路、船標籤換成 ships_tag ⇒ (入口全文：去好註解、記好來源指紋, 來源清單)。"""
    import tempfile
    sc = bool(split_cfg and src_cfg(read)[2] is not None)
    M, over = src_manifest(read, split_cfg=sc), build_srcs(read, split_cfg=sc)
    with tempfile.TemporaryDirectory() as td:
        got = {p: read(p) for p, fp in M['files'].items() if not fp.startswith('lock ') and fp != '（不存在）'}
        got.update(over)                                     # FAR-85：game.json 接回 ships、卡片組好（沒有卡片 ⇒ 不放，同 optional 素材不存在）
        for p, b in got.items():                             # template 與它引用的每一支檔照原位元組放進暫存資料夾（.vxk 不要；不存在的 optional 素材 vxk_inline 自己處理）
            if b is None:
                continue
            f = os.path.join(td, *p.split('/'))
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'wb') as fh:
                fh.write(b)
        n = [0]

        def tag(mt):
            n[0] += 1
            return ships_tag if n[0] == 1 else ''
        tpl = CODE_VXK_RX.sub(tag, got['src/template.html'].decode('utf-8'))
        tf, of = os.path.join(td, 'src', 'template.html'), os.path.join(td, 'index.html')
        with open(tf, 'w', encoding='utf-8', newline='') as fh:
            fh.write(tpl)
        code, out = run([sys.executable, '-I', INLINE, tf, of])
        if code != 0:
            raise Fail(out.strip() + '\n✗ 內嵌失敗（exit %d）' % code)
        L = js_strip_html(of)
        if log is not None:
            log += L
        html = open(of, encoding='utf-8', newline='').read()
        if sc:
            html, cnt = SHIPS_TAG_RX.subn(lambda mt: mt.group(0) + SHIPS_CFG_TAG, html, count=1)
            if cnt != 1:
                raise Fail('找不到 #%s 標籤，無法接入 %s' % (SHIPS_EL, SHIPS_CFG_REL))
    return src_stamp_html(html, M), M


def code_base(fp, base=None, split_cfg=False):
    """成品是照哪一版建的：來源指紋 ＝ fp 的那一版（--base 給的；不給 ⇒ HEAD，合併中再試 MERGE_HEAD）；都不是 ⇒ None。"""
    revs = [base] if base else ['HEAD'] + (['MERGE_HEAD'] if run(['git', 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], cwd=ROOT)[0] == 0 else [])
    for rev in revs:
        r = GitRead(rev + ':')
        try:
            if src_manifest(r, split_cfg=split_cfg)['fp'] == fp:
                return rev
        except Fail:
            pass
        finally:
            r.close()
    return None


def ship_sig(c):
    """What the ship files depend on in the ship list: (id, el, .vxk, el of the variant base) per ship, in order."""
    byid = {s['id']: s['el'] for s in c['ships']}
    return [(s['id'], s['el'], s['vxk'], byid.get(s.get('variant_of'))) for s in c['ships']]


def act_build_code(base=None):
    """build --code：只重建程式（入口 index.html；船檔 ships/ 照舊）—— 沒有 VoxelKit/_cache 的機器用；兩道關見上面。"""
    act_thumbs(check=True)
    cfg = load()
    E = validate(cfg)
    if E:
        raise Fail('設定不合法，不建置：\n' + '\n'.join('  ✗ ' + e for e in E))
    why = atlas_stale()                                         # 同 act_build：原圖改了、圖集沒重做 ⇒ 不建
    if why:
        raise Fail('✗ 海戰圖示的圖集過期（%s）⇒ 先 python -I admin.py atlas，再建置' % '；'.join(why))
    full = ' ⇒ 要整份建置：在有 VoxelKit/_cache 的機器 python -I src/admin.py build'
    html0 = open(OUT, encoding='utf-8', newline='').read()
    m, idx, have = SHIPS_TAG_RX.search(html0), ships_index(html0), src_of(html0)
    if not m or not idx:
        raise Fail('成品不是拆檔的（沒有船清單 #%s）⇒ --code 只換得了拆檔成品的入口' % SHIPS_EL)
    if not have:
        raise Fail('成品沒有來源清單 ⇒ 不知道它是照哪一版建的' + full)
    els = [s['el'] for s in cfg['ships']]
    if els != list(idx):
        raise Fail('船隻清單（%s）跟成品的船清單（%s）不一樣%s' % ('、'.join(els), '、'.join(idx), full))
    for el in idx:
        ship_data(html0, el)                                    # 船檔都在、內容跟雜湊對得上（不然 Fail）
    have_sc = has_split_cfg(html0)
    want = src_manifest(work_read, split_cfg=True)
    vx = lambda F: {k: v for k, v in F.items() if k.endswith('.vxk')}
    bad = sorted(k for k in set(vx(have['files'])) | set(vx(want['files'])) if have['files'].get(k) != want['files'].get(k))
    if bad:
        raise Fail('.vxk 的指紋跟成品記的不一樣（%s）%s' % ('、'.join(posixpath.basename(k) for k in bad), full))
    rev = code_base(have['fp'], base, split_cfg=have_sc)
    if not rev:
        raise Fail('成品的來源指紋 %s 對不到 %s 的來源 ⇒ 用 --base <版> 指定成品是照哪一版建的' % (have['fp'], base or 'HEAD／MERGE_HEAD'))
    ships_tag = m.group(0) + '\n'
    r = GitRead(rev + ':')
    try:
        if ship_sig(src_cfg(r)[0]) != ship_sig(cfg):
            raise Fail('船隻清單（代號、標籤、.vxk、改裝船的原船）跟 %s 不一樣%s' % (rev, full))
        h0, _ = code_html(r, ships_tag, split_cfg=have_sc)
    finally:
        r.close()
    if h0 != html0:
        i = next((k for k in range(min(len(h0), len(html0))) if h0[k] != html0[k]), min(len(h0), len(html0)))
        raise Fail('照 %s 的來源走同一條路重做，跟現在的成品不一樣（第 %d 行起）⇒ 建置程式改過、或成品不是這樣建的%s' % (rev, html0.count('\n', 0, i) + 1, full))
    log = bundle_names_check() + owner_check() + native_check() + act_shell_layers(gate=True) + act_page_layers(gate=True)
    log.append('✓ 船沒變：%d 艘的標籤、.vxk 指紋、改裝船的原船都跟 %s 一樣，船檔都在、雜湊對得上' % (len(idx), rev))
    log.append('✓ 照 %s 的來源走同一條路重做 ⇒ 跟現在的成品逐位元組相同（這個做法 ＝ 正式建置）' % rev)
    h1, M1 = code_html(work_read, ships_tag, log, split_cfg=True)
    if h1 == html0:
        log.append('· 入口 index.html 未變（跟 %s 一樣）' % rev)
    else:
        with open(OUT, 'w', encoding='utf-8', newline='') as f:
            f.write(h1)
        log.append('✓ 只重建程式：入口 index.html 換了（來源指紋 %s → %s）；船檔 ships/ 照舊 %d 個' % (have['fp'], M1['fp'], len(idx)))
    if src_cfg(work_read)[2] is not None:
        sc_changed, sc_fp = ships_cfg_write(work_read)
        log.append('%s %s（指紋 %s）' % ('✓ 更新' if sc_changed else '· 未變', SHIPS_CFG_REL, sc_fp))
    return log + flagloop_ensure() + act_srccheck()


# ───────────────────────── 只建一艘（build --ship；FAR-81，2026-11-19） ─────────────────────────
# Importing or changing one ship should not need the whole fleet's _cache (cache_guard wants every ship). Since the split build,
#   a ship file depends only on that ship (and its variant base), and the entry only holds a { el: hash } list.
# Built together: the ship's variant family (every ship linked to it through variant_of — grid diffs and shared headers stay inside it);
#   their .vxk must be in _cache and match their fingerprints (config/ships/<id>.json lock). No other ship's _cache is read.
# Two gates, as in build --code; failing either writes nothing:
#   1. Other ships unchanged: outside the family, the ship list (id, el, .vxk, variant base) and its order equal the version the product
#      was built from, and so does the product's ship list; the product's recorded .vxk fingerprints equal the current ones; every listed
#      ship file is there and matches its hash. The family may be new (an import); it takes its place in the configured order.
#   2. This path equals the real build: the entry rebuilt from that version's sources must equal the current product byte for byte.
#      Within one command (import/reimport --only, whose rope binding rebuilds again): chain ＝ a dict shared by the calls. A call
#      records the entry it left (after thumbs_finish and srccheck) and the ship list it built from; the next call whose product is
#      still exactly that entry takes it as the base instead of a git version (the first call passed both gates, so the product is
#      the working sources' build).
#      Gate 1 runs as usual; the first call of a command always runs both gates in full.
# Build: the family goes through pack_html's own steps (pack_ship, pack_share, pack_file); pack_verify checks just these ships.
#   A family member whose own and whose base's .vxk fingerprint and ship-list row equal the product's must come out byte-identical
#   to its current ship file (e.g. the variant changed, the base did not), otherwise refuse.
#   The entry is rebuilt with code_html from the working sources (template ship tags per config, ship list with the new hashes).
#   Everything is computed and verified before anything is written (ship files, entry); then act_build's tail:
#   flag-loop bake, thumbnails, srccheck, show-LOD and anchor notes.
def ship_family(ships, sid):
    """Variant family: ids of every ship linked to sid through variant_of (bases, variants, variants of variants…)."""
    byid, fam, todo = {s['id']: s for s in ships}, set(), [sid]
    while todo:
        x = todo.pop()
        if x in fam or x not in byid:
            continue
        fam.add(x)
        todo += [byid[x]['variant_of']] if byid[x].get('variant_of') else []
        todo += [s['id'] for s in ships if s.get('variant_of') == x]
    return fam


def act_build_ship(sid, base=None, chain=None):
    """build --ship: rebuild this ship's (and its variant family's) ship files, swap those entries in the entry's ship list and
    rebuild the entry from the working sources; see the block above. chain: shared by the build --ship calls of one command."""
    cfg = load()
    E = validate(cfg)
    if E:
        raise Fail('設定不合法，不建置：\n' + '\n'.join('  ✗ ' + e for e in E))
    if not any(s['id'] == sid for s in cfg['ships']):
        raise Fail('沒有代號 %s 的船' % sid)
    why = atlas_stale()                                         # same as act_build
    if why:
        raise Fail('✗ 海戰圖示的圖集過期（%s）⇒ 先 python -I admin.py atlas，再建置' % '；'.join(why))
    full = ' ⇒ 要整份建置：在有 VoxelKit/_cache 的機器 python -I src/admin.py build'
    fam = ship_family(cfg['ships'], sid)
    FS = [s for s in cfg['ships'] if s['id'] in fam]
    names = '、'.join(s['id'] for s in FS)
    L = lock_load()
    for s in FS:
        p = os.path.join(CACHE, s['vxk'])
        if not os.path.exists(p):
            raise Fail('%s：_cache 沒有這艘 ⇒ 只建 %s 要 %s 的 .vxk 都在（改裝船家族一起建）；python -I admin.py cache 或 reimport --id %s' % (s['vxk'], sid, names, s['id']))
        have_fp = file_fp(p)
        if have_fp != L.get(s['vxk']):
            raise Fail('%s：_cache %s 跟指紋 %s 不同 ⇒ 不建（會把船換成別的版本）。\n'
                       '  要用 _cache 現在這份 ⇒ python -I admin.py relock --id %s；要雕刻作品的最新版 ⇒ python -I admin.py reimport --id %s'
                       % (s['vxk'], have_fp[:12], (L.get(s['vxk']) or '（沒有）')[:12], s['id'], s['id']))
    html0 = open(OUT, encoding='utf-8', newline='').read()
    m, idx, have = SHIPS_TAG_RX.search(html0), ships_index(html0), src_of(html0)
    if not m or not idx:
        raise Fail('成品不是拆檔的（沒有船清單 #%s）⇒ --ship 只換得了拆檔成品的船檔' % SHIPS_EL)
    if not have:
        raise Fail('成品沒有來源清單 ⇒ 不知道它是照哪一版建的' + full)
    fel = {s['el'] for s in FS}
    rest = [s['el'] for s in cfg['ships'] if s['id'] not in fam]
    if [el for el in idx if el not in fel] != rest:
        raise Fail('%s 以外的船（%s）跟成品的船清單（%s）不一樣 ⇒ 只建一艘只能換、加 %s%s' % (names, '、'.join(rest), '、'.join(el for el in idx if el not in fel), names, full))
    for el in rest:
        ship_data(html0, el)                                    # file present and matching its hash, else Fail
    have_sc = has_split_cfg(html0)
    want = src_manifest(work_read, split_cfg=True)
    vx = lambda F: {posixpath.basename(k): v for k, v in F.items() if k.endswith('.vxk')}
    hv, wv, fv = vx(have['files']), vx(want['files']), {s['vxk'] for s in FS}
    bad = sorted(k for k in set(hv) | set(wv) if hv.get(k) != wv.get(k) and k not in fv)
    if bad:
        raise Fail('%s 以外的船 .vxk 的指紋跟成品記的不一樣（%s）⇒ 那幾艘也變了%s' % (names, '、'.join(bad), full))
    prior = bool(chain) and chain.get('html') == html0          # the product is what the previous call of this command wrote
    if prior:
        rev, sig0 = '這個指令上一次 build --ship 寫的成品', chain['sig']
    else:
        rev = code_base(have['fp'], base, split_cfg=have_sc)
        if not rev:
            raise Fail('成品的來源指紋 %s 對不到 %s 的來源 ⇒ 用 --base <版> 指定成品是照哪一版建的；'
                       '成品是上一次 build --ship 照工作區建的、還沒提交 ⇒ 先提交那次的成品和設定（index.html、ships/、src/），再建下一艘' % (have['fp'], base or 'HEAD／MERGE_HEAD'))
        r = GitRead(rev + ':')
    try:
        if not prior:
            sig0 = ship_sig(src_cfg(r)[0])
        if [x for x in sig0 if x[0] not in fam] != [x for x in ship_sig(cfg) if x[0] not in fam]:
            raise Fail('%s 以外的船（代號、標籤、.vxk、改裝船的原船）跟 %s 不一樣%s' % (names, rev, full))
        h0 = html0 if prior else code_html(r, m.group(0) + '\n', split_cfg=have_sc)[0]
    finally:
        if not prior:
            r.close()
    if h0 != html0:
        i = next((k for k in range(min(len(h0), len(html0))) if h0[k] != html0[k]), min(len(h0), len(html0)))
        raise Fail('照 %s 的來源走同一條路重做，跟現在的成品不一樣（第 %d 行起）⇒ 建置程式改過、或成品不是這樣建的%s' % (rev, html0.count('\n', 0, i) + 1, full))
    log = bundle_names_check() + owner_check() + act_shell_layers(gate=True) + act_page_layers(gate=True)
    log.append('✓ 要建的：%s（改裝船家族）的 .vxk 都在 _cache、跟指紋對得上' % names)
    log.append('✓ 其他船沒變：%d 艘的標籤、.vxk 指紋、改裝船的原船都跟 %s 一樣，船檔都在、雜湊對得上' % (len(rest), rev))
    log.append('✓ 成品是%s（那次兩道關都過了、照工作區的來源寫的）⇒ 照它接著建' % rev if prior else
               '✓ 照 %s 的來源走同一條路重做 ⇒ 跟現在的成品逐位元組相同（這個做法 ＝ 正式建置）' % rev)
    items = [pack_ship(zlib.decompress(open(os.path.join(CACHE, s['vxk']), 'rb').read(), -15), s['el'], cfg['ships']) for s in FS]
    pack_share(items)
    files, new = {}, {}
    for it in items:
        new[it['el']], files[ship_file(it['el'])] = pack_file(it)
    sig0, sig1, byid = {x[0]: x for x in sig0}, {x[0]: x for x in ship_sig(cfg)}, {s['id']: s for s in cfg['ships']}
    same = lambda s: s['el'] in idx and sig0.get(s['id']) == sig1[s['id']] and hv.get(s['vxk']) == wv.get(s['vxk'])
    for s in FS:
        if same(s) and (not s.get('variant_of') or same(byid[s['variant_of']])) and new[s['el']] != idx[s['el']]:
            raise Fail('%s 跟它的原船都跟成品一樣，重做出來的船檔卻不一樣（%s → %s）⇒ 船檔的做法改過、或 _cache 那份跟建置時那份只差在指紋不算的地方（匯出時間、JSON 鍵的順序：換機器重新匯出）%s'
                       % (s['id'], idx[s['el']], new[s['el']], full))
    index = {s['el']: new[s['el']] if s['id'] in fam else idx[s['el']] for s in cfg['ships']}
    h1, M1 = code_html(work_read, '<script type="application/json" id="%s">%s</script>\n' % (SHIPS_EL, json.dumps(index, separators=(',', ':'))), log, split_cfg=True)
    nv, E = pack_verify(h1, lambda rel: files[rel].encode('utf-8') if rel in files else work_read(rel), fam)
    if E:
        raise Fail('壓縮版還原出來跟 _cache 原檔對不上（什麼都沒寫）：\n' + '\n'.join('  ✗ ' + e for e in E[:12]))
    log.append('✓ 還原驗算：%d 艘、%d 份網格的三角形跟 _cache 原檔逐個相同，格子、繩、帆一位元組不差' % (len(FS), nv))
    wrote = []
    for s in FS:
        f = ship_file(s['el'])
        if work_read(f) != files[f].encode('utf-8'):
            with open(os.path.join(ROOT, *f.split('/')), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(files[f])
            wrote.append(f)
        log.append('  %s：%s' % (f, '新的 %s' % new[s['el']] if s['el'] not in idx else '照舊 %s' % new[s['el']] if new[s['el']] == idx[s['el']] else '%s → %s' % (idx[s['el']], new[s['el']])))
    if h1 == html0:
        log.append('· 入口不用換（船清單、來源都跟 %s 一樣）' % rev)
    else:
        with open(OUT, 'w', encoding='utf-8', newline='') as f:
            f.write(h1)
        log.append('✓ 入口 index.html 換了（來源指紋 %s → %s）' % (have['fp'], M1['fp']))
    if src_cfg(work_read)[2] is not None:
        sc_changed, sc_fp = ships_cfg_write(work_read)
        log.append('%s %s（指紋 %s）' % ('✓ 更新' if sc_changed else '· 未變', SHIPS_CFG_REL, sc_fp))
    log.append('✓ 只建 %s：寫了船檔 %d 個（%s）；其他 %d 艘的船檔照舊' % (names, len(wrote), '、'.join(wrote) or '都跟原本一樣', len(rest)))
    log += flagloop_ensure() + thumbs_finish() + act_srccheck()
    if chain is not None:                                       # after the tail: thumbs_finish may rewrite the entry (from the working sources too)
        chain.update(html=open(OUT, encoding='utf-8', newline='').read(), sig=ship_sig(cfg))
    return log + showlod_note(cfg) + anc_note(cfg)


# ───────────────────────── 每艘一個檔的搬移（split-ships；FAR-85，一次性） ─────────────────────────
def act_split_ships(build=True):
    """FAR-85 以前的設定 ⇒ 每艘一個檔：game.json 的 ships、ship_cards.json、vxk_lock.json 搬進 config/ships/<代號>.json（order 照現在的順序 10、20、30…），
    template.html 船標籤那一段清空，兩個檔刪掉。組回來內嵌的 game.json、卡片、template 要跟搬以前逐位元組相同才搬（不然擋下、什麼都不寫）。
    之後 build --code：成品只有來源清單換成新的檔。"""
    base = json.loads(work_read(CFG_REL).decode('utf-8'))
    if 'ships' not in base:
        raise Fail('已經是每艘一個檔了（game.json 沒有 ships）')
    E = validate(base)
    if E:
        raise Fail('設定不合法，不搬：\n' + '\n'.join('  ✗ ' + e for e in E))
    lock = json.loads((work_read(LOCK_REL) or b'{}').decode('utf-8'))
    cb = work_read(CARDS_REL)
    cards = (json.loads(cb.decode('utf-8')).get('ships') or {}) if cb is not None else {}
    ships = base['ships']
    extra = sorted(set(lock) - {s['vxk'] for s in ships}) + sorted(set(cards) - {s['id'] for s in ships})
    if extra:
        raise Fail('vxk_lock.json／ship_cards.json 有船隻清單沒有的（%s）⇒ 搬了就不見了，先整理再搬' % '、'.join(extra))
    t = open(TPL, encoding='utf-8').read()
    if tpl_fill(t, base) != t:
        raise Fail('template.html 的船標籤跟船隻清單不一致 ⇒ 先照舊的做法建置一次（會照設定改寫）、提交，再搬')
    R = {}
    for i, s in enumerate(ships):
        R[s['id']] = r = {'order': 10 * (i + 1), 'ship': s}
        if s['id'] in cards:
            r['card'] = cards[s['id']]
        if lock.get(s['vxk']):
            r['lock'] = lock[s['vxk']]
    rest = {k: v for k, v in base.items() if k != 'ships'}
    lf = lambda b: b.replace(b'\r\n', b'\n')
    if (dumps(cfg_join(rest, R)) + '\n').encode('utf-8') != lf(work_read(CFG_REL)):
        raise Fail('接回去的 game.json 跟現在這份不是同樣的位元組（排版不是 admin.py 寫的、或 ships 不在 %s 後面）⇒ 先 python -I src/admin.py fmt、建置、提交，再搬' % SHIPS_AT)
    ct = cards_text(base, cards)
    if cb is not None and (ct or '').encode('utf-8') != lf(cb):
        raise Fail('組出來的 ship_cards.json 跟現在這份不是同樣的位元組 ⇒ 先用 FAR-85 以前的 admin.py 跑一次 shipcheck（照它的寫法重寫）、建置、提交，再搬')
    a, b = t.find(SHIPS_A) + len(SHIPS_A), t.find(SHIPS_B)
    os.makedirs(SHIPS_D, exist_ok=True)
    for sid, r in R.items():
        write_text(os.path.join(SHIPS_D, sid + '.json'), rec_text(r))
    write_text(CFG_P, dumps(rest) + '\n')
    write_text(TPL, t[:a] + t[b:])
    for p in (LOCK_REL, CARDS_REL):
        f = os.path.join(ROOT, *p.split('/'))
        if os.path.exists(f):
            os.remove(f)
    log = ['✓ 每艘一個檔：%d 艘 ⇒ config/ships/<代號>.json（order 10～%d；卡片 %d 張、指紋 %d 個）；game.json 拿掉 ships、template.html 的船標籤清空、ship_cards.json 和 vxk_lock.json 刪掉'
           % (len(R), 10 * len(R), sum('card' in r for r in R.values()), sum('lock' in r for r in R.values()))]
    if build:
        log += act_build_code()
    return log + ['提交：git add -A -- src/config src/template.html index.html']


# ───────────────────────── 合併後重建產物（remerge；FAR-85） ─────────────────────────
# git merge 有衝突時：設定、程式這些來源由人解；產生的檔（入口 index.html、ships/ 的船檔、anchor.js、showlod.js、選船縮圖）不用手解 ⇒ 跑 remerge。
# 只用兩邊（HEAD、MERGE_HEAD）已經建好的產物，不用 _cache、不用 Chrome：
#   · 船檔：每艘照合併後的指紋（config/ships/<代號>.json 的 lock；改裝船連原船）與船隻清單那一列（代號、標籤、.vxk、原船），
#     取「成品記的指紋與清單那一列都對得上」的那一邊的船檔。兩邊都對不上（兩邊都改了這艘）、兩邊都對得上卻不一樣 ⇒ 擋下（要有 _cache 的機器 build --ship）。
#   · anchor.js、showlod.js：一型一筆、每筆記著那一型的指紋 ⇒ 照型合，取指紋對得上的那一筆，不用重烘（兩邊都對不上 ⇒ 留 HEAD 那一筆，跟合併前一樣要重烘）。
#   · 選船縮圖（有衝突才動）：shipthumbs.py --merge 拿兩邊圖集裡跟船檔對得上的格重排一張（兩邊都沒有 ⇒ 跟合併前一樣是舊的，最後一行會列）。
#   · 入口：照合併後的來源走 build --code 同一條路（code_html），船清單換成挑好的船檔。
#   · 一邊還是 FAR-85 以前的格式（ships 在 game.json 裡）⇒ 先把那一邊跟合併基底比改了什麼搬進每艘一個檔（port_old）；兩邊改到同一艘、同一個設定鍵 ⇒ 擋下。
# 全部先算好、照 srccheck 同一套驗過（對還沒寫的那一份）才寫；擋下 ⇒ 什麼都不寫。寫完：循環布的預烘、srccheck，列出要 git add 的檔。
REMERGE_FIXED = ('index.html', 'src/art/ships/thumbs.json', 'src/art/ships/atlas.png')
BAKED = ('flagloop.js', 'showlod.js', 'anchor.js', 'ships_cfg.js')


def gen_path(p):
    return p in REMERGE_FIXED or (p.startswith('ships/') and p.endswith('.js'))


def git_z(*a):
    p = subprocess.run(['git'] + list(a), cwd=ROOT, capture_output=True)
    if p.returncode:
        raise Fail('git %s 失敗：%s' % (a[0], p.stderr.decode('utf-8', 'replace').strip()))
    return p.stdout.decode('utf-8')


def unmerged():
    """合併中還沒解的檔 ⇒ { 路徑: 有哪幾個 stage }（2 ＝ HEAD、3 ＝ MERGE_HEAD；少一個 ＝ 一邊刪了、一邊改了）。"""
    U = {}
    for e in git_z('ls-files', '-u', '-z').split('\0'):
        if e:
            info, p = e.split('\t', 1)
            U.setdefault(p, set()).add(int(info.split()[2]))
    return U


def tpl_strip(b):
    t = b.decode('utf-8').replace('\r\n', '\n')
    return t[:t.find(SHIPS_A) + len(SHIPS_A)] + t[t.find(SHIPS_B):]


def port_old(o, n, sides, S):
    """o 那一邊還是 FAR-85 以前的格式：它跟合併基底比改了什麼（船、卡片、指紋、game.json 的其他鍵、template）⇒ 搬進 n 那一邊的每艘一個檔。
    回 (要換掉的檔, 處理掉的路徑, 讀數)；兩邊改到同一艘、同一個鍵 ⇒ Fail。"""
    rb = GitRead(git_z('merge-base', 'HEAD', 'MERGE_HEAD').strip() + ':')
    try:
        cB, lB, RB = src_cfg(rb)
        kB = json.loads((rb(CARDS_REL) or b'{}').decode('utf-8')).get('ships') or {}
        tB = rb('src/template.html')
    finally:
        rb.close()
    if RB is not None:
        raise Fail('合併基底已經是每艘一個檔，%s 卻是以前的格式 ⇒ 認不得，手解' % o)
    cO, lO, _ = S[o]
    kO = json.loads((sides[o](CARDS_REL) or b'{}').decode('utf-8')).get('ships') or {}
    RN = S[n][2]
    sB, sO = {s['id']: s for s in cB['ships']}, {s['id']: s for s in cO['ships']}
    one = lambda s, K, L: None if s is None else (s, K.get(s['id']), L.get(s['vxk']))
    R, bad, mx, log = {k: dict(v) for k, v in RN.items()}, [], max([r['order'] for r in RN.values()] or [0]), []
    for k in [s['id'] for s in cO['ships']] + [k for k in sB if k not in sO]:
        vB, vO = one(sB.get(k), kB, lB), one(sO.get(k), kO, lO)
        rN = RN.get(k)
        vN = None if rN is None else (rN['ship'], rN.get('card'), rN.get('lock'))
        if vO == vB or vO == vN:
            continue
        if vN != vB:
            bad.append('船 %s：兩邊都改了' % k)
            continue
        if vO is None:
            R.pop(k, None)
            log.append('  %s 那邊拿掉了 %s' % (o, k))
            continue
        r = R.setdefault(k, {})
        if 'order' not in r:
            mx += 10
            r['order'] = mx
        r['ship'] = vO[0]
        for key, v in (('card', vO[1]), ('lock', vO[2])):
            if v is None:
                r.pop(key, None)
            else:
                r[key] = v
        log.append('  %s 那邊%s %s' % (o, '加了' if vB is None else '改了', k))
    miss = object()
    rB, rO = {k: v for k, v in cB.items() if k != 'ships'}, {k: v for k, v in cO.items() if k != 'ships'}
    rN = json.loads(sides[n](CFG_REL).decode('utf-8'))
    rest = {}
    for k in list(rN) + [k for k in rO if k not in rN]:
        b, x, y = rB.get(k, miss), rO.get(k, miss), rN.get(k, miss)
        v = y if x == b or x == y else x if y == b else None
        if v is None:
            bad.append('game.json 的 %s：兩邊都改了' % k)
        elif v is not miss:
            rest[k] = v
    t = work_read('src/template.html')
    if t is not None and not re.search(rb'^(<{7}|>{7}) ', t, re.M):
        tpl = tpl_strip(t)                                     # git 合好了 ⇒ 照它，只清掉船標籤那一段
    else:
        tb, to, tn = tpl_strip(tB), tpl_strip(sides[o]('src/template.html')), tpl_strip(sides[n]('src/template.html'))
        tpl = tn if to in (tb, tn) else to if tn == tb else None
        if tpl is None:
            bad.append('template.html：船標籤以外兩邊都改了 ⇒ 手解（船標籤那一段留空）')
    if bad:
        raise Fail('%s 還是 FAR-85 以前的格式，它的改動搬不進每艘一個檔：\n' % o + '\n'.join('  ✗ ' + x for x in bad))
    over = {CFG_REL: (dumps(rest) + '\n').encode('utf-8'), LOCK_REL: None, CARDS_REL: None, 'src/template.html': tpl.encode('utf-8')}
    for k in set(RN) | set(R):
        over['%s/%s.json' % (SHIPS_REL, k)] = rec_text(R[k]).encode('utf-8') if k in R else None
    return over, set(over), ['%s 是 FAR-85 以前的格式 ⇒ 它的改動搬進每艘一個檔（跟合併基底比）：' % o] + (log or ['  （船沒有改）'])


def remerge_run():
    if run(['git', 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], cwd=ROOT)[0]:
        raise Fail('不在合併中（沒有 MERGE_HEAD）⇒ remerge 只在 git merge 有衝突、還沒提交的時候用')
    sides = {rev: GitRead(rev + ':') for rev in ('HEAD', 'MERGE_HEAD')}
    try:
        return remerge(sides)
    finally:
        for r in sides.values():
            r.close()


def act_remerge():
    log, add = remerge_run()
    return log + ['下一步：看過沒問題 ⇒ git add -A -- %s，再 git commit' % ' '.join(add)]


def act_merge_driver_shipcfg(base_p, ours_p, theirs_p):
    """Git custom merge driver (%O %A %B)：逐船三路合併 ships/ships_cfg.js；不同船各改各的自動合併，同一艘衝突才退回 exit 1。"""
    parsed = []
    for label, p in (('base', base_p), ('ours', ours_p), ('theirs', theirs_p)):
        try:
            raw = open(p, 'rb').read()
        except OSError as e:
            sys.stderr.write('✗ merge-driver-shipcfg 讀不到 %s（%s）：%s\n' % (label, p, e))
            return 1
        obj = ships_cfg_parse(raw)
        if obj is None:
            sys.stderr.write('✗ merge-driver-shipcfg：%s 不是拆檔格式 BS_SHIPS_CFG（退回一般衝突交給 remerge）\n' % label)
            return 1
        parsed.append(obj)
    o, a, b = parsed
    recO, recA, recB = o['records'], a['records'], b['records']
    fO, fA, fB = o['src']['files'], a['src']['files'], b['src']['files']
    sids = sorted(set(recO) | set(recA) | set(recB) | {posixpath.basename(k)[:-5] for k in set(fO) | set(fA) | set(fB) if k.endswith('.json')})
    out_rec, out_files, conflicts = {}, {}, []
    for sid in sids:
        fp_key = '%s/%s.json' % (SHIPS_REL, sid)
        vO = (recO.get(sid), fO.get(fp_key))
        vA = (recA.get(sid), fA.get(fp_key))
        vB = (recB.get(sid), fB.get(fp_key))
        if vA == vB:
            pick = vA
        elif vA == vO:
            pick = vB
        elif vB == vO:
            pick = vA
        else:
            conflicts.append(sid)
            continue
        if pick[0] is not None:
            out_rec[sid] = pick[0]
        if pick[1] is not None:
            out_files[fp_key] = pick[1]
    if conflicts:
        sys.stderr.write('✗ ships/ships_cfg.js 衝突（兩邊都改了同一艘：%s）\n' % '、'.join(conflicts))
        return 1
    fp = sha1_bytes('\n'.join('%s %s' % (k, out_files[k]) for k in sorted(out_files)).encode('utf-8'))[:16]
    text = ships_cfg_render(out_rec, {'fp': fp, 'files': out_files})
    with open(ours_p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    return 0


def act_merge(ref, no_ff=False):
    """merge <ref>：執行 git merge --no-commit；若只有產物衝突（index.html／ships/*.js／縮圖）自動跑 remerge 並具名 stage。"""
    if run(['git', 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], cwd=ROOT)[0] == 0:
        raise Fail('已經在合併中（有 MERGE_HEAD）⇒ 解完來源跑 python -I src/admin.py remerge，或 git merge --abort')
    code, staged = run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT)
    if code != 0:
        raise Fail('git diff --cached 失敗：' + staged.strip())
    if staged.strip():
        raise Fail('暫存區已有尚未提交的變更 ⇒ 請先清空或提交再 merge：\n' + staged.strip())
    cmd = ['git', 'merge', '--no-commit'] + (['--no-ff'] if no_ff else []) + [ref]
    m_code, m_out = run(cmd, cwd=ROOT)
    in_merge = (run(['git', 'rev-parse', '-q', '--verify', 'MERGE_HEAD'], cwd=ROOT)[0] == 0)
    log = [l for l in m_out.strip().splitlines() if l.strip()]
    if m_code == 0:
        good, out = src_check_one(work_read, '合併後')
        if good:
            tail = '下一步：確認無誤後提交（git commit / senate cmd commit）' if in_merge else '✓ 已快轉完成（無需再 commit）'
            return log + out + [tail]
        if not in_merge:
            raise Fail('\n'.join(log + out))
        r_log, add = remerge_run()
        for p in add:
            sc, so = run(['git', 'add', '-A', '--', p], cwd=ROOT)
            if sc != 0:
                raise Fail('git add %s 失敗：%s' % (p, so.strip()))
        return log + r_log + ['✓ 已自動更新並 stage：%s' % '、'.join(add), '下一步：確認無誤後提交（git commit / senate cmd commit）']
    U = unmerged()
    if not in_merge or not U:
        raise Fail('git merge 失敗（exit %d）：\n%s' % (m_code, m_out.strip()))
    src_u = [p for p in sorted(U) if not gen_path(p)]
    if src_u:
        raise Fail('下列來源檔有衝突，請先手解後再跑 python -I src/admin.py remerge：\n' + '\n'.join('  ✗ ' + p for p in src_u))
    r_log, add = remerge_run()
    for p in add:
        sc, so = run(['git', 'add', '-A', '--', p], cwd=ROOT)
        if sc != 0:
            raise Fail('git add %s 失敗：%s' % (p, so.strip()))
    return log + r_log + ['✓ 產物衝突已自動重建並 stage：%s' % '、'.join(add), '下一步：確認無誤後提交（git commit / senate cmd commit）']


def remerge(sides):
    import tempfile
    U, log = unmerged(), []
    S = {rev: src_cfg(r) for rev, r in sides.items()}
    old = [rev for rev in S if S[rev][2] is None]
    over, done = {}, set()
    if len(old) == 2:
        raise Fail('兩邊都還是 FAR-85 以前的格式 ⇒ 照以前的做法：設定手解、python -I src/admin.py build')
    if old:
        over, done, L = port_old(old[0], next(rev for rev in S if rev not in old), sides, S)
        log += L
    bad = []
    for p, st in sorted(U.items()):
        if gen_path(p) or p in done:
            continue
        sid = p[len(SHIPS_REL) + 1:-5] if p.startswith(SHIPS_REL + '/') and p.endswith('.json') else None
        why = '（%s：兩邊都改了這艘的設定或指紋 ⇒ 挑一邊或手解；兩邊都重新匯入過 ⇒ 解完在有 _cache 的機器 build --ship %s）' % (sid, sid) if sid else ''
        if st != {1, 2, 3} and st != {2, 3}:
            bad.append('%s：一邊刪了、一邊改了 ⇒ git add（留）或 git rm（刪）決定%s' % (p, why))
        elif re.search(rb'^(<{7}|>{7}) ', work_read(p) or b'', re.M):
            bad.append(p + why)
    if bad:
        raise Fail('這幾個來源還有衝突，先解完再 remerge（產生的檔不用解）：\n' + '\n'.join('  ✗ ' + x for x in bad))
    R = Overlay(work_read, over)
    cfg, lock, _ = src_cfg(R)
    E = validate(cfg)
    if E:
        raise Fail('合併後的設定不合法：\n' + '\n'.join('  ✗ ' + e for e in E))
    why = atlas_stale()
    if why:
        raise Fail('✗ 海戰圖示的圖集過期（%s）⇒ 先 python -I src/admin.py atlas，再 remerge' % '；'.join(why))
    log += bundle_names_check() + owner_check() + act_shell_layers(gate=True) + act_page_layers(gate=True)
    side = {}
    for rev, r in sides.items():
        html = (r('index.html') or b'').decode('utf-8')
        side[rev] = {'r': r, 'html': html, 'idx': ships_index(html), 'files': (src_of(html) or {}).get('files') or {},
                     'sig': {x[0]: x for x in ship_sig(S[rev][0])}}
        if not side[rev]['idx']:
            raise Fail('%s 的成品不是拆檔的（沒有船清單）⇒ 照以前的做法：整份建置' % rev)
    sig, byid = {x[0]: x for x in ship_sig(cfg)}, {s['id']: s for s in cfg['ships']}
    lk = lambda vxk: 'lock ' + (lock.get(vxk) or '（沒有指紋）')[:14]
    files, index, bad, took = {}, {}, [], {'HEAD': 0, 'MERGE_HEAD': 0}
    for s in cfg['ships']:
        need = [s] + ([byid[s['variant_of']]] if s.get('variant_of') in byid else [])
        got = {}
        for rev, d in side.items():
            h = d['idx'].get(s['el'])
            if not h or any(d['files'].get('VoxelKit/_cache/' + x['vxk']) != lk(x['vxk']) or d['sig'].get(x['id']) != sig[x['id']] for x in need):
                continue
            try:
                ship_data(d['html'], s['el'], d['r'])                      # 檔在、內容跟雜湊對得上
            except Fail:
                continue
            got[rev] = (h, d['r'](ship_file(s['el'])))
        if not got:
            bad.append('%s：兩邊的船檔都不是照合併後的指紋與船隻清單建的（兩邊都改了這艘？）⇒ 在有 _cache 的機器 python -I src/admin.py build --ship %s' % (s['id'], s['id']))
        elif len({h for h, _ in got.values()}) > 1:
            bad.append('%s：兩邊的船檔都對得上指紋，內容卻不一樣（船檔的做法改過？）⇒ 在有 _cache 的機器 python -I src/admin.py build --ship %s' % (s['id'], s['id']))
        else:
            rev = next(iter(got))
            index[s['el']], files[ship_file(s['el'])] = got[rev]
            if len(got) == 1:
                took[rev] += 1
    if bad:
        raise Fail('船檔接不回來（什麼都沒寫）：\n' + '\n'.join('  ✗ ' + x for x in bad))
    log.append('✓ 船檔：%d 艘，只有一邊對得上的取那一邊（HEAD %d 艘、MERGE_HEAD %d 艘），其他兩邊一樣' % (len(index), took['HEAD'], took['MERGE_HEAD']))
    for f in work_ls('ships'):
        if f.endswith('.js') and f not in BAKED and 'ships/' + f not in files:
            files['ships/' + f] = None                              # 船隻清單拿掉的船（同 ships_sync）
    if 'ships/flagloop.js' in U:
        files['ships/flagloop.js'] = sides['HEAD']('ships/flagloop.js')   # 寫完 flagloop_ensure 照合併後的程式重烘（指紋一樣 ⇒ 不動）
    for name, var, head, want in (('ships/anchor.js', 'BS_ANCHOR', ANCHOR_HEAD, anc_want(cfg, lock)), ('ships/showlod.js', 'BS_SHOWLOD', SHOWLOD_HEAD, showlod_want(cfg, lock))):
        B = {rev: baked_parse((d['r'](name) or b'').decode('utf-8'), var) for rev, d in side.items()}
        out = {}
        for k in sorted(set(B['HEAD']) | set(B['MERGE_HEAD'])):
            hit = [B[rev][k] for rev in B if k in B[rev] and B[rev][k].get('fp') == want.get(k)]
            out[k] = hit[0] if hit else B['HEAD'].get(k) or B['MERGE_HEAD'][k]
        files[name] = baked_text(head, out).encode('utf-8')
        miss = sorted(k for k in want if (out.get(k) or {}).get('fp') != want[k])
        log.append('✓ %s：照型合了 %d 型%s' % (name, len(out), '；⚠ %s 兩邊都跟指紋對不上（合併前就是）' % '、'.join(miss) if miss else '，都對得上指紋'))
    TH = [p for p in REMERGE_FIXED[1:] if p in U]
    if TH:
        sha = lambda b: hashlib.sha256(b.replace(b'\r\n', b'\n')).hexdigest()
        want = {'renderer': sha(R('src/js/05_thumb.js')), 'ships': {s['id']: sha(files[ship_file(s['el'])]) for s in cfg['ships']}}
        with tempfile.TemporaryDirectory() as td:
            args = []
            for rev, d in side.items():
                os.makedirs(os.path.join(td, rev))
                for p in REMERGE_FIXED[1:]:
                    b = d['r'](p)
                    if b is not None:
                        open(os.path.join(td, rev, posixpath.basename(p)), 'wb').write(b)
                args += ['--from', os.path.join(td, rev)]
            json.dump(want, open(os.path.join(td, 'want.json'), 'w', encoding='utf-8'))
            code, out = run([sys.executable, '-I', os.path.join(HERE, 'shipthumbs.py'), '--merge', os.path.join(td, 'out'), '--want', os.path.join(td, 'want.json')] + args)
            if code:
                raise Fail('選船縮圖合不起來（什麼都沒寫）：\n' + out.strip())
            for p in REMERGE_FIXED[1:]:
                files[p] = open(os.path.join(td, 'out', posixpath.basename(p)), 'rb').read()
        log += ['✓ 選船縮圖：兩邊圖集裡跟船檔對得上的格重排一張'] + ['  ' + l for l in out.strip().splitlines()]
    files[SHIPS_CFG_REL] = ships_cfg_text(R).encode('utf-8')
    over.update(files)
    tag = '<script type="application/json" id="%s">%s</script>\n' % (SHIPS_EL, json.dumps(index, separators=(',', ':')))
    h1, M1 = code_html(Overlay(work_read, over), tag, log, split_cfg=True)
    over['index.html'] = h1.encode('utf-8')
    good, out = src_check_one(Overlay(work_read, over), '合併後（還沒寫）')
    if not good:
        raise Fail('\n'.join(out + ['（什麼都沒寫）']))
    log += out
    wrote = []
    for p, b in sorted(over.items()):
        f = os.path.join(ROOT, *p.split('/'))
        if b is None:
            if os.path.exists(f):
                os.remove(f)
                wrote.append(p)
        elif not os.path.exists(f) or open(f, 'rb').read() != b:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'wb') as fh:
                fh.write(b)
            wrote.append(p)
    log.append('✓ 寫了 %d 個檔（入口來源指紋 %s）' % (len(wrote), M1['fp']))
    fl0 = work_read('ships/flagloop.js')
    log += flagloop_ensure() + act_srccheck() + thumbs_note() + showlod_note(cfg) + anc_note(cfg)
    if work_read('ships/flagloop.js') != fl0:
        wrote.append('ships/flagloop.js')
    add = sorted(set(wrote) | set(p for p in U if gen_path(p) or p in done))
    return log, add


def flagloop_ensure():
    """循環布的預烘（TASK-1102；src/flagloop_bake.cjs）：js/11_rig_loop.js「烘」那一段的指紋跟 ships/flagloop.js 記的不一樣、或沒有檔 ⇒ 重烘（Node，約 40 秒）；一樣 ⇒ 跳過。
    沒有 node ⇒ 照舊（遊戲抓不到這個檔就自己在 Worker 烘）。"""
    node = shutil.which('node')
    if not node:
        return ['· 循環布的預烘：找不到 node ⇒ ships/flagloop.js 照舊（遊戲載不到就自己在 Worker 烘）']
    r = subprocess.run([node, os.path.join(HERE, 'flagloop_bake.cjs'), os.path.join(os.path.dirname(OUT), 'ships', 'flagloop.js')], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise Fail('循環布的預烘失敗（exit %d）：%s' % (r.returncode, (r.stdout + r.stderr).strip()[-400:]))
    return [l for l in r.stdout.strip().splitlines() if l.strip()]


# ───────────────────────── 船檔重切（reseg：船檔分段的切法改了、這台沒有 _cache；2026-10-20） ─────────────────────────
# 船檔裡就是建置時的原文（檔頭 JSON ＋ 格子），切法（ship_segments）只決定怎麼切 ⇒ 不用 _cache 也重切得了：
#   照入口清單讀每艘船檔（雜湊對得上才讀）⇒ 解回原文 ⇒ 檔頭 JSON 讀進來再寫回去要逐位元組相同（不然不保證切得跟建置一樣）⇒ ship_pieces 重切
#   ⇒ 新的一份解回來要跟原文逐位元組相同 ⇒ 才寫船檔、換入口清單上的雜湊（入口別的地方一個字都不動）；最後 srccheck。
# 重切的 ＝ 有 _cache 的機器整份建置會寫的：同一份檔頭與格子、同一支 ship_pieces（zlib 同一版 ⇒ 逐位元組相同）。
# 只換切法：解回來的原文不變 ⇒ 遊戲、build --code、srccheck 照舊；船的內容要變（匯入、metasync…）還是要整份建置。

def act_reseg():
    """reseg：船檔照現在的切法重切（見上面）。"""
    html = open(OUT, encoding='utf-8', newline='').read()
    m, idx = SHIPS_TAG_RX.search(html), ships_index(html)
    if not m or not idx:
        raise Fail('成品不是拆檔的（沒有船清單 #%s）⇒ 沒有船檔可以重切' % SHIPS_EL)
    files, new, log, n0, n1 = {}, {}, [], 0, 0
    for el, hx in idx.items():
        f = ship_file(el)
        raw = zlib.decompress(ship_data(html, el), -15)
        n = struct.unpack('<I', raw[4:8])[0] if raw[:4] == b'VXK1' and len(raw) >= 8 else -1
        if n < 0 or len(raw) < 8 + n:
            raise Fail('%s 解開不是 VXK1（或檔頭長度對不上）' % f)
        hb = raw[8:8 + n]
        h = json.loads(hb.decode('utf-8'))
        if _jb(h) != hb:
            raise Fail('%s 的檔頭 JSON 讀進來再寫回去跟原本不一樣 ⇒ 不保證切得跟建置一樣，不重切' % f)
        P = ship_pieces(h, raw[8 + n:])
        if zlib.decompress(b''.join(base64.b64decode(p) for p in P), -15) != raw:
            raise Fail('%s 重切後解回來跟原本不一樣（什麼都沒寫）' % f)
        new[el] = ship_hash(P)
        old = work_read(f)
        t = ship_text(el, P, new[el])
        n0, n1 = n0 + len(old), n1 + len(t)
        if new[el] != hx:
            files[f] = t
        log.append('  %s：%d → %d 段、%d → %d KB%s' % (el, old.count(b'\n') - 2, len(P), len(old) // 1024, len(t) // 1024, '' if new[el] != hx else '（本來就是這樣切，不動）'))
    if not files:
        return log + ['· %d 艘的船檔本來就是現在的切法 ⇒ 什麼都沒寫' % len(idx)]
    for f, t in files.items():
        with open(os.path.join(ROOT, *f.split('/')), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)
    with open(OUT, 'w', encoding='utf-8', newline='') as fh:
        fh.write(html[:m.start(1)] + json.dumps(new, separators=(',', ':')) + html[m.end(1):])
    log.append('✓ 重切 %d 艘（解回來跟原本逐位元組相同）：船檔合計 %.2f → %.2f MB；入口只換了船清單上的雜湊' % (len(files), n0 / 1048576, n1 / 1048576))
    return log + act_srccheck()

# ───────────────────────── 壓縮版成品（預設；build --raw ＝ 原格式。Tim 2026-10-14，TASK-0583：雕刻作品與匯出的 .vxk 格式不變，匯進遊戲才壓縮） ─────────────────────────
# 量過（六艘、壓縮後）：格子合計約 0.87 MB，模型網格（砲、燈、舵輪…的三角形，header 的 rig.meshes）約 3.50 MB ⇒ 大頭是網格：
#   ① 同一份網格（同一門砲的模型）在幾艘船上各存一份 —— 161 種裡 55 種出現在兩艘以上 ⇒ 成品裡收成一個池子（<script id="vxk-meshes">），每艘只記編號；
#   ② 頂點逐角存（三角形的每一角一個頂點）⇒ 同一點只存一次、照順序存差值（整數 ×100：座標全是 0.01 的倍數，量過誤差 ≤ 4e-12）、三角形的索引也存差值。
#   兩招一起：網格 3.50 → 0.85 MB。格子、繩、帆照原樣。
# 只動成品裡內嵌的那一份：_cache 的 .vxk、指紋（config/ships 的 lock）不動；遊戲讀的時候還原（05_hull.js meshPool），三角形一個一個比過、對不上的那一份照原樣留在船裡。
# ⛔ 壓縮過的成品解不回原檔（cache 會擋）：_cache 掉了要 reimport。
#
# 拆檔（Tim 2026-10-20：「如果變成拆檔案呢(index.html變成入口)」；repo 變肥的分析見 src/REPO_SIZE.md）：
#   以前全部船共用一個池子（#vxk-meshes），照第一次出現的順序編號 ⇒ 加一個網格，池子整份重存、後面每艘船檔頭的編號跟著位移、整艘重存
#   （dev 主線 287 版：池子 46.7 MiB、沒換的船被連累 47.0 MiB，比真的換船的 37.2 MiB 還多）。
#   現在每艘船帶自己的池子（header.mpool ＝ {q, meshes}，編號只在這艘船裡）⇒ 一艘船的資料只跟它自己有關；
#   成品預設拆檔：入口 index.html 只留程式和一張清單 <script type="application/json" id="vxk-ships">{ 標籤: 雜湊 }</script>，
#   每艘一個檔 ships/<標籤>.js（內容 VoxelKit.ship("<標籤>",[段…],"<雜湊>")，見下面「船檔分段」）；遊戲要用才用 <script> 載（voxelkit.js embeddedBytes），網址帶 ?v=<雜湊> 擋舊快取。
#   雜湊 ＝ 內容的 sha1 前 10 碼，入口清單一份、船檔裡一份：載進來對不上 ⇒ 明說「不是同一次建置的」（舊的入口配上新的 ships/），不會悄悄混用。
#   ⛔ 檔名不帶雜湊：git 打包時照路徑最後十幾個字元把同一個檔的各版排在一起找差異 ⇒ 檔名每版都換，同一艘船的新舊版排不到一起、分段省下來的又吃回去。
#   build --single ＝ 照舊一個檔（船內嵌；封存、要單一檔案的地方用），--raw ＝ 原格式。
#   船檔分段（同一天量的：dev 主線 287 版、291 次船檔重存裡 206 次只有檔頭變了 —— meta、繩端綁定、id；格子很少動）：
#     一艘壓成一整條 ⇒ 改一欄也整艘重存（同一段歷史 107.9 MiB）；照結構切段、各自 base64 一行 ⇒ git 只存變了的那幾段（17.5 MiB）。
#     壓法：同一條 deflate 串流，段跟段之間 Z_FULL_FLUSH（清掉字典、對齊位元組 ⇒ 每段的壓縮位元組只看那一段；gzip --rsyncable 同一招）；
#     每段各自 base64（⛔ 整條一起 base64 ⇒ 前面一段長度一變，後面全部錯位）。讀的時候各段解 base64、接起來 ＝ 一條普通的 deflate-raw ⇒ inflate、parse 照舊。
#     細切（ship_segments；同一天晚上。第一版檔頭一欄一段、格子一段 ⇒ 繩改一個數，整個 rig.ropes 那段重存 60–90 KB；改一格，整個格子那段重存 60 KB）：
#       一段壓縮後約 SEG_T（4 KB）。檔頭頂層一欄一段、rig／mpool 一個子欄一段（同第一版）；再往下壓縮後超過 SEG_T 的才切（_vsegs）：
#         物件一欄一段、陣列幾個元素一組（自己就超過的元素自己成段、再往下切 ⇒ 網格池的大網格 v、t 各自幾千個數一組）。
#       格子（_gsegs）：塊的鍵一段、4096 位元組的塊幾塊一組；鏡射／改裝船的 diff 幾筆一組（索引差值、顏色各自一段）。
#       分組照內容定切點（_cuts；content-defined chunking，rsync、restic 同一招）：元素後面切不切只看它自己的鍵 —— 繩、模型、零件看名字，
#         數字陣列看連續三個數，塊看塊座標，diff 看格子索引 ⇒ 改了、插了一個，只動它那一組（頂多連帶隔壁一組）；照個數切的話插一條繩，後面每組都換。
#       大小用估的（壓縮等級 6，比 9 快五倍；只定切點，出貨照樣 9）；一組實際壓起來超過 2×SEG_T ⇒ 只在那一組裡再切。
#       量（餘燼號，每種改法隨機六處、git 打包後一版的平均）：見 src/REPO_SIZE.md §0。船檔合計比整條壓大 3.6%（第一版 3.4%）。
#     切法改了、這台沒有 _cache ⇒ reseg（從船檔自己解回原文重切、驗算；見「船檔重切」）。⛔ 切點、壓出來的位元組都跟 zlib 版本有關：換了 zlib 的實作，船檔整份換一次。
POOL_EL = 'vxk-meshes'                                       # 舊的共用池子（拆檔之前的成品才有；現在只拿來擋「已經壓過」）
POOL_Q = 100
SHIPS_EL = 'vxk-ships'                                       # 入口裡的船清單
SHIP_RX = r'(<script type="application/x-vxk" id="[^"]+">)([^<]*)(</script>)'
SHIP_NAME_RX = re.compile(r'^[A-Za-z0-9_-]+\.js$')
SEG_T = 4096                                                 # 細切：一段壓縮後的目標位元組
SEG_LV = 6                                                   # 估大小用的壓縮等級（只拿來定切點；出貨照樣 9）
SEG_BLK = 65536                                              # 估壓縮比：每這麼多位元組一塊各自壓


def _jb(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def _zn(b):
    """估：b 壓縮後幾位元組（等級 SEG_LV；只拿來定切點）。"""
    c = zlib.compressobj(SEG_LV, zlib.DEFLATED, -15)
    return len(c.compress(b)) + len(c.flush())


def _zr(parts):
    """估：一串 bytes 接起來、每 SEG_BLK 位元組一塊各自壓 ⇒ 壓縮後／壓縮前（一組只有幾 KB：整串一起壓的比例會低估一組的大小）。"""
    c = r = n = 0
    blk = []
    for p in parts:
        blk.append(p)
        n += len(p)
        if n >= SEG_BLK:
            c, r, blk, n = c + _zn(b''.join(blk)), r + n, [], 0
    if blk:
        c, r = c + _zn(b''.join(blk)), r + n
    return c / r if r else 1.0


def _cuts(keys, sizes, zs):
    """分組（照內容定切點）：元素 i 後面是切點 ⇔ crc32(鍵 i) < 大小 i／SEG_T（平均一組 SEG_T）；這組還不到 SEG_T/4 ⇒ 不切（太碎壓不好）。
    一組壓起來（zs(a, e) ＝ 第 a 到 e−1 個元素一段壓縮後的位元組）超過 2×SEG_T ⇒ 從組裡最像切點的地方（crc32／大小最小；一樣 ⇒ 靠中間）再切，切到不超過。
    切不切只看那個元素自己、再切只看那一組 ⇒ 改了、插了一個元素，只動它那一組（頂多連帶隔壁一組），後面的組不會跟著錯位。回傳每組的結尾（不含）。"""
    n = len(keys)
    q = [zlib.crc32(k) * SEG_T / (s * 4294967296) if s > 0 else math.inf for k, s in zip(keys, sizes)]   # < 1 ⇒ 切點
    P = [0.0]
    for s in sizes:
        P.append(P[-1] + s)
    ends, a = [], 0
    for i in range(n - 1):
        if q[i] < 1 and P[i + 1] - P[a] >= SEG_T / 4:
            ends.append(i + 1)
            a = i + 1
    out, a = [], 0
    for e in ends + [n]:
        st = [(a, e)]
        while st:
            x, y = st.pop()
            if y - x < 2 or zs(x, y) <= 2 * SEG_T:
                out.append(y)
                continue
            mid = (P[x] + P[y]) / 2
            m = min(range(x, y - 1), key=lambda i: (q[i], abs(P[i + 1] - mid)))
            st += [(m + 1, y), (x, m + 1)]
        a = e
    return out


def _ekey(x):
    """陣列元素的鍵（_cuts 只看它）：物件 ⇒ name／path／id（繩改了數字、換了綁定，鍵不變 ⇒ 切點不動）；
    沒有名字的物件（網格池的網格）⇒ 各欄的名字與長度（動了頂點，鍵不變）；其他 ⇒ 整個元素。"""
    if isinstance(x, dict):
        for k in ('name', 'path', 'id'):
            if isinstance(x.get(k), str):
                return x[k].encode('utf-8')
        return ';'.join('%s:%d' % (k, len(y)) if isinstance(y, (list, dict, str)) else k for k, y in x.items()).encode('utf-8')
    return _jb(x)


def _dsegs(d, sub):
    """物件一欄一段：sub(鍵, 值) 切好的段，第一段前面接 {"鍵": 或 ,"鍵":，最後一段後面接 }。"""
    out = []
    for j, (k, x) in enumerate(d.items()):
        s = sub(k, x)
        s[0] = (b'{' if j == 0 else b',') + _jb(k) + b':' + s[0]
        out += s
    out[-1] += b'}'
    return out


def _vsegs(v):
    """_jb(v) 切成段（接起來 ＝ _jb(v)）：壓縮後不到 SEG_T ⇒ 一段；物件 ⇒ 一欄一段（各欄再切）；
    陣列 ⇒ 幾個元素一組（_cuts；鍵：物件看名字、數字看連續三個數），自己就超過 SEG_T 的元素自己成段、往下切（網格池的大網格 ⇒ v、t 各自分組）。"""
    b = _jb(v)
    if len(b) <= SEG_T or _zn(b) <= SEG_T:
        return [b]
    if isinstance(v, dict):
        return _dsegs(v, lambda k, x: _vsegs(x))
    if not isinstance(v, list) or len(v) < 2:
        return [b]
    if all(type(x) in (int, float) for x in v):
        E = b[1:-1].split(b',')                              # 數字陣列：JSON 裡的逗號只當分隔
        K = [b','.join(E[max(0, i - 2):i + 1]) for i in range(len(E))]
        big = [False] * len(E)
    else:
        E = [_jb(x) for x in v]
        K = [_ekey(x) for x in v]
        big = [len(e) > SEG_T and _zn(e) > SEG_T for e in E]
    r = _zr(E)
    out, i = [], 0
    while i < len(E):
        if big[i]:
            out.append(_vsegs(v[i]))
            i += 1
            continue
        j = i
        while j < len(E) and not big[j]:
            j += 1
        a = i
        for e in _cuts(K[i:j], [(len(x) + 1) * r for x in E[i:j]], lambda x, y: _zn(b','.join(E[i + x:i + y]))):
            out.append([b','.join(E[a:i + e])])
            a = i + e
        i = j
    S = []
    for t, s in enumerate(out):
        s[0] = (b'[' if t == 0 else b',') + s[0]
        S += s
    S[-1] += b']'
    return S


def _segs(h):
    """檔頭切段：頂層一欄一段、rig／mpool 一個子欄一段（小欄常常單獨變：checksum、exported_at…）；再往下照 _vsegs。"""
    return _dsegs(h, lambda k, x: _dsegs(x, lambda k2, y: _vsegs(y)) if k in ('rig', 'mpool') and isinstance(x, dict) and x else _vsegs(x))


def _gsegs(h, grid):
    """格子那一段切段（接起來 ＝ grid）。格式照檔頭認：塊 ＝ 鍵 u16×3 × n ＋ 資料 4096 位元組 × n（鏡射 ⇒ 一半的塊、n ＝ nhalf）；
    鏡射、改裝船後面接 diff ＝ 索引差值 u32 × nd ＋ 顏色 u8 × nd（改裝船只有 diff）；長度對不上（不認得的格式）⇒ 整段一段。
    鍵一段；資料幾塊一組（_cuts：鍵 ＝ 塊座標，大小 ＝ 那塊各自壓的大小）；diff 幾筆一組（鍵 ＝ 格子的索引），差值、顏色照同一組切。"""
    V, M = h.get('variant'), h.get('mirror')
    nc, nd = (0, V['ndiff']) if V else (M['nhalf'], M['ndiff']) if M else (h.get('nchunks') or 0, 0)
    if len(grid) != nc * 4102 + nd * 5:
        return [grid]
    out = [grid[:nc * 6]]
    D = [grid[nc * 6 + i * 4096:nc * 6 + (i + 1) * 4096] for i in range(nc)]
    if D:
        al = [_zn(x) for x in D]
        r = _zr(D) * nc * 4096 / sum(al)                     # 各自壓的大小 ⇒ 換算成一組裡的大小
        a = 0
        for e in _cuts([grid[i * 6:i * 6 + 6] for i in range(nc)], [x * r for x in al], lambda x, y: _zn(b''.join(D[x:y]))):
            out.append(b''.join(D[a:e]))
            a = e
    if nd:
        p = nc * 4102
        dl, dc, at, K = grid[p:p + nd * 4], grid[p + nd * 4:], 0, []
        for d in struct.unpack('<%dI' % nd, dl):
            at += d
            K.append(struct.pack('<Q', at))
        E = _cuts(K, [(_zn(dl) + _zn(dc)) / nd] * nd, lambda x, y: max(_zn(dl[x * 4:y * 4]), _zn(dc[x:y])))
        for w, X in ((4, dl), (1, dc)):
            a = 0
            for e in E:
                out.append(X[a * w:e * w])
                a = e
    return [x for x in out if x]


def ship_segments(h, grid):
    """一艘船 ⇒ 段（bytes 的清單；接起來 ＝ b'VXK1' ＋ 檔頭長度 ＋ 檔頭 JSON ＋ 格子，跟以前整條壓的那一份原文一樣）。"""
    S = _segs(h)
    hb = b''.join(S)
    if hb != _jb(h):
        raise Fail('檔頭切段接回去跟原本不一樣（_segs）')
    G = _gsegs(h, grid)
    if b''.join(G) != grid:
        raise Fail('格子切段接回去跟原本不一樣（_gsegs）')
    S[0] = b'VXK1' + struct.pack('<I', len(hb)) + S[0]
    return S + G


def ship_pieces(h, grid):
    """段 ⇒ 每段壓縮後的 base64（同一條 deflate 串流，段之間 Z_FULL_FLUSH）。"""
    S = ship_segments(h, grid)
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return [base64.b64encode(c.compress(s) + c.flush(zlib.Z_FULL_FLUSH if i < len(S) - 1 else zlib.Z_FINISH)).decode('ascii') for i, s in enumerate(S)]


def ship_text(el, pieces, h):
    """船檔的內容：一段一行（git 存得到差異；.gitattributes 讓 diff 不印內容）、最後是內容雜湊（載的時候跟入口清單比）。"""
    return 'VoxelKit.ship(%s,[\n%s\n],"%s");\n' % (json.dumps(el), ',\n'.join('"%s"' % p for p in pieces), h)


def ship_hash(pieces):
    return hashlib.sha1('\n'.join(pieces).encode('ascii')).hexdigest()[:10]


def ship_file(el):
    """船檔的相對路徑（跟入口同一層的 ships/）。"""
    return 'ships/%s.js' % el


SHIPS_TAG_RX = re.compile(r'<script type="application/json" id="%s">(\{(?:"[^<]*)?\})</script>' % SHIPS_EL)   # 內容一定是 JSON 物件 ⇒ 程式註解裡提到這個標籤不會被當成清單


def ships_index(html):
    """入口的船清單 { 標籤: 雜湊 }；不是拆檔的成品 ⇒ {}。"""
    m = SHIPS_TAG_RX.search(html)
    return json.loads(m.group(1)) if m else {}


def ship_data(html, el, read=None):
    """成品裡那一艘壓縮過的位元組（deflate-raw；zlib.decompress(…, -15) 解）：內嵌的（--single、--raw）或清單指的船檔（拆檔：各段解 base64、接起來）。
    read(相對路徑) ⇒ bytes｜None（不給 ⇒ 讀工作區）。沒有這一艘 ⇒ None；清單有、檔不在或內容跟檔名對不上 ⇒ Fail。"""
    mt = re.search(r'<script type="application/x-vxk" id="%s">([^<]*)</script>' % re.escape(el), html)
    if mt:
        return base64.b64decode(mt.group(1))
    h = ships_index(html).get(el)
    if not h:
        return None
    f = ship_file(el)
    b = (read or work_read)(f)
    if b is None:
        raise Fail('清單上的 %s 不在' % f)
    t = b.decode('utf-8', 'replace').strip()
    try:
        if not (t.startswith('VoxelKit.ship(') and t.endswith(');')):
            raise ValueError
        e, P, hx = json.loads('[' + t[len('VoxelKit.ship('):-2] + ']')
    except ValueError:
        raise Fail('%s 的內容不是 VoxelKit.ship("<標籤>",[段…],"<雜湊>");' % f)
    if e != el:
        raise Fail('%s 裡面是 #%s，不是 #%s' % (f, e, el))
    if hx != h:
        raise Fail('%s 不是同一次建置的（入口清單要 %s，檔是 %s）' % (f, h, hx))
    if ship_hash(P) != h:
        raise Fail('%s 的內容跟它寫的雜湊 %s 對不上（被改過？）' % (f, h))
    return b''.join(base64.b64decode(p) for p in P)


def ships_sync(root, files):
    """船檔寫進 <root>/ships/：files ＝ { 相對路徑: 內容 }；ships/ 裡不在 files 的船檔（船隻清單拿掉的船）拿掉。回 (寫了幾個, 拿掉幾個)。"""
    d = os.path.join(root, 'ships')
    old = [f for f in os.listdir(d) if f.endswith('.js') and f not in BAKED] if os.path.isdir(d) else []   # ships/ 只放建置寫的船檔 ⇒ 不在這次清單上的 .js 都是舊的（flagloop.js、showlod.js、anchor.js、ships_cfg.js 各自獨立管理）
    if files:
        os.makedirs(d, exist_ok=True)
    for rel, t in files.items():
        with open(os.path.join(root, *rel.split('/')), 'w', encoding='utf-8', newline='\n') as f:
            f.write(t)
    gone = [f for f in old if 'ships/' + f not in files]
    for f in gone:
        os.remove(os.path.join(d, f))
    return len(files), len(gone)


def _deflate(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


def mesh_pack(m):
    """一份網格 ⇒ 池子裡那一格（同一點只存一次、差值）；還原不回原樣（不是 0.01 的倍數）⇒ None。"""
    V, idx, U, remap = m['verts'], {}, [], []
    for i in range(0, len(V), 3):
        k = (round(V[i] * POOL_Q), round(V[i + 1] * POOL_Q), round(V[i + 2] * POOL_Q))
        if k[0] / POOL_Q != V[i] or k[1] / POOL_Q != V[i + 1] or k[2] / POOL_Q != V[i + 2]:
            return None
        if k not in idx:
            idx[k] = len(U)
            U.append(k)
        remap.append(idx[k])
    v, p = [], (0, 0, 0)
    for q in U:
        v += [q[0] - p[0], q[1] - p[1], q[2] - p[2]]
        p = q
    t, pt = [], 0
    for i in m['tris']:
        x = remap[i]
        t.append(x - pt)
        pt = x
    return {'v': v, 't': t, 'tmat': m['tmat'], 'mats': m['mats']}


def pool_entry(P, ref):
    """網格的引用 { pool: i, o?: [x, y, z] } ⇒ 池子那一格；有 o ⇒ 起點換成 o（差值編碼的第一個頂點；只差起點的網格共用一格，TASK-0667）。"""
    e = P['meshes'][ref['pool']]
    return dict(e, v=list(ref['o']) + e['v'][3:]) if 'o' in ref else e


def mesh_unpack(e):
    """池子裡那一格 ⇒ 網格（跟 05_hull.js meshPoolMesh 同一個算法；驗算用）。"""
    V, p = [], [0, 0, 0]
    for i in range(0, len(e['v']), 3):
        p = [p[0] + e['v'][i], p[1] + e['v'][i + 1], p[2] + e['v'][i + 2]]
        V += [p[0] / POOL_Q, p[1] / POOL_Q, p[2] / POOL_Q]
    T, x = [], 0
    for d in e['t']:
        x += d
        T.append(x)
    return {'verts': V, 'tris': T, 'tmat': e['tmat'], 'mats': e['mats']}


# ── 格子：左右鏡射＋diff（TASK-0602；Tim 2026-10-15「船體如果是左右對稱的 是否可以只存一半然後鏡射解壓縮」「不對稱部分如果很少 可以鏡射後 額外保存diff」）──
# 量過（七艘前的六艘、壓縮後）：格子 852 KB → 一半＋diff 485 KB；不對稱的格 三叉戟號 67（名牌）、夜隼號 0、風暴角號 43,898（8 %，照樣划算）。
# 格式（只在成品裡；_cache 的 .vxk 不動）：header.mirror ＝ {s, nhalf, ndiff}，鏡面 y ↔ s − y；格子那一段換成
#   一半（2y ≤ s 的格，照 voxel_export.pack 的塊格式：nhalf 塊的鍵 u16×3 ＋ 4096 位元組）＋ diff（線性索引 x＋sx·(y＋sy·z) 的差值 u32 × ndiff ＋ 顏色 u8 × ndiff；顏色 0 ＝ 刪掉）。
# 還原（voxelkit.js parse 同一個算法）：一半照放、2y < s 的格鏡到 s − y（出界的不放）、套 diff、照 (cx, cy, cz) 排序、全空的塊不留 ⇒ 跟原檔一位元組不差（pack_verify 比）。
# 壓起來沒有比較小（例：對不上的太多）⇒ 不用，照原樣存。

def _grid_cells(grid, nch):
    import numpy as np
    keys = np.frombuffer(grid, '<u2', nch * 3).reshape(-1, 3).astype(np.int64)
    data = np.frombuffer(grid, np.uint8, nch * 4096, nch * 6).reshape(nch, 4096)
    ci, li = np.nonzero(data)
    return (keys[ci, 0] * 16 + (li & 15), keys[ci, 1] * 16 + ((li >> 4) & 15), keys[ci, 2] * 16 + (li >> 8), data[ci, li].astype(np.int64))


def _grid_chunks(x, y, z, c):
    """格 ⇒ 塊（跟 VoxelKit/voxel_export.pack 同一個排法：鍵照 (cx, cy, cz) 字典序）⇒ (塊數, 鍵與資料的位元組)。"""
    import numpy as np
    k = np.stack([x // 16, y // 16, z // 16], 1)
    uk, inv = np.unique(k, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    data = np.zeros((len(uk), 4096), np.uint8)
    data[inv, (x % 16) + 16 * (y % 16) + 256 * (z % 16)] = c
    return len(uk), uk.astype('<u2').tobytes() + data.tobytes()


def grid_mirror_pack(h, grid):
    """一艘的格子那一段 ⇒ (mirror 欄, 新的格子那一段)；沒有比較小 ⇒ None。"""
    import numpy as np
    sx, sy, _ = h['size']
    x, y, z, c = _grid_cells(grid, h['nchunks'])
    if not len(x):
        return None
    lin = x + sx * (y + sy * z)
    key = np.sort(lin * 256 + c)
    best = None
    for s in range(int(y.min() + y.max()) - 3, int(y.min() + y.max()) + 4):     # 鏡面：照「鏡過去顏色也一樣」的格最多的那一個
        ym = s - y
        ok = (ym >= 0) & (ym < sy)
        same = int(np.isin((x + sx * (ym + sy * z)) * 256 + c, key)[ok].sum())
        if best is None or same > best[1]:
            best = (s, same)
    s = best[0]
    hf = 2 * y <= s
    src = (2 * y < s) & (s - y < sy)
    pred = np.sort((x[src] + sx * ((s - y[src]) + sy * z[src])) * 256 + c[src])     # 一半鏡過去「應該有」的格
    far = np.sort(lin[~hf] * 256 + c[~hf])                                          # 另一半實際有的格
    add = far[~np.isin(far, pred)]                                                  # 多出來或換色 ⇒ 照實際的顏色
    dele = np.setdiff1d(pred // 256, far // 256)                                    # 鏡過去有、其實是空的 ⇒ 顏色 0
    diff = np.concatenate([add, dele * 256])
    diff = diff[np.argsort(diff // 256, kind='stable')]
    di = diff // 256
    nh, hb = _grid_chunks(x[hf], y[hf], z[hf], c[hf])
    body = hb + np.diff(np.concatenate([[0], di])).astype('<u4').tobytes() + (diff % 256).astype(np.uint8).tobytes()
    if len(_deflate(body)) >= len(_deflate(grid)):
        return None
    return {'s': int(s), 'nhalf': int(nh), 'ndiff': int(len(diff))}, body


def grid_mirror_unpack(h, body):
    """grid_mirror_pack 的反向（跟 voxelkit.js parse 的還原同一個算法；驗算用）⇒ 原本的格子那一段。"""
    import numpy as np
    M = h['mirror']
    sx, sy, _ = h['size']
    s, nh, nd = M['s'], M['nhalf'], M['ndiff']
    x, y, z, c = _grid_cells(body, nh)
    p = nh * 6 + nh * 4096
    di = np.cumsum(np.frombuffer(body, '<u4', nd, p).astype(np.int64))
    dc = np.frombuffer(body, np.uint8, nd, p + nd * 4).astype(np.int64)
    src = (2 * y < s) & (s - y < sy)
    cell = {}
    lin = x + sx * (y + sy * z)
    for a, b in zip(lin.tolist(), c.tolist()):
        cell[a] = b
    for a, b in zip((x[src] + sx * ((s - y[src]) + sy * z[src])).tolist(), c[src].tolist()):
        cell[a] = b
    for a, b in zip(di.tolist(), dc.tolist()):
        if b:
            cell[a] = b
        else:
            cell.pop(a, None)
    L = np.fromiter(cell.keys(), np.int64, len(cell))
    C = np.fromiter(cell.values(), np.int64, len(cell))
    n, b = _grid_chunks(L % sx, (L // sx) % sy, L // (sx * sy), C)
    return n, b


# ── 格子：改裝船存成跟原船的差（TASK-0657；Tim 2026-10-16「可以把一艘船當成子作品概念去做改裝船(減少資料量)」「只要記錄diff的部分(不過匯入時就要兩個一起匯入)」）──
# 格式（只在成品裡；_cache 的 .vxk 不動）：header.variant ＝ {el: 原船的內嵌標籤, ndiff}；格子那一段 ＝ 跟原船 _cache 原檔的格子的差
#   （線性索引 x＋sx·(y＋sy·z) 的差值 u32 × ndiff ＋ 顏色 u8 × ndiff；多的、換色的照改裝船的色，原船有、改裝船沒有的顏色 0）。
# 還原（voxelkit.js unvariant 同一個算法）：原船照它自己的讀法還原 ⇒ 複製、套 diff、全空的塊不留、照 (cx, cy, cz) 排序 ⇒ 跟原檔一位元組不差（pack_verify 比）。
# 原船、改裝船的 sx、sy 要一樣（線性索引才對得上；sz 可以不同）；壓起來沒有比較小 ⇒ 不用。原船重新匯入 ⇒ 下一次 build 照當下的兩份重算。

def grid_variant_pack(h, grid, h0, grid0, el0):
    """改裝船的格子那一段 ⇒ (variant 欄, 新的格子那一段)；x、y 尺寸跟原船不一樣 ⇒ None。"""
    import numpy as np
    sx, sy, _ = h['size']
    if h0['size'][0] != sx or h0['size'][1] != sy:
        return None
    x, y, z, c = _grid_cells(grid, h['nchunks'])
    x0, y0, z0, c0 = _grid_cells(grid0, h0['nchunks'])
    lin, lin0 = x + sx * (y + sy * z), x0 + sx * (y0 + sy * z0)
    k = lin * 256 + c
    add = k[~np.isin(k, lin0 * 256 + c0)]                                           # 多出來或換色 ⇒ 照改裝船的顏色
    dele = np.setdiff1d(lin0, lin)                                                   # 原船有、改裝船沒有 ⇒ 顏色 0
    diff = np.concatenate([add, dele * 256])
    diff = diff[np.argsort(diff // 256, kind='stable')]
    di = diff // 256
    body = np.diff(np.concatenate([[0], di])).astype('<u4').tobytes() + (diff % 256).astype(np.uint8).tobytes()
    return {'el': el0, 'ndiff': int(len(diff))}, body


def grid_variant_unpack(h, body, h0, grid0):
    """grid_variant_pack 的反向（跟 voxelkit.js unvariant 同一個算法；驗算用）⇒ 原本的格子那一段（塊數, 位元組）。grid0 ＝ 原船還原好的格子那一段。"""
    import numpy as np
    sx, sy, _ = h['size']
    nd = h['variant']['ndiff']
    if len(body) != nd * 5:
        raise Fail('改裝船段長度 %d ≠ %d' % (len(body), nd * 5))
    di = np.cumsum(np.frombuffer(body, '<u4', nd, 0).astype(np.int64))
    dc = np.frombuffer(body, np.uint8, nd, nd * 4).astype(np.int64)
    x0, y0, z0, c0 = _grid_cells(grid0, h0['nchunks'])
    cell = dict(zip((x0 + sx * (y0 + sy * z0)).tolist(), c0.tolist()))
    for a, b in zip(di.tolist(), dc.tolist()):
        if b:
            cell[a] = b
        else:
            cell.pop(a, None)
    L = np.fromiter(cell.keys(), np.int64, len(cell))
    C = np.fromiter(cell.values(), np.int64, len(cell))
    return _grid_chunks(L % sx, (L // sx) % sy, L // (sx * sy), C)


# ── 檔頭：改裝船跟原船相同的欄位不存（TASK-0667 ①；Tim 2026-10-17「哨兵號這種用其他船當子模組的改造模式 能省下多少空間」→「重構時重點處理這一塊」）──
# 格式（只在成品裡）：header.vh ＝ {el: 原船的內嵌標籤, k: [路徑, …]}，路徑 ＝ 一串鍵（只走物件、不走陣列：['render', 'runs']）；那幾欄從改裝船的檔頭拿掉。
# 比的是兩艘都處理好的檔頭（帆只留配方、網格換成池子編號之後）；兩邊寫成 JSON 逐字相同才算（⛔ 不用 ==：Python 的 True == 1、1 == 1.0，JS 分得出來）。
# 還原（voxelkit.js unshare 同一個算法）：原船照它自己的讀法解（原船自己是改裝船 ⇒ 先還原它的）⇒ 照路徑把那幾欄放回改裝船；pack_verify 照同一個讀法比 _cache 原檔。
VH_SKIP = {'size', 'nchunks', 'variant', 'mirror', 'mesh_pool', 'vh', 'checksum', 'voxels'}   # 頂層這幾欄是改裝船自己的（或太小）
VH_MIN = 32                                                                                     # 比這個短（JSON 位元組）的欄不值得記路徑


def _js(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


def header_shared(h, h0, pre=()):
    """改裝船檔頭 h 跟原船 h0 逐字相同的欄 ⇒ 路徑清單（物件不同 ⇒ 往下一層找）。"""
    out = []
    for k in h:
        if (not pre and k in VH_SKIP) or k not in h0:
            continue
        a, b = h[k], h0[k]
        if isinstance(a, dict) and isinstance(b, dict) and _js(a) != _js(b):
            out += header_shared(a, b, pre + (k,))
        elif _js(a) == _js(b) and len(_js(a).encode('utf-8')) >= VH_MIN:
            out.append(list(pre + (k,)))
    return out


def header_drop(h, p):
    for k in p[:-1]:
        h = h[k]
    del h[p[-1]]


def header_unshare(h, h0):
    """header_shared 的反向（跟 voxelkit.js unshare 同一個算法）：照 h['vh'] 的路徑從原船 h0 放回來、拿掉 vh。"""
    for p in h.pop('vh')['k']:
        a, b = h, h0
        for k in p[:-1]:
            a, b = a.setdefault(k, {}), b[k]
        a[p[-1]] = json.loads(_js(b[p[-1]]))


def _emb_header(html, el, depth=0, read=None):
    """成品裡的那一艘（內嵌或船檔，見 ship_data）⇒ 照遊戲的讀法還原好的檔頭（vh 照原船放回；原船自己有 vh ⇒ 先還原它的）。"""
    if depth > 8:
        raise Fail('改裝船的原船鏈太長（成環？）：#%s' % el)
    b = ship_data(html, el, read)
    if b is None:
        raise Fail('成品裡沒有 #%s' % el)
    a = zlib.decompress(b, -15)
    na = struct.unpack('<I', a[4:8])[0]
    h = json.loads(a[8:8 + na].decode('utf-8'))
    if h.get('vh'):
        header_unshare(h, _emb_header(html, h['vh']['el'], depth + 1, read))
    return h


def _cache_raw(s):
    """一艘的 _cache 原檔 ⇒ (header, 格子那一段)。"""
    b = zlib.decompress(open(os.path.join(CACHE, s['vxk']), 'rb').read(), -15)
    n = struct.unpack('<I', b[4:8])[0]
    return json.loads(b[8:8 + n].decode('utf-8')), b[8 + n:]


def same_tris(a, b):
    """兩份網格的三角形一個一個比：每一角的座標、材質都一樣（頂點的編號可以不同）。"""
    if len(a['tris']) != len(b['tris']) or a['tmat'] != b['tmat'] or a['mats'] != b['mats']:
        return False
    va, vb = a['verts'], b['verts']
    for ia, ib in zip(a['tris'], b['tris']):
        if va[ia * 3:ia * 3 + 3] != vb[ib * 3:ib * 3 + 3]:
            return False
    return True


def pack_ship(raw, el, ships):
    """One ship (raw ＝ the inflated _cache .vxk, which is what vxk_inline embeds) ⇒ the packed form: sails keep only their recipe,
    meshes go to the ship's own pool, the grid is mirrored or diffed against the variant base. ships ＝ the ship list (finds the base,
    whose _cache is read). Returns the item: el, h, grid, changed, base (the base's el), keep／moved／npool and mirror (report).
    Shared by pack_html and build --ship, so both write byte-identical ship files."""
    byel, byid = {s['el']: s for s in ships}, {s['id']: s for s in ships}
    keep, moved, npool = 0, 0, 0
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    rs = sail_strip(h)                                       # TASK-0602 ①：有配方的帆只留配方（遊戲照配方生帆，js/29_sailrecipe.js）
    rs += vox_strip(h)                                       # TASK-0793：主機、鍋爐（自帶格子的模型）的網格拿掉（遊戲照 vox 放回船殼、網格不建）
    ms = (h.get('rig') or {}).get('meshes')
    if ms:
        out, pool, where, shape = [], [], {}, {}             # 池子只在這艘船裡（編號照這艘船裡第一次出現的順序）
        for m in ms:
            key = hashlib.sha1(json.dumps(m, separators=(',', ':')).encode()).hexdigest()
            if key not in where:
                e = mesh_pack(m)
                if e is None or not same_tris(m, mesh_unpack(e)):
                    where[key] = None
                else:
                    # TASK-0667：只差起點的網格（同一種砲擺在不同位置：差值編碼只有第一個頂點不同）共用池子的同一格，引用帶自己的起點 o
                    sk = hashlib.sha1(json.dumps([e['v'][3:], e['t'], e['tmat'], e['mats']], separators=(',', ':')).encode()).hexdigest()
                    if sk not in shape:
                        shape[sk] = len(pool)
                        pool.append(e)
                    i = shape[sk]
                    where[key] = {'pool': i} if pool[i]['v'][:3] == e['v'][:3] else {'pool': i, 'o': e['v'][:3]}
            if where[key] is None:
                out.append(m)
                keep += 1
            else:
                out.append(dict(where[key]))
                moved += 'o' in where[key]
        h['rig']['meshes'] = out
        if pool:
            h['mpool'] = {'q': POOL_Q, 'meshes': pool}
            npool += len(pool)
    grid = raw[8 + n:]
    g0 = len(_deflate(grid))
    mr = grid_mirror_pack(h, grid)                        # TASK-0602：格子鏡射＋diff（沒有比較小 ⇒ None，照原樣）
    vr = None
    sv = byel.get(el)
    if sv and sv.get('variant_of') in byid:              # TASK-0657：改裝船 ⇒ 跟原船的差；比鏡射（或原樣）小才用
        s0 = byid[sv['variant_of']]
        h0, g0raw = _cache_raw(s0)
        vr = grid_variant_pack(h, grid, h0, g0raw, s0['el'])
        if vr and len(_deflate(vr[1])) >= len(_deflate(mr[1] if mr else grid)):
            vr = None
    if vr:
        h['variant'], grid = vr
        mr = None
    elif mr:
        h['mirror'], grid = mr
    return {'el': el, 'h': h, 'grid': grid, 'changed': bool(ms or mr or vr or rs), 'base': byid[sv['variant_of']]['el'] if sv and sv.get('variant_of') in byid else None,
            'keep': keep, 'moved': moved, 'npool': npool, 'mirror': (el, h.get('mirror'), g0, len(_deflate(grid)), h.get('variant'))}


def pack_share(items):
    """Shared headers (TASK-0667): fields a variant has in common with its packed base are dropped and listed in h['vh'].
    items must include each variant's base. Returns (el, base el, paths, bytes saved) for the report."""
    proc = {it['el']: it['h'] for it in items}
    shared = []
    for it in items:                                          # 先全部比完（比的是處理好、還沒拿掉任何欄位的檔頭）再拿掉 ⇒ 原船自己也是改裝船時照樣對
        if it['base'] in proc:
            P = header_shared(it['h'], proc[it['base']])
            if P:
                it['vh'] = {'el': it['base'], 'k': P}
    for it in items:
        if it.get('vh'):
            n0 = len(json.dumps(it['h'], ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            for p in it['vh']['k']:
                header_drop(it['h'], p)
            it['h']['vh'] = it['vh']
            shared.append((it['el'], it['base'], it['vh']['k'], n0 - len(json.dumps(it['h'], ensure_ascii=False, separators=(',', ':')).encode('utf-8'))))
            it['changed'] = True
    return shared


def pack_file(it):
    """A packed ship (pack_ship ＋ pack_share) ⇒ (hash, ship file text)."""
    P = ship_pieces(it['h'], it['grid'])
    hx = ship_hash(P)
    return hx, ship_text(it['el'], P, hx)


def pack_html(path, split=True):
    """成品（vxk_inline.py 嵌好的）⇒ 壓縮版：每艘的網格換成它自己池子（header.mpool）的編號。
    split（預設）⇒ 船拆成 ships/<標籤>.js（分段）、入口留船清單；False（build --single）⇒ 船照舊內嵌、一個檔。回傳讀數。"""
    html = open(path, encoding='utf-8').read()
    if 'id="%s"' % POOL_EL in html or SHIPS_TAG_RX.search(html):
        raise Fail('成品已經壓過了（有 #%s 或 #%s）' % (POOL_EL, SHIPS_EL))
    log, files, index = [], {}, {}
    size0 = len(html.encode('utf-8'))
    ships = load()['ships']

    def one(mt):
        if len(mt.group(2)) < 64:   # 程式註解裡的「<script type="application/x-vxk" id="…">base64</script>」不是船
            return mt.group(0)
        it = pack_ship(zlib.decompress(base64.b64decode(mt.group(2)), -15), re.search(r'id="([^"]+)"', mt.group(1)).group(1), ships)
        it['mt'] = mt
        items.append(it)
        return '\x00SHIP%d\x00' % (len(items) - 1)                # 檔頭共用（TASK-0667）要等每艘都處理完才比得了 ⇒ 先佔位，最後一起寫

    items = []
    RX = SHIP_RX
    first = next(mt for mt in re.finditer(RX, html) if len(mt.group(2)) >= 64).start()   # 船清單放在第一艘船前面（⛔ 照字串找第一個：voxelkit.js 的註解裡就有一模一樣的標籤 ⇒ 清單插進程式中間）
    html2 = html[:first] + '\x00POOL\x00' + html[first:]
    html2, k = re.subn(RX, one, html2)
    keep, moved, npool = (sum(it[x] for it in items) for x in ('keep', 'moved', 'npool'))
    mirrors = [it['mirror'] for it in items]
    shared = pack_share(items)

    def emit(m):
        it = items[int(m.group(1))]
        mt = it['mt']
        if split:                                               # 船檔：照結構分段（見上面「船檔分段」）
            index[it['el']], files[ship_file(it['el'])] = pack_file(it)
            return ''                                           # 標籤拿掉、換行留著 ⇒ 後面的行號不變
        if not it['changed']:
            return mt.group(0)
        hb = _jb(it['h'])
        b = base64.b64encode(_deflate(b'VXK1' + struct.pack('<I', len(hb)) + hb + it['grid'])).decode('ascii')
        return mt.group(1) + b + mt.group(3)
    html2 = re.sub('\x00SHIP(\\d+)\x00', emit, html2)
    k = sum(1 for mt in re.finditer(RX, html) if len(mt.group(2)) >= 64)
    split_cfg = bool(split and src_cfg(work_read)[2] is not None)
    tag = '<script type="application/json" id="%s">%s</script>%s\n' % (SHIPS_EL, json.dumps(index, separators=(',', ':')), SHIPS_CFG_TAG if split_cfg else '') if split else ''
    html2 = html2.replace('\x00POOL\x00', tag, 1)
    nv, E = pack_verify(html2, lambda rel: files[rel].encode('utf-8') if rel in files else None)   # 寫出去之前：照遊戲的讀法還原、跟 _cache 原檔逐個比（對不上 ⇒ 不寫，舊成品留著）
    if E:
        raise Fail('壓縮版還原出來跟原檔對不上（成品沒寫）：\n' + '\n'.join('  ✗ ' + e for e in E[:12]))
    log.append('✓ 網格池：每艘船自己一個，合計 %d 份；只差起點的網格共用同一格 ⇒ %d 個引用帶自己的起點（TASK-0667）' % (npool, moved))
    log.append('✓ 還原驗算：%d 艘、%d 份網格的三角形跟 _cache 原檔逐個相同，格子、繩、帆一位元組不差（有配方的帆只存配方，頂點由遊戲照配方生，不在這裡比）' % (k, nv))
    for el, M, g0, g1, V in mirrors:
        what = ('改裝船：跟原船 #%s 差 %d 格' % (V['el'], V['ndiff'])) if V else ('鏡射 y ↔ %d − y、一半 %d 塊、diff %d 格' % (M['s'], M['nhalf'], M['ndiff'])) if M else '照原樣（鏡射沒有比較小）'
        log.append('  格子 %s：%s　%d KB → %d KB' % (el, what, g0 // 1024, g1 // 1024))
    for el, el0, P, dn in shared:
        log.append('  檔頭 %s：跟原船 #%s 相同的 %d 欄不存（%s）⇒ 少 %d KB（壓縮前）' % (el, el0, len(P), '、'.join('.'.join(p) for p in P[:8]) + ('…' if len(P) > 8 else ''), dn // 1024))
    open(path, 'w', encoding='utf-8', newline='').write(html2)
    nw, ng = ships_sync(os.path.dirname(path), files)
    if split_cfg:
        sc_changed, sc_fp = ships_cfg_write(work_read)
        log.append('%s %s（指紋 %s）' % ('✓ 更新' if sc_changed else '· 未變', SHIPS_CFG_REL, sc_fp))
    size1 = len(html2.encode('utf-8'))
    sf = sum(len(t) for t in files.values())
    log.append('✓ 壓縮版：%d 艘%s；%s' % (k, '（網格照原樣留在船裡 %d 份）' % keep if keep else '',
        '拆檔：入口 %.2f MB ＋ ships/ %d 個檔 %.2f MB（一艘 %d–%d KB；拿掉舊的 %d 個）⇒ 合計 %.2f MB（內嵌原格式 %.2f MB）' % (
            size1 / 1048576, nw, sf / 1048576, min(len(t) for t in files.values()) // 1024, max(len(t) for t in files.values()) // 1024, ng,
            (size1 + sf) / 1048576, size0 / 1048576) if split else
        '一個檔（--single）%.2f MB（內嵌原格式 %.2f MB）' % (size1 / 1048576, size0 / 1048576)))
    return log


# ───────────────────────── 成品去註解（TASK-0667，Tim 2026-10-17：成品瘦身）─────────────────────────
# 只動成品（壓縮版）裡內嵌的程式（<script> 不帶屬性的那幾段：voxelkit.js、遊戲閉包）；原始碼的註解照留，build --raw 也照留。
# 拿掉：註解、行首縮排、行尾空白、行內連續空白縮成一格。⛔ 換行一個都不拿 ⇒ 成品的行號跟去註解前一樣（錯誤訊息照樣對得到原本那一行）；
#   每支檔開頭那一行「// ── js/xx.js ──」照留（照行號找是哪一支檔）。
# 掃描器照 JS 的讀法分：字串、正則、註解、其他；'/' 是正則還是除號照前一個字（運算子、左括號、return 這類關鍵字之後 ⇒ 正則）。
# 驗算（寫回去之前）：node 內建的 acorn 把去註解前後各解析一次，語法樹（拿掉位置）逐個節點相同才寫（js_ast_same.cjs，另一份獨立的讀法）；
#   沒有 node ⇒ 照寫、讀數明寫「沒驗」。樣板字串（反引號）遊戲沒用 ⇒ 碰到就擋（不猜它的 ${} 怎麼巢狀）。
JS_RX_AFTER = {'return', 'typeof', 'instanceof', 'in', 'of', 'new', 'delete', 'void', 'throw', 'case', 'do', 'else', 'yield', 'await'}
JS_KEEP_LINE = '// ── '


def js_strip(src):
    """一段 JS ⇒ 去掉註解與多餘空白（換行全留）。"""
    out, i, n = [], 0, len(src)
    last, word = '', ''                                   # 前一個有意義的字：'' 開頭、'id' 名字（word）、'num'、'str'、'rx' 正則、其他 ＝ 那個符號
    at_line = True
    while i < n:
        c = src[i]
        if c == '\r':
            i += 1
            continue
        if c == '\n':
            while out and out[-1] == ' ':
                out.pop()
            out.append('\n')
            i += 1
            while i < n and src[i] in ' \t':
                i += 1
            at_line = True
            continue
        if c in ' \t':
            j = i
            while j < n and src[j] in ' \t':
                j += 1
            if out and out[-1] not in ' \n':
                out.append(' ')
            i = j
            continue
        if src.startswith('//', i):
            j = src.find('\n', i)
            j = n if j < 0 else j
            if at_line and src.startswith(JS_KEEP_LINE, i):
                out.append(src[i:j].rstrip())
            i = j
            continue
        if src.startswith('/*', i):
            j = src.find('*/', i + 2)
            if j < 0:
                raise Fail('去註解：/* 沒有結尾（第 %d 行）' % (src.count('\n', 0, i) + 1))
            k = src.count('\n', i, j)
            if k:
                while out and out[-1] == ' ':
                    out.pop()
                out.append('\n' * k)
                at_line = True
            elif out and out[-1] not in ' \n':
                out.append(' ')
            i = j + 2
            continue
        at_line = False
        if c in '\'"':
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == '\\':
                    j += 1
                elif src[j] == '\n':
                    raise Fail('去註解：字串沒有結尾（第 %d 行）' % (src.count('\n', 0, i) + 1))
                j += 1
            out.append(src[i:j + 1])
            last, i = 'str', j + 1
            continue
        if c == '`':
            raise Fail('去註解：碰到樣板字串（第 %d 行）—— 遊戲沒用、掃描器不認 ⇒ 擋下（要用就先把掃描器補上）' % (src.count('\n', 0, i) + 1))
        if c == '/':
            rx = last in ('',) or (last == 'id' and word in JS_RX_AFTER) or (last not in ('id', 'num', 'str', 'rx') and last not in (')', ']'))
            if rx:
                j, cls = i + 1, False
                while j < n:
                    d = src[j]
                    if d == '\\':
                        j += 2
                        continue
                    if d == '\n':
                        raise Fail('去註解：正則沒有結尾（第 %d 行）' % (src.count('\n', 0, i) + 1))
                    if d == '[':
                        cls = True
                    elif d == ']':
                        cls = False
                    elif d == '/' and not cls:
                        break
                    j += 1
                j += 1
                while j < n and (src[j].isalnum() or src[j] == '_'):
                    j += 1
                out.append(src[i:j])
                last, i = 'rx', j
                continue
            out.append(c)
            last, i = c, i + 1
            continue
        if c.isalpha() or c in '_$' or ord(c) > 127:
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in '_$' or ord(src[j]) > 127):
                j += 1
            word = src[i:j]
            out.append(word)
            last, i = 'id', j
            continue
        if c.isdigit() or (c == '.' and i + 1 < n and src[i + 1].isdigit()):
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in '._' or (src[j] in '+-' and src[j - 1] in 'eE' and not src[i:j].lower().startswith('0x'))):
                j += 1
            out.append(src[i:j])
            last, i = 'num', j
            continue
        out.append(c)
        last, i = c, i + 1
    return ''.join(out)


def js_strip_html(path):
    """成品裡每段 <script>（不帶屬性：程式本體）去註解；驗算過才寫回。回傳讀數。"""
    import tempfile
    html = open(path, encoding='utf-8').read()
    parts, log = [], []

    def one(mt):
        a = mt.group(1)
        b = js_strip(a)
        if a.count('\n') != b.count('\n'):
            raise Fail('去註解：行數 %d → %d（應該一樣）' % (a.count('\n'), b.count('\n')))
        parts.append((a, b))
        return '<script>' + b + '</script>'

    html2 = re.sub(r'<script>(.*?)</script>', one, html, flags=re.S)
    node = shutil.which('node')
    checked = 0
    if node:
        with tempfile.TemporaryDirectory() as td:
            for k, (a, b) in enumerate(parts):
                fa, fb = os.path.join(td, '%d_a.js' % k), os.path.join(td, '%d_b.js' % k)
                open(fa, 'w', encoding='utf-8', newline='').write(a.replace('<\\/script', '</script'))
                open(fb, 'w', encoding='utf-8', newline='').write(b.replace('<\\/script', '</script'))
                r = subprocess.run([node, '--expose-internals', os.path.join(HERE, 'js_ast_same.cjs'), fa, fb], capture_output=True, text=True, encoding='utf-8')
                try:
                    res = json.loads(r.stdout.strip().splitlines()[-1])
                except Exception:
                    res = {'ok': False, 'why': (r.stdout + r.stderr).strip()[-300:]}
                if not res.get('ok'):
                    raise Fail('去註解的驗算沒過（成品照去註解前的留著）：第 %d 段 %s' % (k + 1, res.get('why')))
                checked += res.get('nodes', 0)
    open(path, 'w', encoding='utf-8', newline='').write(html2)
    a0, b0 = sum(len(a.encode('utf-8')) for a, _ in parts), sum(len(b.encode('utf-8')) for _, b in parts)
    log.append('✓ 成品去註解：%d 段程式 %.2f MB → %.2f MB（行數不變）；%s' % (
        len(parts), a0 / 1048576, b0 / 1048576, '語法樹逐點相同（acorn，%d 個節點）' % checked if node else '⚠ 沒驗（找不到 node）'))
    log.append('✓ 成品 %.2f MB' % (len(html2.encode('utf-8')) / 1048576))
    return log


def sail_strip(h):
    """TASK-0602 ①（Tim 2026-10-17：「匯入時可以只包含配方（吹鼓直接用遊戲內的帆繩物理）」）：有 recipe 的帆拿掉雕刻引擎模擬完的 verts、tris、貼圖的 uv ——
    遊戲載入時照配方生出來（js/29_sailrecipe.js）。回：拿掉了幾面。_cache 的原檔照留（量偏差、舊讀者用）。"""
    n = 0
    for s in (h.get('rig') or {}).get('sails') or []:
        if 'recipe' not in s:
            continue
        s.pop('verts', None)
        s.pop('tris', None)
        if isinstance(s.get('texture'), dict):
            s['texture'].pop('uv', None)
        n += 1
    return n


def vox_strip(h):
    """自帶格子的模型（HULLV_KINDS：主機、鍋爐；TASK-0793，Tim 2026-10-21「全包」）：遊戲載入時照 vox 把格子放回船殼、模型拿掉、網格不建（js/38_fit.js fitHullVox），
    網格只在換裝時拿來量長寬高、擺外框 ⇒ 那兩件改照模型的外框（bbox ＝ vox 的外框 ＝ 網格的外框，20 艘量過逐格相同）⇒ 只給這種模型用的網格換成空的。
    別的模型也用同一份網格 ⇒ 照留。回：拿掉了幾份。_cache 的原檔照留（vox_flip 照網格判鏡像要用）。"""
    rig = h.get('rig') or {}
    ms, use, n = rig.get('meshes') or [], {}, 0
    for m in rig.get('models') or []:
        use.setdefault(m.get('mesh'), []).append(m)
    for i, L in use.items():
        if isinstance(i, int) and 0 <= i < len(ms) and isinstance(ms[i], dict) and ms[i].get('verts') and all((x.get('meta') or {}).get('kind') in HULLV_KINDS and x.get('vox') for x in L):
            ms[i] = {'verts': [], 'tris': [], 'tmat': [], 'mats': ms[i].get('mats') or []}
            n += 1
    return n


def pack_verify(html, read=None, only=None):
    """壓縮版成品 ⇒ 每艘照遊戲的讀法還原（池子編號 ⇒ 那艘船自己池子 header.mpool 的那一格 ⇒ mesh_unpack），跟 _cache 原檔比：
    網格的三角形逐個相同；header 其他欄位相同；格子那一段一位元組不差。回傳 (比了幾份網格, 錯誤清單)。原格式的成品 ⇒ 只比格子與 header。
    拆檔的成品：船從清單指的檔讀（read(相對路徑) ⇒ bytes｜None；不給 ⇒ 讀工作區）。
    only (a set of ids) ⇒ check just those ships (build --ship)."""
    n, E = 0, []
    for s in load()['ships']:
        if only is not None and s['id'] not in only:
            continue
        try:
            dz = ship_data(html, s['el'], read)
        except Fail as e:
            E.append('%s：%s' % (s['id'], e))
            continue
        if dz is None:
            E.append('%s：成品裡沒有 #%s' % (s['id'], s['el']))
            continue
        a = zlib.decompress(dz, -15)
        b = zlib.decompress(open(os.path.join(CACHE, s['vxk']), 'rb').read(), -15)
        na, nb = struct.unpack('<I', a[4:8])[0], struct.unpack('<I', b[4:8])[0]
        ha, hb = json.loads(a[8:8 + na].decode('utf-8')), json.loads(b[8:8 + nb].decode('utf-8'))
        ga = a[8 + na:]
        if ha.get('vh'):                                        # TASK-0667：跟原船相同的檔頭欄 ⇒ 照遊戲的讀法從原船（成品裡內嵌的那一份，還原好的）放回來
            try:
                header_unshare(ha, _emb_header(html, ha['vh']['el'], read=read))
            except (Fail, KeyError, TypeError) as e:
                E.append('%s：檔頭從原船放回來失敗（%s）' % (s['id'], e))
                continue
        if ha.get('variant'):                                   # TASK-0657：改裝船 ⇒ 原船的原檔＋差（原船自己的成品另外在它那一輪比）
            s0 = next((x for x in load()['ships'] if x['el'] == ha['variant']['el']), None)
            if s0 is None:
                E.append('%s：改裝船的原船 #%s 不在船隻清單裡' % (s['id'], ha['variant']['el']))
                continue
            h0, g0raw = _cache_raw(s0)
            nc, ga = grid_variant_unpack(ha, ga, h0, g0raw)
            ha.pop('variant')
            if nc != ha.get('nchunks'):
                E.append('%s：改裝船還原出 %d 塊，header 說 %s 塊' % (s['id'], nc, ha.get('nchunks')))
        if ha.get('mirror'):                                    # TASK-0602：格子鏡射＋diff ⇒ 照遊戲的讀法（voxelkit.js parse）還原再比
            nc, ga = grid_mirror_unpack(ha, ga)
            ha.pop('mirror')
            if nc != ha.get('nchunks'):
                E.append('%s：鏡射還原出 %d 塊，header 說 %s 塊' % (s['id'], nc, ha.get('nchunks')))
        if ga != b[8 + nb:]:
            E.append('%s：格子那一段跟原檔不一樣' % s['id'])
        vox_strip(hb)                                           # 主機、鍋爐的網格：成品裡是空的 ⇒ 原檔那一份也換成空的再比
        ma, mb = (ha.get('rig') or {}).get('meshes') or [], (hb.get('rig') or {}).get('meshes') or []
        P = ha.pop('mpool', None)
        if P is not None:
            ma = [mesh_unpack(pool_entry(P, x)) if isinstance(x, dict) and 'pool' in x else x for x in ma]
        elif any(isinstance(x, dict) and 'pool' in x for x in ma):
            E.append('%s：網格是池子編號，檔頭卻沒有 mpool' % s['id'])
            continue
        if len(ma) != len(mb):
            E.append('%s：網格 %d 份，原檔 %d 份' % (s['id'], len(ma), len(mb)))
            continue
        for i, (x, y) in enumerate(zip(ma, mb)):
            n += 1
            if not same_tris(x, y):
                E.append('%s：第 %d 份網格的三角形跟原檔不一樣' % (s['id'], i))
        if ha.get('rig'):
            ha['rig'] = dict(ha['rig'], meshes=None)
        if hb.get('rig'):
            hb['rig'] = dict(hb['rig'], meshes=None)
        sail_strip(hb)                                          # 有配方的帆：成品本來就沒有 verts／tris／uv（遊戲照配方生）⇒ 原檔那一份也拿掉再比，其他欄位照樣逐欄相同
        if ha != hb:
            E.append('%s：header（網格以外）跟原檔不一樣' % s['id'])
    return n, E


def act_verify():
    """成品 ⇒ 跟 _cache 原檔比（壓縮版照遊戲的讀法還原）。"""
    if not os.path.exists(OUT):
        raise Fail('還沒有成品（先 build）')
    html = open(OUT, encoding='utf-8').read()
    n, E = pack_verify(html)
    if E:
        raise Fail('成品跟 _cache 原檔對不上：\n' + '\n'.join('  ✗ ' + e for e in E[:20]))
    return ['✓ 成品（%s）跟 _cache 原檔相同：%d 份網格的三角形逐個比過，格子、header 一致' % ('拆檔' if ships_index(html) else '一個檔', n)]



def product_header(s, html):
    """成品裡那一艘的檔頭（ship_data；壓縮版只換了網格，繩、exported_at 照原樣）＝ 建置時 _cache 那一份的檔頭。讀不到 ⇒ (None, 原因)。"""
    try:
        b = ship_data(html, s['el'])
    except Fail as e:
        return None, '成品讀不到這艘：%s' % e
    if b is None:
        return None, '成品裡沒有這艘'
    pr = zlib.decompress(b, -15)
    return json.loads(pr[8:8 + struct.unpack('<I', pr[4:8])[0]].decode('utf-8')), ''


def vxk_patch(path, f):
    """改 .vxk 的檔頭：f(h) 回真 ⇒ 寫回（格子那一段原樣）。"""
    raw = zlib.decompress(open(path, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h = json.loads(raw[8:8 + n].decode('utf-8'))
    if f(h):
        vxk_write(path, h, raw[8 + n:])


def product_binds(tmp, ph):
    """繩端綁定從版控的成品補回 tmp（重新匯出的 .vxk；kaguya 2026-11-02）：rig.ropes[].bind 是匯入之後 act_ropebind 照遊戲現場算了寫進 _cache 的，作品裡沒有
    ⇒ 重新匯出的那份少了它，內容指紋（連 bind 一起算）一定對不上 lock：有綁定的船（42 型裡二十幾艘）全部報「作品變過了」、空的 _cache 補不回來。
    ⇒ 照成品檔頭 ph 的順序把每條繩的 bind 補回去再比指紋；繩的條數或名字跟成品不同 ⇒ 不補（作品的繩改過了，照舊對不上）。回 (補了幾條, 沒補的原因)。"""
    RP, out = (ph.get('rig') or {}).get('ropes') or [], [0, '']

    def f(h):
        RF = (h.get('rig') or {}).get('ropes') or []
        if len(RF) != len(RP) or any(a.get('name') != q.get('name') for a, q in zip(RF, RP)):
            out[1] = '繩的條數或名字跟成品不同（作品 %d 條、成品 %d 條）' % (len(RF), len(RP))
            return False
        for a, q in zip(RF, RP):
            if 'bind' in q:
                a['bind'], out[0] = q['bind'], out[0] + 1
        return out[0] > 0
    vxk_patch(tmp, f)
    return out[0], out[1]



# 換一台作業系統重新匯出、作品沒變，檔頭還是有兩種地方會不一樣（FAR-78）：
#   ① source 每行 `link … 作品@<版本>`：Senate SCP_SculptWorks.Revision() 把最後一個事件檔的相對路徑算進 sha256，路徑用平台分隔符（Windows `\`、Linux `/`）
#   ② 小數的最後幾位：.NET 的 Math 三角、雙曲函式照各平台的 C 函式庫算，最後一位可能差一點（看到的是繩端參數 `rope:母繩/比例`，橫繩組照母繩形狀算的；bizerte_barque 34 條）
# plat_align 放過的範圍比 ② 大：檔頭裡（exported_at 以外）每個浮點數、每個字串裡的每段小數，只要相對誤差在 1e-12 內都換成成品那份，不只繩端。
#   這樣放還是安全：product_plat 換完要整個檔頭＋格子那一段的指紋等於 lock 才寫回，不等就不動；格子那一段一字不差，
#   lock 又是上次建置那份的指紋 ⇒ 寫回的檔頭就是上次建置那份，不會因為放過小數把別的內容混進 _cache。
PLAT_LINK = re.compile(r'^(link .+ \S+@)[0-9a-f]{64}((?: .*)?)$')
PLAT_NUM = re.compile(r'(-?\d+\.\d+(?:[eE][-+]?\d+)?)')


def plat_close(a, b):
    return abs(a - b) <= 1e-12 * max(1.0, abs(a), abs(b))


def plat_align(a, q, src=False):
    """a（這台匯出的檔頭的一部分）跟 q（成品的同一處）只差在上面那兩種 ⇒ 回 (q, 換了幾處)；其他不同的地方照 a 留著（之後指紋照樣對不上）。"""
    if isinstance(a, dict) and isinstance(q, dict):           # 成品的檔頭多了壓縮版的網格池（mpool…）⇒ 只對兩邊都有的鍵
        out, n = {}, 0
        for k in a:
            out[k], m = (a[k], 0) if k == 'exported_at' or k not in q else plat_align(a[k], q[k], src or k == 'source')
            n += m
        return out, n
    if isinstance(a, list) and isinstance(q, list) and len(a) == len(q):
        out, n = [], 0
        for x, y in zip(a, q):
            v, m = plat_align(x, y, src)
            out.append(v)
            n += m
        return out, n
    if a == q or type(a) is not type(q):
        return a, 0
    if isinstance(a, float):
        return (q, 1) if plat_close(a, q) else (a, 0)
    if isinstance(a, str):
        ma, mq = (PLAT_LINK.match(a), PLAT_LINK.match(q)) if src else (None, None)
        if ma and mq and ma.groups() == mq.groups():
            return q, 1
        A, Q = PLAT_NUM.split(a), PLAT_NUM.split(q)       # 奇數位是小數、偶數位是其他字：其他字一字不差、小數只差最後幾位 ⇒ 同一個
        if len(A) == len(Q) and all(x == y if i % 2 == 0 else plat_close(float(x), float(y)) for i, (x, y) in enumerate(zip(A, Q))):
            return q, 1
    return a, 0


def product_plat(tmp, ph, want):
    """重新匯出的 tmp 跟指紋 want 對不上時：檔頭照成品 ph 換掉只因作業系統而不同的地方（見上），換完指紋等於 want 才寫回 tmp（⛔ 不等就不動 tmp）。
    格子那一段、繩帆模型的其他內容照樣要一字不差，所以作品真的改過還是對不上。回換了幾處（沒寫回 ⇒ 0）。"""
    raw = zlib.decompress(open(tmp, 'rb').read(), -15)
    n = struct.unpack('<I', raw[4:8])[0]
    h, body = json.loads(raw[8:8 + n].decode('utf-8')), raw[8 + n:]
    g, m = plat_align(h, ph)
    if not m or head_fp(g, body) != want:
        return 0
    vxk_write(tmp, g, body)
    return m

def act_cache(every=False):
    """_cache 的 .vxk 從雕刻作品重新匯出、跟指紋（config/ships/<代號>.json 的 lock，入版控）比（TASK-0586：.vxk 不入版控 ⇒ 換一台機器 _cache 是空的）。
    預設只補缺的；every（cache --all）⇒ 每艘都比 ＝ 比對來源：雕刻作品現在這份跟上次建置用的是不是同一份。
    比之前先從版控的成品補回繩端綁定（product_binds：bind 是匯入後才寫進 _cache 的，作品裡沒有）；
    還對不上 ⇒ 只因作業系統而不同的地方照成品換掉再比一次（product_plat，FAR-78：Windows 匯入、Linux 補 _cache 或反過來）。
    對得上 ⇒ 放進 _cache；對不上（作品之後又改過）⇒ ⛔ 不蓋 _cache、不改指紋，新匯出的留成 <船>.vxk.source，說是哪一艘、要用新的就 reimport。
    （以前從成品內嵌的那份解回；壓縮版（TASK-0583，預設）的網格換成了池子，解不回原檔 ⇒ 改成從來源重新匯出。）"""
    cfg, L, log, bad = load(), lock_load(), [], []
    html = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    os.makedirs(CACHE, exist_ok=True)
    for s in cfg['ships']:
        p, want = os.path.join(CACHE, s['vxk']), L.get(s['vxk'])
        if os.path.exists(p) and not every:
            log.append('  %s：已有（只補缺的；每艘都跟作品比 ⇒ cache --all）' % s['vxk'])
            continue
        if not s.get('work'):
            bad.append(s['vxk'])
            log.append('  ✗ %s：設定檔沒寫是哪件雕刻作品（ships[].work）⇒ reimport --id %s --work <作品>' % (s['vxk'], s['id']))
            continue
        tmp = p + '.source'
        try:
            export(s['work'], tmp)
        except RuntimeError as e:
            bad.append(s['vxk'])
            log.append('  ✗ %s：從 %s 匯出失敗：%s' % (s['vxk'], s['work'], str(e).strip().splitlines()[-1] if str(e).strip() else e))
            continue
        ph, why = product_header(s, html)
        nb, why = product_binds(tmp, ph) if ph else (0, why)
        bn = '（繩端綁定 %d 條從成品補回）' % nb if nb else ''
        got, have = file_fp(tmp), file_fp(p)
        if want and got != want and want.startswith('c:') and ph:
            nplat = product_plat(tmp, ph, want)
            if nplat:
                got, bn = file_fp(tmp), bn + '（%d 處只差在作業系統：來源版本雜湊的路徑分隔符、小數最後一位 ⇒ 照成品那份）' % nplat
        if want and not want.startswith('c:'):
            bad.append(s['vxk'])
            log.append('  ✗ %s：指紋還是舊格式（整個檔的 sha1，比不了重新匯出的）⇒ 先在有 _cache 的機器 build 一次（會換成內容指紋）再提交' % s['vxk'])
        elif want is None or got == want:
            if have == got:
                os.remove(tmp)
                log.append('  ✓ %s：作品 %s 跟指紋同一份，_cache 本來就是這份%s' % (s['vxk'], s['work'], bn))
            else:
                if want and ph and ph.get('exported_at'):           # 內容跟指紋同一份 ⇒ 匯出時間也照成品那一份（指紋不算它，verify 的檔頭比對、下一次 build 的船檔會算）
                    vxk_patch(tmp, lambda h: h.__setitem__('exported_at', ph['exported_at']) is None)
                os.replace(tmp, p)
                log.append('  ✓ %s：從作品 %s 重新匯出，%s%s ⇒ 放進 _cache' % (s['vxk'], s['work'], '跟指紋同一份' if want else '還沒有指紋（照這份登記）', bn))
                if want is None:
                    log.append(lock_put(s['vxk']))
        else:
            bad.append(s['vxk'])
            log.append('  ✗ %s：作品 %s 變過了 —— 指紋 %s、作品現在 %s%s ⇒ _cache 不動（新匯出的留在 %s.source）；要用作品現在這份 ⇒ python -I admin.py reimport --id %s'
                       % (s['vxk'], s['work'], want[:14], got[:14], bn or ('（繩端綁定沒補：%s）' % why if why else ''), s['vxk'], s['id']))
    if bad:
        raise Fail('\n'.join(log) + '\n✗ %d 艘跟指紋對不上：%s' % (len(bad), '、'.join(bad)))
    return log


def act_import(work, sid, name, build=True, variant_of=None, only=False):   # only: build just this ship (build --ship), no full-fleet _cache needed
    cfg = load()
    work, sid, name = (work or '').strip(), (sid or '').strip(), (name or '').strip()
    if not work:
        raise Fail('要給雕刻作品 ID')
    if any(s['id'] == sid for s in cfg['ships']):
        raise Fail('已經有代號 %s 的船 ⇒ 要換新版本用「重新匯入」' % sid)
    ship = {'id': sid, 'el': 'ship-' + sid.replace('_', '-'), 'name': name, 'vxk': sid + '.vxk', 'work': work}
    if variant_of:                                             # 改裝船（TASK-0657）：原船要已經在清單裡（validate 擋）
        ship['variant_of'] = variant_of.strip()
        base = next((x for x in cfg['ships'] if x['id'] == ship['variant_of']), None)
        if base:                                               # 船隻設定照原船開始（航速、動力、geo、船員配置…；名字、檔案、作者是自己的）
            for k, v in base.items():
                if k not in ('id', 'el', 'name', 'vxk', 'work', 'author', 'variant_of', 'names'):
                    ship[k] = json.loads(json.dumps(v))
    E = validate(dict(cfg, ships=cfg['ships'] + [ship]))
    if E:
        raise Fail('\n'.join('✗ ' + e for e in E))
    dest = os.path.join(CACHE, ship['vxk'])
    if os.path.exists(dest):
        raise Fail('_cache 已經有 %s（不是這份清單裡的船）⇒ 先搬走或換代號' % ship['vxk'])
    os.makedirs(CACHE, exist_ok=True)
    try:
        export(work, dest)
    except RuntimeError as e:
        raise Fail(str(e))
    info = vxk_info(dest)
    log = ['✓ 匯出 %s ← %s' % (ship['vxk'], work)] + ['  %s：%s' % (n, info.get(k)) for k, n in DIFF_KEYS]
    if info.get('owner'):                                # 建造者（Tim 2026-10-15）：.vxk 檔頭的 owner ＝ 雕刻作品的作者 ⇒ 船隻配置頁顯示
        ship['author'] = info['owner']
        log.append('  建造者：%s（.vxk 檔頭 owner）' % info['owner'])
    else:
        log.append('  ⚠ .vxk 檔頭沒有 owner ⇒ 不記建造者（船隻配置頁不顯示）')
    ref = vxk_info(os.path.join(CACHE, cfg['ships'][0]['vxk']))
    if ref and ref.get('meters_per_voxel') != info.get('meters_per_voxel'):
        log.append('⚠ 比例 %s 公尺／格，跟 %s 的 %s 不一樣 ⇒ 遊戲不會同時載這兩艘（模擬只吃同一個比例）' % (info.get('meters_per_voxel'), cfg['ships'][0]['name'], ref.get('meters_per_voxel')))
    cfg['ships'].append(ship)
    save(cfg)
    log.append('✓ 登記進船隻清單：%s（%s）—— 航速、靈活、船員照預設，要調到後台的船隻設定' % (name, sid))
    log.append(lock_put(ship['vxk']))                    # 指紋記在這艘自己的 config/ships/<代號>.json ⇒ 登記之後才記
    if build:
        chain = {}                                       # build --ship: the rope-binding rebuild starts from the product this one writes
        log += act_build_ship(sid, chain=chain) if only else act_build()
        log += act_ropebind([sid], only=sid if only else None, chain=chain)   # 繩端綁定（TASK-0716）：匯入時算好寫進檔頭、出報表
        log += act_ancbake([sid])                        # 找最近實心格的預烘（TASK-1229）：這一型開戰要查的先烘進 ships/anchor.js（匯入檢查照表讀）
        log += act_shipcheck([sid])                      # 匯入檢查：缺 meta、砲班站不滿、開場就掉的（只讀）
        log += act_showlod([sid])                        # 表演船的低模與貼圖（TASK-1104；js/60_showlod.js）：沒烘過的這一型烘進 ships/showlod.js（堡壘、砲台不烘）
    else:
        log.append('· --no-build ⇒ 表演船低模沒烘（烘要讀成品）；之後 build 的最後一行會列出要烘的型')
    return log


def act_reimport(sid, work=None, build=True, only=False):   # only: as in act_import
    cfg = load()
    s = next((x for x in cfg['ships'] if x['id'] == sid), None)
    if not s:
        raise Fail('沒有代號 %s 的船' % sid)
    dest = os.path.join(CACHE, s['vxk'])
    old = vxk_info(dest)
    work = (work or '').strip() or s.get('work') or (old or {}).get('work')
    if not work:
        raise Fail('不知道 %s 是哪件雕刻作品 ⇒ 帶 --work' % s['name'])
    os.makedirs(CACHE, exist_ok=True)
    tmp = dest + '.new'
    try:
        export(work, tmp)
    except RuntimeError as e:
        raise Fail(str(e))
    new = vxk_info(tmp)
    log = ['%s（%s）← %s　上一版 → 這一版：' % (s['name'], s['vxk'], work)] + vxk_diff(old, new)
    if old and old['sha256'] == new['sha256']:
        os.remove(tmp)
        log.append('＝ 檔案逐位元組相同 ⇒ 不換、不重建')
        return log
    if old:                                              # 差在哪：VoxelKit 的對拍（格子逐格逐色、header 逐欄；exported_at 不比）
        code, out = run([sys.executable, '-I', os.path.join(VKD, 'vxk_compare.py'), dest, tmp, '--max', '12'], cwd=VKD)
        log += ['  內容對拍（vxk_compare.py）：'] + ['    ' + l for l in out.strip().splitlines()[2:]] if code in (0, 1) else ['  ⚠ vxk_compare.py 跑不起來（exit %d）：%s' % (code, out.strip()[-300:])]
        if code == 0:                                    # 只差匯出時間 ⇒ 換了只會讓成品多一份 diff、戰局一位元都不變
            os.remove(tmp)
            log.append('＝ 內容相同（只差匯出時間）⇒ 不換、不重建')
            return log
        os.replace(dest, dest + '.prev')
    os.replace(tmp, dest)
    log.append('✓ 換上新的 .vxk（上一版留成 %s.prev）' % s['vxk'])
    log.append(lock_put(s['vxk']))
    dirty = False
    if s.get('work') != work:
        s['work'] = work
        dirty = True
    if new.get('owner') and s.get('author') != new['owner']:   # 建造者跟著 .vxk 檔頭的 owner 走（換了作者的作品、或以前匯入時還沒記）
        log.append('  建造者：%s → %s' % (s.get('author') or '（沒記）', new['owner']))
        s['author'] = new['owner']
        dirty = True
    if dirty:
        save(cfg)
    if build:
        chain = {}                                       # build --ship: the rope-binding rebuild starts from the product this one writes
        log += act_build_ship(sid, chain=chain) if only else act_build()
        log += act_ropebind([sid], only=sid if only else None, chain=chain)   # 繩端綁定（TASK-0716）：新的 .vxk 沒有 bind ⇒ 算好寫進去
        log += act_ancbake([sid])                        # 找最近實心格的預烘（TASK-1229）：.vxk 換了 ⇒ 指紋對不上 ⇒ 這一型重烘
        log += act_shipcheck([sid])                      # 匯入檢查（只讀）
        log += act_showlod([sid])                        # 表演船的低模與貼圖（TASK-1104）：.vxk 換了 ⇒ 指紋對不上 ⇒ 這一型重烘（不重烘的話遊戲裡這一型退回原模）
    else:
        log.append('· --no-build ⇒ 表演船低模沒烘（烘要讀成品）；之後 build 的最後一行會列出要烘的型')
    return log


def vxk_guns(path, guns):
    """這艘船各砲種幾門（後台的砲設定頁、船隻卡片用）：模型 meta kind=gun 的 gun 代號 ⇒ 砲種 key（跟遊戲 10_ship.js modelKind 同一套：不認得的代號當長砲）。
    沒有 meta 的舊模型照名字（carronade／chase／…/砲-S1）認。讀不到 ⇒ None。"""
    if not os.path.exists(path):
        return None
    try:
        h = vxk_header(open(path, 'rb').read())
    except Exception:
        return None
    code = {g.get('code'): k for k, g in guns.items()}
    out = {}
    for m in (h.get('rig') or {}).get('models') or []:
        mt, nm = m.get('meta') or {}, m.get('name') or ''
        if mt.get('kind') == 'gun':
            k = code.get(mt.get('gun'), 'long')
        elif mt.get('kind'):
            continue
        else:
            k = 'carr' if 'carronade' in nm else 'chase' if 'chase' in nm else 'long' if re.search(r'/砲-[SP]\d+$', nm) else None
        if k:
            out[k] = out.get(k, 0) + 1
    return out


# ── 零件表（TASK-0714；js/38_fit.js）：換裝要用的砲從哪一艘拿 ──
# 每一種砲（砲種表的鍵；弩砲這類 weapon 不收）× 砲架類別（meta mount；沒寫 ＝ carriage）一門：照 ships 的順序、模型的順序，第一門有 id、有固定點 breech 與 muzzle 的。
# 只記「哪一艘的哪一門」（⛔ 不把網格另存一份：船檔裡本來就有，22 種另存 ~120 KB ＝ 成品 +6%）；遊戲要用才載那艘的船檔。重匯拿掉了那一門 ⇒ check 會叫，重跑 parts。
FIT_KINDS = ('oar', 'rudder', 'propeller', 'wheel', 'wheel_stand', 'light', 'lantern', 'boat', 'capstan', 'binnacle', 'grating', 'deco', 'anchor', 'engine', 'boiler')   # js/38_fit.js FIT_KINDS（第二段：本來就是模型的零件；第四段 TASK-0793：錨、自帶格子的主機與鍋爐）


def fit_deco(mt):
    v = mt.get('deco')
    return v not in (None, '', 0, '0', False)


def parts_scan(cfg):
    G = cfg.get('guns') or {}
    code = {g.get('code'): k for k, g in G.items()}
    wpn = {g['weapon']: k for k, g in G.items() if g.get('weapon')}
    out, other, seen = {}, {}, {}
    for s in cfg['ships']:
        p = os.path.join(CACHE, s.get('vxk') or '')
        if not s.get('vxk') or not os.path.exists(p):
            continue
        h = vxk_header(open(p, 'rb').read())
        for m in (h.get('rig') or {}).get('models') or []:
            mt, pts = m.get('meta') or {}, m.get('points') or {}
            if mt.get('kind') != 'gun' or not mt.get('id') or 'muzzle' not in pts or 'breech' not in pts:
                continue
            t = wpn.get(mt.get('weapon')) or code.get(mt.get('gun'), 'long')
            if (G.get(t) or {}).get('weapon'):
                continue
            out.setdefault(t, {}).setdefault(str(mt.get('mount') or 'carriage'), '%s#%s' % (s['id'], mt['id']))
        M = (h.get('rig') or {}).get('meshes') or []
        for m in (h.get('rig') or {}).get('models') or []:          # 第二段：每一種 kind 不同長相的每一件（網格＋換色＋固定點名字一樣的只收第一件）
            mt = m.get('meta') or {}
            k = mt.get('kind') or ('deco' if fit_deco(mt) else '')
            if k not in FIT_KINDS or not mt.get('id') or (k == 'engine' and mt.get('engine') == 'organ'):   # 管風琴（魔法動力源）不當零件（js/38_fit.js fitOrgan）
                continue
            me = M[m['mesh']] if isinstance(m.get('mesh'), int) and m['mesh'] < len(M) else None
            if not me:
                continue
            sig = hashlib.sha1(json.dumps([me.get('verts'), me.get('tris'), m.get('mats') or me.get('mats'), sorted((m.get('points') or {}).keys())], separators=(',', ':')).encode()).hexdigest()
            if sig in seen.setdefault(k, set()):
                continue
            seen[k].add(sig)
            other.setdefault(k, {})['%s#%s' % (s['id'], mt['id'])] = '%s・%s' % (s.get('name', s['id']), m['name'].split('/')[-1])
    o = {'guns': {t: dict(sorted(v.items())) for t, v in sorted(out.items())}}
    for k in FIT_KINDS:
        if other.get(k):
            o[k] = other[k]
    return o


def act_parts(check=False):
    cfg = load()
    new, old = parts_scan(cfg), cfg.get('parts')
    G = cfg.get('guns') or {}
    lines = ['  %s（%s）：%s' % (t, (G.get(t) or {}).get('name', '?'), '、'.join('%s %s' % (c, r) for c, r in v.items())) for t, v in new['guns'].items()]
    lines += ['  %s：%d 件' % (k, len(new[k])) for k in FIT_KINDS if k in new]
    miss = [t for t, g in G.items() if not g.get('weapon') and t not in new['guns']]
    lines += ['  （船上都沒有、換不進來：%s）' % '、'.join(miss)] if miss else []
    if new == old:
        return ['✓ 零件表跟 _cache 對得上（%d 種砲）' % len(new['guns'])] + lines
    if check:
        raise Fail('\n'.join(['✗ 零件表 config parts 跟 _cache 對不上（重匯拿掉了、或多了一種砲）⇒ python -I admin.py parts'] + lines))
    cfg['parts'] = new
    save(cfg)
    return ['✓ 零件表寫進 config/game.json parts（%d 種砲；重建才吃得到）' % len(new['guns'])] + lines


def act_state():
    cfg = load()
    r = GitRead('HEAD:')
    try:
        committed = src_cfg(r)[0]
    except (Fail, ValueError):
        committed = None
    finally:
        r.close()
    infos = {}
    for s in cfg['ships']:
        p = os.path.join(CACHE, s['vxk'])
        infos[s['id']] = vxk_info(p)
        if infos[s['id']] is not None:
            infos[s['id']]['guns'] = vxk_guns(p, cfg.get('guns') or {})   # 各砲種幾門（後台的砲設定頁，TASK-0621）
    return {'config': cfg, 'committed': committed,
            'ships': infos,
            'built': os.path.getmtime(OUT) if os.path.exists(OUT) else None, 'saved': max([os.path.getmtime(CFG_P)] + [os.path.getmtime(os.path.join(SHIPS_D, f)) for f in work_ls(SHIPS_REL)]),
            'paths': {'config': CFG_P, 'out': OUT, 'cache': CACHE}}


def act_defaults(lim):
    """出廠預設值（Tim 2026-10-15：「用一樣的頁面去設定出廠預設值」）：遊戲的細節設定頁（/game?admin=defaults）送來 { 鍵: 值 } ⇒ 只改 lim[鍵] 的第三格（預設），上下限不動；照樣過 validate 才存。"""
    if not isinstance(lim, dict) or not lim:
        raise Fail('沒有要改的預設值')
    prev = load()
    new = json.loads(json.dumps(prev))
    L, log, bad = new.get('lim') or {}, [], []
    for k, v in lim.items():
        if k not in L or not isnum(v):
            bad.append(k)
            continue
        lo, hi, d = L[k][0], L[k][1], L[k][2]
        if not (lo <= v <= hi):
            bad.append('%s（%s 不在 %s～%s）' % (k, v, lo, hi))
            continue
        if v != d:
            L[k][2] = v
            log.append('  %s：%s → %s' % (k, d, v))
    if bad:
        raise Fail('這幾項不是滑桿的鍵或超出範圍，整批沒有存：' + '、'.join(bad))
    if not log:
        return ['（預設值都一樣，沒有存）']
    E = validate(new, prev)
    if E:
        raise Fail('設定不合法，沒有存：\n' + '\n'.join('  ✗ ' + e for e in E))
    save(new)
    return ['✓ 出廠預設改了 %d 項（config/game.json lim；重建之後遊戲才吃得到）：' % len(log)] + log


FURN_KEYS = ('tpm', 'crew', 'cap', 'hold', 'rate', 'doc', 'hp', 'buff.heal', 'staff.surgeon', 'staff.carpenter', 'staff.sailmaker', 'auto', 'autoDeck', 'wood', 'cloth', 'carry')            # 道具設定頁（js/67_furncfg.js FURN_ITEMS）調得到的那幾格
DRVP_KEYS = ('lo', 'hi', 'wet', 'cell', 'hpK')                                  # 同一頁的動力件（DRV_ITEMS ⇒ config drvparts）

# 問題回報的 Discord webhook（Tim 2026-10-18「那妳先把網址加密在填吧(工具直接填加密後的)」）：game.json 只存 x1:<base64url>，遊戲（js/01_gl.js hookDec）解開。
#   ⚠ 是混淆、不是加密：遊戲自己要解得開 ⇒ 鑰匙跟著成品公開。擋的是掃 repo 找 webhook 的機器人與順手一瞥，擋不住有心翻程式的人。
#   x1 ＝ UTF-8 位元組逐位 XOR HOOK_KEY（循環）再 base64url（不補 =）。鑰匙兩處：這裡、js/01_gl.js HOOK_KEY（⛔ 改一邊另一邊解不開 ⇒ 遊戲沒有「送出回報」）。
HOOK_KEY = b'Blockside/report/x1'
HOOK_RE = re.compile(r'^https://(discord|discordapp)\.com/api/webhooks/\d+/[A-Za-z0-9_-]+$')


def hook_enc(url):
    b = url.encode('utf-8')
    return 'x1:' + base64.urlsafe_b64encode(bytes(c ^ HOOK_KEY[i % len(HOOK_KEY)] for i, c in enumerate(b))).decode('ascii').rstrip('=')


def hook_dec(s):
    try:
        t = s[3:]
        b = base64.urlsafe_b64decode(t + '=' * (-len(t) % 4))
        return bytes(c ^ HOOK_KEY[i % len(HOOK_KEY)] for i, c in enumerate(b)).decode('utf-8')
    except Exception:
        return ''


def act_keys(keys):
    """鍵位的出廠預設值（Tim 2026-10-17：「不是後台 而是遊戲中(後台可以設定預設值)」）：遊戲的鍵位設定頁（/game?admin=keys，js/66_keys.js）送來 { 動作: 鍵 }
    ⇒ 蓋進 config/game.json 的 keys（沒有就建）；照樣過 validate 才存。同一個模式撞鍵由遊戲那頁先對調好（這裡不知道動作屬於哪個模式）。"""
    if not isinstance(keys, dict) or not keys:
        raise Fail('沒有要改的鍵')
    prev = load()
    new = json.loads(json.dumps(prev))
    K, log = new.get('keys') or {}, []
    for a, k in keys.items():
        if not isinstance(a, str) or not isinstance(k, str):
            raise Fail('格式不對：' + repr(a))
        if K.get(a) != k:
            log.append('  %s：%s → %s' % (a, json.dumps(K.get(a), ensure_ascii=False), json.dumps(k, ensure_ascii=False)))
            K[a] = k
    if not log:
        return ['（鍵位的預設都一樣，沒有存）']
    new['keys'] = K
    E = validate(new, prev)
    if E:
        raise Fail('設定不合法，沒有存：\n' + '\n'.join('  ✗ ' + e for e in E))
    save(new)
    return ['✓ 鍵位的出廠預設改了 %d 個（config/game.json keys；重建之後遊戲才吃得到）：' % len(log)] + log


def act_furniture(furn, drv=None):
    """道具的出廠預設值（Tim 2026-10-16：「一樣是開發後台調預設 玩家後台套同一個UI」）：遊戲的道具設定頁（/game?admin=furn）送來 { 道具: { 鍵: 值 } }
    ⇒ 改 furniture[道具][鍵]（buff.heal ＝ furniture[道具].buff.heal）；只認 FURN_KEYS、而且那一種本來就有那一格；照樣過 validate 才存。
    drv ＝ 同一頁的動力件 { 種類: { 鍵: 值 } } ⇒ 改 drvparts[種類][鍵]（只認 DRVP_KEYS、那一種本來就有那一格）。"""
    furn, drv = furn or {}, drv or {}
    if not isinstance(furn, dict) or not isinstance(drv, dict) or not (furn or drv):
        raise Fail('沒有要改的道具')
    prev = load()
    new = json.loads(json.dumps(prev))
    FU, log, bad = new.get('furniture') or {}, [], []
    DP = new.get('drvparts') or {}
    for kd, kv in drv.items():
        if kd not in DP or not isinstance(kv, dict):
            bad.append('drv:' + str(kd))
            continue
        for k, v in kv.items():
            if k not in DRVP_KEYS or k not in DP[kd] or not isnum(v) or v < 0:
                bad.append('drv:%s.%s' % (kd, k))
                continue
            if DP[kd][k] != v:
                log.append('  %s（%s，動力件）%s：%s → %s' % (kd, DP[kd].get('name', ''), k, DP[kd][k], v))
                DP[kd][k] = v
    for fid, kv in furn.items():
        if fid not in FU or not isinstance(kv, dict):
            bad.append(str(fid))
            continue
        for k, v in kv.items():
            path = k.split('.')
            box = FU[fid].get(path[0]) if len(path) > 1 else FU[fid]
            leaf = path[-1]
            if k not in FURN_KEYS or not isinstance(box, dict) or leaf not in box or not isnum(v) or v < 0:
                bad.append('%s.%s' % (fid, k))
                continue
            if box[leaf] != v:
                log.append('  %s（%s）%s：%s → %s' % (fid, FU[fid].get('name', ''), k, box[leaf], v))
                box[leaf] = v
    if bad:
        raise Fail('這幾項不是道具設定調得到的格，整批沒有存：' + '、'.join(bad))
    if not log:
        return ['（道具的預設都一樣，沒有存）']
    E = validate(new, prev)
    if E:
        raise Fail('設定不合法，沒有存：\n' + '\n'.join('  ✗ ' + e for e in E))
    save(new)
    return ['✓ 道具的出廠預設改了 %d 項（config/game.json furniture、drvparts；重建之後遊戲才吃得到）：' % len(log)] + log


def act_hook(url):
    """admin.py hook：明文網址（標準輸入）⇒ x1:… 寫進 config/game.json 的 report.webhook —— 只換那一格的字（其他排版不動）；照樣過 validate。印出來的只有解開後的 id 與 token 長度。"""
    url = (url or '').strip()
    if url and not HOOK_RE.match(url):
        raise Fail('不是 Discord webhook 網址（https://discord.com/api/webhooks/<id>/<token>），沒有存')
    enc = hook_enc(url) if url else ''
    if url and hook_dec(enc) != url:
        raise Fail('加密後解不回原文（HOOK_KEY 壞了？），沒有存')
    text = open(CFG_P, encoding='utf-8').read()
    rx = re.compile(r'("report"\s*:\s*\{[^{}]*?"webhook"\s*:\s*)"[^"]*"')
    if not rx.search(text):
        raise Fail('config/game.json 找不到 report.webhook 那一格（先在設定後台存一次「問題回報」）')
    new_text = rx.sub(lambda m: m.group(1) + json.dumps(enc), text, count=1)
    prev = load()
    new = dict(json.loads(new_text), ships=prev['ships'])   # FAR-85：ships 在 config/ships/，這一格以外照舊
    E = validate(new, prev)
    if E:
        raise Fail('設定不合法，沒有存：\n' + '\n'.join('  ✗ ' + e for e in E))
    with open(CFG_P, 'w', encoding='utf-8', newline='') as f:
        f.write(new_text)
    if not url:
        return ['✓ 清掉了 report.webhook（遊戲不再有「送出回報」；重建之後生效）']
    hid = url.rstrip('/').split('/')[-2]
    return ['✓ report.webhook ＝ 加密後的網址（webhook id %s、token %d 字；解開驗過 ＝ 原文）—— 重建之後遊戲才有「送出回報」' % (hid, len(url.rsplit('/', 1)[1]))]


def act_save(new):
    prev = load()
    RP = new.get('report') if isinstance(new, dict) else None
    if isinstance(RP, dict) and isinstance(RP.get('webhook'), str) and HOOK_RE.match(RP['webhook'].strip()):
        RP['webhook'] = hook_enc(RP['webhook'].strip())    # 設定後台貼的明文 ⇒ 存成 x1:…（見 hook_enc）；明文不落地
    E = validate(new, prev)
    if E:
        raise Fail('設定不合法，沒有存：\n' + '\n'.join('  ✗ ' + e for e in E))
    save(new)
    return ['✓ 存了 config/game.json＋config/ships/（重建之後遊戲才吃得到）']


# ───────────────────────── 本機後台 ─────────────────────────
class Exclusive(HTTPServer):
    """埠被佔就綁不上。⛔ HTTPServer 預設開 SO_REUSEADDR：Windows 上那是「可以搶別人正在聽的埠」⇒ 第二次雙擊捷徑會再開一個、兩個一起聽（量過）。"""
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def serve(port, do_open=False):
    hosts = {'127.0.0.1:%d' % port, 'localhost:%d' % port}

    class H(BaseHTTPRequestHandler):
        timeout = 10                                 # 一次只服務一個連線（Exclusive）⇒ 瀏覽器預先開好、不送請求的連線（Chrome preconnect）會把整個後台卡住；閒置 10 秒就放掉

        def log_message(self, fmt, *a):
            sys.stderr.write('  %s %s\n' % (self.command, self.path))

        def send(self, code, body, ctype='application/json; charset=utf-8'):
            b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(b)

        def guard(self, write):
            # 只認本機、寫入要帶自訂標頭（別的網頁的表單送不出它；跨來源的 fetch 會先問 OPTIONS，這裡不答）
            if self.headers.get('Host') not in hosts:
                self.send(403, {'ok': False, 'log': ['只接受 127.0.0.1／localhost']})
                return False
            if write and self.headers.get('X-Admin') != '1':
                self.send(403, {'ok': False, 'log': ['缺 X-Admin 標頭']})
                return False
            return True

        def body(self):
            n = int(self.headers.get('Content-Length') or 0)
            return json.loads(self.rfile.read(n).decode('utf-8') or '{}')

        def do_GET(self):
            if not self.guard(False):
                return
            if self.path == '/favicon.ico':
                return self.send(204, b'', 'image/x-icon')
            path = self.path.split('?')[0]
            if path in ('/', '/index.html'):
                return self.send(200, open(PAGE, 'rb').read(), 'text/html; charset=utf-8')
            if path == '/game':                      # 後台嵌的甲板與艙房編輯器（成品 ?admin=rooms；要船型的格子 ⇒ 用建好的成品）；出廠預設值（?admin=defaults：細節設定頁）
                if not os.path.exists(OUT):
                    return self.send(404, {'ok': False, 'log': ['還沒建置成品']})
                return self.send(200, open(OUT, 'rb').read(), 'text/html; charset=utf-8')
            if path.startswith('/ships/') and SHIP_NAME_RX.match(path[7:]):    # 拆檔的成品：/game 那一頁照相對路徑要的船檔
                p = os.path.join(ROOT, 'ships', path[7:])
                if os.path.isfile(p):
                    return self.send(200, open(p, 'rb').read(), 'text/javascript; charset=utf-8')
            if self.path == '/api/state':
                return self.send(200, dict(act_state(), ok=True))
            self.send(404, {'ok': False, 'log': ['沒有這一頁']})

        def do_PUT(self):
            self.do_POST()

        def do_POST(self):
            if not self.guard(True):
                return
            try:
                b = self.body()
                if self.path == '/api/config':
                    log = act_save(b.get('config'))
                elif self.path == '/api/defaults':
                    log = act_defaults(b.get('lim'))
                elif self.path == '/api/keys':
                    log = act_keys(b.get('keys'))
                elif self.path == '/api/furniture':
                    log = act_furniture(b.get('furn'), b.get('drv'))
                elif self.path == '/api/build':
                    log = act_build()
                elif self.path == '/api/import':
                    log = act_import(b.get('work'), b.get('id'), b.get('name'))
                elif self.path == '/api/reimport':
                    log = act_reimport(b.get('id'), b.get('work'))
                elif self.path == '/api/cache':
                    log = act_cache()
                else:
                    return self.send(404, {'ok': False, 'log': ['沒有這個動作']})
                self.send(200, {'ok': True, 'log': log})
            except Fail as e:
                self.send(400, {'ok': False, 'log': [str(e)]})
            except Exception as e:                       # 工具本身的錯：原樣回報，伺服器不停
                self.send(500, {'ok': False, 'log': ['%s: %s' % (type(e).__name__, e)]})

    url = 'http://127.0.0.1:%d/' % port
    try:
        srv = Exclusive(('127.0.0.1', port), H)         # 一次一個請求 ⇒ 存檔、建置、匯入不會同時寫
    except OSError:
        # 埠被佔：是已經開著的設定後台 ⇒ 只開頁面（雙擊捷徑兩次不會報錯）；是別的程式 ⇒ 說清楚、換埠
        try:
            with urllib.request.urlopen(url + 'api/state', timeout=5) as r:
                mine = json.loads(r.read().decode('utf-8')).get('ok') is True
        except Exception:
            mine = False
        if not mine:
            raise Fail('埠 %d 被別的程式佔了 ⇒ 帶 --port <別的埠>' % port)
        print('設定後台已經開著：%s' % url, flush=True)
        if do_open:
            webbrowser.open(url)
        return
    print('設定後台：%s　（Ctrl+C 或關掉這個視窗就結束；只聽本機）' % url, flush=True)
    if do_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='《憲法號對轟》設定後台（TASK-0542）')
    sp = ap.add_subparsers(dest='op', required=True)
    sp.add_parser('check')
    s = sp.add_parser('metaspec', help='meta 規格表（config/meta_kinds.json）對拍：規格表本身、每艘船用到的 kind、造船規格文件（TASK-0672）')
    s.add_argument('--doc', help='造船規格的檔案（不給 ⇒ senate cmd doc 讀）')
    s = sp.add_parser('shipcheck', help='匯入檢查：缺 meta、砲班站不滿、開場就掉的 ⇒ reports/shipcheck_<船>.md（import／reimport／metasync 之後會自動跑）')
    s.add_argument('--id', action='append', help='哪一艘（可以給好幾次）；不給 ＝ 每一艘')
    s.add_argument('--selftest', action='store_true', help='反向對照：在記憶體裡把一件家具往下搬進甲板、一個人搬到半空，「穿模」「開場就摔」都要多報一條（admin.py SCTEST）')
    s = sp.add_parser('fleetcheck', help='全船前後對照（FAR-87）：每艘船在 --base 那一版的成品和工作區的成品各跑一次匯入檢查、逐條比 ⇒ reports/fleetcheck.md；有一艘多出 ✗／⚠ ⇒ exit 1。改船員、家具、取用點、甲板高度這類遊戲規則時，交審查前跑一次')
    s.add_argument('--base', default='HEAD', help='跟哪一版比（commit、分支名；預設 HEAD ＝ 還沒提交的改動之前）')
    s.add_argument('--id', action='append', help='哪一艘（可以給好幾次）；不給 ＝ 每一艘')
    s = sp.add_parser('ladcheck', help='樓梯自檢（TASK-0838）：每座梯子的梯口有沒有洞、兩端站不站得住、走不走得出去 ⇒ reports/ladcheck_<船>.md（不給 --id ⇒ 每一艘，另寫 reports/ladcheck.md）；shipcheck 也會順手寫')
    s.add_argument('--id', action='append', help='哪一艘（可以給好幾次）；不給 ＝ 每一艘')
    s.add_argument('--selftest', action='store_true', help='反向對照：在記憶體裡把正常的梯子挪 2 格、出口前立柱子、head 四周圍牆、拿掉靠 head 那一頭幾柱，每一種都要報出來（admin.py LADTEST）')
    s = sp.add_parser('warnack', help='⚠ 確認不修（Blocksail TASK-1351）：--last 上一次的 ⚠ 與 key、--add <key> --by --note 確認（照上一次的內容）、--list 確認表、--clear <key> 拿掉；表在 src/config/warn_ack.json')
    for a in ('--add', '--clear', '--sig', '--by', '--note', '--check'):
        s.add_argument(a)
    s.add_argument('--last', action='store_true')
    s.add_argument('--list', action='store_true')
    s = sp.add_parser('showlod', help='表演船中那一級的低模（TASK-1104）：跑成品的 ?showlodbake=<船> 降採樣 ⇒ ships/showlod.js（指紋一樣不重烘）')
    s.add_argument('--id', action='append', help='哪一型（可以給好幾次）；不給 ＝ 每一型（不含堡壘、砲台）')
    s.add_argument('--force', action='store_true', help='指紋一樣也重烘')
    s.add_argument('--check', action='store_true', help='不烘，只列每一型對不對得上')
    s = sp.add_parser('thumbs', help='選船卡縮圖：沿用 Sharkside 的模型拍攝，更新 src/art/ships/ 圖集；模型換了 build 會擋')
    s.add_argument('--check', action='store_true', help='只驗縮圖來源、覆蓋與圖集雜湊，不寫')
    s.add_argument('--force', action='store_true', help='即使來源相同也重拍全部船型')
    s = sp.add_parser('atlas', help='海戰圖示的圖集：src/art/battle/*.png 縮成每格 48 px 的一張 atlas.png ＋ atlas.json（原圖改了 build 會擋）')
    s.add_argument('--check', action='store_true', help='不寫，只看圖集跟原圖對不對得上')
    s = sp.add_parser('ancbake', help='找最近實心格的預烘（TASK-1229）：跑成品的 ?ancbake=<船> 記下開戰時的每一次查詢 ⇒ ships/anchor.js（指紋一樣不重烘）')
    s.add_argument('--id', action='append', help='哪一型（可以給好幾次）；不給 ＝ 每一型')
    s.add_argument('--force', action='store_true', help='指紋一樣也重烘')
    s.add_argument('--check', action='store_true', help='不烘，只列每一型對不對得上')
    s = sp.add_parser('disp', help='排水量與壓艙物：每一型的空載／設計水線／滿載排水量、壓艙空間（＝ Blocksail 貨只換壓艙石的上限）、ships[].cargoT 的缺口與補法 ⇒ reports/disp.md')
    s.add_argument('--id', action='append', help='哪一艘（可以給好幾次）；不給 ＝ 每一艘（不含堡壘）')
    s.add_argument('--margin', type=float, help='滿載線比淹到最低砲甲板／頂層甲板低幾公尺（預設 0.3）')
    s = sp.add_parser('build')
    s.add_argument('--raw', action='store_true', help='原格式（不壓縮、船內嵌）；預設是壓縮版：每艘船的模型網格收成它自己的池子（同一份只存一次、頂點去重＋差值），_cache 不動')
    s.add_argument('--single', action='store_true', help='壓縮版但不拆檔：船照舊內嵌在 index.html（一個檔；封存、要單一檔案的地方用）。預設拆成入口＋ships/')
    s.add_argument('--code', action='store_true', help='只重建程式：入口 index.html 照工作區的來源重建、船檔 ships/ 照舊 —— 沒有 VoxelKit/_cache 的機器用；船變了、或照同一條路重做不出現在的成品 ⇒ 擋下')
    s.add_argument('--ship', metavar='代號', help='只建一艘：這艘（和它的改裝船家族）的船檔照 _cache 重建、換入口船清單上這幾格，其他船檔照舊 —— _cache 只要有這幾艘；別的船變了、或照同一條路重做不出現在的成品 ⇒ 擋下')
    s.add_argument('--base', help='--code、--ship：成品是照哪一版建的（不給 ⇒ HEAD，合併中再試 MERGE_HEAD）')
    s = sp.add_parser('shell', help='外掛外殼：拿建好的成品（入口；船檔共用）套別的遊戲的外殼（標題、樣式、掛鉤）寫成另一頁 —— 例 Blocksail 的 battle.html；格式見 admin.py「外掛外殼」')
    s.add_argument('cfg', help='外殼設定（JSON；裡面的路徑相對於它）')
    s.add_argument('--check', action='store_true', help='只比：那一頁是不是照現在的成品與外殼做的（舊了 ⇒ exit 1）')
    s = sp.add_parser('shellsync', help='外殼頁跟著核心：這份是別的遊戲的 submodule 時，外層的 shell.json、*/shell.json 裡 core 指到這份成品的頁全部重套（.githooks 的合併後／切換後／改寫後／提交後會叫）；沒有外層 ⇒ 什麼都不做')
    s.add_argument('--check', action='store_true', help='只比：有一頁舊了 ⇒ exit 1（外層的檢查用）')
    s.add_argument('--hook', help='誰叫的（印在第一行；.githooks 帶）')
    s = sp.add_parser('split-ships', help='一次性搬移（FAR-85）：game.json 的 ships、ship_cards.json、vxk_lock.json ⇒ 每艘一個檔 config/ships/<代號>.json；template.html 的船標籤清空；接著 build --code')
    s.add_argument('--no-build', action='store_true', help='只搬，不跑 build --code')
    sp.add_parser('remerge', help='合併後重建產物（FAR-85）：git merge 有衝突時，來源解完之後跑；入口、船檔、anchor.js、showlod.js、選船縮圖照兩邊建好的產物組回來（不用 _cache、不用 Chrome）')
    s = sp.add_parser('merge', help='合併分支：git merge --no-commit；若只有產物衝突（index.html／ships/*.js／縮圖）自動跑 remerge 並具名 stage')
    s.add_argument('ref', help='要合併進來的分支或 commit（例：release/dev）')
    s.add_argument('--no-ff', action='store_true', help='一律產生 merge commit')
    s = sp.add_parser('merge-driver-shipcfg', help='Git merge driver 內部入口（由 .gitattributes 呼叫）：逐船三路合併 ships/ships_cfg.js')
    s.add_argument('base')
    s.add_argument('ours')
    s.add_argument('theirs')
    sp.add_parser('reseg', help='船檔照現在的切法重切（不用 _cache：從船檔自己解回原文重切、解回來逐位元組相同才寫、換入口清單上的雜湊）—— 只有 ship_segments 的切法改了才要')
    s = sp.add_parser('snapshot', help='某一版的成品（入口＋它清單上的船檔＋ships/ 的預烘檔）取出到一個資料夾：拆檔之後 git show <版本>:index.html 只拿得到入口（對拍的對照組用這個）')
    s.add_argument('rev', help='commit、分支名')
    s.add_argument('to', help='資料夾（會寫 index.html、ships/）')
    sp.add_parser('verify', help='成品跟 _cache 原檔比（壓縮版照遊戲的讀法還原）')
    s = sp.add_parser('srccheck', help='成品跟來源對不對得上（TASK-0674）：成品裡的來源清單 vs 照工作區／暫存區／某一版重算')
    g = s.add_mutually_exclusive_group()
    g.add_argument('--staged', action='store_true', help='比暫存區（要提交的那一份）')
    g.add_argument('--rev', help='比某一版（commit、分支名都可以）')
    s.add_argument('--hook', choices=['pre-commit', 'pre-push'], help='git 鉤子用（.githooks/ 裡的兩支）')
    s = sp.add_parser('corejs', help='成品 index.html ⇒ blockside.js（BS.mount 掛進別人頁面的 shadow root；TASK-1271）')
    s.add_argument('--out', help='寫到哪（不給 ⇒ 只印讀數）')
    s.add_argument('--page', help='另外寫一頁掛載測試頁（blockside.js 放同一個資料夾）；量測用，不提交')
    s = sp.add_parser('layers', help='模擬層（20–54 號檔）直接用到上層的名字（TASK-0669；node 照作用域判）')
    s.add_argument('--src', help='另一份 src 目錄（量別的版本）')
    s.add_argument('--shell', action='store_true', help='改量核心直接用到外殼（主選單、設定頁；SHELL_UI）的名字、直接碰 #cover 裡的 DOM')
    s.add_argument('--page', action='store_true', help='改量核心直接綁在這一頁上的地方（document、window、網址…；TASK-1271 函式庫化）')
    s.add_argument('--every', action='store_true', help='--page：逐處列出（檔:行 字）')
    sp.add_parser('hooks', help='裝提交前／推送前的成品檢查：git config core.hooksPath .githooks（這個 repo 的每個 worktree 共用）')
    s = sp.add_parser('cache', help='_cache 缺的 .vxk 從雕刻作品重新匯出、跟指紋比；--all 每艘都比（比對來源）')
    s.add_argument('--all', action='store_true')
    sp.add_parser('fmt')
    s = sp.add_parser('serve')
    s.add_argument('--port', type=int, default=8642)
    s.add_argument('--open', action='store_true', help='開好之後用預設瀏覽器打開後台頁')
    s = sp.add_parser('import')
    s.add_argument('--work', required=True)
    s.add_argument('--id', required=True)
    s.add_argument('--name', required=True)
    s.add_argument('--variant-of', help='改裝船：原船的代號（TASK-0657；成品裡格子存成跟原船的差，原船要先匯入）')
    s.add_argument('--no-build', action='store_true')
    s.add_argument('--only', action='store_true', help='只建這艘（build --ship）：_cache 只要有這艘（改裝船連原船）；不加 ⇒ 整份建置')
    s = sp.add_parser('metasync', help='只同步 meta 與固定點（格子不動）')
    s.add_argument('--id', required=True)
    s.add_argument('--no-build', action='store_true')
    s = sp.add_parser('cells', help='只寫動力件、梯子、揚弾筒的格子清單（parts[].cellRuns；meta、格子不動）')
    s.add_argument('--id', required=True)
    s.add_argument('--no-build', action='store_true')
    s = sp.add_parser('ids', help='物件 id（TASK-0715；造船規格 §12）：每件關聯、模型發一個 <類別>-<序號>、指名別的部件的 meta 換成 id、寫回雕刻作品，再 metasync')
    s.add_argument('--id', action='append', required=True, help='哪一艘（可以給好幾次；改裝船排在原船後面）')
    s.add_argument('--dry', action='store_true', help='只列要發的號與要換的關聯，一筆都不寫')
    s.add_argument('--no-build', action='store_true')
    s = sp.add_parser('ropebind', help='繩端綁定（TASK-0716）：先建置、跑成品算每條繩兩端綁在哪寫進 .vxk 檔頭（遊戲照它、不猜）、出 reports/ropebind_<船>.md；檔頭變了再建置')
    s.add_argument('--id', action='append', help='哪一艘（可以給好幾次）；不給 ＝ 每一艘')
    s = sp.add_parser('relock', help='指紋改成 _cache 現在那份')
    s.add_argument('--id', required=True)
    s = sp.add_parser('parts', help='零件表（TASK-0714）：換裝用的砲從哪一艘拿（每一種砲 × 砲架類別一門），照 _cache 寫進 config/game.json parts；--check 只比')
    s.add_argument('--check', action='store_true')
    sp.add_parser('authors', help='建造者：每艘船照 _cache 那份 .vxk 檔頭的 owner 記 ships[].author（補以前匯入的船；不重建）')
    s = sp.add_parser('reimport')
    s.add_argument('--id', required=True)
    s.add_argument('--work')
    s.add_argument('--no-build', action='store_true')
    s.add_argument('--only', action='store_true', help='只建這艘（build --ship）：_cache 只要有這艘（改裝船家族一起）；不加 ⇒ 整份建置')
    sp.add_parser('hook', help='問題回報的 Discord webhook：從標準輸入讀明文網址（貼上、Enter；⛔ 不收參數 ⇒ 不留在指令歷史）⇒ 加密成 x1:… 寫進 config/game.json report.webhook（只換那一格）；空白一行 ＝ 清掉')
    o = ap.parse_args()
    try:
        if o.op == 'serve':
            return serve(o.port, o.open)
        if o.op == 'check':
            log = act_check()
        elif o.op == 'metaspec':
            log = act_metaspec(o.doc)
        elif o.op == 'shipcheck':
            log = act_sctest() if o.selftest else act_shipcheck(o.id)
        elif o.op == 'warnack':
            try:
                log = _warn_ack().cli(o)
            except ValueError as e:
                raise Fail(str(e))
        elif o.op == 'fleetcheck':
            log = act_fleetcheck(o.base, o.id)
        elif o.op == 'showlod':
            log = act_showlod(o.id, o.force, o.check)
        elif o.op == 'ancbake':
            log = act_ancbake(o.id, o.force, o.check)
        elif o.op == 'thumbs':
            log = act_thumbs(o.check, o.force)
        elif o.op == 'atlas':
            log = act_atlas(o.check)
        elif o.op == 'ladcheck':
            log = act_ladtest() if o.selftest else act_ladcheck(o.id)
        elif o.op == 'disp':
            log = act_disp(o.id, o.margin)
        elif o.op == 'build':
            if o.code and (o.raw or o.single):
                raise Fail('--code 不能跟 --raw、--single 一起用（--code 只換拆檔成品的入口）')
            if o.ship and (o.code or o.raw or o.single):
                raise Fail('--ship 不能跟 --code、--raw、--single 一起用（--ship 只換拆檔成品的船檔與入口）')
            if o.base and not (o.code or o.ship):
                raise Fail('--base 只給 --code、--ship 用')
            log = act_build_ship(o.ship, o.base) if o.ship else act_build_code(o.base) if o.code else act_build(not o.raw, o.single)
        elif o.op == 'reseg':
            log = act_reseg()
        elif o.op == 'split-ships':
            log = act_split_ships(not o.no_build)
        elif o.op == 'remerge':
            log = act_remerge()
        elif o.op == 'merge':
            log = act_merge(o.ref, o.no_ff)
        elif o.op == 'merge-driver-shipcfg':
            sys.exit(act_merge_driver_shipcfg(o.base, o.ours, o.theirs))
        elif o.op == 'shell':
            log = act_shell(o.cfg, o.check)
        elif o.op == 'shellsync':
            log = act_shellsync(o.check, o.hook)
            if not log:
                return
        elif o.op == 'snapshot':
            log = act_snapshot(o.rev, o.to)
        elif o.op == 'verify':
            log = act_verify()
        elif o.op == 'srccheck':
            log = act_srccheck(o.staged or o.hook == 'pre-commit', o.rev, o.hook)
        elif o.op == 'hooks':
            log = act_hooks()
        elif o.op == 'corejs':
            log = act_corejs(o.out, o.page)
        elif o.op == 'layers':
            log = act_page_layers(o.src, every=o.every) if o.page else act_shell_layers(o.src) if o.shell else act_layers(o.src)
        elif o.op == 'cache':
            log = act_cache(o.all)
        elif o.op == 'fmt':
            cfg = load()
            E = validate(cfg)
            if E:
                raise Fail('設定不合法：\n' + '\n'.join('  ✗ ' + e for e in E))
            if 'ships' in json.loads(work_read(CFG_REL).decode('utf-8')):
                write_text(CFG_P, dumps(cfg) + '\n')                # FAR-85 以前的格式（split-ships 之前排版用）
            else:
                save(cfg)
            log = ['✓ 重新排版 config/game.json＋config/ships/']
        elif o.op == 'relock':
            log = act_relock(o.id)
        elif o.op == 'authors':
            log = act_authors()
        elif o.op == 'parts':
            log = act_parts(o.check)
        elif o.op == 'metasync':
            log = act_metasync(o.id, not o.no_build)
        elif o.op == 'ids':
            log = []
            for i in o.id:
                log += act_ids(i, o.dry, not o.no_build and i == o.id[-1])
        elif o.op == 'ropebind':
            log = act_build() + act_ropebind(o.id)
        elif o.op == 'cells':
            log = act_cells(o.id, not o.no_build)
        elif o.op == 'import':
            log = act_import(o.work, o.id, o.name, not o.no_build, o.variant_of, o.only)
        elif o.op == 'hook':
            if sys.stdin.isatty():
                print('貼上 Discord webhook 網址後按 Enter（空白 ＝ 清掉）：', end='', flush=True)
            log = act_hook(sys.stdin.readline())
        else:
            log = act_reimport(o.id, o.work, not o.no_build, o.only)
    except Fail as e:
        print(str(e))
        sys.exit(1)
    print('\n'.join(log))
    if o.op in ('showlod', 'ancbake') and not o.check and any(l.lstrip().startswith('✗') for l in log):
        sys.exit(1)                                      # 有型沒烘成（TASK-1170）⇒ 不讓呼叫的人當成全過
    if o.op == 'atlas' and any(l.lstrip().startswith('✗') for l in log):
        sys.exit(1)                                      # atlas --check 對不上


if __name__ == '__main__':
    main()
