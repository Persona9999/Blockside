// ───────────────────────── 海圖塊的畫面（TASK-0721；只給人看） ─────────────────────────
// 每塊一份網格（P.bed：位置、法線、底色、紋理權重；照常吃陰影與霧），載進來（08_seabed.js 'bedChunk'）就排隊建、丟掉（'bedDrop'）就刪。
// 底質的顏色與程序紋理（Tim 2026-10-19：「是否可以嘗試讓不同地形用不同的顏色(甚至可以用程序生成紋理) 例如珊瑚礁(目前是綠色 可以參考現實顏色&外觀)」）：
//   每個頂點帶底色（bedCol）＋四種紋理的權重（BED_TEX：沙、草地、岩石、礁；相鄰兩種照頂點內插 ⇒ 交界平滑）；陸地照坡度、海拔再混進岩石。
//   片段照世界座標算紋理（不用貼圖檔）：沙 ＝ 細顆粒＋風紋；草地 ＝ 兩種尺度的斑駁、帶一點色相；岩石 ＝ 水平層理＋雜訊；
//   珊瑚礁 ＝ 一顆一顆的珊瑚頭（細胞雜訊，約 3 m 一顆）照實物配色 —— 赭、黃褐、橄欖褐為主，夾珊瑚藻的粉、紫，頭與頭之間是淺色的礁沙。
//   紋理細節照距離淡掉（250 m～1.8 km）⇒ 遠處只剩底色、不閃；底色挑成紋理的平均色 ⇒ 淡掉時顏色不跳。
//   近看（Tim 2026-10-20「是否可以強化一下近看地形時的紋理(一樣用程式生成)」）：70～260 m 以內再疊一層細的 ——
//     沙：細風紋、顆粒、海面上 0.6 m 內的濕沙（深一點、有反光）、再往上一條打上岸的海草與貝殼；草地：草叢、順一個方向的草葉紋、露土的斑塊、零星小花；
//     岩石：粗糙柔和的坑洞、顆粒、地衣斑（2026-10-20 拿掉裂縫網、粗一級）；珊瑚礁：頭鼓起來、表面細紋；海底泥沙：水流沙紋。
//     凹凸：每種另外給一個微高度 hb（公尺），照螢幕導數擾動法線（Mikkelsen 的 surface gradient，不多算雜訊）⇒ 光照看得出起伏；陰影照舊用網格的法線。
//     細的那幾層照一個像素佔幾公尺（fw）淡掉（baa：一個週期不到兩三個像素就不畫）⇒ 斜看、遠一點都不閃。
//   在用的那幾圈（中心 ± ring）每 8 m 一點、預載的那一圈每 16 m；四邊往下垂 40 m 的裙邊 ⇒ 粗細不同的兩塊接在一起也看不到縫。
//   水下的部分由海面的折射（07_gfx.js 折射：高）透出來，越深越被水的顏色蓋掉 ⇒ 礁、沙洲在淺水裡看得出顏色。
// 遠景（BEDFAR）：載入的 5×5 以外也要看得到島 ⇒ 整個海域有檔的塊每塊照 32 m 抽一份粗網格（bedMesh stride 8），開戰後在背景一塊一塊讀
//   （08_seabed.js bedPeek：⛔ 不放進模擬查的那一份；離開戰位置近的先讀），網格建好就丟掉解碼的資料。那一塊有細的（BEDGL）就畫細的、沒有才畫粗的 ⇒ 不疊在一起。
//   多遠看得到：鏡頭的遠裁切面 5 km（03_camera.js）、地形的霧淡成 0.4 倍（BED_FOG）⇒ 晴天 4 km 外還剩一成的輪廓。
// 岸邊的白沫（BEDFOAM）：5×5 那幾塊的高度照 8 m 一格放進一張貼圖（RGBA16F、雙線性；r ＝ 高度），海的著色器（01_gl.js）照「海面 − 海底」< 2 m 畫一圈白沫。只給人看。
//   同一張的 g、b ＝ 河口場（BEDMOUTH，下面 bedMouthField）：海面抬高多少、海畫幾成。
// 內陸水（BEDWAT；TASK-0768，海圖塊的段 3：src/MAP_CHUNK.md §4）：湖、河、瀑布照「高度＋水深」畫一層水面（淡水的顏色、照水深變透），只給人看、⛔ 模擬不讀。
//   有內陸水的塊才有一份水面網格（g.w，跟著那一塊的地形網格建、丟）：在用的那幾圈每個取樣點一個頂點（4 m；河窄，8 m 一點會斷）、遠景照地形同一個點距；
//   有水的點 ⇒ 那一點的水面（湖是平的、河照每一點）；格子的其他角（岸上）⇒ 旁邊有水的點裡最低的水面、水深 0（全透）⇒ 跟岸的地形交出岸線、邊上淡出去。
//   瀑布：水面在崖口陡降 ⇒ 網格本身就是一面陡的水幕；片段照坡度把陡的那幾格畫成白的、往下流的條紋（水花之後）。
//   有內陸水的塊，地形在用的那幾圈也是 4 m 一點（bedLod）⇒ 窄的河床不會被 8 m 一點抹平、蓋過水面。
//   流動、平滑（Tim 2026-10-27「讓河流有流動感 並平滑(目前階梯明顯)」）：頂點多帶水流（段 4，m/s）與法線（照旁邊的水面算）⇒ 不再一個三角形一個平面；
//     水面先照旁邊的有水點抹一次（差 0.35 m 以內才抹 ⇒ 分米捨入的小台階抹掉、瀑布不動；塊的四邊不抹 ⇒ 跟隔壁那一塊接得起來）。
//     片段的漣漪、順流的條紋照水流往下游推（兩層錯開半個週期、輪流淡入淡出 ⇒ 不會越推越扭），流得越快越明顯。
//   跟海接（河口場 BEDMOUTH）：離海 BED_MOUTH.band 公尺內河面淡出、底下的海（抬到河面那麼高）透出來；畫的時候往鏡頭推一點（polygonOffset）⇒ 跟同高的海不搶深度。
// 河口場（BEDMOUTH；Tim 2026-10-27「河海交界處(整體優化 而非針對某地) 目前有明顯分界 破圖 且水太淺」「可以參考漩渦 讓海水在這部分稍微抬高嗎」）：
//   以前河道底低於 0 的那一段被海「淹」進去（8 m 遮罩）、再上去被 32 m 的遮罩一塊一塊切掉 ⇒ 河面底下疊著 0 m 的海（同高就搶深度、一塊一塊的方塊），切的地方一條直線；
//   河面比 0 高的河口 ⇒ 河面在岸上一刀斷掉、外面是平的淺海。
//   ⇒ 跟白沫同一張 8 m 的格（bedMouthField）：河接海的那幾格（內陸水、水面在 low～top，旁邊一格是海）＝ 源頭；
//     河道裡離源頭 band 公尺內 ＝ 交接帶：海抬到那一格的河面、畫的成數從 1 淡到 0（河面反過來淡入），再往上游整段不畫海；
//     海（離源頭 reach 公尺內，只走海的格）：抬高量 ＝ 交接帶的河面（帶出去、四鄰平均鬆弛 it 次）× 照離源頭多遠的平滑衰減（1 → 0）
//       ⇒ 像漩渦的漏斗一樣平滑地凸起來（只是往上）、接上河面，不再一道坎；岸上 0；
//     同一圈的海混進河水的顏色與濁度（羽流 P，a 通道）⇒ 河面淡出、海接手的時候顏色不跳。
//     接不了海的內陸水（湖、高處的河、低於海平面的湖）與它旁邊一格的岸：不畫海（交給地形與 32 m 遮罩，照以前）。
//   物理也照同一份抬高量（08_sea.js seaH：海的那一份 ＋ bedLift；河裡照舊是河面）⇒ 船浮在畫出來的水面上。沒有內陸水 ⇒ 整張 g 0、b 1（畫面、物理逐位元組不變）。
// 低於海平面的乾地（BEDDRY；例：恩里基約湖 −40 m 的湖岸與湖）：0 m 的海面會蓋住它 ⇒ 一張遮罩（BED_DRY_SP 公尺一格、蓋整個海域的窗），海與遠海的著色器照它丟掉海面（01_gl.js BED_DRY_GLSL）。
//   只算有「不是海（陸地 ≥ 10 或內陸水）而且地面低於 0」的點的塊：那一塊每一格裡的點全都不是海 ⇒ 遮；岸邊那一格裡有海的點 ⇒ 不遮 ⇒ 海岸照舊。
//   沒有這種點的塊不算 ⇒ 沒有的海域整段跳過（uDryOn 0 ⇒ 畫面逐位元組不變；托爾圖加 43 塊 0 點）。
//   另外（2026-10-21）跟海斷開的低地也遮：8 m 一格、照城鎮整過地的地面，只走水格從海往裡淹，淹不到的水坑、離海超過一條岸帶的低地不畫海（bedDryTex）。
//   水體（TASK-1231）：海圖本身是水的格（挖回來的河、港內水道）直接算海、不靠連到窗邊；內陸水（湖、河）整個窗都不畫海，只留接海的河口交接帶（bedDryH）。
if (Q.get('shore') === '0') BED_SHORE.on = false;                     // 岸邊細分、起伏關掉（反向對照）
var BEDGL = {}, BEDGL_Q = [], BEDGL_ID = null, BED_FOG = 0.4, BED_FAR_ST = 8;
// 地形網格換過幾次（建好、換粗細、丟掉）與換的是哪一塊（外框）：陰影的靜態那一層，那一段碰到換掉的塊就重畫（60_render.js shadowPass）
//   —— 粗的網格比細的高出幾公尺，晚一秒才重畫 ⇒ 那一整塊（1 km）的地面與樹被粗網格的影子蓋住、暗一下（Tim 2026-10-20「只動了一點點陰影就完全不同」）。
var BED_MESH_GEN = 0, BED_MESH_LOG = [];
function bedMeshChanged(bb) { BED_MESH_GEN++; BED_MESH_LOG.push([BED_MESH_GEN, bb]); if (BED_MESH_LOG.length > 512) BED_MESH_LOG.splice(0, 256); }
var BEDWAT = { on: true, n: 0, tris: 0, prog: null };                    // on：畫不畫（__game.inland）；n、tris：上一格畫了幾塊、幾個三角形
var BEDDRY = { c: {}, src: {}, tver: -1, tex: null, dirty: false, on: false, r: [0, 0, 1, 1], cells: 0, cut: 0, builds: 0, ms: 0 }, BED_DRY_SP = 32;   // src：每塊最新的那一份（bedDryTex 照它的 C.h 算跟海連不連）   // c：每塊的遮罩（沒有 ⇒ null）；r：第 0 格的世界 x、z、整張多寬、多高（公尺）
var BEDFAR = { g: {}, todo: null, fly: 0, inF: {}, ready: [], fail: 0, n: 0, bytes: 0, ms: 0 };   // todo：還要讀的塊 [cx, cy, 有檔, 失敗次數]；fly／inF：在路上的；ready：到了、等著建網格的
var BED_FAR_PAR = 4;                                                     // 遠景同時跟外面那一頁要幾塊（它有 2 個 Worker；以前一次一塊 ⇒ 托爾圖加 182 塊要 4 秒，一格一格出來）
var BEDDRAW = { n: 0, cull: 0, tris: 0 };                                // 上一格畫了幾塊、剔掉幾塊、幾個三角形（__game.bed）
var BEDFOAM = { tex: null, dtex: null, dR: null, dA: null, dirty: true, cx: null, cy: null, ox: 0, oz: 0, sp: 8, N: 0, ms: 0, builds: 0 };
var BED_MOUTH = { band: 48, reach: 160, top: 6, low: -0.5, it: 48 };   // 河口場（檔頭）：交接帶多長、抬高往外伸多遠（公尺）、能接海的水面範圍（公尺）、鬆弛幾次
var BEDMOUTH = { L: null, ox: 0, oz: 0, sp: 8, N: 0, src: 0, top: 0 };    // 物理用的那一份抬高量（bedLift）；src ＝ 幾個源頭、top ＝ 最高抬多少（0 ⇒ 沒有）
var BED_COL = { 0: [0.30, 0.31, 0.27], 1: [0.74, 0.70, 0.52], 2: [0.66, 0.57, 0.44], 3: [0.86, 0.81, 0.62], 4: [0.40, 0.38, 0.35], 5: [1.42, 1.46, 1.50], 10: [0.84, 0.77, 0.57], 12: [0.45, 0.42, 0.38] };   // 2 珊瑚礁：紋理的平均色（以前是綠的）；5 冰棚：雪面（> 1：南極的太陽低、平的雪面照起來只剩五成多 ⇒ 底色先放亮，照完約 0.8，看得出是白的、不跟海混在一起）
// 每種底質的紋理權重 [沙, 草地, 岩石, 礁]；全 0（深海底）⇒ 片段只照底色加一點泥的斑駁
var BED_TEX = { 0: [0, 0, 0, 0], 1: [1, 0, 0, 0], 2: [0, 0, 0, 1], 3: [1, 0, 0, 0], 4: [0, 0, 1, 0], 5: [0, 0, 0, 0], 10: [1, 0, 0, 0], 11: [0, 1, 0, 0], 12: [0, 0, 1, 0] };
function bedCol(h, m) {
  if (m === BED_MAT.LAND) {                                              // 陸地：低的綠、往上變褐、很高變灰
    var t = Math.min(1, Math.max(0, h / 450)), u = Math.min(1, Math.max(0, (h - 900) / 900));
    var c = [0.30 + 0.16 * t, 0.43 - 0.03 * t, 0.20 + 0.10 * t];
    return [c[0] + (0.52 - c[0]) * u, c[1] + (0.50 - c[1]) * u, c[2] + (0.47 - c[2]) * u];
  }
  return BED_COL[m] || BED_COL[0];
}
evOn('bedChunk', function (cx, cy, C) { BEDGL_Q.push(bedKey(cx, cy)); BEDFOAM.dirty = true; bedDryPut(bedKey(cx, cy), C, true); }, 0, true);
evOn('bedDrop', function (cx, cy) { var k = bedKey(cx, cy), g = BEDGL[k]; BEDFOAM.dirty = true; if (g) { bedMeshChanged(g.bb); gl.deleteVertexArray(g.vao); gl.deleteBuffer(g.vb); gl.deleteBuffer(g.ib); bedWatSet(g, null); delete BEDGL[k]; } }, 0, true);   // 遮罩（BEDDRY.c）留著：遠景照樣畫那一塊
evOn('bedWin', function () {                                             // 海域的窗換了（08_seabed.js bedWinApply）：窗外的遠景（網格、樹）丟掉；要讀的清單照新的窗重排
  Object.keys(BEDFAR.g).forEach(function (k) { var c = k.split('_').map(Number); if (bedIdx(c[0], c[1]) < 0) bedFarDrop(k); });
  BEDFAR.todo = null; BEDFAR.ready = BEDFAR.ready.filter(function (r) { return bedIdx(r[1].cx, r[1].cy) >= 0; }); BEDFOAM.dirty = true;
  Object.keys(BEDDRY.c).forEach(function (k) { var c = k.split('_').map(Number); if (bedIdx(c[0], c[1]) < 0) { if (BEDDRY.c[k]) BEDDRY.dirty = true; delete BEDDRY.c[k]; } });
  Object.keys(BEDDRY.src).forEach(function (k) { var c = k.split('_').map(Number); if (bedIdx(c[0], c[1]) < 0) delete BEDDRY.src[k]; }); BEDSPR.dirty = true;
  if (BEDDRY.on) BEDDRY.dirty = true;                                    // 遮罩照新的窗重排
}, 0, true);
/** 丟掉一塊的遠景：網格、遠景的樹（63_trees.js）。 */
function bedFarDrop(k) {
  if (BEDFAR.g[k]) bedMeshChanged(BEDFAR.g[k].bb);
  var g = BEDFAR.g[k]; if (g) { gl.deleteVertexArray(g.vao); gl.deleteBuffer(g.vb); gl.deleteBuffer(g.ib); bedWatSet(g, null); delete BEDFAR.g[k]; }
  var s = TREES.far[k]; if (s) { if (s.vao) { gl.deleteVertexArray(s.vao); gl.deleteBuffer(s.vb); gl.deleteBuffer(s.ib); } delete TREES.far[k]; }
  treeUnq(k, true);                                                     // 排著還沒擺的遠景樹冠殼（63_trees.js treePump）一起丟
}
function bedLod(C) {                                                     // 每幾個取樣點取一個：在用的那幾圈 8 m（有城、有內陸水的塊 4 m，63_towns.js）、預載那一圈 16 m —— 照公尺算 ⇒ 外圈的中等塊（16 m 一點）每點都取
  var R = bedRingN(BED_CFG.ring), w = Math.abs(C.cx - BED.cx) <= R && Math.abs(C.cy - BED.cy) <= R ? (townFine(C) || C.wd ? 1 : 2) : 4;
  return Math.max(1, Math.round(w * BED.A.step / C.step));
}
/** 一格切哪一條對角線（h：取樣點高度、n：每邊幾點、(i, j)：格的西北角、s：格寬幾個取樣點）：兩端高度差小的那一條 ⇒ true ＝ 西北—東南。
 *  以前一律東北—西南 ⇒ 岸線斜著走時每一格的三角形一邊伸出一邊縮回，整排朝同一邊的鋸齒；照高度挑 ⇒ 階梯的轉角一格一格削成斜的一條線。一樣大 ⇒ 照以前。 */
function bedDiag(h, n, i, j, s) {
  var o = j * n + i, p = o + s * n;
  return Math.abs(h[o] - h[p + s]) < Math.abs(h[o + s] - h[p]);
}
/** 一格兩個三角形（a 西北、b 東北、c 西南、d 東南；跟以前同一個繞向）。 */
function bedQuad(I, a, b, c, d, nw) { if (nw) I.push(a, c, d, a, d, b); else I.push(a, c, b, b, c, d); }
/** 岸邊細分（BED_SHORE，01_gl.js；Tim 2026-11-07）：格寬 ≤ 16 m 的網格跨過水面的格子細分成 2 m（8 m 的格）、4 m（16 m 的格）一點，高度照平滑的曲線＋岸邊起伏 ⇒ 岸線不再照 8 m（河 4 m）的格子走。
 *  一條邊「彎」＝ 兩端跨過某個水面（海 0 m、兩端裡有內陸水的那一點的水面）、或碰到水面 ± band 而且有一端的坡度 ≥ flat ⇒ 只看這條邊自己的兩端（坡度：網格點的中央差分，塊邊照隔壁那一塊的點）
 *  ⇒ 隔壁那一格、隔壁那一塊判得一樣（塊的四邊共用的點逐位元相同）；平地不細分（起伏照坡度在 flat 以下 ＝ 0 ⇒ 直的邊上一定是 0）。
 *  有一條邊彎的格子才細分；彎的邊照三次 Hermite（切線照這一條線上前後的點、夾住不過衝），直的邊照直線 ⇒ 跟沒細分的隔壁那一格接得起來；格子裡照四條邊的 Coons 面。
 *  起伏照經緯度的雜湊（bedShoreN；跟海的著色器 snN 同一套）× 照離水面多遠淡掉（band 外 0 ⇒ 直的邊上一定是 0）。⛔ 只給人看：bedHgt、擱淺、模擬照舊查原本的點。 */
function bedHash(x, y, s) {
  var h = (Math.imul((x + 1073741824) | 0, 0x8da6b343) ^ Math.imul((y + 1073741824) | 0, 0xd8163841) ^ Math.imul(s | 0, 0xcb1ab31f)) >>> 0;
  h = (h ^ (h >>> 13)) >>> 0; h = Math.imul(h, 0x5bd1e995) >>> 0; return ((h ^ (h >>> 15)) >>> 0) / 4294967295;
}
function bedVN(I, J, fx, fy, s) { var u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy), a = bedHash(I, J, s), b = bedHash(I + 1, J, s), c = bedHash(I, J + 1, s), d = bedHash(I + 1, J + 1, s); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; }
var BEDSHN = { A: null, ax: null, az: null, P: null };
/** 這個海域的雜訊格點起點（每一層：整數、小數、世界 x、z 每公尺幾格；海域或原點換了才重算）。 */
function bedShoreP() {
  var A = BED.A, S = BEDSHN; if (S.A === A && S.ax === BED.ax && S.az === BED.az) return S.P;
  var la = +A.lat0 || 0, kx = 1 / Math.cos(la * Math.PI / 180), X0 = (+A.lon0 || 0) * 111320 + BED.ax * kx, Y0 = la * 110540 - BED.az;
  function set(lam, wt, s) { var P = lam.map(function (l) { var bx = X0 / l, by = Y0 / l, ix = Math.floor(bx), iy = Math.floor(by); return { ix: ix, iy: iy, fx: bx - ix, fy: by - iy, kx: kx / l, kz: 1 / l }; }); P.wt = wt; P.s = s; return P; }
  var s0 = (BED_SHORE.seed + (A.seed | 0)) | 0;
  S.P = set(BED_SHORE.lam, BED_SHORE.wt, s0); S.P.R = set(BED_SHORE.lamR, BED_SHORE.wtR, (s0 + 101) | 0);   // .R ＝ 河岸那一組
  S.A = A; S.ax = BED.ax; S.az = BED.az; return S.P;
}
/** 世界 (x, z) 的岸邊起伏雜訊（−1～1）。 */
function bedShoreN(P, x, z) {
  var t = 0;
  for (var k = 0; k < P.length; k++) { var o = P[k], qx = x * o.kx + o.fx, qy = -z * o.kz + o.fy, X = Math.floor(qx), Y = Math.floor(qy); t += P.wt[k] * (2 * bedVN(o.ix + X, o.iy + Y, qx - X, qy - Y, P.s + k) - 1); }
  return t;
}
/** 哪幾條邊彎、哪幾格要細分（m：每邊幾個網格點）；沒有 ⇒ null。 */
function bedShoreCells(C, stride, m) {
  var B = BED_SHORE, cs = C.step * stride; if (!B.on || cs > 16 || !BED.A) return null;   // 16 m 的格（預載那一圈、中等塊）也細分：河多半在內陸、離船遠
  var n = C.n, h = C.h, wd = C.wd, h0 = C.h0, M = m - 1, band = B.band, H = new Float32Array(m * m), S = new Float32Array(m * m).fill(NaN);
  for (var j = 0; j < m; j++) for (var i = 0; i < m; i++) { var o = j * stride * n + i * stride, q = j * m + i; H[q] = h[o] / 10; if (wd && wd[o]) S[q] = (h0[o] + wd[o]) / 10; }
  var G = new Float32Array(m * m), D = {};                               // 坡度（起伏照它縮：BED_SHORE.flat～slope）；塊外的點照隔壁那一塊（同一個 n、step 才用），沒有 ⇒ 單邊差分
  function nb(dx, dy) { var k2 = dx + ',' + dy; if (!(k2 in D)) { var N2 = bedShowC(bedKey(C.cx + dx, C.cy + dy)); D[k2] = N2 && N2.n === n && N2.step === C.step ? N2 : null; } return D[k2]; }
  function hs(I, J) {
    var L = n - 1, dx = I < 0 ? -1 : I > L ? 1 : 0, dy = J < 0 ? -1 : J > L ? 1 : 0; if (!dx && !dy) return h[J * n + I] / 10;
    var N2 = nb(dx, dy); return N2 ? N2.h[(J - dy * L) * n + I - dx * L] / 10 : NaN;
  }
  function d1(I, J, di, dj) { var a = hs(I - di, J - dj), b = hs(I + di, J + dj), c = h[J * n + I] / 10; return a === a && b === b ? (b - a) / (2 * cs) : b === b ? (b - c) / cs : a === a ? (c - a) / cs : 0; }
  for (j = 0; j < m; j++) for (i = 0; i < m; i++) { var gx = d1(i * stride, j * stride, stride, 0), gz = d1(i * stride, j * stride, 0, stride); G[j * m + i] = Math.sqrt(gx * gx + gz * gz); }
  // 岸上（乾的）點的河面：照旁邊 8 點有水的那幾點裡最低的水面（跟水面網格 bedWaterMesh 岸角同一套；塊外照隔壁那一塊）⇒ 岸上那一排點也跟著起伏，
  //   不然只有水裡的點會動、岸上一格一個釘死的點 ⇒ 規律的台階還在（第三版量到的）
  function ws(I, J) { var L = n - 1, dx = I < 0 ? -1 : I > L ? 1 : 0, dy = J < 0 ? -1 : J > L ? 1 : 0, N2 = !dx && !dy ? C : nb(dx, dy); if (!N2 || !N2.wd) return NaN; var o2 = (J - dy * L) * n + I - dx * L; return N2.wd[o2] ? (N2.h0[o2] + N2.wd[o2]) / 10 : NaN; }
  for (j = 0; j < m; j++) for (i = 0; i < m; i++) {
    q = j * m + i; if (S[q] === S[q]) continue; var lo2 = Infinity;
    for (var b2 = -1; b2 <= 1; b2++) for (var a2 = -1; a2 <= 1; a2++) { if (!a2 && !b2) continue; var s2 = ws((i + a2) * stride, (j + b2) * stride); if (s2 < lo2) lo2 = s2; }
    if (lo2 < Infinity) S[q] = lo2;
  }
  var Am = new Float32Array(m * m), Ar = new Float32Array(m * m), Bd = new Float32Array(m * m);   // 每個網格點的起伏量（垂直公尺；海岸、河岸各一份）與它管的範圍（離水面幾公尺）
  for (q = 0; q < m * m; q++) { var sl0 = Math.max(0, G[q] - B.flat); Am[q] = Math.min(B.lat * sl0, B.cap); Ar[q] = Math.min(B.latR * sl0, B.capR); Bd[q] = Math.max(band, 1.6 * Math.max(Am[q], Ar[q])); }
  function near(lo, hi, l, sl, be) { return lo < l && hi > l || sl && lo < l + be && hi > l - be; }
  function curved(p, q) { var lo = Math.min(H[p], H[q]), hi = Math.max(H[p], H[q]), sl = Am[p] > 0 || Am[q] > 0 || Ar[p] > 0 || Ar[q] > 0, be = Math.max(Bd[p], Bd[q]); return near(lo, hi, 0, sl, be) || S[p] === S[p] && near(lo, hi, S[p], sl, be) || S[q] === S[q] && near(lo, hi, S[q], sl, be) ? 1 : 0; }
  var eh = new Uint8Array(M * m), ev = new Uint8Array(m * M), cell = new Uint8Array(M * M), any = 0;   // eh[j·M + i]：(i, j)—(i+1, j)；ev[j·m + i]：(i, j)—(i, j+1)
  for (j = 0; j < m; j++) for (i = 0; i < M; i++) eh[j * M + i] = curved(j * m + i, j * m + i + 1);
  for (j = 0; j < M; j++) for (i = 0; i < m; i++) ev[j * m + i] = curved(j * m + i, (j + 1) * m + i);
  for (j = 0; j < M; j++) for (i = 0; i < M; i++) if (eh[j * M + i] | eh[(j + 1) * M + i] | ev[j * m + i] | ev[j * m + i + 1]) { cell[j * M + i] = 1; any++; }
  return any ? { H: H, S: S, A: Am, AR: Ar, Bd: Bd, eh: eh, ev: ev, cell: cell, n: any, m: m, cs: cs } : null;
}
/** 細分的格子另外長頂點、三角形，接在網格後面（V0：原本的頂點；顏色、紋理權重照四個角雙線性）。 */
function bedShoreMesh(R, V0, I, ox, oz) {
  var B = BED_SHORE, m = R.m, M = m - 1, H = R.H, S = R.S, cs = R.cs, k = Math.max(2, Math.min(4, Math.round(cs / 2))), K = M * k, d = cs / k, P = bedShoreP();   // 8 m 的格 2 m 一點、16 m 的格 4 m 一點
  var cache = new Map(), ids = new Map(), X3 = [], base = V0.length / 13, As = R.A, Ars = R.AR, Bs = R.Bd;
  function hv(i, j) { return H[j * m + i]; }
  function herm(a, b, ta, tb, u) {
    var df = b - a; if (df === 0) ta = tb = 0; else { if (ta * df <= 0) ta = 0; if (tb * df <= 0) tb = 0; var r = (ta * ta + tb * tb) / (df * df); if (r > 9) { r = 3 / Math.sqrt(r); ta *= r; tb *= r; } }
    var u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * ta + (3 * u2 - 2 * u3) * b + (u3 - u2) * tb;
  }
  function edgeH(i, j, di, dj, u, cur) {                                 // (i, j) 往 (di, dj) 那一條邊上 u 那一點的底高
    var a = hv(i, j), b = hv(i + di, j + dj); if (!cur) return a + (b - a) * u;
    var i0 = i - di, j0 = j - dj, i3 = i + 2 * di, j3 = j + 2 * dj;
    return herm(a, b, i0 < 0 || j0 < 0 ? b - a : (b - hv(i0, j0)) / 2, i3 > M || j3 > M ? b - a : (hv(i3, j3) - a) / 2, u);
  }
  function fb(y, l, be) { var t = Math.min(Math.abs(y - l) / be, 1); return (1 - t) * (1 - t); }
  function F(X, Y) {                                                    // 細格點 (X, Y)（0～K）的高度：角、邊照那一條邊自己、格子裡照 Coons；沒細分的格子裡（只給法線用）照雙線性
    var key = X * 4096 + Y, v = cache.get(key); if (v !== undefined) return v;
    var i = Math.floor(X / k), j = Math.floor(Y / k), a = X - i * k, b = Y - j * k, y, l0 = NaN, l1 = NaN, l2 = NaN, l3 = NaN, nz = true, g, be, q0 = j * m + i;   // g ＝ 起伏量、be ＝ 管的範圍：角照自己、邊照兩端（量內插、範圍取大的）、格子裡照四個角
    var gr;
    if (!a && !b) { y = hv(i, j); l0 = S[q0]; g = As[q0]; gr = Ars[q0]; be = Bs[q0]; }
    else if (!b) { y = edgeH(i, j, 1, 0, a / k, R.eh[j * M + i]); l0 = S[q0]; l1 = S[q0 + 1]; g = As[q0] + (As[q0 + 1] - As[q0]) * a / k; gr = Ars[q0] + (Ars[q0 + 1] - Ars[q0]) * a / k; be = Math.max(Bs[q0], Bs[q0 + 1]); }
    else if (!a) { y = edgeH(i, j, 0, 1, b / k, R.ev[j * m + i]); l0 = S[q0]; l1 = S[q0 + m]; g = As[q0] + (As[q0 + m] - As[q0]) * b / k; gr = Ars[q0] + (Ars[q0 + m] - Ars[q0]) * b / k; be = Math.max(Bs[q0], Bs[q0 + m]); }
    else {
      var u = a / k, w = b / k, bl = (1 - u) * (1 - w) * hv(i, j) + u * (1 - w) * hv(i + 1, j) + (1 - u) * w * hv(i, j + 1) + u * w * hv(i + 1, j + 1);
      if (!R.cell[j * M + i]) { y = bl; nz = false; }
      else {
        y = (1 - w) * edgeH(i, j, 1, 0, u, R.eh[j * M + i]) + w * edgeH(i, j + 1, 1, 0, u, R.eh[(j + 1) * M + i]) + (1 - u) * edgeH(i, j, 0, 1, w, R.ev[j * m + i]) + u * edgeH(i + 1, j, 0, 1, w, R.ev[j * m + i + 1]) - bl;
        l0 = S[q0]; l1 = S[q0 + 1]; l2 = S[q0 + m]; l3 = S[q0 + m + 1]; g = (1 - u) * (1 - w) * As[q0] + u * (1 - w) * As[q0 + 1] + (1 - u) * w * As[q0 + m] + u * w * As[q0 + m + 1]; gr = (1 - u) * (1 - w) * Ars[q0] + u * (1 - w) * Ars[q0 + 1] + (1 - u) * w * Ars[q0 + m] + u * w * Ars[q0 + m + 1]; be = Math.max(Bs[q0], Bs[q0 + 1], Bs[q0 + m], Bs[q0 + m + 1]);
      }
    }
    if (nz) {
      var f = fb(y, 0, be), fr = 0, wx = ox + X * cs / k, wz = oz + Y * cs / k;   // f：海岸（0 m）、fr：河岸（內陸水的水面）
      if (l0 === l0) fr = Math.max(fr, fb(y, l0, be)); if (l1 === l1) fr = Math.max(fr, fb(y, l1, be)); if (l2 === l2) fr = Math.max(fr, fb(y, l2, be)); if (l3 === l3) fr = Math.max(fr, fb(y, l3, be));
      var y0 = y; if (f > 0 && g > 0) y += g * f * bedShoreN(P, wx, wz); if (fr > 0 && gr > 0) y += gr * fr * bedShoreN(P.R, wx, wz);
      if (f > 0 && g > 0 && fr > 0 && gr > 0) y = y0 + (y - y0) * 0.5 * (1 + Math.abs(f - fr) / Math.max(f, fr));   // 河口：兩組都管的地方別疊兩倍
    }
    cache.set(key, y); return y;
  }
  function vid(X, Y) {
    var key = X * 4096 + Y, q = ids.get(key); if (q !== undefined) return q;
    var y = F(X, Y), xl = X > 0 ? X - 1 : X, xr = X < K ? X + 1 : X, yl = Y > 0 ? Y - 1 : Y, yr = Y < K ? Y + 1 : Y;
    var gx = (F(xr, Y) - F(xl, Y)) / ((xr - xl) * d), gz = (F(X, yr) - F(X, yl)) / ((yr - yl) * d), L = Math.sqrt(gx * gx + 1 + gz * gz);
    var i = Math.min(M - 1, Math.floor(X / k)), j = Math.min(M - 1, Math.floor(Y / k)), u = X / k - i, w = Y / k - j, c0 = (j * m + i) * 13, c1 = c0 + 13, c2 = c0 + m * 13, c3 = c2 + 13;
    q = base + X3.length / 13; ids.set(key, q);
    X3.push(ox + X * cs / k, y, oz + Y * cs / k, -gx / L, 1 / L, -gz / L);
    for (var t = 6; t < 13; t++) X3.push((1 - u) * (1 - w) * V0[c0 + t] + u * (1 - w) * V0[c1 + t] + (1 - u) * w * V0[c2 + t] + u * w * V0[c3 + t]);
    return q;
  }
  for (var j = 0; j < M; j++) for (var i = 0; i < M; i++) {
    if (!R.cell[j * M + i]) continue;
    for (var b = 0; b < k; b++) for (var a = 0; a < k; a++) {
      var X = i * k + a, Y = j * k + b, nw = Math.abs(F(X, Y) - F(X + 1, Y + 1)) < Math.abs(F(X + 1, Y) - F(X, Y + 1));
      bedQuad(I, vid(X, Y), vid(X + 1, Y), vid(X, Y + 1), vid(X + 1, Y + 1), nw);
    }
  }
  var V = new Float32Array(V0.length + X3.length); V.set(V0); V.set(X3, V0.length);
  return V;
}
/** 一塊 ⇒ 網格（stride：每幾個取樣點取一個）。頂點：位置 3、法線 3、底色 3、紋理權重 4（世界座標：原點 ＝ 開戰位置）。
 *  高度照 C.h（城鎮不整地，63_towns.js 檔頭）；點距照這一塊自己的 C.step（遠景塊可以是粗的：@host 的 peek 回 32 m 一點的 33×33，src/MAP_CHUNK.md §5）；塊的原點照海域的 A.chunk。 */
function bedMesh(C, stride) {
  var n = C.n, m = (n - 1) / stride + 1, A = BED.A, st = C.step, h = C.h, nv = m * m + 4 * m, V = new Float32Array(nv * 13), I = [];
  var ox = C.cx * A.chunk - BED.ax, oz = C.cy * A.chunk - BED.az;
  function put(k, i, j, dy) {
    var o = j * n + i, y = h[o] / 10, il = Math.max(0, i - stride), ir = Math.min(n - 1, i + stride), jl = Math.max(0, j - stride), jr = Math.min(n - 1, j + stride);
    var gx = (h[j * n + ir] - h[j * n + il]) / 10 / ((ir - il) * st), gz = (h[jr * n + i] - h[jl * n + i]) / 10 / ((jr - jl) * st), L = Math.sqrt(gx * gx + 1 + gz * gz), c = bedCol(y, C.mat[o]);
    var q = k * 13, mt = C.mat[o], w = BED_TEX[mt] || BED_TEX[0], wr = 0;
    if (mt === BED_MAT.ICE) { var si = Math.min(1, Math.max(0, (Math.sqrt(gx * gx + gz * gz) - 0.6) / 0.8)); c = [c[0] + (0.72 - c[0]) * si, c[1] + (0.90 - c[1]) * si, c[2] + (1.05 - c[2]) * si]; }   // 冰棚的前緣（冰崖，tan 0.6～1.4）：雪面 ⇒ 冰的藍；紋理權重全 0 ⇒ 片段照底色加一點斑駁（沙的風紋在冰棚頂看起來像海浪）
    if (mt === BED_MAT.LAND) { var sl = Math.sqrt(gx * gx + gz * gz); wr = Math.max(Math.min(1, Math.max(0, (sl - 0.45) / 0.5)), Math.min(1, Math.max(0, (y - 700) / 600))); }   // 陸地：陡坡（tan 0.45～0.95）、高山（700～1300 m）混進岩石
    V[q] = ox + i * st; V[q + 1] = y + dy; V[q + 2] = oz + j * st; V[q + 3] = -gx / L; V[q + 4] = 1 / L; V[q + 5] = -gz / L; V[q + 6] = c[0]; V[q + 7] = c[1]; V[q + 8] = c[2];
    V[q + 9] = w[0]; V[q + 10] = w[1] * (1 - wr); V[q + 11] = w[2] + w[1] * wr; V[q + 12] = w[3];
  }
  for (var j = 0; j < m; j++) for (var i = 0; i < m; i++) put(j * m + i, i * stride, j * stride, 0);
  var SR = bedShoreCells(C, stride, m);                                  // 岸邊細分的格子（bedShoreMesh）不在這裡畫
  for (j = 0; j < m - 1; j++) for (i = 0; i < m - 1; i++) { if (SR && SR.cell[j * (m - 1) + i]) continue; var a = j * m + i; bedQuad(I, a, a + 1, a + m, a + m + 1, bedDiag(h, n, i * stride, j * stride, stride)); }
  // 裙邊：四條邊各 m 點，往下 40 m
  var edges = [[0, 0, 1, 0], [0, m - 1, 1, 0], [0, 0, 0, 1], [m - 1, 0, 0, 1]];
  edges.forEach(function (e, q) {
    var base = m * m + q * m;
    for (var t = 0; t < m; t++) { var ii = e[0] + e[2] * t, jj = e[1] + e[3] * t; put(base + t, ii * stride, jj * stride, -40); }
    for (t = 0; t < m - 1; t++) { var a0 = (e[1] + e[3] * t) * m + e[0] + e[2] * t, a1 = (e[1] + e[3] * (t + 1)) * m + e[0] + e[2] * (t + 1); I.push(a0, a1, base + t, a1, base + t + 1, base + t); }
  });
  if (SR) V = bedShoreMesh(SR, V, I, ox, oz);
  return { V: V, I: new Uint32Array(I), shore: SR ? SR.n : 0 };
}
function bedUpload(k, C, lod) {
  bedMeshChanged(bedBox(C));
  var g = bedGpu(bedMesh(C, lod), BEDGL[k]);
  g.lod = lod; g.C = C; g.cx = C.cx; g.cy = C.cy; g.bb = bedBox(C); BEDGL[k] = g;   // g.C：建網格用的那一份（原精度到了、或換回中等塊 ⇒ 重建）
  if (g.wC !== C) { bedWatSet(g, bedWaterMesh(C, 1)); g.wC = C; }       // 內陸水：每個取樣點一個頂點（粗細不跟著地形換；那一份換了才重建）
}
/** 一塊的內陸水 ⇒ 水面網格（s：每幾個取樣點取一個）；沒有段 3、取到的點都沒有水 ⇒ null。
 *  頂點：位置 3、水深 1、水流 2（m/s，世界 x、z；段 4，沒有 ⇒ 0）、水面坡度 2（∂y/∂x、∂y/∂z ⇒ 片段的法線）（世界座標，同 bedMesh）。 */
var BEDW_SMOOTH = 0.35, BEDW_PAD = 2;                                   // BEDW_PAD：水面網格往岸上多鋪幾圈（bedWaterMesh）                                                  // 水面抹平：旁邊的有水點差這麼多公尺以內才算進來（分米捨入的台階抹掉、瀑布不動）
function bedWaterMesh(C, s) {
  var wd = C.wd; if (!wd) return null;
  var n = C.n, m = (n - 1) / s + 1, A = BED.A, st = C.step * s, h = C.h0, F = C.wf, M2 = m * m, sf = new Float32Array(M2), dp = new Float32Array(M2), wet = new Uint8Array(M2), any = 0;
  for (var j = 0; j < m; j++) for (var i = 0; i < m; i++) { var o = j * s * n + i * s, q = j * m + i; if (wd[o]) { wet[q] = 1; sf[q] = (h[o] + wd[o]) / 10; dp[q] = wd[o] / 10; any++; } }   // h0：漩渦烤之前的那一份（水深照它存）
  if (!any) return null;
  // 抹平（檔頭「流動、平滑」）：塊裡面的有水點照 3 × 3 的有水點（1-2-1 加權、差 BEDW_SMOOTH 以內）平均兩次；四邊不動 ⇒ 跟隔壁那一塊共用的點逐位元相同
  for (var pass = 0; pass < 2; pass++) {
    var sm = sf.slice();
    for (j = 1; j < m - 1; j++) for (i = 1; i < m - 1; i++) {
      q = j * m + i; if (!wet[q]) continue;
      var tw = 0, ts = 0;
      for (var b = -1; b <= 1; b++) for (var a = -1; a <= 1; a++) { var r = q + b * m + a; if (!wet[r] || Math.abs(sf[r] - sf[q]) > BEDW_SMOOTH) continue; var w = (2 - Math.abs(a)) * (2 - Math.abs(b)); tw += w; ts += w * sf[r]; }
      sm[q] = ts / tw;
    }
    sf = sm;
  }
  var ox = C.cx * A.chunk - BED.ax, oz = C.cy * A.chunk - BED.az, id = new Int32Array(M2).fill(-1), V = [], I = [], lo = Infinity, hi = -Infinity, ys = new Float32Array(M2);
  for (q = 0; q < M2; q++) {                                             // 每一點的水面（岸上的角：旁邊最低的水面 —— 瀑布旁邊照下游那一層 ⇒ 不會浮在岸上）
    var y = sf[q];
    if (!wet[q]) { var qi = q % m, qj = (q - qi) / m; y = Infinity; for (b = Math.max(0, qj - 1); b <= Math.min(m - 1, qj + 1); b++) for (a = Math.max(0, qi - 1); a <= Math.min(m - 1, qi + 1); a++) { r = b * m + a; if (wet[r] && sf[r] < y) y = sf[r]; } }
    ys[q] = y;
  }
  // 岸上再多鋪 BEDW_PAD 圈（Tim 2026-11-08「近景…還是可以看到規律鋸齒」：水面網格只畫到有水的點旁邊那一格 ⇒ 岸邊起伏把地形壓得比水面低、水邊想往岸上跑時被網格的邊切成一格一格的鋸齒）
  //   ⇒ 再往外的點照旁邊那一圈最低的水面；地形比水面高的地方照樣擋住（深度），只是水邊不再被網格的邊切
  for (var pad = 0; pad < BEDW_PAD; pad++) {
    var y2 = ys.slice();
    for (q = 0; q < M2; q++) { if (ys[q] < Infinity) continue; var qi2 = q % m, qj2 = (q - qi2) / m, lp = Infinity; for (b = Math.max(0, qj2 - 1); b <= Math.min(m - 1, qj2 + 1); b++) for (a = Math.max(0, qi2 - 1); a <= Math.min(m - 1, qi2 + 1); a++) { r = b * m + a; if (ys[r] < lp) lp = ys[r]; } y2[q] = lp; }
    ys = y2;
  }
  function slope(i, j, di, dj) {                                         // 往 (di, dj) 的坡度：兩邊有水（或有算過的岸角）才算，不然照單邊；都沒有 ⇒ 0
    var q0 = j * m + i, y0 = ys[q0], ya = i - di >= 0 && j - dj >= 0 ? ys[q0 - di - dj * m] : Infinity, yb = i + di < m && j + dj < m ? ys[q0 + di + dj * m] : Infinity, ha = ya < Infinity, hb = yb < Infinity;
    return ha && hb ? (yb - ya) / (2 * st) : ha ? (y0 - ya) / st : hb ? (yb - y0) / st : 0;
  }
  function vert(i, j) {
    var q = j * m + i; if (id[q] >= 0) return id[q];
    var y = ys[q], o = j * s * n + i * s;
    id[q] = V.length / 8; V.push(ox + i * st, y, oz + j * st, wet[q] ? dp[q] : 0, wet[q] && F ? F[0][o] : 0, wet[q] && F ? F[1][o] : 0, slope(i, j, 1, 0), slope(i, j, 0, 1)); if (y < lo) lo = y; if (y > hi) hi = y;
    return id[q];
  }
  for (j = 0; j < m - 1; j++) for (i = 0; i < m - 1; i++) {
    var q0 = j * m + i; if (!(wet[q0] | wet[q0 + 1] | wet[q0 + m] | wet[q0 + m + 1]) && !(ys[q0] < Infinity && ys[q0 + 1] < Infinity && ys[q0 + m] < Infinity && ys[q0 + m + 1] < Infinity)) continue;   // 有水的格，或四個角都有水面（多鋪的那幾圈）
    bedQuad(I, vert(i, j), vert(i + 1, j), vert(i, j + 1), vert(i + 1, j + 1), bedDiag(C.h, n, i * s, j * s, s));   // 對角線跟地形網格同一條 ⇒ 岸線在同一組三角形裡交
  }
  return { V: new Float32Array(V), I: new Uint32Array(I), lo: lo, hi: hi, wet: any, x0: ox, z0: oz };
}
/** 換掉一塊的水面網格（g ＝ 那一塊的地形網格；M ＝ null ⇒ 只刪）。 */
function bedWatSet(g, M) {
  var w = g.w;
  if (w) { gl.deleteVertexArray(w.vao); gl.deleteBuffer(w.vb); gl.deleteBuffer(w.ib); g.w = null; }
  if (!M || !M.I.length) return;
  w = { vao: gl.createVertexArray(), vb: gl.createBuffer(), ib: gl.createBuffer(), n: M.I.length, wet: M.wet, bb: [M.x0, M.lo - 1, M.z0, M.x0 + BED.A.chunk, M.hi + 1, M.z0 + BED.A.chunk] };
  gl.bindVertexArray(w.vao); gl.bindBuffer(gl.ARRAY_BUFFER, w.vb); gl.bufferData(gl.ARRAY_BUFFER, M.V, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 32, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 32, 16);   // 水流
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, 32, 24);   // 水面坡度
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, w.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, M.I, gl.STATIC_DRAW); gl.bindVertexArray(null);
  g.w = w;
}
/** 一塊的外框（世界座標；高度含往下垂 40 m 的裙邊）。 */
function bedBox(C) { var x0 = C.cx * BED.A.chunk - BED.ax, z0 = C.cy * BED.A.chunk - BED.az; return [x0, C.min - 40, z0, x0 + BED.A.chunk, C.max + Math.max(BED_SHORE.cap, BED_SHORE.capR), z0 + BED.A.chunk]; }   // 上緣多岸邊起伏的量
/** 視錐的六個面（從 VP 抽：每個面 a·x + b·y + c·z + d ≥ 0 在裡面）。 */
function bedPlanes(m) {
  var P = [], r = function (i) { return [m[i], m[4 + i], m[8 + i], m[12 + i]]; }, w = r(3);
  [0, 1, 2].forEach(function (i) { var a = r(i); P.push([w[0] + a[0], w[1] + a[1], w[2] + a[2], w[3] + a[3]], [w[0] - a[0], w[1] - a[1], w[2] - a[2], w[3] - a[3]]); });
  return P;
}
/** 外框整個在某一面外面 ⇒ 看不到（保守：只剔除確定看不到的）。 */
function bedSeen(P, b) {
  for (var i = 0; i < 6; i++) { var p = P[i]; if (p[0] * (p[0] > 0 ? b[3] : b[0]) + p[1] * (p[1] > 0 ? b[4] : b[1]) + p[2] * (p[2] > 0 ? b[5] : b[2]) + p[3] < 0) return false; }
  return true;
}
/** 網格 ⇒ GPU（g 給了就重用那一組 VAO 與緩衝區）。 */
function bedGpu(M, g) {
  g = g || { vao: gl.createVertexArray(), vb: gl.createBuffer(), ib: gl.createBuffer() };
  gl.bindVertexArray(g.vao); gl.bindBuffer(gl.ARRAY_BUFFER, g.vb); gl.bufferData(gl.ARRAY_BUFFER, M.V, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 52, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 52, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 52, 24);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 52, 36);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, g.ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, M.I, gl.STATIC_DRAW); gl.bindVertexArray(null);
  g.n = M.I.length; return g;
}
// 地形的著色器（第一次畫的時候建）：光照跟 P.tri 同一套（天光、陽光、陰影、霧），顏色換成「底色 × 紋理」
var BED_VS = '#version 300 es\nlayout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec3 aC; layout(location=3) in vec4 aK; uniform mat4 uVP; out vec3 vN; out vec3 vW; out vec3 vC; out vec4 vK;\n' +
  'void main(){ vN=aN; vW=aP; vC=aC; vK=aK; gl_Position=uVP*vec4(aP,1.0); }\n';
function bedFS() {
  return '#version 300 es\nprecision highp float;\n' + SHADOW_GLSL + TLAMP_GLSL + BED_HOLE_GLSL + 'in vec3 vN; in vec3 vW; in vec3 vC; in vec4 vK; uniform vec3 uSun,uEye,uFog,uSky,uGround; uniform float uFogD; out vec4 o;\n' +
    'float bh(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }\n' +
    'float bn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(bh(i),bh(i+vec2(1.0,0.0)),f.x),mix(bh(i+vec2(0.0,1.0)),bh(i+vec2(1.0,1.0)),f.x),f.y); }\n' +
    'float bf(vec2 p){ return (bn(p)*0.5+bn(p*2.03)*0.25+bn(p*4.01)*0.125+bn(p*8.07)*0.0625)/0.9375; }\n' +
    // 細胞雜訊：(到最近一點的距離, 那一格的兩個亂數)
    'vec3 bcell(vec2 p){ vec2 i=floor(p), f=fract(p); float d=8.0; vec2 id=i; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(float(x),float(y)); vec2 q=g+vec2(bh(i+g),bh(i+g+17.3))-f; float e=dot(q,q); if(e<d){ d=e; id=i+g; } } return vec3(sqrt(d),bh(id+3.7),bh(id+9.1)); }\n' +
    // 細胞雜訊（兩近點）：(到最近一點, 到第二近一點, 最近那一格的兩個亂數) —— 第二近減最近 ≈ 0 的地方是兩格的交界（裂縫）
    'vec4 bcell2(vec2 p){ vec2 i=floor(p), f=fract(p); float d1=8.0, d2=8.0; vec2 id=i; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(float(x),float(y)); vec2 q=g+vec2(bh(i+g),bh(i+g+17.3))-f; float e=dot(q,q); if(e<d1){ d2=d1; d1=e; id=i+g; } else if(e<d2) d2=e; } return vec4(sqrt(d1),sqrt(d2),bh(id+3.7),bh(id+9.1)); }\n' +
    // 每公尺 f 個週期的那一層：一個像素佔 fw 公尺 ⇒ 一個週期不到三個像素就淡掉（不閃）
    'float baa(float f, float fw){ return 1.0-smoothstep(0.3,0.6,f*fw); }\n' +
    // 岩石（照平面座標 q、高度 yy）：水平層理（照雜訊扭）＋細雜訊；近看多中尺度的明暗斑駁、
    //   坑洞（岸邊石灰岩那種蝕出來的洞，約 1 m 一格、四成的格子有；邊緣照兩層雜訊咬得粗糙、從坑心到外圈慢慢淡、坑底也有一點起伏）、顆粒（約 0.5 m）、地衣斑
    //   ⇒ (亮度倍數, 地衣多少, 那一塊的亂數（挑地衣的顏色）, 微高度)
    //   （Tim 2026-10-20「這個沙地就太細了(裂紋不用 紋理可以在粗一個水平)」「圓洞可以粗糙柔和一點」：拿掉裂縫網；坑洞、顆粒、地衣斑各粗一倍；坑洞淡一點、邊緣不再是一圈硬邊）
    'vec4 brock(vec2 q, float yy, float fw, float nk){ float st=sin(yy*1.1+bf(q*0.05)*7.0)*0.5+0.5, m=(0.82+0.2*st)*(0.88+0.24*bn(q*0.6+vec2(yy*0.3)));\n' +
    ' vec3 ck=bcell(q*0.45+vec2(bn(q*0.3),yy*0.2)); float gn=(bn(q*2.15+vec2(yy))-0.5)*baa(2.15,fw);\n' +
    ' vec3 pc=bcell(q*0.95+vec2(bn(q*0.4),bn(q*0.4+3.3))*0.9); float ed=pc.x+(bn(q*3.1)-0.5)*0.22+(bn(q*7.3)-0.5)*0.08*baa(7.3,fw);\n' +
    ' float pt=(1.0-smoothstep(0.08+0.1*pc.z,0.34+0.1*pc.z,ed))*step(pc.y,0.4)*baa(0.95,fw), pf=0.8+0.4*bn(q*5.0), mo=bf(q*0.22+vec2(yy*0.1));\n' +
    ' m*=(1.0+nk*(0.18*gn+0.3*(mo-0.5)))*(1.0-nk*0.22*pt*pf); return vec4(m, smoothstep(0.62,0.75,bf(q*0.45+vec2(yy*0.5,3.0)))*nk, ck.y, nk*(0.06*ck.x-0.07*pt*pf+0.04*gn+0.05*st+0.08*mo)); }\n' +
    'void main(){ if(vW.y<uClip) discard; if(bedHole(vW.xz)) discard; vec3 n=normalize(vN); vec2 p=vW.xz; float fd=length(vW-uEye), dk=1.0-smoothstep(250.0,1800.0,fd), nk=1.0-smoothstep(70.0,260.0,fd);\n' +
    ' float fw=max(length(dFdx(p)),length(dFdy(p))), hb=0.0, wet=0.0; vec3 col=vC;\n' +
    // 陡的面（岩石用）：側面的座標 sq（照法線比較朝東西還是南北）與它一個像素佔幾公尺；sv：坡越陡越照側面（法線 y 0.85 ⇒ 0.6）
    ' vec2 sq=abs(n.x)>abs(n.z)?vW.zy:vW.xy; float fws=max(length(dFdx(sq)),length(dFdy(sq))), sv=smoothstep(0.85,0.6,n.y);\n' +
    ' if(dk>0.0){ vec4 w=vK; float ws=w.x+w.y+w.z+w.w; vec3 det;\n' +
    // 海底（深海底、沒有紋理權重的）：泥的斑駁＋水流沙紋（約 1.6 m 一道）
    // 冰棚（BED_MAT.ICE；底色 > 1 只有它）：雪原 —— 大尺度的柔和明暗＋近看一點細顆粒，不加凹凸（海底的沙紋在雪面上看起來像海浪）
    '  if(ws<0.01&&vC.r>1.0){ det=vC*(0.94+0.08*bf(p*0.015)+0.03*(bn(p*0.7)-0.5)*nk); }\n' +
    '  else if(ws<0.01){ float rp=sin(dot(p,vec2(0.6,0.8))*4.0+bf(p*0.08)*5.0)*baa(0.64,fw); det=vC*(0.85+0.3*bn(p*0.4))*(1.0+0.05*rp*nk); hb=0.025*rp; }\n' +
    '  else { det=vec3(0.0);\n' +
    // 沙：細顆粒＋風紋（照雜訊彎）；近看多一層細風紋（約 0.57 m 一道）與兩種顆粒
    //   濕沙：海面上 wl（0.55 m 照雜訊抖 ±0.35）以下變深、有反光（wet）；水下 0.6 m 以下不算（折射那邊本來就暗）
    //   打上岸的東西：濕沙線再往上 0.45 m 那一條，零星的貝殼（白）與海草（深褐）；其他乾沙只有很少的貝殼
    '   if(w.x>0.0){ float g=bn(p*1.7), wf=bf(p*0.12)*6.0, r=sin(dot(p,vec2(0.8,0.6))*2.2+wf)*0.5+0.5;\n' +
    '    float a2=baa(1.75,fw), rf=(sin(dot(p,vec2(0.74,0.67))*11.0+wf*2.3+bn(p*0.9)*2.0)*0.5+0.5-0.5)*a2, gr=(bn(p*23.0)-0.5)*baa(23.0,fw), gr2=(bn(p*61.0)-0.5)*baa(61.0,fw);\n' +
    '    float wl=0.55+0.35*(bn(p*0.15)-0.5)*2.0, wt=(1.0-smoothstep(wl-0.25,wl+0.1,vW.y))*smoothstep(-0.6,-0.2,vW.y);\n' +
    '    vec3 sc=vC*(0.95+0.12*(g-0.5)+0.07*(r-0.5)+nk*(0.06*rf+0.10*gr+0.08*gr2))*(1.0-0.32*wt*nk);\n' +
    '    if(nk>0.0){ vec4 sh=bcell2(p*1.6+vec2(bn(p*0.5))*0.6); float dr=1.0-smoothstep(0.0,0.3,abs(vW.y-wl-0.45+0.25*(bn(p*0.3)-0.5)));\n' +
    '     float sp=(1.0-smoothstep(0.05,0.1,sh.x))*step(sh.z,0.03+0.3*dr)*(1.0-wt)*nk*baa(5.0,fw);\n' +
    '     sc=mix(sc,sh.w>0.55&&dr>0.3?vec3(0.30,0.24,0.14):vec3(0.92,0.88,0.79),sp*0.85); }\n' +
    '    hb+=w.x*(0.05*(r-0.5)+nk*(0.018*rf+0.004*gr)*(1.0-0.7*wt)); wet+=w.x*wt*nk; det+=w.x*sc; }\n' +
    // 草地：兩種尺度的斑駁、乾的地方偏黃褐；近看多草叢（約 1.8 m）、順一個方向的草葉紋（照雜訊彎）、被踩薄露出土的斑塊、零星的黃白小花
    '   if(w.y>0.0){ float m1=bf(p*0.06), m2=bn(p*0.8), cl=bf(p*0.55);\n' +
    '    vec2 q=vec2(dot(p,vec2(0.94,0.34)),dot(p,vec2(-0.34,0.94)))+vec2(bn(p*0.4),bn(p*0.4+5.7))*1.5; float bl=(bn(vec2(q.x*7.0,q.y*2.2))-0.5)*baa(7.0,fw), bl2=(bn(vec2(q.x*19.0,q.y*5.0)+3.1)-0.5)*baa(19.0,fw);\n' +
    '    vec3 tu=bcell(p*1.3+vec2(bn(p*0.9),bn(p*0.9+4.1))*1.2); float tf=(1.0-smoothstep(0.15,0.8,tu.x+(bn(p*3.3)-0.5)*0.35))*baa(1.3,fw);\n' +
    '    vec3 gc=(vC*(0.8+0.4*m1)*(0.93+0.14*m2)+vec3(0.06,0.03,-0.02)*(m1-0.5))*(1.0+nk*(0.3*(cl-0.5)+0.3*bl+0.2*bl2+0.22*(tf-0.5)+0.1*(tu.y-0.5)*tf));\n' +
    '    float dy=smoothstep(0.55,0.75,bf(p*0.2+vec2(9.1,2.4)))*nk; gc=mix(gc,gc*vec3(1.18,1.06,0.62),dy*0.6);\n' +
    '    float dz=smoothstep(0.64,0.74,bf(p*0.11+vec2(5.2,1.3)))*nk; gc=mix(gc,vec3(0.40,0.32,0.21)*(0.85+0.3*bn(p*3.1)),dz*0.85);\n' +
    '    if(nk>0.0){ vec4 fl=bcell2(p*2.3); float fs=(1.0-smoothstep(0.05,0.09,fl.x))*step(fl.z,0.04)*(1.0-dz)*nk*baa(9.0,fw); gc=mix(gc,fl.w<0.5?vec3(0.86,0.76,0.26):vec3(0.88,0.86,0.80),fs*0.85); }\n' +
    '    hb+=w.y*nk*(0.10*(cl-0.5)+0.025*bl+0.05*tf-0.04*dz); det+=w.y*gc; }\n' +
    // 岩石（brock）：陡的面改照側面的座標（坡越陡越換過去，sv）⇒ 崖壁上不會被拉成直條；地衣灰綠、赭
    '   if(w.z>0.0){ vec4 rt=brock(p,vW.y,fw,nk); if(sv>0.0) rt=mix(rt,brock(sq,vW.y,fws,nk),sv);\n' +
    '    vec3 rc=mix(vC*rt.x,rt.z<0.5?vec3(0.60,0.62,0.52):vec3(0.64,0.50,0.32),rt.y*0.4); hb+=w.z*rt.w; det+=w.z*rc; }\n' +
    // 珊瑚礁：珊瑚頭（約 3 m 一顆）照實物配色，頭與頭之間是礁沙
    // 每顆大小不同（c.z）、約兩成的格子空著（只有礁沙）、邊緣照雜訊咬得不規則；珊瑚藻的粉、紫偏灰（實物不艷）；近看頭鼓起來（最高 0.3 m）、表面細紋
    '   if(w.w>0.0){ vec3 c=bcell(p*0.33+vec2(bn(p*0.21),bn(p*0.21+7.3))*0.9); vec3 cc=c.y<0.3?vec3(0.62,0.48,0.30):c.y<0.52?vec3(0.50,0.44,0.28):c.y<0.66?vec3(0.70,0.58,0.36):c.y<0.8?vec3(0.66,0.50,0.50):c.y<0.9?vec3(0.52,0.43,0.50):vec3(0.86,0.80,0.66);\n' +
    '    float rr=0.16+0.26*c.z, ed=c.x+(bn(p*1.4)-0.5)*0.24; float head=(1.0-smoothstep(rr-0.06,rr+0.06,ed))*step(0.2,c.z); vec3 sd=vec3(0.82,0.77,0.62)*(0.9+0.15*bn(p*2.0));\n' +
    '    float po=(bn(p*9.0+c.y*31.0)-0.5)*baa(9.0,fw);\n' +
    '    det+=w.w*mix(sd,cc*(0.78+0.4*bn(p*2.7+c.z*13.0))*(1.0+0.2*po*nk),head*(0.7+0.3*c.z)); hb+=w.w*nk*(head*0.3*sqrt(max(0.0,1.0-ed/rr))+0.015*po); }\n' +
    '   det/=ws; hb/=ws; wet/=ws; }\n' +
    '  col=mix(vC,det,dk); }\n' +
    // 凹凸（近看）：法線照 hb 的螢幕導數擾動 —— 導數在分支外算（分支裡的導數沒有定義）
    ' vec3 sx=dFdx(vW), sy=dFdy(vW), r1=cross(sy,n), r2=cross(n,sx); float hx=dFdx(hb), hy=dFdy(hb), dt=dot(sx,r1); vec3 nb=n;\n' +
    ' if(nk>0.0){ vec3 nq=abs(dt)*n-sign(dt)*(hx*r1+hy*r2); if(dot(nq,nq)>1e-12) nb=normalize(mix(n,normalize(nq),nk)); }\n' +
    ' float sd2=dot(nb,uSun), d=abs(sd2), sg=dot(n,uSun); float sk=shadowK(vW,(sg<0.0?-n:n)*(3.0-2.0*abs(sg))); d*=sk; col=col*(mix(uGround,uSky,0.6)*0.65+vec3(1.0,0.96,0.88)*d*0.7+townLamp(vW,nb));\n' +   // townLamp：城裡夜裡的燈（63_towns.js）
    // 濕沙的反光：太陽的半向量，照陰影
    ' if(wet>0.0){ vec3 hv=normalize(uSun+normalize(uEye-vW)); col+=vec3(1.0,0.96,0.88)*pow(max(dot(nb,hv),0.0),40.0)*wet*0.35*sk; }\n' +
    ' o=vec4(mix(col,uFog,1.0-exp(-fd*uFogD)),1.0); }\n';
}
/** 遠景（每格；nb ＝ 這一格最多建幾塊網格，bedDraw 這一格建過細的 ⇒ 0）：離焦點（旗艦）那一塊近的先（2026-10-20：以前照離開戰位置近的排一次就定了 ⇒ 開遠了旁邊的最後才來）。
 *  那一塊現在載著（原精度或外圈的中等塊）⇒ 直接抽；沒有 ⇒ 讀檔（bedPeek，同時最多 BED_FAR_PAR 塊，到了先放 ready 等建）；要不到 ⇒ 放回去再要，三次都不行才放棄。 */
function bedFarStep(nb) {
  var F = BEDFAR;
  if (!F.todo) F.todo = BED.A.chunks.filter(function (c) { return c[2] && !F.g[bedKey(c[0], c[1])]; }).map(function (c) { return [c[0], c[1], 1, 0]; });   // 第一次、換過窗：有檔、還沒有遠景的
  var t0 = performance.now();
  while (F.ready.length && nb > 0 && !bedBusy()) { var r = F.ready.shift(); if (!F.g[r[0]] && bedIdx(r[1].cx, r[1].cy) >= 0) { bedFarPut(r[0], r[1], r[2]); nb--; bedSpent(t0); t0 = performance.now(); } }
  var fx = BED.cx == null ? 0 : BED.cx, fy = BED.cy == null ? 0 : BED.cy;
  while (F.todo.length) {
    var b = -1, bd = Infinity;
    for (var i = 0; i < F.todo.length; i++) { var c = F.todo[i], kv = bedViewK(c[0], c[1]), dd = ((c[0] - fx) * (c[0] - fx) + (c[1] - fy) * (c[1] - fy)) * kv * kv; if (dd < bd) { bd = dd; b = i; } }   // 鏡頭看得到的那一邊先（bedViewK）
    var q = F.todo[b], k = bedKey(q[0], q[1]);
    if (F.g[k] || F.inF[k] || bedIdx(q[0], q[1]) < 0) { F.todo.splice(b, 1); continue; }   // 已經有了、在路上、窗外
    var C = bedShowC(k);
    if (C) { if (nb <= 0 || bedBusy()) break; F.todo.splice(b, 1); bedFarPut(k, C, 0); nb--; bedSpent(t0); t0 = performance.now(); continue; }
    if (F.fly >= BED_FAR_PAR) break;
    F.todo.splice(b, 1); bedFarAsk(q, k);
  }
}
function bedFarAsk(q, k) {
  var F = BEDFAR; F.fly++; F.inF[k] = 1;
  bedPeek(q[0], q[1]).then(function (b64) { F.fly--; delete F.inF[k]; var t0 = performance.now(), C = bedDecode(b64); F.ready.push([k, C, performance.now() - t0]); },
    function (e) { F.fly--; delete F.inF[k]; q[3]++; if (q[3] < 3 && F.todo) F.todo.push(q); else { F.fail++; console.warn('遠景：' + e.message); } });
}
function bedFarPut(k, C, ms) {
  if (!BED || !BED.A || BEDFAR.g[k]) return;
  bedMeshChanged(bedBox(C));
  var t0 = performance.now(), fs = Math.max(1, Math.round(BED_FAR_ST * BED.A.step / C.step)), M = bedMesh(C, fs), g = bedGpu(M, null);   // 32 m 一點：細的塊（4 m）每 8 點取一點，粗的（32 m）每點都取
  g.bb = bedBox(C); BEDFAR.g[k] = g; treeFar(k, C); chartPut(C);                    // treeFar：遠景的樹（貼圖；63_trees.js）
  bedWatSet(g, bedWaterMesh(C, fs)); bedDryPut(k, C, false);           // 內陸水（同一個點距；窄的河取不到點就沒有）、低於海平面的乾地（細的那一份算過就不重算）
  BEDFAR.n++; BEDFAR.bytes += M.V.byteLength + M.I.byteLength; BEDFAR.ms += ms + performance.now() - t0;   // （以前這三個寫在上一行的註解後面 ⇒ 讀數一直是 0）
}
/** 白沫的高度貼圖：中心 ± (ring＋prefetch) 那幾塊，每 2 個取樣點（8 m）一格；沒載的、深海塊 ⇒ deep。換中心、載進來、丟掉之後重建。
 *  另外一張離岸距離場（dtex：16 m 一格、同一個範圍；bedShoreDist）給海的著色器的碎浪、沖刷。 */
function bedFoamTex() {
  var Fm = BEDFOAM, A = BED.A;
  if (BED.cx === null || !Fm.dirty && Fm.cx === BED.cx && Fm.cy === BED.cy) return;
  if (Fm.tex && bedBusy()) return;                                      // 背景預算用完了 ⇒ 下一格再重建（收塊時每一塊都會弄髒它；一次約 30 ms）
  var t0 = performance.now(), R = bedRingN(BED_CFG.ring) + bedRingN(BED_CFG.prefetch), n = A.n, sk = 2, per = (n - 1) / sk, W = (2 * R + 1) * per, D = new Float32Array(W * W).fill(A.deep), V = null, Ld = BED_DRY_INL_ON ? new Uint8Array(W * W) : null;   // Ld：原本是陸地的格（河口場：低於 0 的乾地不是海）
  for (var cj = 0; cj <= 2 * R; cj++) for (var ci = 0; ci <= 2 * R; ci++) {
    var C = bedShowC(bedKey(BED.cx - R + ci, BED.cy - R + cj)); if (!C) continue;
    var wd = C.wd; if (wd && !V) V = new Float32Array(W * W).fill(NaN);    // 內陸水的水面（河口場；NaN ＝ 不是）
    if (C.step !== A.step) {                                             // 外圈的中等塊（點距比 8 m 粗）：照公尺取最近的點
      var cn = C.n, f = sk * A.step / C.step;
      for (var j2 = 0; j2 < per; j2++) { var r2 = (cj * per + j2) * W + ci * per, s2 = Math.min(cn - 1, Math.round(j2 * f)) * cn; for (var i2 = 0; i2 < per; i2++) { var o2 = s2 + Math.min(cn - 1, Math.round(i2 * f)); D[r2 + i2] = C.h[o2] / 10; if (wd && wd[o2]) V[r2 + i2] = (C.h0[o2] + wd[o2]) / 10; if (Ld) Ld[r2 + i2] = C.mat0[o2] >= BED_MAT.BEACH ? 1 : 0; } }
      continue;
    }
    for (var j = 0; j < per; j++) { var r = (cj * per + j) * W + ci * per, s = j * sk * n; for (var i = 0; i < per; i++) { D[r + i] = C.h[s + i * sk] / 10; if (wd && wd[s + i * sk]) V[r + i] = (C.h0[s + i * sk] + wd[s + i * sk]) / 10; if (Ld) Ld[r + i] = C.mat0[s + i * sk] >= BED_MAT.BEACH ? 1 : 0; } }
  }
  var MF = V ? bedMouthField(D, V, W, A.step * sk, Ld) : null, T4 = new Float32Array(W * W * 4);   // r 高度、g 海面抬高、b 海畫幾成、a 河水羽流
  for (var q = 0; q < W * W; q++) { T4[4 * q] = D[q]; T4[4 * q + 1] = MF ? MF.L[q] : 0; T4[4 * q + 2] = MF ? MF.S[q] : 1; T4[4 * q + 3] = MF ? MF.P[q] : 0; }
  if (!Fm.tex) { Fm.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, Fm.tex); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  gl.bindTexture(gl.TEXTURE_2D, Fm.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, W, W, 0, gl.RGBA, gl.FLOAT, T4); gl.bindTexture(gl.TEXTURE_2D, null);
  Fm.dirty = false; Fm.cx = BED.cx; Fm.cy = BED.cy; Fm.N = W; Fm.sp = A.step * sk; Fm.ox = (BED.cx - R) * A.chunk - BED.ax; Fm.oz = (BED.cy - R) * A.chunk - BED.az;
  Fm.D = D;                                                              // 海堤擋浪（bedWallTex）照同一張高度判哪裡是海
  if (V) { var IW = new Uint8Array(W * W); for (q = 0; q < W * W; q++) if (V[q] === V[q]) IW[q] = 1; Fm.I = IW; } else Fm.I = null;   // 同一張的內陸水（運河、河）：擋浪那一份不當海、浪也不能從它繞進來（2026-11-15）
  var Mo = BEDMOUTH; Mo.L = MF && MF.src ? MF.L : null; Mo.src = MF ? MF.src : 0; Mo.top = MF ? MF.top : 0; Mo.ox = Fm.ox; Mo.oz = Fm.oz; Mo.sp = Fm.sp; Mo.N = W;
  bedShoreReq(D, W);
  Fm.ms = performance.now() - t0; Fm.builds++; bedSpent(t0);
}
/** 河口場（檔頭 BEDMOUTH）：D ＝ 高度、V ＝ 內陸水的水面（NaN ＝ 不是）、Ld ＝ 原本是陸地的格（可以沒有），W × W 格、sp 公尺一格 ⇒ { L（海面抬高多少）, S（海畫幾成）, P（河水羽流 0～1）, src（幾個源頭）, top（最高抬多少）}。
 *  距離照 8 鄰走（直 sp、斜 √2 sp；一個佇列鬆弛到不變）。 */
function bedMouthField(D, V, W, sp, Ld) {
  var M = BED_MOUTH, N = W * W, L = new Float32Array(N), S = new Float32Array(N).fill(1), P = new Float32Array(N), dq =new Float32Array(N).fill(Infinity), st = new Uint8Array(N), Q = [], src = 0, top = 0, i, x, y, k;
  var DX = [-1, 1, 0, 0, -1, 1, -1, 1], DY = [0, 0, -1, 1, -1, -1, 1, 1], NL = [1, 1, 1, 1, Math.SQRT2, Math.SQRT2, Math.SQRT2, Math.SQRT2];
  function inl(o) { return V[o] === V[o]; }
  function cap(o) { return inl(o) && V[o] >= M.low && V[o] <= M.top; }
  function sea(o) { return !inl(o) && D[o] < 0 && !(Ld && Ld[o]); }   // 低於 0 的乾地（恩里基約湖岸、內流河兩岸）不是海（TASK-1231：以前內流河那裡多出源頭，海抬到河面）
  function nb(o, k2) { var X = o % W + DX[k2], Y = (o / W | 0) + DY[k2]; return X < 0 || Y < 0 || X >= W || Y >= W ? -1 : Y * W + X; }
  function walk(ok, lim, lv) {                                           // 從 Q 裡的格往 ok 的格走，dq 記離源頭多遠（公尺，lim 以內）；lv ⇒ 順便帶著最近那個源頭的值
    for (var h = 0; h < Q.length; h++) {
      var o = Q[h]; for (var k2 = 0; k2 < 8; k2++) { var p = nb(o, k2); if (p < 0 || !ok(p)) continue; var d = dq[o] + NL[k2] * sp; if (d < dq[p] && d < lim) { dq[p] = d; if (lv) lv[p] = lv[o]; Q.push(p); } }
    }
  }
  // 源頭：能接海的內陸水、上下左右有一格是海
  for (i = 0; i < N; i++) {
    if (inl(i)) S[i] = 0;
    if (!cap(i)) continue; x = i % W;
    if ((x > 0 && sea(i - 1)) || (x < W - 1 && sea(i + 1)) || (i >= W && sea(i - W)) || (i < N - W && sea(i + W))) { dq[i] = 0; Q.push(i); src++; }
  }
  if (src) {
    // 交接帶：河道裡（只走能接海的內陸水）離源頭 band 公尺內 ⇒ 海抬到那一格的河面、成數 1 → 0
    walk(cap, M.band);
    for (i = 0; i < N; i++) if (cap(i) && dq[i] < M.band) { var u = dq[i] / M.band; S[i] = 1 - u * u * (3 - 2 * u); L[i] = V[i]; st[i] = 1; if (V[i] > top) top = V[i]; }
    // 海：從交接帶往外（只走海的格，reach 以內）⇒ 抬高量 ＝ 那一帶的河面 × 照離源頭多遠的平滑衰減（1 → 0，smoothstep）：
    //   那一帶的河面 Lv：先帶著最近那個源頭的河面走出去，再照四鄰（海的格、交接帶）平均鬆弛 it 次 ⇒ 兩個源頭的河面不一樣也不會在中間切出一道坎。
    //   岸上不走 ⇒ 抬高量只在水上、岸邊照格子內插回 0（⛔ 岸上也走 ⇒ 抬高量漫過低的沙灘、水邊往陸上跑幾十公尺，一條細細的水膜拖在沙灘上；
    //   ⛔ 鬆弛的時候每一輪都乘衰減 ⇒ 出了河口第一格就只剩兩成，等於沒抬）
    //   羽流 P（a 通道）：交接帶 1、海裡照離源頭多遠淡到 0 ⇒ 海的著色器在河口外混進河水的顏色與濁度（淡水羽流），河面淡出時顏色接得上
    var R = [], Lv = new Float32Array(N), rg = new Uint8Array(N); Q.length = 0; dq.fill(Infinity);
    for (i = 0; i < N; i++) if (st[i]) { dq[i] = 0; Q.push(i); P[i] = 1; Lv[i] = Math.max(0, V[i]); }
    walk(sea, M.reach, Lv);
    for (i = 0; i < N; i++) if (!st[i] && dq[i] < M.reach) { R.push(i); rg[i] = 1; var pu = 1 - dq[i] / M.reach; P[i] = pu * pu; }
    for (var it = 0; it < M.it; it++) for (k = 0; k < R.length; k++) {
      i = R[k]; x = i % W; var a = 0, c = 0;
      if (x > 0 && (rg[i - 1] || st[i - 1])) { a += Lv[i - 1]; c++; } if (x < W - 1 && (rg[i + 1] || st[i + 1])) { a += Lv[i + 1]; c++; }
      if (i >= W && (rg[i - W] || st[i - W])) { a += Lv[i - W]; c++; } if (i < N - W && (rg[i + W] || st[i + W])) { a += Lv[i + W]; c++; }
      if (c) Lv[i] = a / c;
    }
    for (k = 0; k < R.length; k++) { i = R[k]; var du = dq[i] / M.reach; L[i] = Lv[i] * (1 - du * du * (3 - 2 * du)); }
  }
  // 接不了海的內陸水、交接帶以外的河道（S 0）：旁邊一格（8 鄰）的岸也不畫海 ⇒ 海跟它的邊不會在河岸上內插出一條（海那一格照畫）
  var Z = [];
  for (i = 0; i < N; i++) if (inl(i) && !st[i]) for (k = 0; k < 8; k++) { var p2 = nb(i, k); if (p2 >= 0 && !inl(p2) && !sea(p2)) Z.push(p2); }
  Z.forEach(function (o) { S[o] = 0; });
  return { L: L, S: S, P: P, src: src, top: top };
}
/** 海面抬高量（物理用；08_sea.js seaH、seaLv）：河口場照雙線性取；場外、沒有源頭 ⇒ 0。 */
function bedLift(x, z) {
  var Mo = BEDMOUTH, Lf = Mo.L; if (!Lf) return 0;
  var u = (x - Mo.ox) / Mo.sp, v = (z - Mo.oz) / Mo.sp, W = Mo.N; if (!(u >= 0 && v >= 0 && u < W - 1 && v < W - 1)) return 0;
  var i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j, o = j * W + i;
  return (Lf[o] * (1 - fu) + Lf[o + 1] * fu) * (1 - fv) + (Lf[o + W] * (1 - fu) + Lf[o + W + 1] * fu) * fv;
}
// 離岸距離場在 Worker 算（BEDSHW；跟低地遮罩 BEDDRYW 同一種做法）：640 × 640 ⇒ 兩倍粗 320 × 320，在這一頁冷跑（一場只建幾次，JIT 還沒熱）每次 15～30 ms ⇒ 換塊那一格卡。
//   這一頁只做 2 × 2 平均、送過去；回來才換貼圖（dtex，記著算的時候的範圍 dR ⇒ 中心換了也不跟高度貼圖錯位）。算的時候又要一份 ⇒ 只留最新的那份，回來再送。
//   還沒有 ⇒ 海的著色器碎浪、沖刷整段關（60_render.js）。開不了 Worker ⇒ 照舊在這一頁算。
var BEDSHW = { w: null, ok: null, busy: null, next: null, id: 0, ms: 0, builds: 0 };
function bedShoreReq(D, W) {
  var Fm = BEDFOAM, h = W >> 1, H2 = new Float32Array(h * h), x, y, k;
  for (y = 0; y < h; y++) for (x = 0; x < h; x++) { k = 2 * y * W + 2 * x; H2[y * h + x] = (D[k] + D[k + 1] + D[k + W] + D[k + W + 1]) * 0.25; }
  var m = { id: ++BEDSHW.id, H: H2, h: h, sp: Fm.sp * 2, R: [Fm.ox, Fm.oz, Fm.sp, W], A: BED.A }, w = bedShoreWorker();
  if (!w) { var t0 = performance.now(); bedShoreDone(m, bedShoreDist(H2, h, m.sp), performance.now() - t0); return; }
  if (BEDSHW.busy) { BEDSHW.next = m; return; }
  bedShoreSend(m);
}
function bedShoreSend(m) { BEDSHW.busy = m; BEDSHW.w.postMessage({ id: m.id, H: m.H, h: m.h, sp: m.sp }, [m.H.buffer]); }
function bedShoreWorker() {
  var W = BEDSHW; if (W.ok !== null) return W.ok ? W.w : null;
  try {
    var src = 'var BED_SHORE_MAX = ' + BED_SHORE_MAX + ';\n' + bedShoreDist.toString() +
      '\nonmessage = function (e) { var m = e.data, t0 = performance.now(), S = bedShoreDist(m.H, m.h, m.sp); postMessage({ id: m.id, S: S, ms: performance.now() - t0 }, [S.buffer]); };\n';
    W.w = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    W.w.onmessage = bedShoreMsg;
    W.w.onerror = function (e) { if (e && e.preventDefault) e.preventDefault(); try { W.w.terminate(); } catch (x) { /* 已經停了 */ } W.w = null; W.ok = false; W.busy = W.next = null; BEDFOAM.dirty = true; };   // 掛了 ⇒ 收掉、整張重建（改在這一頁算）
    W.ok = true;
  } catch (e) { W.ok = false; W.w = null; }
  return W.w;
}
function bedShoreMsg(e) {
  var W = BEDSHW, m = W.busy, n = W.next; W.busy = W.next = null;
  if (m && e.data.id === m.id && BED && BED.A === m.A) bedShoreDone(m, e.data.S, e.data.ms);   // 算的時候換了海域 ⇒ 作廢
  if (n && BED && BED.A === n.A) bedShoreSend(n);
}
/** 這個海域的離岸距離場到了沒（沒有 ⇒ 碎浪、沖刷關；60_render.js、bedWaterU）。 */
function bedShoreOn() { return !!(BED && BED.A && BEDFOAM.tex && BEDFOAM.dtex && BEDFOAM.dA === BED.A); }
function bedShoreDone(m, S, ms) {
  var Fm = BEDFOAM;
  if (!Fm.dtex) { Fm.dtex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, Fm.dtex); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  gl.bindTexture(gl.TEXTURE_2D, Fm.dtex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, m.h, m.h, 0, gl.RED, gl.FLOAT, S); gl.bindTexture(gl.TEXTURE_2D, null);
  Fm.dR = m.R; Fm.dA = m.A; BEDSHW.ms = ms; BEDSHW.builds++;
}
/** 離岸距離場（Tim 2026-10-24「照離岸距離場＋碎浪＋沖刷做下去」；跟別的遊戲一樣：碎浪照它往岸上推、浪頭跟著岸線彎，梯度 ＝ 朝岸的方向）：
 *  D ＝ 高度（W × W 格、sp 公尺一格，< 0 是海）⇒ 每一格離岸線幾公尺：海裡正、岸上負；岸線在岸邊那兩格中間（岸邊的格 ＝ 半格）；最多 BED_SHORE_MAX。
 *  從岸邊的格（上下左右有一格是另一邊）出發掃兩趟、每格記最近那一格的相對位移（8SSEDT 的做法，歐氏距離；暴力對照逐點相同）。
 *  ⛔ 陸地、海各掃一次、記格子編號再取餘數 ⇒ 640 × 640 要 60～78 ms（換塊那一格卡住）。只給畫面；換中心、載塊時跟高度一起重建。 */
var BED_SHORE_MAX = 2000;
function bedShoreDist(D, W, sp) {
  var N = W * W, out = new Float32Array(N), ox = new Int16Array(N), oy = new Int16Array(N), d2 = new Int32Array(N), INF = 0x3fffffff, x, y, i, w;
  for (y = 0; y < W; y++) for (x = 0; x < W; x++) {
    i = y * W + x; w = D[i] < 0;
    d2[i] = x > 0 && (D[i - 1] < 0) !== w || x < W - 1 && (D[i + 1] < 0) !== w || y > 0 && (D[i - W] < 0) !== w || y < W - 1 && (D[i + W] < 0) !== w ? 0 : INF;
  }
  function tr(i, j, dx, dy) { if (d2[j] === INF) return; var sx = ox[j] + dx, sy = oy[j] + dy, e = sx * sx + sy * sy; if (e < d2[i]) { d2[i] = e; ox[i] = sx; oy[i] = sy; } }   // j ＝ i 旁邊那一格（相對 i 是 dx、dy）
  for (y = 0; y < W; y++) {
    for (x = 0; x < W; x++) { i = y * W + x; if (x > 0) tr(i, i - 1, -1, 0); if (y > 0) { tr(i, i - W, 0, -1); if (x > 0) tr(i, i - W - 1, -1, -1); if (x < W - 1) tr(i, i - W + 1, 1, -1); } }
    for (x = W - 2; x >= 0; x--) { i = y * W + x; tr(i, i + 1, 1, 0); }
  }
  for (y = W - 1; y >= 0; y--) {
    for (x = W - 1; x >= 0; x--) { i = y * W + x; if (x < W - 1) tr(i, i + 1, 1, 0); if (y < W - 1) { tr(i, i + W, 0, 1); if (x < W - 1) tr(i, i + W + 1, 1, 1); if (x > 0) tr(i, i + W - 1, -1, 1); } }
    for (x = 1; x < W; x++) { i = y * W + x; tr(i, i - 1, -1, 0); }
  }
  for (i = 0; i < N; i++) out[i] = (D[i] < 0 ? 1 : -1) * (d2[i] === INF ? BED_SHORE_MAX : Math.min(BED_SHORE_MAX, (Math.sqrt(d2[i]) + 0.5) * sp));
  return out;
}
/** 海的著色器（60_render.js 畫海那一段）：白沫的高度貼圖接第 10 號；沒有海圖 ⇒ uBedOn 0（整段跳過）。 */
function bedWaterU(u) {
  var on = !!(BED && BED.A && BEDFOAM.tex);
  gl.uniform1f(u.uBedOn, on ? 1 : 0);
  gl.activeTexture(gl.TEXTURE10); gl.bindTexture(gl.TEXTURE_2D, on ? BEDFOAM.tex : DUMMY); gl.uniform1i(u.uBedT, 10);
  if (u.uShoreT) {                                                       // 離岸距離場（第 5 號；9 是帆、10 高度、12 遮罩）：範圍照它算的時候的那一份（dR）
    var ds = bedShoreOn(); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, ds ? BEDFOAM.dtex : DUMMY); gl.uniform1i(u.uShoreT, 5);
    if (ds) gl.uniform4f(u.uShoreR, BEDFOAM.dR[0], BEDFOAM.dR[1], BEDFOAM.dR[2], BEDFOAM.dR[3]);
  }
  gl.activeTexture(gl.TEXTURE0);
  if (on) gl.uniform4f(u.uBedR, BEDFOAM.ox, BEDFOAM.oz, BEDFOAM.sp, BEDFOAM.N);
  bedDryU(u); bedWallU(u); bedShoreU(u);
}
/** 海的著色器的岸邊起伏（BED_SHORE_GLSL）：跟網格同一套格點起點。 */
function bedShoreU(u) {
  if (!u.uSnA) return; var on = BED_SHORE.on && BED && BED.A ? 1 : 0;
  gl.uniform4f(u.uSnA, on ? BED_SHORE.lat : 0, BED_SHORE.cap, BED_SHORE.band, BED_SHORE.flat); if (!on) return;
  var P = bedShoreP(); gl.uniform4i(u.uSnI, P[0].ix, P[0].iy, P[1].ix, P[1].iy); gl.uniform4f(u.uSnF0, P[0].fx, P[0].fy, P[0].kx, P[0].kz); gl.uniform4f(u.uSnF1, P[1].fx, P[1].fy, P[1].kx, P[1].kz); gl.uniform2i(u.uSnJ, P[2].ix, P[2].iy); gl.uniform4f(u.uSnF2, P[2].fx, P[2].fy, P[2].kx, P[2].kz); gl.uniform1i(u.uSnS, P.s);
}
// 海堤擋浪（BEDWALL；Tim 2026-11-01「請嘗試修正海浪淹過海堤(儘可能不要太花效能的做法)」）：沖刷上岸（01_gl.js shoreW）只照 8 m 一格的地形與 16 m 的離岸距離，
//   不知道城裡的碼頭線（海堤）、石砌長碼頭、防波堤 ⇒ 堤後的低地照樣被浪沖上去，浪大時海面也冒出堤面。
//   2026-11-15（Tim「是否有辦法讓河堤 海堤阻擋浪 因為目前除了威尼斯 其他地方其實也有浪穿越海堤問題」）：運河的河堤（規劃的 banks）、城牆臨水的那幾段也算 ——
//   以前只有碼頭線、wharf、mole ⇒ 威尼斯大運河兩岸 0.3 m 的地被浪沖上去（一條條白沫）、海牆後面的低地也是。
//   ⇒ 一張細格遮罩（BED_WALL_SP 公尺一格，只蓋這些石砌結構的外框再往外 BED_WALL_PAD；城鎮換了、白沫那張高度貼圖重建了才重算，算在 Worker）：
//     g ＝ 堤身（格子中心在堤面往內 0.75 格以內 ⇒ 丟掉的邊一定藏在堤面底下）⇒ 海面不畫；
//     r ＝ 堤後：從海走過來、不能穿過堤身的路（dw）比直線（de）多繞 BED_WALL_K[0]～[1] 公尺 ⇒ 0 → 1 ⇒ 沖刷、岸線曲折收掉（堤的盡頭繞得過去的那一段照舊有浪）；離堤身 BED_WALL_IN 公尺內一律 0（海面伸進堤身底下，TASK-1304）；
//       r > 0.5 而且地面高於海面 ⇒ 海面整個不畫（2026-11-16，Tim「海面在有河堤(海堤)部分不穿透」：以前只收沖刷，碎浪照樣把海面抬過 0.3 m 的地、畫出白沫）。
//     b ＝ 貼著石堤的水面：離堤身 BED_WALL_CALM[0] 公尺內 1、[1] 公尺外 0 ⇒ 碎浪、白沫、沖刷收掉（石堤前的水不碎浪；威尼斯的窄運河照海畫之後整條都離岸很近）。
//     a ＝ 石堤旁（離堤身 BED_WALL_CALM[1] 公尺內）4 m 精度的水：每塊最新那一份地面（BEDDRY.src，細的優先）最近的點低於 BED_WALL_WET 分米 ⇒ 著色器那一點照水深 1.5 m 畫；
//       也當成算 r 的海（起點）。窄運河（6 m）在 8 m 的高度貼圖裡跟岸混成淺灘 ⇒ 以前水面照淺灘畫成鋸齒、中間露出河床，堤後的地也算不到「在堤後」。
//   哪裡是海照白沫那張高度貼圖（同一個 8 m 雙線性，< 0）判 ⇒ 跟著色器的岸線一致。木棧橋（trunk、skala…）水從底下過 ⇒ 不算。
//   沒有石砌結構 ⇒ uWallOn 0（著色器整段跳過）。畫面才用，⛔ 不進物理。
var BEDWALL = { tex: null, on: false, A: null, r: [0, 0, 1, 1], tver: -1, fb: -1, dirty: true, segs: 0, cells: 0, foot: 0, ms: 0, builds: 0 };
var BED_WALL_SP = 2, BED_WALL_PAD = 48, BED_WALL_MAX = 2.5e6, BED_WALL_LIM = 96, BED_WALL_K = [6, 20], BED_WALL_CALM = [6, 14], BED_WALL_WET = -1, BED_WALL_IN = 4, BED_WALL_UNIT = 21;   // WET：石堤旁地面低於幾分米算水   // 最多幾格（大的城照比例放粗）、繞路量到幾公尺為止；離堤身幾公尺內不碎浪（滿 → 淡出）
//   BED_WALL_IN（TASK-1304 第二輪；Tim 2026-11-17「還是有一點點裁切到外部海面(可以保守一點 讓海面穿進石堤內 因為看不到內部海浪)」）：離堤身幾公尺內 r 一律 0 ⇒ 海面伸進堤身底下、不在牆外切
//     （以前繞堤那一份把堤身外一格也當擋路 ⇒ 牆外那 2 m 的 r 是 1，岸坡高過 0 的地方海面就在牆面外被丟掉、露出底下的沙）
var BED_WALL_KIND = { wharf: 1, mole: 1 };                               // 石砌的棧橋（碼頭線 quay 一律算）；運河的河堤（banks）一律算；城牆只算臨水那幾段（bedWallWet）
var BED_WALL_NEAR = 24, BED_WALL_WW = 4;                                 // 城牆離海幾公尺內算臨水；規劃沒寫牆厚 ⇒ 幾公尺（同 Blocksail town_links 的預設）
/** 世界座標 e（T.E 的輸出）BED_WALL_NEAR 公尺內，白沫那張高度貼圖有沒有一格在水面下（同 bedWallCalc 判海的那一把：高度 < 0）。 */
function bedWallWet(e) {
  var Fm = BEDFOAM, D = Fm.D, N = Fm.N, sp = Fm.sp; if (!D) return false;
  var i0 = Math.round((e[0] - BED.ax - Fm.ox) / sp), j0 = Math.round((e[1] - BED.az - Fm.oz) / sp), r = Math.ceil(BED_WALL_NEAR / sp);
  for (var j = Math.max(0, j0 - r); j <= Math.min(N - 1, j0 + r); j++) for (var i = Math.max(0, i0 - r); i <= Math.min(N - 1, i0 + r); i++) if (D[j * N + i] < 0) return true;
  return false;
}
var BEDWALLW = { w: null, ok: null, busy: null, id: 0 };
function bedWallTex() {
  var Wl = BEDWALL, Fm = BEDFOAM;
  if (TOWNS.ver !== Wl.tver || Fm.builds !== Wl.fb) { Wl.tver = TOWNS.ver; Wl.fb = Fm.builds; Wl.dirty = true; }   // 城鎮換了（含建築模式改的堤）、高度貼圖換了
  if (!Wl.dirty || BEDWALLW.busy || !Fm.D) return;
  Wl.dirty = false;
  var S = [], bx = [1e9, 1e9, -1e9, -1e9];
  TOWNS.list.forEach(function (T) {
    var p = T.p; if (!p) return;
    function add(q) {
      var P = (q.path || []).map(function (a) { var e = T.E(a); return [e[0] - BED.ax, e[1] - BED.az]; }), hw = (+q.w || 0) / 2; if (hw <= 0) return;
      for (var i = 1; i < P.length; i++) {                              // 後兩格：這一段的頭、尾是不是轉折（不是整條的盡頭）⇒ 堤身照圓頭接；盡頭 ⇒ 平頭（同模型）
        var a = P[i - 1], b = P[i]; S.push(a[0], a[1], b[0], b[1], hw, i > 1 || q.closed ? 1 : 0, i < P.length - 1 || q.closed ? 1 : 0);
        bx[0] = Math.min(bx[0], a[0] - hw, b[0] - hw); bx[1] = Math.min(bx[1], a[1] - hw, b[1] - hw); bx[2] = Math.max(bx[2], a[0] + hw, b[0] + hw); bx[3] = Math.max(bx[3], a[1] + hw, b[1] + hw);
      }
    }
    (p.quay || []).forEach(add); (p.piers || []).forEach(function (q) { if (BED_WALL_KIND[q.kind]) add(q); });
    townBankList(p, T.id).forEach(add);                                 // 接頭接好的那一份（townBankJx：轉角斜接、T 形伸到對方中線）                                        // 運河的河堤（Blocksail TASK-1289／1291）：石砌直牆，牆後是城（Tim 2026-11-15「是否有辦法讓河堤 海堤阻擋浪」—— 威尼斯大運河兩岸 0.3 m 的地被浪沖上去）
    (p.walls || []).forEach(function (q) {                               // 城牆：只收臨水的那幾段（端點或中點 BED_WALL_NEAR 公尺內有海）⇒ 內陸的牆不把遮罩的框撐大、格不變粗
      var P = q.path || [], C = q.closed && P.length > 2 ? P.concat([P[0]]) : P, run = [];
      function flush() { if (run.length > 1) add({ path: run, w: +q.w || BED_WALL_WW }); run = []; }
      for (var i = 1; i < C.length; i++) {
        var a = T.E(C[i - 1]), b = T.E(C[i]), m2 = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        if (bedWallWet(a) || bedWallWet(b) || bedWallWet(m2)) { if (!run.length) run.push(C[i - 1]); run.push(C[i]); } else flush();
      }
      flush();
    });
  });
  var lx = Fm.ox - Fm.sp / 2, lz = Fm.oz - Fm.sp / 2, L = Fm.N * Fm.sp;   // 高度貼圖蓋的範圍（第 i 格的中心在 ox ＋ i × sp）
  var x0 = Math.max(lx, bx[0] - BED_WALL_PAD), z0 = Math.max(lz, bx[1] - BED_WALL_PAD), x1 = Math.min(lx + L, bx[2] + BED_WALL_PAD), z1 = Math.min(lz + L, bx[3] + BED_WALL_PAD);
  if (!S.length || x1 <= x0 || z1 <= z0) { Wl.on = false; Wl.segs = Wl.cells = Wl.foot = 0; return; }
  var c = Math.max(BED_WALL_SP, Math.sqrt((x1 - x0) * (z1 - z0) / BED_WALL_MAX)), nx = Math.ceil((x1 - x0) / c), nz = Math.ceil((z1 - z0) / c);
  var m = { S: new Float32Array(S), x0: x0, z0: z0, c: c, nx: nx, nz: nz, ox: Fm.ox, oz: Fm.oz, sp: Fm.sp, N: Fm.N, lim: BED_WALL_LIM, k: BED_WALL_K, calm: BED_WALL_CALM, wet: BED_WALL_WET, inr: BED_WALL_IN, I: Fm.I ? Fm.I.slice() : null };
  var ch = BED.A.chunk, hx0 = Math.floor((x0 + BED.ax) / ch), hy0 = Math.floor((z0 + BED.az) / ch), hnx = Math.floor((x1 + BED.ax) / ch) - hx0 + 1, hny = Math.floor((z1 + BED.az) / ch) - hy0 + 1, H = [];
  for (var hj = 0; hj < hny; hj++) for (var hi = 0; hi < hnx; hi++) { var HC = BEDDRY.src[bedKey(hx0 + hi, hy0 + hj)]; H.push(HC && HC.h ? { h: HC.h, n: HC.n, step: HC.step } : null); }   // 石堤旁的水照每塊最新的那一份地面（細的 4 m 優先；同 bedDryTex）
  m.H = H; m.hc = [hx0, hy0, hnx, ch, BED.ax, BED.az];
  var ctx = { A: BED.A, fb: Fm.builds, tver: TOWNS.ver, r: [x0, z0, nx * c, nz * c], nx: nx, nz: nz, segs: S.length / 7 }, t0 = performance.now(), w = bedWallWorker();
  if (!w) { m.D = Fm.D; bedWallDone(ctx, bedWallCalc(m), performance.now() - t0); bedSpent(t0); return; }
  m.D = Fm.D.slice(); ctx.id = m.id = ++BEDWALLW.id; BEDWALLW.busy = ctx; w.postMessage(m, m.I ? [m.D.buffer, m.I.buffer] : [m.D.buffer]);
}
/** 算遮罩（純函式：Worker 與這一頁共用同一份原始碼）。m：S ＝ 堤的每一段 [ax, az, bx, bz, 半寬, 頭是轉折, 尾是轉折]…、格（x0、z0、c 公尺一格、nx × nz）、D ＝ 高度（N × N、sp 公尺一格、第 0 格中心在 ox、oz）
 *  ⇒ { T：nx × nz × 4（r 堤後（離堤身 inr 公尺內一律 0）、g 堤身、b 貼著石堤、a 石堤旁細的水，0～255）, foot：堤身幾格 }；H／hc ＝ 窗蓋到的那幾塊的地面（細的水 a 用）。距離照 8 鄰兩趟掃（直 c、斜 √2 c）；繞堤的那一份來回掃到不變（最多 4 次）。 */
function bedWallCalc(m) {
  var nx = m.nx, nz = m.nz, n = nx * nz, c = m.c, S = m.S, D = m.D, N = m.N, I = m.I, F = new Uint8Array(n), G = new Uint8Array(n), de = new Float32Array(n), dw = new Float32Array(n), df = new Float32Array(n), Wt = new Uint8Array(n), T = new Uint8Array(4 * n);
  var INF = 1e9, foot = 0, x, z, o, s, gi = 0.75 * c;
  for (s = 0; s < S.length; s += 7) {
    var ax = S[s], az = S[s + 1], ux = S[s + 2] - ax, uz = S[s + 3] - az, hw = S[s + 4], L2 = ux * ux + uz * uz || 1e-9, hg = Math.max(0, hw - gi), ca = S[s + 5], cb = S[s + 6];
    var i0 = Math.max(0, Math.floor((Math.min(ax, ax + ux) - hw - m.x0) / c)), i1 = Math.min(nx - 1, Math.floor((Math.max(ax, ax + ux) + hw - m.x0) / c));
    var j0 = Math.max(0, Math.floor((Math.min(az, az + uz) - hw - m.z0) / c)), j1 = Math.min(nz - 1, Math.floor((Math.max(az, az + uz) + hw - m.z0) / c));
    for (z = j0; z <= j1; z++) for (x = i0; x <= i1; x++) {
      var px = m.x0 + (x + 0.5) * c - ax, pz = m.z0 + (z + 0.5) * c - az, tr = (px * ux + pz * uz) / L2, t = Math.max(0, Math.min(1, tr)), dx = px - t * ux, dz = pz - t * uz, d2 = dx * dx + dz * dz;
      o = z * nx + x; if (d2 <= hw * hw && !F[o]) F[o] = 1;
      if (d2 <= hg * hg && !G[o] && (tr >= 0 || ca) && (tr <= 1 || cb)) { G[o] = 1; foot++; }   // 堤身：盡頭平頭（TASK-1304：以前圓頭 ⇒ 堤的盡頭外面多丟掉半圓的海面、透出底下的沙）
    }
  }
  if (m.H) {                                                             // 細的水（Wt）：每一格照那一塊最近的取樣點（4 m）低於 wet 分米 ⇒ 窄運河在 8 m 的高度貼圖裡跟岸混成淺灘、這一份還認得出是水
    var hc = m.hc, hs = hc[3];
    for (z = 0; z < nz; z++) for (x = 0; x < nx; x++) {
      var wx = m.x0 + (x + 0.5) * c + hc[4], wz = m.z0 + (z + 0.5) * c + hc[5], ci = Math.floor(wx / hs) - hc[0], cj = Math.floor(wz / hs) - hc[1];
      if (ci < 0 || cj < 0 || ci >= hc[2]) continue;
      var HC = m.H[cj * hc[2] + ci]; if (!HC) continue;
      var hi = Math.min(HC.n - 1, Math.round((wx - (ci + hc[0]) * hs) / HC.step)), hj = Math.min(HC.n - 1, Math.round((wz - (cj + hc[1]) * hs) / HC.step));
      if (HC.h[hj * HC.n + hi] < m.wet) Wt[z * nx + x] = 1;
    }
  }
  for (z = 0; z < nz; z++) for (x = 0; x < nx; x++) {                   // 海 ＝ 高度貼圖（雙線性，同著色器）< 0、或細的水：兩份距離的起點（繞堤那一份，堤身不算）
    var u = Math.max(0, Math.min(N - 1.001, (m.x0 + (x + 0.5) * c - m.ox) / m.sp)), v = Math.max(0, Math.min(N - 1.001, (m.z0 + (z + 0.5) * c - m.oz) / m.sp));
    var i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j, k = j * N + i, b = (D[k] * (1 - fu) + D[k + 1] * fu) * (1 - fv) + (D[k + N] * (1 - fu) + D[k + N + 1] * fu) * fv;
    o = z * nx + x;
    if (I && I[Math.round(v) * N + Math.round(u)]) { de[o] = INF; dw[o] = INF; if (!F[o]) F[o] = 2; continue; }   // 內陸水（運河、河）：不是海、繞堤那一份也走不過（F 2 ＝ 只擋路、不算堤身）—— 以前河床 < 0 就當海 ⇒ 浪從運河口繞進城、堤後永遠算不到
    var sea = b < 0 || Wt[o]; de[o] = sea ? 0 : INF; dw[o] = sea && !F[o] ? 0 : INF;
  }
  var Bk = new Uint8Array(n);                                           // 繞堤那一份擋路的格：堤身、內陸水再往外一格 ⇒ 牆與牆、牆與運河之間 ≤ 2 格的縫堵起來（河口轉角的牆只砌到離河口約 2.5 m ⇒ 以前浪從那道縫鑽進堤後）
  for (z = 0; z < nz; z++) for (x = 0; x < nx; x++) {
    o = z * nx + x; if (F[o]) { Bk[o] = 1; continue; }
    for (var dz2 = -1; dz2 <= 1 && !Bk[o]; dz2++) for (var dx2 = -1; dx2 <= 1; dx2++) { var xx = x + dx2, zz = z + dz2; if (xx >= 0 && zz >= 0 && xx < nx && zz < nz && F[zz * nx + xx]) { Bk[o] = 1; break; } }
    if (Bk[o]) dw[o] = INF;
  }
  var d1 = c, d2s = c * Math.SQRT2;
  function sweep(Q, wall) {
    var ch = 0, q, a;
    for (z = 0; z < nz; z++) for (x = 0; x < nx; x++) {
      o = z * nx + x; if (wall && Bk[o]) continue; a = Q[o]; q = a;
      if (x > 0) q = Math.min(q, Q[o - 1] + d1);
      if (z > 0) { q = Math.min(q, Q[o - nx] + d1); if (x > 0) q = Math.min(q, Q[o - nx - 1] + d2s); if (x < nx - 1) q = Math.min(q, Q[o - nx + 1] + d2s); }
      if (q < a) { Q[o] = q; ch++; }
    }
    for (z = nz - 1; z >= 0; z--) for (x = nx - 1; x >= 0; x--) {
      o = z * nx + x; if (wall && Bk[o]) continue; a = Q[o]; q = a;
      if (x < nx - 1) q = Math.min(q, Q[o + 1] + d1);
      if (z < nz - 1) { q = Math.min(q, Q[o + nx] + d1); if (x < nx - 1) q = Math.min(q, Q[o + nx + 1] + d2s); if (x > 0) q = Math.min(q, Q[o + nx - 1] + d2s); }
      if (q < a) { Q[o] = q; ch++; }
    }
    return ch;
  }
  sweep(de, false);
  for (var it = 0; it < 4 && sweep(dw, true); it++);
  for (o = 0; o < n; o++) df[o] = F[o] === 1 ? 0 : INF;                // 離堤身多遠（b：貼著石堤的水面不碎浪）
  sweep(df, false);
  var lim = m.lim, k0 = m.k[0], k1 = m.k[1], q0 = m.calm[0], q1 = m.calm[1];
  for (o = 0; o < n; o++) {
    var g = Math.min(dw[o], lim) - Math.min(de[o], lim), w = Math.max(0, Math.min(1, (g - k0) / (k1 - k0))), v = 1 - Math.max(0, Math.min(1, (df[o] - q0) / (q1 - q0)));
    if (df[o] < m.inr) w = 0;                                            // 堤身與牆外 inr 公尺內不丟海面（BED_WALL_IN）
    T[4 * o] = Math.round(255 * w * w * (3 - 2 * w)); T[4 * o + 1] = G[o] ? 255 : 0; T[4 * o + 2] = Math.round(255 * v * v * (3 - 2 * v)); T[4 * o + 3] = Wt[o] && de[o] < INF && df[o] < q1 ? 255 : 0;   // a：石堤旁、細的水（內陸水不算：de 是 INF）
  }
  return { T: T, foot: foot };
}
function bedWallWorker() {
  var W = BEDWALLW; if (W.ok !== null) return W.ok ? W.w : null;
  try {
    var src = bedWallCalc.toString() + '\nonmessage = function (e) { var m = e.data, t0 = performance.now(), R = bedWallCalc(m); R.id = m.id; R.ms = performance.now() - t0; postMessage(R, [R.T.buffer]); };\n';
    W.w = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    W.w.onmessage = bedWallMsg;
    W.w.onerror = function (e) { if (e && e.preventDefault) e.preventDefault(); try { W.w.terminate(); } catch (x) { /* 已經停了 */ } W.w = null; W.ok = false; W.busy = null; BEDWALL.dirty = true; };   // 掛了 ⇒ 改在這一頁算
    W.ok = true;
  } catch (e) { W.ok = false; W.w = null; }
  return W.w;
}
function bedWallMsg(e) {
  var R = e.data, ctx = BEDWALLW.busy; BEDWALLW.busy = null;
  if (!ctx || R.id !== ctx.id) return;
  if (!BED || BED.A !== ctx.A || BEDFOAM.builds !== ctx.fb || TOWNS.ver !== ctx.tver) { BEDWALL.dirty = true; return; }   // 算的時候換了 ⇒ 作廢、照新的再算
  bedWallDone(ctx, R, R.ms);
}
/** 算好的遮罩 ⇒ 貼圖（RG8、雙線性；nx × nz 格）。 */
function bedWallDone(ctx, R, ms) {
  var Wl = BEDWALL; Wl.ms = +ms.toFixed(1); Wl.builds++; Wl.segs = ctx.segs; Wl.cells = ctx.nx * ctx.nz; Wl.foot = R.foot;
  if (!Wl.tex) { Wl.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, Wl.tex); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  gl.bindTexture(gl.TEXTURE_2D, Wl.tex); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, ctx.nx, ctx.nz, 0, gl.RGBA, gl.UNSIGNED_BYTE, R.T); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.bindTexture(gl.TEXTURE_2D, null);
  Wl.on = true; Wl.A = ctx.A; Wl.r = ctx.r;
}
/** 海堤擋浪的遮罩（01_gl.js BED_WALL_GLSL）：接第 BED_WALL_UNIT 號；沒有 ⇒ uWallOn 0。 */
function bedWallU(u) {
  if (!u.uWallT) return;
  var Wl = BEDWALL, on = !!(BED && BED.A && Wl.on && Wl.tex && Wl.A === BED.A) && SEA_DBG.wall !== 0;   // __game.seaDbg({ wall: 0 }) ⇒ 關掉比較
  gl.uniform1f(u.uWallOn, on ? 1 : 0);
  gl.activeTexture(gl.TEXTURE0 + BED_WALL_UNIT); gl.bindTexture(gl.TEXTURE_2D, on ? Wl.tex : DUMMY); gl.uniform1i(u.uWallT, BED_WALL_UNIT); gl.activeTexture(gl.TEXTURE0);
  if (on) gl.uniform4fv(u.uWallR, Wl.r);
}
// 地形挖洞（BEDHOLE；Tim 2026-10-23「細格地形限制 是否可以讓建築meta決定是否顯示下方地形(建築可以往下挖坑)」「同時廣場也支援」）：
//   城鎮的地塊框（63_towns.js townHoles：模型 meta ground=hide 的建築、規劃寫 hide 的廣場）裡面的地形不畫 —— 遠近每一層（細的、遠景塊）、陰影那一支都丟
//   ⇒ 地面由模型自己給（池底、坑、台地）；只給人看（模擬查的地形照舊）。框 ＝ 中心、沿 d 的單位向量、半深、半寬（海域座標 − BED.ax／az）；最多 BED_HOLE_N 個（多了 ⇒ 離鏡頭近的先）。
var BEDHOLE = { list: [], a: null, b: null }, BED_HOLE_N = 32;
var BED_HOLE_GLSL = 'uniform vec4 uHoleA[' + BED_HOLE_N + ']; uniform vec4 uHoleB[' + BED_HOLE_N + ']; uniform int uHoleN;\n' +
  'bool bedHole(vec2 p){ for(int i=0;i<' + BED_HOLE_N + ';i++){ if(i>=uHoleN) break; vec4 a=uHoleA[i]; vec2 d=p-a.xy, u=uHoleB[i].xy; if(abs(dot(d,u))<a.z && abs(d.x*u.y-d.y*u.x)<a.w) return true; } return false; }\n';
var BED_DEPTH_FS = '#version 300 es\nprecision highp float; in vec3 vW;\n' + BED_HOLE_GLSL + 'void main(){ if(bedHole(vW.xz)) discard; }\n';   // 地形的陰影：挖了洞的地方也不擋光（不然坑底被看不見的地面遮暗）
/** 63_towns.js 建好實例時叫：list ＝ [{ x, z, ux, uz, hd, hw }…]；換了 ⇒ 那幾格的陰影重畫。 */
function bedHoleSet(list) {
  var old = BEDHOLE.list; BEDHOLE.list = list || [];
  old.concat(BEDHOLE.list).forEach(function (h) { var r = h.hd + h.hw; bedMeshChanged([h.x - r, -1e4, h.z - r, h.x + r, 1e4, h.z + r]); });
}
function bedHoleU(u) {
  if (!u.uHoleN) return;
  var L = BEDHOLE.list, e = CAM.eye;
  if (L.length > BED_HOLE_N) L = L.slice().sort(function (a, b) { return Math.hypot(a.x - e[0], a.z - e[2]) - Math.hypot(b.x - e[0], b.z - e[2]); }).slice(0, BED_HOLE_N);
  var A = BEDHOLE.a || (BEDHOLE.a = new Float32Array(4 * BED_HOLE_N)), B = BEDHOLE.b || (BEDHOLE.b = new Float32Array(4 * BED_HOLE_N));
  L.forEach(function (h, i) { A[4 * i] = h.x; A[4 * i + 1] = h.z; A[4 * i + 2] = h.hd; A[4 * i + 3] = h.hw; B[4 * i] = h.ux; B[4 * i + 1] = h.uz; });
  gl.uniform1i(u.uHoleN, L.length); if (L.length) { gl.uniform4fv(u.uHoleA, A); gl.uniform4fv(u.uHoleB, B); }
}
/** 低於海平面的乾地的遮罩（01_gl.js BED_DRY_GLSL）：接第 12 號；沒有 ⇒ uDryOn 0（整段跳過）。海、遠海兩支著色器都叫。 */
function bedDryU(u) {
  var on = !!(BED && BED.A && BEDDRY.on && BEDDRY.tex && BEDWAT.on);
  gl.uniform1f(u.uDryOn, on ? 1 : 0);
  gl.activeTexture(gl.TEXTURE12); gl.bindTexture(gl.TEXTURE_2D, on ? BEDDRY.tex : DUMMY); gl.uniform1i(u.uDryT, 12); gl.activeTexture(gl.TEXTURE0);
  if (on) gl.uniform4fv(u.uDryR, BEDDRY.r);
}
/** 一塊的遮罩（BED_DRY_SP 公尺一格，1 ＝ 不畫海）：那一塊有「不是海、地面低於 0」的點才算，每一格裡的點全都不是海 ⇒ 遮。fine ⇒ 細的那一份（換掉粗的）；不然已經算過就不算。 */
function bedDryPut(k, C, fine) {
  if ((fine || !BEDDRY.src[k]) && BEDDRY.src[k] !== C) { BEDDRY.src[k] = C; BEDDRY.dirty = true; BEDSPR.dirty = true; }   // 跟海連不連（bedDryTex）用的地面：細的那一份優先；泉眼（BEDSPR）照同一份
  if (!fine && k in BEDDRY.c) return;
  var wd = C.wd, h = C.h0, mt = C.mat0, n = C.n, N = n * n, D = null, any = false, o, lw = BED_MOUTH.low * 10;
  // 不是海：陸地、低於海平面的內陸水（恩里基約湖）；水面在 low 以上的內陸水交給河口場（BEDMOUTH；⛔ 算進來 ⇒ 河道 32 m 一塊一塊切掉海、河口一排方塊）
  function dry(o2) { return wd && wd[o2] ? h[o2] + wd[o2] < lw : mt[o2] >= BED_MAT.BEACH; }
  for (o = 0; o < N; o++) if (dry(o) && h[o] < 0) { any = true; break; }   // 內陸水的水底、陸地低於 0（漩渦烤之前的那一份：水面、陸地本來在哪）
  if (any) {
    var G = BED.A.chunk / BED_DRY_SP, f = BED_DRY_SP / C.step, cnt = 0;
    D = new Uint8Array(G * G);
    for (var b = 0; b < G; b++) for (var a = 0; a < G; a++) {
      var i0 = Math.floor(a * f), i1 = Math.min(n - 1, Math.ceil((a + 1) * f)), j0 = Math.floor(b * f), j1 = Math.min(n - 1, Math.ceil((b + 1) * f)), all = true;
      for (var j = j0; j <= j1 && all; j++) for (var i = i0; i <= i1; i++) { o = j * n + i; if (!dry(o)) { all = false; break; } }
      if (all) { D[b * G + a] = 255; cnt++; }
    }
    if (!cnt) D = null;
  }
  if (D || BEDDRY.c[k]) BEDDRY.dirty = true;
  BEDDRY.c[k] = D;
}
/** 遮罩的貼圖（R8、雙線性，BED_SEA_SP 公尺一格、蓋整個海域的窗；1 ＝ 不畫海）：有塊的遮罩、地面（城鎮整地）變了、換了窗 ⇒ 重建；一格都不用遮 ⇒ 關（uDryOn 0）。怎麼算見 bedDryCalc。 */
var BED_SEA_SP = 8, BED_SEA_LOW = 4, BED_SEA_WET = 0, BED_SEA_BAND = 2;
// 遮罩在 Worker 算（TASK-0816；Tim 2026-10-22「目前進入航海模式時 會卡頓(lag)一段時間」「是否可以讓載入改到其他thread並且降低占用呢(目前感覺遠景沒加載影響不大 慢慢載就好)」）：
//   進航海那幾秒遠景一塊一塊進來，每一塊都弄髒遮罩 ⇒ 以前每格在這一頁重算整個窗（±10 塊、8 m 一格 ＝ 690 萬格）：皇家港外進場後 3 秒幾乎每格 50～100 ms、淡入那一下 971 ms。
//   ⇒ 算的那一段（bedDryCalc：純函式，⛔ 不碰外面的變數 —— 它的原始碼整段送進 Worker）搬到 Worker；一次只算一份，算的時候又髒了 ⇒ 回來之後再算一次（中間進來的塊併成一次）；
//   回來才換貼圖（算的那段時間畫舊的那一張）。每塊的地面只在換了（新的一份、城鎮整過地）才送過去（BEDDRYW.sent），Worker 自己留著、窗外的丟掉。
//   開不了 Worker ⇒ 照舊在這一頁算（同一支 bedDryCalc ⇒ 遮罩逐位元組相同），但兩次之間至少隔 BED_DRY_GAP ms（遮罩晚一點到沒關係）。
//   Worker 那一條也節流（TASK-0819；Tim 2026-10-22「第1格照erina建議加節流吧」）：已經有貼圖 ⇒ 離上次建好不到 BED_DRY_GAP_W ms 先不送（dirty 留著，下一次再看）。
//     塊改 512 m 之後塊到得更頻繁 ⇒ 君士坦丁堡進場 45 秒重建 187～203 次（一次 29～49 ms，在 Worker）；第一次（還沒有貼圖）照舊馬上送。新塊進來後遮罩最多晚這麼久跟上。
var BEDDRYW = { w: null, ok: null, busy: null, sent: {}, id: 0 }, BED_DRY_GAP = 500, BED_DRY_GAP_W = 2000;
function bedDryTex() {
  var Dy = BEDDRY, A = BED.A; if (TOWNS.ver !== Dy.tver) { Dy.tver = TOWNS.ver; Dy.dirty = true; }   // 城鎮換了 ⇒ 整地換了
  if (!Dy.dirty || BEDDRYW.busy) return;
  var w = bedDryWorker();
  if (!w && Dy.tex && (bedBusy() || performance.now() - (Dy.at || 0) < BED_DRY_GAP)) return;
  if (w && Dy.tex && performance.now() - (Dy.at || 0) < BED_DRY_GAP_W) return;      // Worker 也節流（見上）
  var S = BED_SEA_SP, GS = A.chunk / S, nx = A.x[1] - A.x[0] + 1, ny = A.y[1] - A.y[0] + 1, L = [], st = {}, sent = {}, old = [], nOld = 0, t0 = performance.now();
  Dy.dirty = false;
  Object.keys(Dy.src).forEach(function (k) {                             // 有陸地的塊（地面最高 > 0）、有內陸水的塊（整塊在湖裡的地面全低於 0，⛔ 不算進來 ⇒ 當成海、湖底下照畫海；TASK-1231 阿蘇埃湖）
    var C = Dy.src[k], c = k.split('_').map(Number), ci = c[0] - A.x[0], cj = c[1] - A.y[0];
    if (!(C && (C.max0 > 0 || BED_DRY_INL_ON && C.wd) && ci >= 0 && cj >= 0 && ci < nx && cj < ny)) return;
    var hv = bedDryH(C), one = { h: hv, n: C.n, step: C.step }; L.push([k, ci, cj]);
    if (!w) { st[k] = one; return; }
    sent[k] = hv; if (BEDDRYW.sent[k] !== hv) { one.h = hv.slice(); w.postMessage({ op: 'put', k: k, c: one }, [one.h.buffer]); }
  });
  Object.keys(Dy.c).forEach(function (k) {                               // 以前那一種（32 m 一格）
    var D = Dy.c[k]; if (!D) return; nOld++;
    var c = k.split('_').map(Number), ci = c[0] - A.x[0], cj = c[1] - A.y[0]; if (ci >= 0 && cj >= 0 && ci < nx && cj < ny) old.push([ci, cj, D]);
  });
  BEDDRYW.sent = sent;
  if (!L.length && !nOld) { Dy.on = false; Dy.cells = Dy.cut = 0; return; }   // 沒有陸地 ⇒ 不用遮（海上的海域整段跳過，畫面逐位元組不變）
  var m = { op: 'calc', S: S, GS: GS, G: A.chunk / BED_DRY_SP, sp: BED_DRY_SP, nx: nx, ny: ny, wet: BED_SEA_WET, low: BED_SEA_LOW, band: BED_SEA_BAND, L: L, old: old,
    SEA: BED_DRY_SEA, INL: BED_DRY_INL, CAP: BED_DRY_CAP, mouth: Math.round(BED_MOUTH.band / S) };
  var ctx = { A: A, key: bedDryKey(), r: [A.x[0] * A.chunk - BED.ax, A.y[0] * A.chunk - BED.az, nx * GS * S, ny * GS * S], Wd: nx * GS, Hd: ny * GS };
  if (!w) { var R = bedDryCalc(m, st); bedDryDone(ctx, R, performance.now() - t0); bedSpent(t0); return; }
  ctx.id = m.id = ++BEDDRYW.id; BEDDRYW.busy = ctx; w.postMessage(m);
}
/** 遮罩看的地面（TASK-1231；Tim 2026-11-06「讓河流是特例(河流應該都要有水) 且湖泊也一樣(等於直接標記為水體)」）：三種水換成記號，bedDryCalc 照記號算 ——
 *  · 海平面的水（海圖本身是水：底質是海那幾種、原始高度 < 0、整過地之後還 < 0、不是內陸水；挖回來的河、港內的水道）⇒ BED_DRY_SEA：直接算海（淹水的起點）。
 *    以前只能從窗邊淹進來 ⇒ 塞維亞那種一路是陸地的窗，河要自己一格不斷地連到窗邊；城鎮整地、粗塊取樣切斷一格，上游整段就被遮。
 *  · 內陸水（湖、河，不管水面多高）⇒ 一律不畫海（它有自己的水面）：水面在河口場接得了海的範圍（BED_MOUTH.low～top）⇒ BED_DRY_CAP，其他 ⇒ BED_DRY_INL。
 *    以前水面 ≥ low 的當成高地、不遮 ⇒ 河口場（船附近那一圈）外面，湖底低於 0 的湖底下照樣畫海（阿蘇埃湖 +15 m、湖底 −15 m：湖的 64% 透出一條海）。
 *    ⛔ 不能也當成海的起點：恩里基約湖（−40 m）、內流河會蓋上 0 m 的海。
 *  ?drysea=0、?dryinl=0 ⇒ 前兩種照以前（反向對照）。都沒有 ⇒ 就是 C.h（同一個陣列 ⇒ BEDDRYW.sent 照舊認得）；有 ⇒ 換過的那一份記在 C 上，C.h 換了（漩渦重烤、城鎮整地）才重做。 */
var BED_DRY_SEA = -32768, BED_DRY_INL = 32767, BED_DRY_CAP = 32766, BED_DRY_SEA_ON = Q.get('drysea') !== '0', BED_DRY_INL_ON = Q.get('dryinl') !== '0';
function bedDryH(C) {
  if (C.hDry && C.hDrySrc === C.h) return C.hDry;
  var wd = C.wd, h = C.h, h0 = C.h0, mt = C.mat0, N = h.length, lw = BED_MOUTH.low * 10, tp = BED_MOUTH.top * 10, d = null, o;
  function sea(o2) { return BED_DRY_SEA_ON && !(wd && wd[o2]) && mt[o2] < BED_MAT.BEACH && h0[o2] < 0 && h[o2] < 0; }
  for (o = 0; o < N && !d; o++) if (wd && wd[o] || sea(o)) d = h.slice();
  if (d) for (o = 0; o < N; o++) {
    if (wd && wd[o]) { var s = h0[o] + wd[o]; if (BED_DRY_INL_ON) d[o] = s >= lw && s <= tp ? BED_DRY_CAP : BED_DRY_INL; else if (s >= lw) d[o] = 32765; }   // 照以前：水面 ≥ low 當成高地（⛔ 不用 32767：那是內陸水的記號）、低於 low 照水底
    else if (sea(o)) d[o] = BED_DRY_SEA;
  }
  C.hDry = d || h; C.hDrySrc = h; return C.hDry;
}
/** 遮罩對到的那個窗（Worker 算的時候窗換了 ⇒ 回來的那一份作廢、再算一次）。 */
function bedDryKey() { var A = BED && BED.A; return A ? [A.x[0], A.x[1], A.y[0], A.y[1], A.chunk, BED.ax, BED.az].join(',') : ''; }
/** 算好的遮罩 ⇒ 貼圖（R8、雙線性；Wd × Hd 格）。一格都不用遮 ⇒ 關。 */
function bedDryDone(ctx, R, ms) {
  var Dy = BEDDRY; Dy.ms = +ms.toFixed(1); Dy.at = performance.now(); Dy.cells = R.cells; Dy.cut = R.cut;
  if (!R.cells) { Dy.on = false; return; }
  if (!Dy.tex) { Dy.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, Dy.tex); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  gl.bindTexture(gl.TEXTURE_2D, Dy.tex); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, ctx.Wd, ctx.Hd, 0, gl.RED, gl.UNSIGNED_BYTE, R.T); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.bindTexture(gl.TEXTURE_2D, null);
  Dy.on = true; Dy.r = ctx.r; Dy.builds++;
}
/** 遮罩的 Worker（第一次要用才開；Blob ⇒ 單一檔案的成品也開得了）。開不了 ⇒ null（照舊在這一頁算）。 */
function bedDryWorker() {
  var W = BEDDRYW; if (W.ok !== null) return W.ok ? W.w : null;
  try {
    var src = bedDryCalc.toString() + '\nvar st = {};\nonmessage = function (e) {\n  var m = e.data; if (m.op === "put") { st[m.k] = m.c; return; }\n' +
      '  var keep = {}; m.L.forEach(function (l) { keep[l[0]] = 1; }); Object.keys(st).forEach(function (k) { if (!keep[k]) delete st[k]; });\n' +
      '  var t0 = performance.now(), R = bedDryCalc(m, st); R.id = m.id; R.ms = performance.now() - t0; postMessage(R, [R.T.buffer]);\n};\n';
    W.w = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    W.w.onmessage = bedDryMsg;
    W.w.onerror = function (e) { if (e && e.preventDefault) e.preventDefault(); bedDryFail(); };
    W.ok = true;
  } catch (e) { W.ok = false; W.w = null; }
  return W.w;
}
function bedDryMsg(e) {
  var R = e.data, ctx = BEDDRYW.busy; BEDDRYW.busy = null;
  if (!ctx || R.id !== ctx.id) return;
  if (!BED || BED.A !== ctx.A || bedDryKey() !== ctx.key) { BEDDRY.dirty = true; return; }   // 算的時候海域、窗換了 ⇒ 作廢、照新的再算
  bedDryDone(ctx, R, R.ms);
}
function bedDryFail() {                                                  // Worker 掛了 ⇒ 收掉、改在這一頁算
  var W = BEDDRYW; try { W.w.terminate(); } catch (e) { /* 已經停了 */ }
  W.w = null; W.ok = false; W.busy = null; W.sent = {}; BEDDRY.dirty = true;
}
/** 算遮罩（純函式：Worker 與這一頁共用同一份原始碼）。m：窗（nx × ny 塊、每塊 GS × GS 格、S 公尺一格）、L ＝ [[塊, ci, cj]…]、old ＝ [[ci, cj, 舊遮罩]…]；
 *  st[塊] ＝ { h：地面（城鎮整過地的那一份，公寸）, n, step }。⇒ { T：Wd × Hd（255 ＝ 不畫海）, cells, cut }。
 *  兩種都遮：
 *  1. 跟海斷開的低地（Tim 2026-10-21「是否可以用遮罩或其他方式 避免海水跑到岸上太深位置(且已跟海斷開) 保留沿岸的浪」；圖上是城裡被整地壓到快貼海面的地）：
 *     每一格取那一塊最近的點（細的塊 4 m、中等塊 8～16 m）。
 *     · 海：只走「水」的格子（地面 < wet）—— 從窗邊、從沒有陸地的塊（整塊都是海，不逐格算）往裡淹（四鄰），淹得到的才是海。
 *       ⛔ 不能走「低地」：海灘本身就低於幾公尺，走得過去的話城裡的坑都會經過海灘「連到海」（2026-10-21 第一版就是這樣，一格都沒遮到）。
 *     · 岸：跟海連著的水邊往裡 band 格以內、地面 < low 的低地 ⇒ 照舊畫海（浪沖得上海灘）。
 *     · 其他的低地（再往裡的、沒跟海連著的水坑）⇒ 遮；它旁邊高的那一圈也遮（雙線性的交界不會在坑邊露出一條海）。
 *     只在有陸地的塊裡逐格算（沒有陸地的塊整塊當成海、跳過）⇒ 時間跟陸地的面積走，不跟整個窗。
 *  2. 以前那一種（old，sp 公尺一格）：「不是海（陸地或內陸水）而且低於 0」的點、整格都不是海 ⇒ 遮（恩里基約湖；跟海連著的低於 0 的陸地也算）。
 *  3. 內陸水（TASK-1231，記號見 bedDryH）：一律遮；只留河口的交接帶 —— 接得了海的內陸水碰到海（淹得到的水格、窗外）⇒ 沿著它往上游 mouth 格不遮（河口場在那一段淡出海）。
 *  海平面的水（同上）不管連不連得到窗邊，都直接當成淹水的起點。⇒ { …, inl：內陸水遮了幾格 }。 */
function bedDryCalc(m, st) {
  var S = m.S, GS = m.GS, G = m.G, Wd = m.nx * GS, Hd = m.ny * GS, N = Wd * Hd, LC = [], cut = 0, cells = 0;
  m.L.forEach(function (l) { var c = st[l[0]]; if (c) LC.push({ h: c.h, n: c.n, step: c.step, ci: l[1], cj: l[2] }); });
  var inL = new Uint8Array(N), wet = new Uint8Array(N), low = new Uint8Array(N), sea = new Uint8Array(N), T = new Uint8Array(N), wat = new Uint8Array(N), Q = [], qh = 0, o, x, y, q, nInl = 0;
  LC.forEach(function (L) {                                              // 每一格的地面：照那一塊最近的取樣點（記號見 bedDryH：wat 1 ＝ 海平面的水、2 ＝ 內陸水、3 ＝ 接得了海的內陸水）
    var hv = L.h, n = L.n, f = S / L.step, Wl = m.wet * 10, Ll = m.low * 10;
    for (var b2 = 0; b2 < GS; b2++) {
      var j = Math.min(n - 1, Math.round((b2 + 0.5) * f)), row = (L.cj * GS + b2) * Wd + L.ci * GS;
      for (var a2 = 0; a2 < GS; a2++) {
        var h = hv[j * n + Math.min(n - 1, Math.round((a2 + 0.5) * f))]; o = row + a2; inL[o] = 1;
        if (h === m.INL || h === m.CAP) { wat[o] = h === m.CAP ? 3 : 2; continue; }   // 內陸水：不淹、不算低地（下面另外遮）
        if (h === m.SEA) wat[o] = 1;
        if (h < Ll) low[o] = 1; if (h < Wl) wet[o] = 1;
      }
    }
  });
  function outside(X, Y) { return X < 0 || Y < 0 || X >= Wd || Y >= Hd || !inL[Y * Wd + X]; }   // 窗外、沒有陸地的塊 ⇒ 海
  LC.forEach(function (L) {                                              // 種子：碰到「外面」（海）的水格；海平面的水不管連不連得到
    for (var b3 = 0; b3 < GS; b3++) for (var a3 = 0; a3 < GS; a3++) {
      x = L.ci * GS + a3; y = L.cj * GS + b3; o = y * Wd + x; if (!wet[o]) continue;
      if (wat[o] === 1 || outside(x - 1, y) || outside(x + 1, y) || outside(x, y - 1) || outside(x, y + 1)) { sea[o] = 1; Q.push(o); }
    }
  });
  function go(o2) { if (inL[o2] && wet[o2] && !sea[o2]) { sea[o2] = 1; Q.push(o2); } }
  while (qh < Q.length) { o = Q[qh++]; x = o % Wd; if (x > 0) go(o - 1); if (x < Wd - 1) go(o + 1); if (o >= Wd) go(o - Wd); if (o < N - Wd) go(o + Wd); }
  // 岸：從海（連著的水格、陸地塊外面）往裡 band 格的低地 ⇒ 照舊畫海（sea 標 2）
  var front = Q.slice(); LC.forEach(function (L) {
    for (var b4 = 0; b4 < GS; b4++) for (var a4 = 0; a4 < GS; a4++) {
      x = L.ci * GS + a4; y = L.cj * GS + b4; o = y * Wd + x; if (sea[o] || !low[o]) continue;
      if (outside(x - 1, y) || outside(x + 1, y) || outside(x, y - 1) || outside(x, y + 1)) { sea[o] = 2; front.push(o); }
    }
  });
  for (var step = 0; step < m.band; step++) {
    var nf = []; front.forEach(function (o3) { var X = o3 % Wd; [X > 0 ? o3 - 1 : -1, X < Wd - 1 ? o3 + 1 : -1, o3 - Wd, o3 + Wd].forEach(function (o4) { if (o4 >= 0 && o4 < N && inL[o4] && low[o4] && !sea[o4]) { sea[o4] = 2; nf.push(o4); } }); });
    front = nf;
  }
  LC.forEach(function (L) {                                              // 遮：剩下的低地；再一圈：旁邊高的（八鄰）
    for (var b5 = 0; b5 < GS; b5++) for (var a5 = 0; a5 < GS; a5++) { o = (L.cj * GS + b5) * Wd + L.ci * GS + a5; if (low[o] && !sea[o]) { T[o] = 255; cut++; } }
  });
  // 內陸水：一律遮，只留河口的交接帶（接得了海的內陸水、旁邊是海 ⇒ 源頭，沿著它走 mouth 格）—— 那一段的海由河口場（bedMouthField）淡出、接上河面
  var keep = new Uint8Array(N), MQ = [], mh = 0;
  function seaAt(X, Y) { return outside(X, Y) || sea[Y * Wd + X] === 1; }
  LC.forEach(function (L) {
    for (var b8 = 0; b8 < GS; b8++) for (var a8 = 0; a8 < GS; a8++) {
      x = L.ci * GS + a8; y = L.cj * GS + b8; o = y * Wd + x; if (wat[o] !== 3) continue;
      if (seaAt(x - 1, y) || seaAt(x + 1, y) || seaAt(x, y - 1) || seaAt(x, y + 1)) { keep[o] = 1; MQ.push(o); }
    }
  });
  while (mh < MQ.length) {
    o = MQ[mh++]; x = o % Wd; var d8 = keep[o];
    if (d8 > m.mouth) continue;
    [x > 0 ? o - 1 : -1, x < Wd - 1 ? o + 1 : -1, o - Wd, o + Wd].forEach(function (p) { if (p >= 0 && p < N && wat[p] === 3 && !keep[p]) { keep[p] = d8 + 1; MQ.push(p); } });
  }
  for (o = 0; o < N; o++) if (wat[o] >= 2 && !keep[o]) { T[o] = 255; cut++; nInl++; }
  if (cut) LC.forEach(function (L) {
    for (var b6 = 0; b6 < GS; b6++) for (var a6 = 0; a6 < GS; a6++) {
      x = L.ci * GS + a6; y = L.cj * GS + b6; o = y * Wd + x; if (low[o] || T[o]) continue;
      for (var dy = -1; dy <= 1 && !T[o]; dy++) for (var dx = -1; dx <= 1; dx++) { var X2 = x + dx, Y2 = y + dy; if (X2 < 0 || Y2 < 0 || X2 >= Wd || Y2 >= Hd) continue; q = Y2 * Wd + X2; if (T[q] === 255) { T[o] = 128; break; } }
    }
  });
  m.old.forEach(function (d) {                                           // 以前那一種（sp 公尺一格）⇒ 那一格蓋的 r × r 格
    var D = d[2], ci = d[0], cj = d[1], r = m.sp / S;
    for (var b7 = 0; b7 < G; b7++) for (var a7 = 0; a7 < G; a7++) if (D[b7 * G + a7]) for (var v = 0; v < r; v++) for (var u = 0; u < r; u++) T[(cj * GS + b7 * r + v) * Wd + ci * GS + a7 * r + u] = 255;
  });
  for (o = 0; o < N; o++) if (T[o]) { T[o] = 255; cells++; }
  return { T: T, cells: cells, cut: cut, inl: nInl };
}
// 內陸水的著色器（第一次畫的時候建）：淡水的顏色（偏綠褐）、照水深變透（岸上的角 0 ⇒ 岸線淡出去）、菲涅耳反射天空、陽光的亮點、細的漣漪；
//   陡的地方（瀑布的水幕：法線 y < 0.5 左右）⇒ 白的、往下流的條紋，比平的水不透明。霧照地形（BED_FOG）。
//   法線照頂點帶的水面坡度（bedWaterMesh；⛔ 以前照畫面上的微分 ⇒ 一個三角形一個平面，河面一片一片的）。
//   流動（檔頭「流動、平滑」）：漣漪兩種 —— 細碎的（0.45／m）＋順著水流拉長的條紋（沿水流 0.12、橫向 0.7）—— 都照 p − 水流 × 時間往下游推；
//     一層推 1／BEDW_FLOW_K 秒就跳回原位（淡到 0 的那一刻跳、順便換一組雜訊的位置），兩層錯開半個週期 ⇒ 一直在流、不會越推越扭（flow map 的做法）。
//     流得快（1.5 m/s 以上）⇒ 漣漪大一點、條紋上多一點順流漂的白點。水流 0（湖）⇒ 跟以前一樣只有細碎漣漪慢慢飄。
//   河口（河口場 BEDMOUTH 的 b ＝ 海畫幾成）：河面照 1 − b 淡出 ⇒ 交接帶裡底下抬高的海透出來、接上外面的海。
// 泉眼（BEDSPR；TASK-1234，Tim 2026-11-06「河流源頭是否有辦法做一些水湧出的演出(參考現實河流源頭)」；只給人看）：
//   位置照海圖塊的段 5（Blocksail：從泉水開始的河的第一點；src/MAP_CHUNK.md §4）—— 每塊最新的那一份（BEDDRY.src，細的優先）裡收集，換塊、換窗才重收。
//   兩種：0 泉眼湧出（石灰岩泉：清澈的潭、水從底下往上冒）、1 岩縫流出（山裡、第一段很陡：水從崖上出來、起泡）。
//   第一層（水面）：內陸水的著色器照離鏡頭最近的 BED_SPR_N 個畫一圈一圈往外推的湧動、中心翻滾，湧出的偏藍綠、岩縫的偏白（bedWaterFS）。
//   第二層（水花）：離鏡頭 BED_SPR_FX 公尺內、那一點有細的內陸水（bedWet）⇒ 照「船邊水花」那一檔（13_water.js wpLv）冒白沫（貼在水面、順著水流漂）與水滴；
//     湧出的：白沫少、小水泡；岩縫的：白沫多、水滴往上濺。亂數用水花自己的 rndW ⇒ 戰局不變；水花關掉（第 0 檔）⇒ 不冒。
var BEDSPR = { L: [], dirty: true, acc: {} }, BED_SPR_N = 8, BED_SPR_FX = 500;
var BED_SPR_RATE = [{ foam: 2.5, drop: 4, vy: [0.4, 0.9], s: 0.06 }, { foam: 6, drop: 25, vy: [1.0, 2.2], s: 0.12 }];   // 每種每秒幾片白沫、幾顆水滴（×水花那一檔的 k）、水滴往上多快、多大
/** 窗裡的泉眼（世界座標）：[{ x, z, w（寬）, k（種類）, s（水面）}]；換塊、換窗才重收。 */
function bedSprList() {
  var S = BEDSPR; if (!S.dirty) return S.L;
  S.dirty = false; S.L = [];
  if (!BED || !BED.A) return S.L;
  Object.keys(BEDDRY.src).forEach(function (k) { var C = BEDDRY.src[k]; if (C && C.sp) C.sp.forEach(function (s) { S.L.push({ x: s[0] - BED.ax, z: s[1] - BED.az, s: s[2], w: s[3], k: s[4] }); }); });
  return S.L;
}
/** 內陸水著色器的泉眼（離鏡頭最近的 BED_SPR_N 個、3 km 以內）。 */
function bedSprU(u) {
  var L = bedSprList(), e = CAM.eye, M = [];
  for (var i = 0; i < L.length; i++) { var d = Math.hypot(L[i].x - e[0], L[i].z - e[2]); if (d < 3000) M.push([d, L[i]]); }
  M.sort(function (a, b) { return a[0] - b[0]; }); M.length = Math.min(M.length, BED_SPR_N);
  var A = new Float32Array(BED_SPR_N * 4);
  M.forEach(function (m, j) { A[4 * j] = m[1].x; A[4 * j + 1] = m[1].z; A[4 * j + 2] = m[1].w; A[4 * j + 3] = m[1].k; });
  gl.uniform1i(u.uSpN, M.length); if (M.length) gl.uniform4fv(u.uSpA, A);
}
/** 第二層：泉眼冒白沫與水滴（viewStep，水花之後）。 */
function bedSpringFx(dt) {
  var Lv = wpLv(); if (!Lv || !(dt > 0) || !BEDWAT.on || !BED || !BED.A) return;
  var L = bedSprList(), e = CAM.eye;
  L.forEach(function (s) {
    if (Math.hypot(s.x - e[0], s.z - e[2]) > BED_SPR_FX) return;
    var r = BEDW.n ? bedWet(s.x, s.z) : null; if (!r) return;           // 那一點還沒有細的內陸水（還沒載到、遠景）⇒ 不冒
    var P = BED_SPR_RATE[s.k] || BED_SPR_RATE[0], key = s.x.toFixed(1) + ',' + s.z.toFixed(1), A = BEDSPR.acc[key] || (BEDSPR.acc[key] = [0, 0]), R0 = Math.max(1.5, s.w * 0.5), y = r.s;
    WP_SRC = 'spring';
    A[0] += P.foam * Lv.k * dt; A[1] += P.drop * Lv.k * dt;
    while (A[0] >= 1) {
      A[0] -= 1; var a = rndW() * 6.2832, rd = R0 * 0.6 * Math.sqrt(rndW()), cx = Math.cos(a), cz = Math.sin(a);
      wfAdd(s.x + cx * rd, s.z + cz * rd, cx * 0.25 + r.fx * 0.6, cz * 0.25 + r.fz * 0.6, rgW(3, 6), 0.25 + 0.01 * s.w, 0.9 + 0.02 * s.w, s.k ? 0.7 : 0.45, rgW(-0.3, 0.3), y);
    }
    while (A[1] >= 1) {
      A[1] -= 1; var b = rndW() * 6.2832, rb = R0 * 0.5 * Math.sqrt(rndW()), vy = rgW(P.vy[0], P.vy[1]), hs = s.k ? 0.6 : 0.1;
      wsAdd(s.x + Math.cos(b) * rb, y + 0.02, s.z + Math.sin(b) * rb, Math.cos(b) * hs + r.fx * 0.4, vy, Math.sin(b) * hs + r.fz * 0.4, 2 * vy / G + 0.05, P.s * rgW(0.7, 1.3), s.k ? 0.7 : 0.55);
    }
  });
  WP_SRC = '';
}
evOn('viewStep', bedSpringFx, 4, true);                             // 水花之後（13_water.js stepWater order 3）
var BEDW_FLOW_K = 0.3;
var BEDW_VS = '#version 300 es\nlayout(location=0) in vec3 aP; layout(location=1) in float aD; layout(location=2) in vec2 aF; layout(location=3) in vec2 aG; uniform mat4 uVP; out vec3 vW; out float vD; out vec2 vF; out vec2 vG;\n' +
  'void main(){ vW=aP; vD=aD; vF=aF; vG=aG; gl_Position=uVP*vec4(aP,1.0); }\n';
function bedWaterFS() {
  var K = BEDW_FLOW_K.toFixed(3);
  return '#version 300 es\nprecision highp float;\n' + SHADOW_GLSL + 'in vec3 vW; in float vD; in vec2 vF; in vec2 vG; uniform vec3 uSun,uEye,uFog,uSky,uGround; uniform float uFogD,uSeaT,uBedOn; uniform vec4 uBedR; uniform sampler2D uBedT; uniform vec4 uSpA[' + BED_SPR_N + ']; uniform int uSpN; out vec4 o;\n' +
    'float bh(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }\n' +
    'float bn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(bh(i),bh(i+vec2(1.0,0.0)),f.x),mix(bh(i+vec2(0.0,1.0)),bh(i+vec2(1.0,1.0)),f.x),f.y); }\n' +
    // 一層漣漪（q ＝ 推過的位置，d ＝ 水流方向、ks ＝ 流速的成數）⇒ xy 法線的擾動、z 白點
    'vec3 rip(vec2 q,vec2 d,float ks){ vec2 c=vec2(bn(q*0.45)-0.5,bn(q*0.45+vec2(5.2,1.7))-0.5); vec2 e=vec2(-d.y,d.x); vec2 a=vec2(dot(q,d),dot(q,e));\n' +
    '  float s=bn(vec2(a.x*0.12,a.y*0.7)), s2=bn(vec2(a.x*0.3,a.y*1.9)+vec2(3.1,7.7)); vec2 g=c*(0.16+0.1*ks)+e*((s-0.5)*0.22+(s2-0.5)*0.1)*ks;\n' +
    '  return vec3(g,smoothstep(0.8,0.95,s2*0.7+bn(q*0.5+vec2(9.3,2.1))*0.3)*ks); }\n' +
    'void main(){ vec3 n=normalize(vec3(-vG.x,1.0,-vG.y)); float fall=smoothstep(0.3,0.6,1.0-n.y);\n' +
    ' vec2 p=vW.xz; vec3 v=normalize(uEye-vW); float fd=length(uEye-vW);\n' +
    ' float spd=length(vF), ks=smoothstep(0.1,1.5,spd); vec2 d=spd>1e-3?vF/spd:vec2(1.0,0.0);\n' +
    ' float t0=fract(uSeaT*' + K + '), t1=fract(uSeaT*' + K + '+0.5), w0=1.0-abs(2.0*t0-1.0);\n' +
    ' vec2 q0=p-vF*(t0/' + K + ')+vec2(0.0,uSeaT*0.03)+vec2(17.3,5.1)*floor(uSeaT*' + K + '), q1=p-vF*(t1/' + K + ')+vec2(uSeaT*0.03,0.0)+vec2(7.9,13.7)*floor(uSeaT*' + K + '+0.5);\n' +
    ' vec3 R=rip(q0,d,ks)*w0+rip(q1,d,ks)*(1.0-w0);\n' +
    ' float rk=(1.0-fall)*(1.0-smoothstep(60.0,500.0,fd)); vec2 g=R.xy*rk;\n' +
    // 泉眼（BEDSPR；TASK-1234）：一圈一圈往外推的湧動（法線往外的波，越外越弱）＋中心翻滾（兩層雜訊往上冒）；sb ＝ 泉眼湧出的中心（偏清澈的藍綠）、sr ＝ 岩縫流出（白、起泡）
    ' float sb=0.0, sr=0.0, spk=1.0-smoothstep(150.0,700.0,fd);\n' +
    ' for(int i=0;i<' + BED_SPR_N + ';i++){ if(i>=uSpN) break; vec4 q4=uSpA[i]; vec2 dd=p-q4.xy; float r=length(dd), R0=max(1.5,q4.z*0.5); if(r>R0*8.0) continue;\n' +
    '   vec2 dr=dd/max(r,0.05); float fo=exp(-r/(R0*2.5)), bo=1.0-smoothstep(0.0,R0,r);\n' +
    '   g+=dr*cos(r*(2.4/R0)-uSeaT*2.6)*0.35*fo*spk*(1.0-fall);\n' +
    '   g+=vec2(bn(p*1.7+vec2(0.0,uSeaT*1.3))-0.5,bn(p*1.7+vec2(4.1,-uSeaT*1.1))-0.5)*0.5*bo*spk;\n' +
    '   if(q4.w>0.5) sr=max(sr,bo); else sb=max(sb,bo*0.8+fo*0.2); }\n' +
    ' vec3 nn=normalize(n+vec3(g.x,0.0,g.y)); float fr=0.02+0.98*pow(1.0-max(dot(nn,v),0.0),5.0);\n' +
    ' vec3 r=reflect(-v,nn); vec3 sky=mix(uFog,uSky,clamp(r.y*1.6,0.0,1.0)); float sk=shadowK(vW,vec3(0.0,1.0,0.0));\n' +
    ' vec3 lit=mix(uGround,uSky,0.6)*0.65+vec3(1.0,0.96,0.88)*max(dot(n,uSun),0.0)*0.7*sk;\n' +
    ' float sp=pow(max(dot(r,uSun),0.0),160.0)*1.3*sk*(1.0-fall);\n' +
    ' vec3 c=mix(vec3(0.07,0.19,0.16)*lit,sky,fr)+vec3(1.0,0.92,0.75)*sp;\n' +
    ' float e=smoothstep(0.0,0.4,vD), a=clamp(e*mix(0.55,0.9,1.0-exp(-0.25*vD))+fr*0.4*e,0.0,0.97);\n' +
    ' c=mix(c,vec3(0.13,0.45,0.42)*(lit*0.9+0.15),sb*0.55); c=mix(c,vec3(0.86,0.9,0.9)*(lit*0.8+0.2),sr*0.5); a=max(a,(sb*0.45+sr*0.7)*smoothstep(0.0,0.2,vD));\n' +   // 泉眼的顏色
    ' float fw=R.z*rk*0.4*(1.0-smoothstep(150.0,400.0,fd)); c=mix(c,vec3(0.85,0.88,0.86)*(lit*0.8+0.2),fw); a=max(a,fw*e);\n' +   // 順流漂的白點
    ' if(fall>0.0){ vec2 hn=normalize(n.xz+vec2(1e-4,0.0)); float u=dot(p,vec2(-hn.y,hn.x));\n' +
    '   float s=bn(vec2(u*1.3,vW.y*0.25+uSeaT*2.2))*0.6+bn(vec2(u*4.0,vW.y*0.9+uSeaT*4.5))*0.4;\n' +
    '   c=mix(c,vec3(0.88,0.91,0.93)*(lit*0.8+0.25)*(0.78+0.35*s),fall); a=mix(a,0.78+0.2*s,fall*smoothstep(0.0,0.2,vD)); }\n' +
    ' if(uBedOn>0.5){ vec2 bu=((p-uBedR.xy)/uBedR.z+0.5)/uBedR.w; if(bu.x>0.0&&bu.y>0.0&&bu.x<1.0&&bu.y<1.0) a*=smoothstep(0.0,1.0,1.0-textureLod(uBedT,bu,0.0).b); }\n' +   // 河口：交接帶裡淡出（跟海那一邊同一條 rr，01_gl.js P.water 結尾）
    ' o=vec4(mix(c,uFog,1.0-exp(-fd*uFogD)),a); }\n';
}
/** 畫內陸水（60_render.js：海、遠海之後）：在用的塊畫細的、沒有細的才畫遠景那一份；半透明、不寫深度、兩面都畫。
 *  往鏡頭推一點（polygonOffset）⇒ 河口交接帶裡抬到河面的海、河道底低於 0 那一段底下的海跟它同高時，河面一定在前面（⛔ 不推 ⇒ 兩層搶深度、一塊一塊閃）。 */
function bedWaterDraw() {
  var W = BEDWAT; W.n = W.tris = 0;
  if (!BED || !BED.A || !W.on) return;
  var L = [];
  Object.keys(BEDGL).forEach(function (k) { if (BEDGL[k].w) L.push(BEDGL[k].w); });
  Object.keys(BEDFAR.g).forEach(function (k) { if (!BEDGL[k] && BEDFAR.g[k].w) L.push(BEDFAR.g[k].w); });
  if (!L.length) return;
  var PW = W.prog || (W.prog = VK.compile(gl, BEDW_VS, bedWaterFS()));
  gl.useProgram(PW.prog); setCommon(PW); gl.uniform1f(PW.u.uFogD, WX.fog * BED_FOG * CAM.fogK);
  var on = !!BEDFOAM.tex; gl.uniform1f(PW.u.uBedOn, on ? 1 : 0); gl.activeTexture(gl.TEXTURE10); gl.bindTexture(gl.TEXTURE_2D, on ? BEDFOAM.tex : DUMMY); gl.uniform1i(PW.u.uBedT, 10); gl.activeTexture(gl.TEXTURE0);   // 河口場（交接帶淡出）
  if (on) gl.uniform4f(PW.u.uBedR, BEDFOAM.ox, BEDFOAM.oz, BEDFOAM.sp, BEDFOAM.N);
  bedSprU(PW.u);                                                         // 泉眼（BEDSPR）
  var cf = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
  gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-1, -4);
  var PL = bedPlanes(CAM.vp);
  L.forEach(function (w) { if (!bedSeen(PL, w.bb)) return; W.n++; W.tris += w.n / 3; gl.bindVertexArray(w.vao); gl.drawElements(gl.TRIANGLES, w.n, gl.UNSIGNED_INT, 0); });
  gl.bindVertexArray(null); gl.disable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(0, 0); gl.depthMask(true); if (cf) gl.enable(gl.CULL_FACE);
}
// 遠海（轉場拉高時；Tim 2026-10-19：「海面問題可以額外貼一張圖嗎」「拉進後就隱藏這張海面色的填充圖」）：
//   海面網格只有 6 km 半徑（60_render.js SEA_R）、深海塊沒有網格 ⇒ 從 10 km 往下看是中間一個圓、外面空的。⇒ 海之後畫一大片平面（鏡頭正下方 ±40 km、海面下 0.5 m），
//   顏色照海從高處看的顏色＋同一套霧：網格以內不畫（照網格的中心與半徑丟掉，不靠深度 —— 見下面的著色器），網格以外它蓋掉水下的東西（海底、空的），陸地照樣在它上面。
//   只在鏡頭高於 BEDSEA_H（3 km）畫：3 km 以下畫面四角都在網格裡（16:9 ⇒ 0.99 × 高度），本來就被蓋住 ⇒ 關掉不會跳。平常的海戰鏡頭不會到這麼高。
var BEDSEA = { prog: null, vao: null, u: null, col: [0.11, 0.25, 0.31] }, BEDSEA_H = 3000;
function bedSeaDraw() {
  if (CURV_K) { bedSeaCurv(); return; }
  if (!BED || !BED.A || CAM.eye[1] < BEDSEA_H) return;
  var S = BEDSEA;
  if (!S.prog) {
    S.prog = VK.compile(gl,
      '#version 300 es\nlayout(location=0) in vec2 aP; uniform mat4 uVP; uniform vec3 uEye; out vec3 vW; void main(){ vW=vec3(uEye.x+aP.x*40000.0,-0.5,uEye.z+aP.y*40000.0); gl_Position=uVP*vec4(vW,1.0); }\n',
      '#version 300 es\nprecision highp float; in vec3 vW; uniform vec3 uEye,uFog,uCol,uIn; uniform float uFogD; out vec4 o;\n' + BED_DRY_GLSL +   // 低於海平面的乾地照樣丟掉（bedDryU）
      // uIn ＝ 海面網格的中心與內切圓半徑（60_render.js SEAG.c、rIn）：網格蓋得到的地方不畫（⛔ 以前照深度跟網格比 ⇒ 鏡頭 5 km 高時深度只分得出約 0.3 m，
      //   跟 0.5 m 下的這一片一列一列打架成鋸齒橫紋、浪谷低過 −0.5 m 的地方從底下透上來成菱形亮斑 —— Tim 2026-11-13 海圖模式回報）；抖色 ⇒ 霧的漸層不成一圈一圈的色階
      'void main(){ if(length(vW.xz-uIn.xy)<uIn.z) discard; if(bedDry(vW.xz)) discard; float fd=length(vW-uEye); o=vec4(mix(uCol,uFog,1.0-exp(-fd*uFogD))+(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(0.06711056,0.00583715))))-0.5)/255.0,1.0); }\n');
    S.vao = gl.createVertexArray(); var vb = gl.createBuffer();
    gl.bindVertexArray(S.vao); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);
  }
  var cf = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  gl.useProgram(S.prog.prog); setCommon(S.prog); gl.uniform3fv(S.prog.u.uCol, S.col); bedDryU(S.prog.u);
  gl.uniform3f(S.prog.u.uIn, SEAG ? SEAG.c[0] : 0, SEAG ? SEAG.c[1] : 0, SEAG ? SEAG.rIn - 1 : -1);   // 海面網格蓋得到的地方不畫（網格這一格還沒建 ⇒ 全畫）
  gl.depthFunc(gl.LESS);                                                 // 剩下網格外緣那 1 m 的重疊：跟網格同深度時讓網格（⛔ LEQUAL ⇒ 同深度時遠海蓋上去）
  gl.bindVertexArray(S.vao); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.bindVertexArray(null);
  gl.depthFunc(gl.LEQUAL);                                               // 這一趟的其他畫法照 LEQUAL（60_render.js abyssDraw 收尾設的）
  if (cf) gl.enable(gl.CULL_FACE);
}
/** 地球弧度開著的遠海（01_gl.js CURV_K）：遠平面比海面網格遠就畫（沒有海圖也畫）；同心圓 48 圈 × 128 段、半徑 ＝ 遠平面 ⇒ 頂點照 curvW 彎下去、地平線那一圈沉到地平線底下。
 *  其他同上面那一片：網格蓋得到的地方不畫、低於海平面的乾地丟掉、同一套霧。 */
function bedSeaCurv() {
  var far = CAM.nf ? CAM.nf[1] : 5000; if (far <= SEA_R * 0.95) return;
  var S = BEDSEA;
  if (!S.progC) {
    S.progC = VK.compile(gl,
      '#version 300 es\nlayout(location=0) in vec2 aP; uniform mat4 uVP; uniform vec3 uEye; uniform float uR; out vec3 vW; void main(){ vW=vec3(uEye.x+aP.x*uR,-0.5,uEye.z+aP.y*uR); gl_Position=uVP*vec4(vW,1.0); }\n',
      '#version 300 es\nprecision highp float; in vec3 vW; uniform vec3 uEye,uFog,uCol,uIn; uniform float uFogD; out vec4 o;\n' + BED_DRY_GLSL +
      'void main(){ if(length(vW.xz-uIn.xy)<uIn.z) discard; if(bedDry(vW.xz)) discard; float fd=length(vW-uEye); o=vec4(mix(uCol,uFog,1.0-exp(-fd*uFogD))+(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(0.06711056,0.00583715))))-0.5)/255.0,1.0); }\n');
    var NR = 48, NS = 128, V = [], I = [], i, j;
    for (i = 0; i <= NR; i++) { var r = i ? Math.pow(i / NR, 2) : 0; for (j = 0; j < NS; j++) { var a = j / NS * 2 * Math.PI; V.push(Math.cos(a) * r, Math.sin(a) * r); } }
    for (i = 0; i < NR; i++) for (j = 0; j < NS; j++) { var a0 = i * NS + j, a1 = i * NS + (j + 1) % NS; I.push(a0, a0 + NS, a1, a1, a0 + NS, a1 + NS); }
    S.vaoC = gl.createVertexArray(); var vb = gl.createBuffer(), ib = gl.createBuffer();
    gl.bindVertexArray(S.vaoC); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(V), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(I), gl.STATIC_DRAW); gl.bindVertexArray(null); S.nC = I.length;
  }
  var cf = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  gl.useProgram(S.progC.prog); setCommon(S.progC); gl.uniform3fv(S.progC.u.uCol, S.col); gl.uniform1f(S.progC.u.uR, far); bedDryU(S.progC.u);
  gl.uniform3f(S.progC.u.uIn, SEAG ? SEAG.c[0] : 0, SEAG ? SEAG.c[1] : 0, SEAG ? SEAG.rIn - 1 : -1);
  gl.depthFunc(gl.LESS);
  gl.bindVertexArray(S.vaoC); gl.drawElements(gl.TRIANGLES, S.nC, gl.UNSIGNED_INT, 0); gl.bindVertexArray(null);
  gl.depthFunc(gl.LEQUAL);
  if (cf) gl.enable(gl.CULL_FACE);
}
/** 陰影的靜態那一層（60_render.js csmStatic；PASS.vp 已經換成那一段）：地形的網格只寫深度 —— 細的、沒有細的才畫遠景塊，照陰影那一層的範圍（PL）剔除。⇒ 畫了幾塊。 */
function bedDepth(PL) {
  var P0 = P.bedD || (P.bedD = VK.compile(gl, BED_VS, BED_DEPTH_FS)), n = 0;
  gl.useProgram(P0.prog); setCommon(P0); bedHoleU(P0.u);
  function one(g) { if (!g || !g.n || (g.bb && !bedSeen(PL, g.bb))) return; n++; gl.bindVertexArray(g.vao); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_INT, 0); }
  Object.keys(BEDGL).forEach(function (k) { one(BEDGL[k]); });
  Object.keys(BEDFAR.g).forEach(function (k) { if (!BEDGL[k]) one(BEDFAR.g[k]); });
  gl.bindVertexArray(null); return n;
}
/** 畫（60_render.js：帆之後、折射複製之前）。每格最多建 2 塊（新載的、粗細要換的）⇒ 換中心那一下不會卡一大格。 */
function bedDraw() {
  if (!BED || !BED.A) return;
  bedBuild();
  var PB = P.bed || (P.bed = glProgTry(BED_VS, bedFS()));                // 開機時先送出編譯（01_gl.js programs）；還沒編好 ⇒ 這一格不畫地形（TASK-0816：以前在這裡等 2.6 秒）
  if (!PB) return;
  gl.useProgram(PB.prog); setCommon(PB); bedHoleU(PB.u);
  gl.uniform1f(PB.u.uFogD, WX.fog * BED_FOG * CAM.fogK);                            // 霧淡一點：島要從幾公里外就看得到（船照原本的霧）
  var PL = bedPlanes(PASS.vp || CAM.vp), D = BEDDRAW; D.n = D.cull = D.tris = 0;   // 視錐外的塊不畫（鏡頭後面、旁邊的島；BEDDRAW ⇒ __game.bed().draw）
  function one(g) { if (g.bb && !bedSeen(PL, g.bb)) { D.cull++; return; } D.n++; D.tris += g.n / 3; gl.bindVertexArray(g.vao); gl.drawElements(gl.TRIANGLES, g.n, gl.UNSIGNED_INT, 0); }
  Object.keys(BEDGL).forEach(function (k3) { one(BEDGL[k3]); });
  Object.keys(BEDFAR.g).forEach(function (k4) { if (!BEDGL[k4]) one(BEDFAR.g[k4]); });   // 遠景：細的沒有的那幾塊
  gl.bindVertexArray(null);
}
/** 這一格要換的地形網格（新載的、粗細要換的、遠景）：一格一次 —— 60_render.js render 在畫陰影之前先叫（Tim 2026-10-20「是某種更大範圍的陰影閃爍 且是一閃而過」）：
 *  以前在 bedDraw（畫陰影之後）才建 ⇒ 換網格的那一格，陰影圖還是舊的粗網格、主畫面已經是細的 ⇒ 粗的在起伏處高出細的 ⇒ 那一塊（1 km）細網格整片落在影子裡一格
 *  （淺海看得到海底 ⇒ 一大片海暗一下）。先建 ⇒ shadowPass 看到 bedMeshChanged、同一格就重畫那幾段 ⇒ 陰影與主畫面同一份網格。 */
// 淡進來之前先建好靠近船的地形（TASK-0907；Tim 2026-10-25「至少確保鏡頭看到的部分以及載好」「遠距離的可以不管 但是俯瞰靠近船的部分要載好」）：
//   以前 'started'（08_seabed.js bedHostSay，地球儀照它淡進來）只等著色器 ⇒ 君士坦丁堡城鎮模式淡進來那一刻海圖收了 81 塊、地形畫了 0 塊，城整片浮在海上。
//   要等的 ＝ 開場要等的那幾塊（bedNeedBox：原精度 ± BED_NEED_FULL、中等塊 ± BED_NEED_MID；資料開場時就等到了）裡、俯瞰鏡頭看得到的：每一塊的網格照現在那一份建好（g.C ＝ bedShowC）。
//   等的時候（BEDNEAR.hold）那幾塊每格至少建一塊、不看背景預算（這一頁還沒淡進來，看得到的是地球儀）；最多等 BED_NEAR_WAIT 毫秒，等不到照舊淡進來（BEDNEAR.out 記下來）。
//   平常（換中心、新塊進來）網格也照離焦點近的先建（以前照收到的順序）。讀數：__game.bed().near
var BEDNEAR = { hold: false, n: 0, miss: 0, ms: 0, out: false, forced: 0 }, BED_NEAR_WAIT = 15000;
/** 淡進來之前要建好的那幾塊（塊號的鍵）；沒有海圖 ⇒ null。鏡頭照現在的（開場停在正上方那一張）。 */
function bedNearKeys() {
  if (!BED || !BED.A || !CAM.vp) return null;
  var A = BED.A, f = bedFocusAt(), b = bedNeedBox(f[0], f[1], BED.mid ? BED_NEED_MID : BED_NEED_FULL), PL = bedPlanes(CAM.vp), out = [];
  for (var j = b[2]; j <= b[3]; j++) for (var i = b[0]; i <= b[1]; i++) {
    var q = bedIdx(i, j); if (q < 0 || !BED.has[q]) continue;            // 海域外、沒有這一塊（深海：海圖沒有這一塊、畫的是海面 ⇒ 永遠等不到；皇家港第一版等滿 15 秒）
    var x0 = i * A.chunk - BED.ax, z0 = j * A.chunk - BED.az;
    if (bedSeen(PL, [x0, -200, z0, x0 + A.chunk, 2000, z0 + A.chunk])) out.push(bedKey(i, j));
  }
  return out;
}
/** 那幾塊的網格都照現在那一份建好了沒（BEDNEAR.n、miss 記下來）。 */
function bedNearReady() {
  var K = bedNearKeys(); if (!K) return true;
  var miss = 0; K.forEach(function (k) { var C = bedShowC(k), g = BEDGL[k]; if (!C || !g || g.C !== C) miss++; });
  BEDNEAR.n = K.length; BEDNEAR.miss = miss; BEDNEAR.keys = K; return !miss;
}
var BEDBUILD_RFR = -1;
function bedBuild() {
  if (!BED || !BED.A || BEDBUILD_RFR === RFR) return;
  BEDBUILD_RFR = RFR;
  var built = 0, t0 = performance.now();                                 // 建網格照背景預算（08_seabed.js bedBusy：收塊、擺樹先用；用完了這一格就不建）
  if (BEDNEAR.hold) (bedNearKeys() || []).some(function (k) {           // 等淡進來：靠近船、看得到的那幾塊每格至少一塊（不看預算）
    var C = bedShowC(k), g = BEDGL[k]; if (!C || g && g.C === C) return false;
    bedUpload(k, C, bedLod(C)); BEDGL_Q = BEDGL_Q.filter(function (q) { return q !== k; }); built++; BEDNEAR.forced++; bedSpent(t0); t0 = performance.now();
    return built >= 1;
  });
  if (BEDGL_Q.length > 1 && BED_SLICE) {                                 // 離焦點近的先（塊中心到焦點的距離）
    var f = bedFocusAt(), ch = BED.A.chunk;
    BEDGL_Q.sort(function (a, b) {
      var pa = a.split('_'), pb = b.split('_'), da = Math.hypot((+pa[0] + 0.5) * ch - BED.ax - f[0], (+pa[1] + 0.5) * ch - BED.az - f[1]), db = Math.hypot((+pb[0] + 0.5) * ch - BED.ax - f[0], (+pb[1] + 0.5) * ch - BED.az - f[1]);
      return da - db;
    });
  }
  while (BEDGL_Q.length && built < 2 && !bedBusy()) { var k = BEDGL_Q.shift(), C = bedShowC(k); if (C) { bedUpload(k, C, bedLod(C)); built++; bedSpent(t0); t0 = performance.now(); } }
  Object.keys(BEDGL).forEach(function (k2) {                            // 粗細要換的（換中心）、那一份換了的（原精度到了）
    var g = BEDGL[k2], C2 = bedShowC(k2); if (!C2 || built >= 2 || bedBusy()) return;
    var lod = bedLod(C2); bedSpent(t0); t0 = performance.now();
    if (g.lod !== lod || g.C !== C2) { bedUpload(k2, C2, lod); built++; bedSpent(t0); t0 = performance.now(); }
  });
  bedFarStep(built || bedBusy() ? 0 : 2);                                // 遠景：照樣要；這一格建過細的（或預算用完了）就不建遠景的網格
  bedFoamTex(); bedDryTex(); bedWallTex();
}
