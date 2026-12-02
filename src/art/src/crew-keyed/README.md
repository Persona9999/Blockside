# Blockside 海員立繪原稿

14 張各自生成的透明 PNG，以 `../sailor.png` 作畫風參考。青色 `#00BCD4` 標記頭髮、眉毛和短鬚，洋紅 `#C2185B` 標記主制服。船員換色沿用遊戲既有隊色及髮色。送藥手使用 `powder_runner.png`，陸戰隊使用 `marine.png`，舵手使用 `chestnut.png`，圖列、送藥手比例及職位道具由 `make_crew.py` 組裝。

在 Blockside 根目錄執行 `python -I src/art/src/make_crew.py --check crew-mask.png` 可重建圖集並檢查遮罩。執行 `python -I src/admin.py build --code` 將圖集嵌進遊戲。

## 生成提示詞

每張使用同一段規格，接上該角色描述。ImageGen 的透明背景選項開啟，輸入參考圖為 `../sailor.png`。

```text
Draw ONE newly painted full-body Age of Sail ship-crew standing sprite for a real game. Use the attached sailor only for the illustration style: finely crafted Japanese anime pixel art, compact anatomy, visible hard stair-step pixels and controlled clusters of flat cel shading, warm face tones, contrasted dark brown outlines, readable at 164 pixels tall. Tightly centered upright standing pose at three-quarter angle facing screen RIGHT. Entire head, hands, and boot soles visible with a large safety margin, no extended limbs, no separate objects, no ground shadow, no captions or labels. PNG with REAL TRANSPARENT ALPHA BACKGROUND including gaps between body and arms; zero backdrop, no white, no checkerboard or edge glow. Palette is a technical requirement: every visible part of the hair, eyebrows and any short facial hair is saturated CYAN #00BCD4 and distinctly cyan shadow/highlight shades. Every main uniform textile including major jacket and trouser fabrics is MAGENTA #C2185B with clearly saturated hue-matched burgundy-magenta shadows and magenta highlights; keep these hues recognizable even in shadow. No cyan or magenta anywhere else, especially on skin, irises, trims, props or leather. Warm natural skin, dark amber/brown eyes, ivory linen trim, warm dark-neutral fasteners, brown boots, no purple cosmetics, no dangling hair beyond the shoulders. Keep warm neutral details crisp. No black matte. One character only.
```

- `chestnut.png` — Young adult female deck sailor, lightly freckled lively face, short tousled bob under an ivory traditional sailor cap with a brown band, narrow cream sailor collar, ochre neckerchief, practical magenta cropped jacket and high-waisted magenta trousers, lace-up brown boots, hands relaxed beside body. Compact, approachable design.
- `braid.png` — Adult female gunner with confident expression and warm olive complexion, one short thick cyan braid tucked against her left shoulder, fitted magenta canvas sailor jacket and magenta barrel-leg trousers, warm brown belt and boots, small brass powder measure at belt. No large weapons or shoulder-length loose hair.
- `first_mate.png` — Adult female first mate, self-possessed expression, compact cyan side-parted bob under a modest ivory/navy tricorn with brown gold trim, structured magenta naval officer jacket with muted brass buttons and magenta fitted breeches, a narrow buff sash, dark brown leather boots. Keep the waist clear; weapon is provided by the game separately.
- `boatswain.png` — Adult female topsail sailor and boatswain with tan skin and short cyan hair visible under a compact tan cloth headwrap, red-purple magenta practical long-sleeved deck shirt, magenta pants, brown boots, small coil of warm beige rope tucked under one forearm above the waist. Rope is compact and separated from the hair by the shirt neckline.
- `captain.png` — Mature adult female captain with medium-brown skin and commanding calm, short wavy cyan hair, an imposing but compact dark brown tricorn with burnished gold braid, long magenta officer's coat with ivory waistcoat, magenta breeches, warm brown boots. One relaxed hand near waist; leave waist clear for the game to add the sword. No epaulettes wider than shoulders.
- `surgeon.png` — Adult female ship's nurse with freckles and short cyan waves below an ivory linen kerchief, magenta sleeved work dress with an ivory linen apron tied at the waist, brown leather shoes and a tightly held roll of neutral off-white linen bandage at waist, sensitive trustworthy face. The dress’s bodice and visible skirt panels are rich magenta, tucked within compact silhouette.
- `carpenter.png` — Adult female ship carpenter with a broad athletic silhouette, short cyan locks peeking from a dark tan head kerchief, cuffed ivory sleeves under a magenta work vest, straight magenta work trousers, brown boots, a tiny wood-handled mallet tucked into the brown belt. Warm medium-brown skin.
- `cook.png` — Older adult female galley cook with a round friendly freckled face and short cyan curls under a compact ivory chef cap, dark magenta collarless work shirt and magenta trousers, pale linen apron, brown shoes. Small tan wooden spoon tucked into apron rather than protruding, compact sturdy silhouette.
- `sailmaker.png` — Adult female sailmaker, slender and attentive, swept short cyan ponytail above the shoulders, compact cocoa cloth cap, magenta fitted work jacket and magenta trousers, cream cuff trim, warm brown boots, small rolled folded off-white sailcloth tucked under arm above hip and kept against the body.
- `navigator.png` — Adult female navigator with medium-dark brown skin and a reserved thoughtful expression, short straight cyan bob below a dark chocolate tricorn, magenta seafaring coat and magenta trousers, ivory collar and caramel leather boots. A narrow rolled vellum chart tucked at waist, no extended prop. Hat trim and scarf are warm tan.
- `quartermaster.png` — Middle-aged adult female quartermaster with narrow observant eyes and a short cyan curled crop peeking beneath a tan cloth cap, sober magenta long waistcoat and practical magenta trousers, ivory collar and worn brown boots, small leather pocket ledger held against hip, compact pose. Warm dark leather utility strap stays naturally coloured.
- `stoker.png` — Adult female engine-room stoker with strong arms, sun-browned skin and compact short cyan hair under a tan bandanna, magenta mechanic coveralls with rolled sleeves and high waist, dark brown leather gloves and brown scuffed work boots, small neutral soot marks on forearms, no smoke, no shovel, compact standing attention pose.

- `powder_runner.png` — Ship powder runner, a young preteen girl with a recognizably smaller, youthful face and short sturdy limbs, same sprite styling as the game crew. Light freckles, determined expression, short cropped cyan hair under a small oatmeal knit cap. Practical magenta short canvas vest and magenta cropped trousers over cream rolled sleeves; brown ankle boots. A compact brown leather messenger satchel slung across the chest, held close to the hip above the waistline, no writing or emblems, no weapons. Relaxed hands close to body, easy to read at 123 pixels tall. Her cap and hair silhouette must be noticeably different from the original ivory sailor cap and bob.

- `marine.png` — Adult female shipboard marine in a late age-of-sail uniform, taller, broad shouldered, warm medium brown skin, alert expression, short swept cyan hair beneath a compact dark brown military tricorn with tan piping. Clean magenta high-collared tailored regiment coat with understated bronze buttons and pale buff crossbelt, magenta straight breeches, dark brown leather gaiters and boots, compact brown belt pouch. No gloves. Both arms naturally at sides, leave clear space along her facing-right shoulder for the game's separate musket overlay. Draw no firearm, sword, bayonet, or weapon in source. Strongly distinct from the original sailor blouse and ivory cap.

## 原稿 SHA-256

- `boatswain.png` `9138f74c9ff550a1a1b624c35a82510de3e20d68a753cd61051128df5939bfa3`
- `braid.png` `85cfcedbbf56120e894112a1b2864d58c33a3262cee99ab52f95623ffa0e20c6`
- `captain.png` `ed1b472f88e0d08269db3537169aff4f5ee2d559c801b46d3efd8ee388a11690`
- `carpenter.png` `5c7c041eb5889d81fce1a8056cf5815eeaa760fc1e2cf0b59c423bef1911309a`
- `chestnut.png` `4bba1bf9b13204b273460c32be82b1a400c49b812494a8f2d0bbf167e7ea4c86`
- `cook.png` `2177613ef077c40c29732ba8b0f7f5cc960356710d20c947eddc18c9c10a6f40`
- `first_mate.png` `a3404221adef21ef62005f3f784292701cbcd4b22e6f1cd204fd836666e83b35`
- `marine.png` `528e000d478e505cd9cdb65403a77aef5b07c8445e62fb49cc4bb45bb1b47e09`
- `navigator.png` `5fc9f67bd9dbddb95af27b75cbbd665f7d35bfd7e8b2eeba6ac7445715a9df85`
- `powder_runner.png` `d48444db5e03df0b463c099651184b95e7d5863531478afec506d718c6fd312b`
- `quartermaster.png` `cba4fdaf67c86669e39de343fcd448ef47763b054b8edf6d9dbe3992a545fd5f`
- `sailmaker.png` `d3f277ce51943c6b20e53977bb0c4951a228ff2997722cb76156ef8be37357b4`
- `stoker.png` `f89eb680a8d3bc87a4479d313d65eff7b5214bfea599082e1b34c8dff5115c87`
- `surgeon.png` `fb0a5f70a223a8bb75f729b964842039b21531b63bf1fbbca1e77de0ae6d43fd`
