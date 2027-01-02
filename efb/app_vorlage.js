/* Shinkansen Live Map - EFB app for Microsoft Flight Simulator 2024. Classic script, uses the globals EFB_API and msfssdk of the EFB.
   Track data (c) OpenStreetMap contributors (ODbL). Map tiles: Geospatial Information Authority of Japan (GSI). */
(function () {
  'use strict';
  var ID = 'ShinkansenMap', ROOT = 'coui://html_ui/efb_ui/efb_apps/' + ID + '/', VERSION = '1.9.0';
  var R = /*STRECKE*/;
  var TYPE = ['Nozomi', 'Hikari', 'Kodama', 'Mizuho', 'Sakura', 'Tsubame', 'Hayabusa', 'Yamabiko', 'Nasuno', '', 'Doctor Yellow'], EMPTY = 9, DY = 10, TCOL = ['#b8860b', '#c0392b', '#1f6fb2', '#c8641b', '#d6588f', '#5b6b78', '#00857a', '#3c8d40', '#a0622d', '#7a8791', '#f2c200'], COL = ['#0b5cad', '#c2410c', '#00857a', '#b0267d'], INK = '#17242e', GRN = '#0f7b4f';
  var DAY = { bg: '#e9eef1', rim: '#ffffff', line: '#1564cc', ink: '#17242e', halo: '#ffffff', line2: '#00958a', st: '#ffffff', stR: '#17242e', grn: '#0f7b4f', area: 'rgba(15,123,79,0.08)', col: COL, tcol: TCOL };
  var NIGHT = { bg: '#0e161d', rim: '#0e161d', line: '#52baff', ink: '#e6edf2', halo: '#0b1218', line2: '#2fd0c0', st: '#0e161d', stR: '#d5e0e8', grn: '#35c48a', area: 'rgba(53,196,138,0.10)', col: ['#4d9ff0', '#ff8a4c', '#2fd0c0', '#f07cc0'], tcol: ['#e8b93a', '#ff6b5e', '#ff6b5e', '#ff6b5e', '#5fa8ee', '#ffd21f', '#2fd0c0', '#c08cf0'] };
  var TX = /*SPRACHEN*/, FONT = 'TkdJP, sans-serif';
  function fill(t, a, b) { return t.replace('{0}', a).replace('{1}', b); }
  function mx(o) { return (o + 180) / 360; }
  function my(a) { return 0.5 - Math.log(Math.tan(Math.PI / 4 + a * Math.PI / 360)) / 2 / Math.PI; }
  function km(a, b) { var k = Math.PI / 180, x = (b[1] - a[1]) * Math.cos((a[0] + b[0]) / 2 * k), y = b[0] - a[0]; return Math.sqrt(x * x + y * y) * 111.195; }
  function el(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); }
  // the lines (Tokaido and Sanyo, Tohoku) once in map units, thinned for every second zoom step, so that far out only a few points are drawn
  var FIT = [9, -9, 9, -9], LINES = [R.p, R.q].map(function (points) {
    var LINE = [], P = points.map(function (p) { return [mx(p[1]), my(p[0])]; }); P.forEach(function (q) { FIT[0] = Math.min(FIT[0], q[0]); FIT[1] = Math.max(FIT[1], q[0]); FIT[2] = Math.min(FIT[2], q[1]); FIT[3] = Math.max(FIT[3], q[1]); });
    for (var k = 5; k <= 19; k += 2) { var e = 1.2 / 256 / Math.pow(2, k + 1), o = [], l = null; P.forEach(function (q, i) { if (!l || i === P.length - 1 || Math.abs(q[0] - l[0]) + Math.abs(q[1] - l[1]) > e) { o.push(q[0], q[1]); l = q; } }); LINE.push(o); }
    return LINE;
  });
  // which ways of changing colours does this browser know? Tried once on a tiny canvas; without them the map is only covered with a dark tint
  var MODES = null;
  function modes() {
    if (MODES) return MODES; MODES = {};
    try { var c = document.createElement('canvas'); c.width = c.height = 2; var g = c.getContext('2d'); [['difference', '#ffffff', '#c0d0e0', [63, 47, 31]], ['color', '#5f86ad', '#404040', null], ['lighter', '#101820', '#202020', [48, 56, 64]]].forEach(function (m) { g.globalCompositeOperation = 'source-over'; g.fillStyle = m[2]; g.fillRect(0, 0, 2, 2); g.globalCompositeOperation = m[0]; if (g.globalCompositeOperation !== m[0]) return; g.fillStyle = m[1]; g.fillRect(0, 0, 2, 2); var p = g.getImageData(0, 0, 1, 1).data; MODES[m[0]] = m[3] ? Math.abs(p[0] - m[3][0]) + Math.abs(p[1] - m[3][1]) + Math.abs(p[2] - m[3][2]) < 12 : p[2] > p[0] + 8 && p[2] < 160; }); } catch (e) { MODES = {}; }
    return MODES;
  }
  function two(n) { return (n < 10 ? '0' : '') + n; }

  // ------------------------------------------------------------ link to the module
  var lastState = '', bus = null, latest = null, latestAt = 0, station = -1, open = false, pingTimer = null;
  function ping() { if (bus && open) { try { bus.callWasm('N700S_EFB_PING', String(station)); } catch (e) { console.warn('ShinkansenMap: ping failed', e); } } }
  function connect() {
    if (bus) return;
    try {
      if (typeof RegisterCommBusListener === 'function') bus = RegisterCommBusListener(ping);
      else if (typeof RegisterViewListener === 'function') { var raw = RegisterViewListener('JS_LISTENER_COMM_BUS', ping); bus = { callWasm: function (n, t) { raw.call('CALL_WASM', n, t); }, on: function (n, f) { raw.on(n, f); } }; }
      if (bus) bus.on('N700S_EFB_STATE', function (t) { try { if (!open) return;
        var rawState = String(t).replace(/\0+$/, '');
        if (rawState !== lastState) {
          var next = JSON.parse(rawState);
          if (!next || !Array.isArray(next.t) || !Array.isArray(next.cam)) return;
          latest = next; lastState = rawState;
        }
        latestAt = Date.now(); } catch (e) { console.warn('ShinkansenMap: bad data', e); } });
    } catch (e) { console.warn('ShinkansenMap: no connection to the module', e); }
  }

  // ------------------------------------------------------------ map and panel, plain DOM inside one element
  function Karte(root) {
    var self = this, lang = 'en'; try { if (typeof GetStoredData === 'function' && TX.hasOwnProperty(GetStoredData('N700S_EFB_LANG'))) lang = GetStoredData('N700S_EFB_LANG'); } catch (e) { /* default */ }
    var T = TX[lang], W = 0, H = 0, z = 7, cx = 0, cy = 0, sel = null, follow = false, view = 'trains', dirty = true, live = true, seen = 0, tiles = {}, count = 0, loading = 0, stamp = 0, drag = null, sig = '', painted = 0, pan = false, mode = 'auto', dark = false, C = DAY;
    try { if (typeof GetStoredData === 'function') { var gm = GetStoredData('N700S_EFB_MODE'); if (gm === 'day' || gm === 'night') mode = gm; } } catch (e) { /* default */ }
    clear(root); root.className = 'tkd';
    var map = el('div', 'tkd-map', null, root), lay = el('div', 'tkd-lay', null, map), cb = el('canvas', 'tkd-cv', null, lay), cv = el('canvas', 'tkd-cv', null, lay), gb = cb.getContext('2d'), gt = cv.getContext('2d'), g = gb, ctl = el('div', 'tkd-ctl', null, map), att = el('div', 'tkd-att', '', map), ban = el('div', 'tkd-ban', null, map), banT = el('div', 'tkd-bant', '', ban), ring = el('div', 'tkd-ring', null, lay); el('div', 'tkd-run', null, ban); el('div', 'tkd-puls', null, ring); el('div', 'tkd-puls tkd-puls2', null, ring);
    ban.addEventListener('click', function (e) { e.stopPropagation(); if (seenAt) {openBadge();return;} var q = latest && sorted().filter(function (t) { return t[1] === DY; })[0]; if (q) { pickTrain(q, true); upd(); } });
    // Retain the 1.4/1.5 count and most recent trip, including across EFB restarts.
    var thresholds=[0,1,3,5,10,25], levels=['','I','II','III','IV','V'];
    var awards={
      de:['Abzeichen','Noch gesperrt','Bronze','Silber','Gold','Platin','Diamant','Nächster Rang','Höchster Rang','Pro Fahrt zählt eine Sichtung. Komm mit der Kamera auf unter 3 km an Doctor Yellow heran, wenn er im Simulator außerhalb eines Tunnels sichtbar ist.'],
      en:['Badge','Locked','Bronze','Silver','Gold','Platinum','Diamond','Next rank','Top rank','One sighting per trip. Move the camera within 3 km while Doctor Yellow is visible in the simulator outside a tunnel.'],
      fr:['Insigne','Verrouillé','Bronze','Argent','Or','Platine','Diamant','Rang suivant','Rang maximal','Une fois par trajet, à moins de 3 km de la caméra, visible dans le simulateur et hors tunnel.'],
      es:['Insignia','Bloqueada','Bronce','Plata','Oro','Platino','Diamante','Siguiente rango','Rango máximo','Una vez por viaje, a menos de 3 km de la cámara, visible en el simulador y fuera de un túnel.'],
      it:['Distintivo','Bloccato','Bronzo','Argento','Oro','Platino','Diamante','Prossimo grado','Grado massimo','Una volta per corsa, a meno di 3 km dalla fotocamera, visibile nel simulatore e fuori dalle gallerie.'],
      ja:['バッジ','未獲得','ブロンズ','シルバー','ゴールド','プラチナ','ダイヤモンド','次のランク','最高ランク','1回の運行につき1回数えます。トンネルの外でシム内に表示中のドクターイエローに、カメラで3 km以内まで近づいてください。'],
      zh:['徽章','未获得','青铜','白银','黄金','铂金','钻石','下一等级','最高等级','每趟列车计一次。当 Doctor Yellow 在模拟器中显示且位于隧道外时，请将镜头移至 3 公里以内。']
    };
    var seenN=0, seenAt=0, recent=[], promoted=false;
    try {
      var sd=String(GetStoredData('N700S_EFB_DY')||'').split(';');
      seenN=Math.max(0,parseInt(sd[0],10)||0);
      recent=sd.slice(1).filter(Boolean);
    } catch(e) {}
    function tier() {
      var i=5; while(i && seenN<thresholds[i]) i--; return i;
    }
    function awardTitle() {
      var i=tier(); return (i ? levels[i]+' · ' : '') + awards[lang][i+1];
    }
    function syncBadge() {
      var i=tier();
      badge.className='tkd-badge tkd-level'+i;
      badge.title='Doctor Yellow · '+awardTitle();
      badge.setAttribute('aria-label',badge.title);
      badgeText.textContent=i?levels[i]:'';
    }
    function openBadge(){
      if (expanded) expand(false);
      view='badge'; setStation(-1); panel(true); upd();
    }
    function recordSightings() {
      var count=seenN, old=tier();
      if (!latest || Date.now()-latestAt>=5000) return;
      latest.t.forEach(function(t){
        if(t[1]!==DY || !t[7] || t[8] || !(km(latest.cam,[t[3],t[4]])<3)) return;
        var id=key(t);
        if(recent.indexOf(id)!==-1) return;
        seenN++; recent.unshift(id);
      });
      if(seenN===count) return;
      // Preserve simultaneous and recently encountered IDs even during transient dropouts.
      recent.length=Math.min(16,recent.length);
      store('N700S_EFB_DY',seenN+';'+recent.join(';'));
      seenAt=Date.now(); promoted=old<tier(); syncBadge();
      if(view==='badge'||view==='settings'||view==='train') panel(true);
    }
    function banner() {
      var running=latest && latest.t.some(function(t){return t[1]===DY;});
      var now=seenAt && Date.now()-seenAt<20000;
      var s=now ? (promoted ? 'Doctor Yellow  ·  '+awards[lang][0]+' '+awardTitle() : fill(T.dySeen,seenN)) :
        running && view!=='train' && view!=='badge' ? T.dyRun+(T.type?'。':'. ')+T.dyTap : '';
      if(banT.textContent!==s) {banT.textContent=s;ban.classList.toggle('on',!!s);dirty=true;}
    }
    function awardPage(){
      var a=awards[lang], i=tier(), next=thresholds[i+1];
      text('tkd-h2',a[0]+'  /  Doctor Yellow');
      text('tkd-medal tkd-level'+i,'');
      text('tkd-rank',awardTitle());
      text('tkd-count',fill(T.dyNum,seenN));
      text('tkd-progress',next ? a[7]+' · '+a[i+2]+'   '+seenN+' / '+next : a[8]);
      text('tkd-track','');
      text('tkd-rule',a[9]);
      for(var j=1;j<=5;j++) {
        text('tkd-rung tkd-level'+j+(i===j?' current':j>i?' locked':''),levels[j]+'   '+a[j+1]+'    ·    '+thresholds[j]);
      }
    }
    var lite = false, expanded = false;
    try { lite = GetStoredData('N700S_EFB_LITE') === '1'; } catch (e) {}
    var options = {
      en:['Map','Track only','Geographic map','Full screen','Exit full screen'],
      de:['Karte','Nur Strecke','Geografische Karte','Vollbild','Vollbild beenden'],
      fr:['Carte','Voie seule','Carte géographique','Plein écran','Réduire'],
      es:['Mapa','Solo vía','Mapa geográfico','Pantalla completa','Salir'],
      it:['Mappa','Solo linea','Carta geografica','Schermo intero','Riduci'],
      ja:['地図','路線のみ','地図を表示','全画面','全画面を終了'],
      zh:['地图','仅线路','显示地图','全屏','退出全屏']
    };
    var side = el('div', 'tkd-side', null, root), head = el('div', 'tkd-head', null, side), ttl = el('div', 'tkd-title', '', head), stat = el('div', 'tkd-stat', '', head), tabs = el('div', 'tkd-tabs', null, side), body = el('div', 'tkd-body', null, side);
    var simClock = el('div','tkd-clock','',head), scale = el('div','tkd-scale','',map);
    var zoomBox = el('div','tkd-zoom',null,map);
    function expand(v) {
      expanded = v; root.classList.toggle('tkd-full',v); lastWidth = 0; size(); upd(); if (!v) panel(true);
    }
    var full = btn(map,'tkd-expand',function(){expand(!expanded);});
    el('div','tkd-expand-icon',null,full);
    el('div','tkd-logo',null,head);
    var badge=el('div','tkd-badge',null,head), badgeText=el('div','tkd-roman','',badge);
    badge.addEventListener('click',openBadge); syncBadge();
    function btn(p, cls, f) { var b = el('div', 'tkd-btn ' + cls, '', p); b.addEventListener('click', function (e) { e.stopPropagation(); f(); }); return b; }
    var bF = btn(ctl, '', function () { if (!latest || !latest.t.length) return; if (!follow && !sel && latest && latest.t.length) pickTrain(sorted()[0], true); follow = !follow && !!sel; if (follow && train()) { var tr = train(); go(tr[3],tr[4],12); } upd(); });
    var bC = btn(ctl, '', function () { follow = false; if (latest) go(latest.cam[0], latest.cam[1], 11); upd(); }), bA = btn(ctl, '', function () { follow = false; fit(); upd(); });
    var bP = btn(zoomBox, 'tkd-sq', function () { zoom(1); }), bM = btn(zoomBox, 'tkd-sq', function () { zoom(-1); }); bP.textContent = '+'; bM.textContent = '\u2212';
    var bT = btn(tabs, 'tkd-tab', function () { view = 'trains'; setStation(-1); panel(true); upd(); }), bS = btn(tabs, 'tkd-tab', function () { view = 'stations'; setStation(-1); panel(true); upd(); }), bE = btn(tabs, 'tkd-tab', function () { view = 'settings'; setStation(-1); panel(true); upd(); });
    function store(k, v) { try { if (typeof SetStoredData === 'function') SetStoredData(k, v); } catch (e) { /* not kept */ } }
    function setLang(l) { lang = l; T = TX[l]; syncBadge(); dirty = true; store('N700S_EFB_LANG', l); font(); upd(); panel(true); }
    function setMode(m) { mode = m; store('N700S_EFB_MODE', m); theme(true); upd(); panel(true); }
    // Chinese and Japanese write some characters differently, so each has its own font. The simulator draws nothing for a character that is missing in the font, so both fonts hold every character of the app (schrift.py)
    function font() { FONT = lang === 'zh' ? 'TkdSC, sans-serif' : 'TkdJP, sans-serif'; widths = {}; root.style.fontFamily = FONT; }
    // day or night colours; "auto" follows the sun in the simulator
    function theme(force) {
      var n = dark; if (mode === 'auto') { try { var v = SimVar.GetSimVarValue('E:TIME OF DAY', 'Enum'); if (typeof v === 'number' && v >= 0 && v <= 3) n = v >= 2; } catch (e) { n = false; } } else n = mode === 'night';
      if (n === dark && !force) return; dark = n; C = dark ? NIGHT : DAY; root.classList.toggle('tkd-night', dark); dirty = live = true; if (!force) { upd(); panel(true); }
    }
    function sc() { return 256 * Math.pow(2, z); }
    function px(a, o) { return [(mx(o) - cx) * sc() + W / 2, (my(a) - cy) * sc() + H / 2]; }
    function key(t) { return t[0] + ':' + t[2]; }
    function name(i) { if (i < 0) return ''; var n = R.s[i][0], S = T.st; return S ? (Array.isArray(S) ? S[i] : S[n]) || n : n; }
    function kind(k, no) { return k === EMPTY ? T.empty : ((T.type || TYPE)[k] || '') + (no && k !== DY ? ' ' + no : ''); }
    function trip(t, to, no) { return t === EMPTY ? T.empty : fill(T.to, kind(t, no), name(to)); }
    function plat(n) { return n ? ', ' + fill(T.gl, n) : ''; }
    function wait(s) { if (s < 30) return T.now; var m = Math.max(1, Math.round(s / 60)); return fill(T.in, m < 60 ? fill(T.min, m) : fill(T.h, Math.floor(m / 60), two(m % 60))); }
    var clockAt=0, clockValue;
    function clock(s) { var t, now=Date.now(); try {
      if (now-clockAt>250) { clockAt=now; clockValue=SimVar.GetSimVarValue('E:LOCAL TIME', 'seconds'); }
      t=clockValue; } catch (e) { return ''; } if (typeof t !== 'number' || !isFinite(t)) return ''; var m = Math.floor((((t + s) % 86400) + 86400) % 86400 / 60); return two(Math.floor(m / 60)) + ':' + two(m % 60); }
    function train() { if (!sel || !latest) return null; for (var i = 0; i < latest.t.length; i++) if (key(latest.t[i]) === sel) return latest.t[i]; return null; }
    var rankedState, ranked;
    function sorted() {
      if (latest !== rankedState) {
        rankedState = latest;
        ranked = latest.t.map(function(t) { return {t:t,d:km(latest.cam,[t[3],t[4]])}; })
          .sort(function(a,b){return a.d-b.d;}).map(function(x){return x.t;});
      }
      return ranked;
    }
    var overview = true;
    var zTo = null, anchor = null, zoomAt = 0;
    function go(a, o, zz) { zTo = null; overview = false; cx = mx(o); cy = my(a); if (zz && z < zz) z = zz; dirty = true; }
    function fit() { zTo = null; overview = true; cx = (FIT[0] + FIT[1]) / 2; cy = (FIT[2] + FIT[3]) / 2; z = Math.max(5, Math.min(13, Math.log(Math.min((W * 0.88) / (FIT[1] - FIT[0]), (H * 0.8) / (FIT[3] - FIT[2])) / 256) / Math.LN2)); dirty = true; }
    function zoom(d, x, y) {
      if (x === undefined || follow) { x = W / 2; y = H / 2; }
      overview = false; anchor = [cx + (x - W / 2) / sc(), cy + (y - H / 2) / sc(), x, y]; if (zTo === null) zoomAt = Date.now(); zTo = Math.max(5, Math.min(18, (zTo === null ? z : zTo) + d));
    }
    function glide(n) {
      if (zTo === null) return; z += (zTo - z) * (1 - Math.exp(-Math.min(80, n - zoomAt) / 60)); zoomAt = n;
      if (Math.abs(zTo - z) < 0.01) { z = zTo; zTo = null; dirty = true; }
      cx = anchor[0] - (anchor[2] - W / 2) / sc(); cy = anchor[1] - (anchor[3] - H / 2) / sc(); pan = true;
    }
    function setStation(i) { if (station !== i) { station = i; dirty = true; ping(); } }
    function pickTrain(t, center) { if (expanded) expand(false); sel = key(t); view = 'train'; setStation(-1); if (center) go(t[3], t[4], 12); upd(); panel(true); }
    function pickStation(i, center) { sel = null; follow = false; if (expanded) expand(false); view = 'station'; setStation(i); if (center) go(R.s[i][1], R.s[i][2], 12); upd(); panel(true); dirty = true; }
    // a tile is only loaded while it is in view, eight at a time; the least recently used ones go first. The far-out tiles of the whole line are loaded first and stay, so that zooming out always has something to show
    function tile(Z, x, y, load, pin) {
      var k = Z + '/' + x + '/' + y, t = tiles[k]; if (t && t.bad && Date.now() - t.bad > 15000) { delete tiles[k]; count--; t = null; }
      if (!t) { if (!load || (loading >= 8 && !pin)) { if (load) missing = true; return null; } t = { img: new Image() }; tiles[k] = t; count++; loading++; t.img.onload = function () { loading--; t.ok = true; tilesNew = true; }; t.img.onerror = function () { loading--; t.bad = Date.now(); tilesNew = true; }; t.img.src = 'https://cyberjapandata.gsi.go.jp/xyz/pale/' + k + '.png'; }
      if (pin) t.pin = true; t.used = stamp; return t.ok ? t : null;
    }
    var tilesNew = false, missing = false, pinned = false;
    function pinTiles() { pinned = true; for (var Z = 5; Z <= 7; Z++) { var n = Math.pow(2, Z); for (var x = Math.floor(FIT[0] * n); x <= FIT[1] * n; x++) for (var y = Math.floor(FIT[2] * n); y <= FIT[3] * n; y++) tile(Z, x, y, true, true); } }
    function sweep() { if (count <= 150) return; Object.keys(tiles).filter(function (k) { return tiles[k].used < stamp && !tiles[k].pin && (tiles[k].ok || tiles[k].bad); }).sort(function (a, b) { return tiles[a].used - tiles[b].used; }).slice(0, count - 110).forEach(function (k) { delete tiles[k]; count--; }); }
    // night colours are worked out once per tile, not for the whole picture at every step
    function skin(t) {
      if (!dark) return t.img; if (t.night) return t.night; var c = document.createElement('canvas'); c.width = c.height = 256; var q = c.getContext('2d'), M = modes(); q.drawImage(t.img, 0, 0, 256, 256);
      function wash(op, f) { q.globalCompositeOperation = op; q.fillStyle = f; q.fillRect(0, 0, 256, 256); }
      if (M.difference && M.lighter) { wash('difference', '#ffffff'); if (M.color) wash('color', '#5f86ad'); wash('lighter', C.bg); wash('source-over', 'rgba(8,14,20,0.25)'); } else wash('source-over', 'rgba(8,14,20,0.80)');
      return t.night = c;
    }
    function dot(x, y, r, f, s, w) { g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.fillStyle = f; g.fill(); if (w) { g.lineWidth = w; g.strokeStyle = s; g.stroke(); } }
    function label(t, x, y, u) { g.font = 'bold ' + Math.round(u * 1.05) + 'px ' + FONT; g.lineJoin = 'round'; g.lineWidth = u * 0.32; g.strokeStyle = C.halo; g.strokeText(t, x, y); g.fillStyle = C.ink; g.fillText(t, x, y); }
    var U = 14;
    // lower canvas: map, line, stations, names. Only drawn again when the view or a tile changes
    function paint(gliding) {
      if (!lite && !pinned) pinTiles();
      var u = U, m = OVER; g = gb; stamp++; missing = false; g.setTransform(1, 0, 0, 1, m, m); g.fillStyle = C.bg; g.fillRect(-m, -m, W + 2 * m, H + 2 * m);
      var Z = Math.max(5, Math.min(18, Math.round(z))), n = Math.pow(2, Z), s = sc() / n, x0 = cx * n - W / 2 / s, y0 = cy * n - H / 2 / s, x, y, i, t, q, S = sc(), ox = W / 2 - cx * S, oy = H / 2 - cy * S;
      // A projected grid keeps the route legible before tiles arrive and in track-only mode.
      g.beginPath();
      for (x = ox % 64 - 64 * Math.ceil(m / 64); x < W + m; x += 64) { g.moveTo(x,-m); g.lineTo(x,H+m); }
      for (y = oy % 64 - 64 * Math.ceil(m / 64); y < H + m; y += 64) { g.moveTo(-m,y); g.lineTo(W+m,y); }
      g.strokeStyle = dark ? '#1c2d40' : '#d6e1ea'; g.lineWidth = 1; g.stroke();
      var meters = 40075016.7 / S / Math.cosh((cy - 0.5) * 2 * Math.PI);
      var unit = Math.pow(10, Math.floor(Math.log(7*u*meters)/Math.LN10));
      var length = unit * (7*u*meters >= 5*unit ? 5 : 7*u*meters >= 2*unit ? 2 : 1);
      scale.style.width = Math.round(length/meters)+'px';
      scale.textContent = length >= 1000 ? length/1000+' km' : length+' m';
      if (!lite) for (x = Math.floor(x0 - m / s); x <= x0 + (W + m) / s; x++) for (y = Math.floor(y0 - m / s); y <= y0 + (H + m) / s; y++) {
        if (x < 0 || y < 0 || x >= n || y >= n) continue; var X = (x - x0) * s, Y = (y - y0) * s, a, b, f; t = tile(Z, x, y, !gliding); if (t) { g.drawImage(skin(t), X, Y, s + 0.6, s + 0.6); continue; }
        for (i = 1; i < 8 && Z - i >= 5; i++) { f = Math.pow(2, i); var px_ = Math.floor(x / f), py_ = Math.floor(y / f); t = tile(Z - i, px_, py_, false); if (t) { g.drawImage(skin(t), (x - px_ * f) * 256 / f, (y - py_ * f) * 256 / f, 256 / f, 256 / f, X, Y, s + 0.6, s + 0.6); break; } }
        for (i = 2; i > 0; i--) { f = Math.pow(2, i); if (Z + i <= 18) for (a = 0; a < f; a++) for (b = 0; b < f; b++) { t = tile(Z + i, x * f + a, y * f + b, false); if (t) g.drawImage(skin(t), X + a * s / f, Y + b * s / f, s / f + 0.6, s / f + 0.6); } }
      }
      routeSegments.length=0; m = OVER + u; g.lineJoin = 'round';
      for (var w = 0; w < 4; w++) {          // the edge of both lines first, then their colours
      var A = LINES[w % 2], L = A[Math.max(0, Math.min(A.length - 1, Math.floor((z - 5) / 2)))], on = false, ax = 0, ay = 0, bx, by; g.beginPath();
      for (i = 0; i < L.length; i += 2) { bx = L[i] * S + ox; by = L[i + 1] * S + oy; if (i) { if (Math.max(ax, bx) < -m || Math.min(ax, bx) > W + m || Math.max(ay, by) < -m || Math.min(ay, by) > H + m) on = false; else { if (w < 2) routeSegments.push(ax,ay,bx,by); if (!on) g.moveTo(ax, ay); g.lineTo(bx, by); on = true; } } ax = bx; ay = by; }
      g.lineWidth = u * (w < 2 ? 0.5 : 0.25); g.strokeStyle = w < 2 ? C.rim : w < 3 ? C.line : C.line2; g.stroke(); }
      for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); if (q[0] < -99 || q[1] < -99 || q[0] > W + 99 || q[1] > H + 99) continue; var sl = station === i; dot(q[0], q[1], u * (sl ? 0.62 : 0.42), sl ? C.stR : C.st, sl ? C.st : C.stR, u * 0.16); }
      base = [cx, cy, z]; sweep();
    }
    // upper canvas: camera and trains, drawn again with every message of the module
    function paintLive() {
      var u = U; g = gt; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); ring.style.display = 'none'; if (latest) {
        yellowLabels.length=0; liveObstacles.length=0; trains(u); }
      placed.forEach(function(e){var q=px(R.s[e.i][1],R.s[e.i][2]);label(name(e.i),q[0]+e.x,q[1]+e.y,u);});
      if (latest) {
        var used=labelBoxes.slice();
        for(var j=0;j<liveObstacles.length;j++) used.push(liveObstacles[j]);
        yellowLabels.forEach(function(q){ place(kind(DY),q,u*1.05,used,2.7)||place(kind(DY),q,u*1.05,used,4.7); });
      } }
    function trains(u) {
      var i, t, q;
      q = px(latest.cam[0], latest.cam[1]); hasConflict=false; protect(q,u*.75); var r = latest.r / 40075016.7 / Math.cos(latest.cam[0] * Math.PI / 180) * sc(); if (r < 6 * (W + H)) { g.beginPath(); g.arc(q[0], q[1], r, 0, 6.2832); g.fillStyle = C.area; g.fill(); g.lineWidth = u * 0.12; g.strokeStyle = C.grn; g.stroke(); } dot(q[0], q[1], u * 0.5, C.grn, C.halo, u * 0.18);
      // Draw regular services, then Doctor Yellow, then the selected train.
      var order = latest.t;
      for (var layer=0;layer<3;layer++) for (i = 0; i < order.length; i++) {
        t = order[i]; if ((sel && key(t) === sel ? 2 : t[1] === DY ? 1 : 0) !== layer) continue;
        q = px(t[3], t[4]); if (q[0] < -30 || q[1] < -30 || q[0] > W + 30 || q[1] > H + 30) continue; var dy = t[1] === DY, o2 = key(t) === sel, rr = u * (o2 ? 0.75 : 0.5) * (dy ? 1.35 : 1); protect(q,rr*2.15); if (o2) dot(q[0],q[1],rr*1.65,'rgba(30,128,255,0.2)',C.halo,u*0.15);
        g.save(); g.translate(q[0], q[1]); g.rotate(t[5] * Math.PI / 180); g.beginPath(); g.moveTo(0, -rr * 2); g.lineTo(rr * 0.75, -rr * 0.6); g.lineTo(-rr * 0.75, -rr * 0.6); g.fillStyle = dy ? C.tcol[DY] : C.col[t[0]]; if (dy) { g.lineWidth = u * 0.4; g.lineJoin = 'round'; g.strokeStyle = '#1b4fa0'; g.stroke(); } g.fill(); g.restore(); dot(q[0], q[1], rr, dy ? C.tcol[DY] : C.col[t[0]], dy ? '#1b4fa0' : t[7] ? C.ink : C.halo, u * (dy || t[7] ? 0.24 : 0.14)); if (dy) { ring.style.left = q[0].toFixed(1) + 'px'; ring.style.top = q[1].toFixed(1) + 'px'; ring.style.display = 'block'; } if (dy) yellowLabels.push(q); }
    }
    // Reserve controls, route geometry and markers before choosing label positions.
    var placed=[], spotOf={}, widths={}, labelAt=0, relabel=true;
    var routeSegments=[],labelBoxes=[], stationBoxes=[], liveObstacles=[], yellowLabels=[], hasConflict=false;
    function overlaps(a,b) {return a[0]<b[2] && a[2]>b[0] && a[1]<b[3] && a[3]>b[1];}
    function box(q,r){return [q[0]-r,q[1]-r,q[0]+r,q[1]+r];}
    function protect(q,r){
      var b=box(q,r);liveObstacles.push(b);
      for(var j=0;j<stationBoxes.length;j++) if(overlaps(b,stationBoxes[j])){hasConflict=true;break;}
    }
    // Segment/rectangle test in screen space, using the visible line at this zoom.
    function crosses(r) {
      var x=(r[0]+r[2])/2,y=(r[1]+r[3])/2,w=(r[2]-r[0])/2,h=(r[3]-r[1])/2;
      for(var i=0;i<routeSegments.length;i+=4){
        var a=routeSegments[i],b=routeSegments[i+1],c=routeSegments[i+2],d=routeSegments[i+3];
        if(Math.max(a,c)<r[0]||Math.min(a,c)>r[2]||Math.max(b,d)<r[1]||Math.min(b,d)>r[3])continue;
        if(Math.abs((x-a)*(d-b)-(y-b)*(c-a))<=w*Math.abs(d-b)+h*Math.abs(c-a))return true;
      }
      return false;
    }
    // returns the box; box[4], box[5] = where the text goes, box[6] = number of the place around the point. 'last' is tried first so that names do not jump about
    function place(title,q,u,used,gap,quiet,last){
      var wk=title+Math.round(u*1.05),w=widths[wk];
      if(!w){g.font='bold '+Math.round(u*1.05)+'px '+FONT;var measured=g.measureText && g.measureText(title);w=measured && measured.width || title.length*u*(Array.isArray(T.st)?1.1:.65);if(document.fonts && document.fonts.check && document.fonts.check(g.font,title))widths[wk]=w;}
      var x=q[0],y=q[1],d=gap*u,h=1.1*u,pad=.34*u;
      var spots=[[x-w/2,y-d-h],[x-w/2,y+d],[x+d,y-h/2],[x-d-w,y-h/2],
        [x+d*.75,y-d*.75-h],[x-d*.75-w,y+d*.75],[x-d*.75-w,y-d*.75-h],[x+d*.75,y+d*.75]];
      for(var o=last===undefined?0:-1;o<spots.length;o++){
        var k=o<0?last:o;
        var a=spots[k][0],b=spots[k][1],r=[a-pad,b-pad,a+w+pad,b+h+pad];
        if(r[0]<3||r[1]<3||r[2]>W-3||r[3]>H-3)continue;
        var j=0;while(j<used.length && !overlaps(r,used[j]))j++;
        if(j<used.length || crosses(r))continue;
        used.push(r);if(!quiet)label(title,a,b+u*.92,u);r[4]=a;r[5]=b+u*.92;r[6]=k;return r;
      }
    }
    function names(u){
      var used=[],points=[],rank=[0,34,16,12,27,21,15,7,36,33,23,9,30,2,19,17,3,14,10,5,4,1,6,18,8,11,13,20,29,22,28,24,32,31,25,26,35];
      stationBoxes=[]; placed=[]; g=gt; labelAt=Date.now(); relabel=false; hasConflict=false;
      var br=map.getBoundingClientRect ? map.getBoundingClientRect():null;
      if(br && br.width && br.height) [ctl,full,zoomBox,ban,att,scale].forEach(function(e){
        var b=e.getBoundingClientRect();if(!b.width)return;
        used.push([(b.left-br.left)*W/br.width-4,(b.top-br.top)*H/br.height-4,
                   (b.right-br.left)*W/br.width+4,(b.bottom-br.top)*H/br.height+4]);
      });
      R.s.forEach(function(s,i){
        var q=px(s[1],s[2]); points.push(q);
        used.push(box(q,u*(i===station ? .85:.65)));
      });
      labelBoxes=used.slice();
      if(latest){
        used.push(box(px(latest.cam[0],latest.cam[1]),u*.95));
        latest.t.forEach(function(t){
          var r=u*(key(t)===sel ? .75:.5)*(t[1]===DY?1.35:1);
          used.push(box(px(t[3],t[4]),r*2.15+u*.22));
        });
      }
      var limit=z<7?6:z<8?10:z<9?15:99;
      rank=rank.slice(0,limit);
      if(station>=0){rank=rank.filter(function(i){return i!==station;});rank.unshift(station);}
      rank.forEach(function(i){
        var q=points[i];if(q[0]<0||q[0]>W||q[1]<0||q[1]>H)return;
        var r=place(name(i),q,u,used,1.35,true,spotOf[i])||place(name(i),q,u,used,2.55,true,spotOf[i]);
        if(r){placed.push({i:i,x:r[4]-q[0],y:r[5]-q[1]});spotOf[i]=r[6];stationBoxes.push(r);labelBoxes.push(r);}
      });
    }
    var base = [0, 0, 7];
    // the panel is described as a list; existing elements stay and only get the texts that changed
    var spec = [], rows = [];
    function text(cls, t, color) { spec.push({ k: cls, t: [t], c: color || '' }); }
    function put(e, i, v) { if (e.v[i] !== v) { e.v[i] = v; e.n[i].textContent = v; } }
    function show(top) {
      var i, e, q; for (i = 0; i < spec.length; i++) {
        q = spec[i]; e = rows[i];
        if (!e || e.k !== q.k) {
          var n = el('div', q.k === 'row' ? 'tkd-row' : q.k); e = { k: q.k, e: n, n: [n], v: [], c: '', f: null };
          if (q.k === 'row') { e.d = el('div', 'tkd-dot', null, n); var m = el('div', 'tkd-mid', null, n), a = el('div', 'tkd-big', '', m), b = el('div', 'tkd-small', '', m), r = el('div', 'tkd-right', null, n); e.n = [a, b, el('div', 'tkd-big', '', r), el('div', 'tkd-small', '', r)]; (function (e) { e.e.addEventListener('click', function () { if (e.f) e.f(); }); })(e); }
          if(q.k==='tkd-track') {
            var progress=el('div','tkd-fill',null,n);
            progress.style.width=Math.min(100,seenN*100/(thresholds[tier()+1]||25))+'%';
          }
          if (rows[i]) { body.replaceChild(n, rows[i].e); } else body.appendChild(n); rows[i] = e;
        }
        if(q.k==='tkd-track') e.e.firstChild.style.width=Math.min(100,seenN*100/(thresholds[tier()+1]||25))+'%';
        else q.t.forEach(function (v, j) { put(e, j, v); }); if (e.c !== q.c) { e.c = q.c; if (e.d) e.d.style.background = q.c; else e.e.style.color = q.c; }
        if (q.k === 'row') e.e.classList.toggle('active',!!q.active);
        if (q.k === 'row' && !!q.f !== !!e.f) e.e.classList.toggle('tkd-tap', !!q.f); e.f = q.f || null;
      }
      while (rows.length > spec.length) body.removeChild(rows.pop().e); if (top !== null) body.scrollTop = top;
    }
    function row(p, color, big, small, right, rs, f) { spec.push({ k: 'row', t: [big, small, right, rs || ''], c: color, f: f || null }); }
    function where(t) { return t[9] >= 0 ? fill(T.at, name(t[9])) + plat(t[14]) : t[6] + ' km/h' + (t[10] >= 0 ? ', ' + name(t[10]) + ' ' + wait(t[11]) : '') + (t[8] ? ', ' + T.tun : ''); }
    function choice(big, on, f) { row(body, on ? C.grn : 'transparent', big, '', '', on ? T.sel : '', f); }
    function trainRow(t) { var d = km(latest.cam, [t[3], t[4]]); row(body, t[1] === DY ? C.tcol[DY] : C.col[t[0]], trip(t[1], t[12], t[13]), where(t), (d < 10 ? d.toFixed(1) : Math.round(d)) + ' km', t[7] ? T.shown : '', function () { pickTrain(t, true); });
      spec[spec.length-1].active=key(t)===sel;
    }
    function panel(force) {
      if (!force && (expanded || view === 'settings' || view === 'badge')) return;
      root.classList.toggle('tkd-list',view==='trains'||view==='train');
      root.classList.toggle('tkd-stops',view==='stations');
      var s = view + station + sel; spec = []; build(); show(force && s !== sig ? 0 : null); sig = s;
    }
    function build() {
      if(view==='badge'){awardPage();return;}
      if (view === 'settings') {
        var opt = options[lang];
        text('tkd-h2',opt[0]);
        [false,true].forEach(function(v){ choice(opt[v?1:2],lite===v,function(){
          lite=v; store('N700S_EFB_LITE',v?'1':'0'); dirty=true; upd(); panel(true);
        }); });
        text('tkd-h2', T.langs); Object.keys(TX).forEach(function (l) { choice(TX[l].name, l === lang, function () { setLang(l); }); });
        text('tkd-h2', T.dark); ['auto', 'night', 'day'].forEach(function (m) { choice(T[m], m === mode, function () { setMode(m); }); });
        text('tkd-h2',awards[lang][0]);
        row(body,'#efbf36','Doctor Yellow',fill(T.dyNum,seenN),awardTitle(),'',openBadge);return;
      }
      if (view === 'stations') { R.s.forEach(function (s, i) { if (!i || s[0] === 'Ueno') text('tkd-h2', i ? 'Tohoku Shinkansen' : 'Tokaido + Sanyo Shinkansen', i ? C.line2 : C.line); row(body, C.ink, name(i), T.board, latest ? Math.round(km(latest.cam, [s[1], s[2]])) + ' km' : '', '', function () { pickStation(i, true); }); }); return; }
      if (view === 'station') {
        text('tkd-h1', name(station)); text('tkd-sub', T.board + (clock(0) ? ' \u00b7 ' + T.local + ' ' + clock(0) : '')); if (!latest || latest.s !== station || !Array.isArray(latest.b)) return;
        (station === R.s.length - 1 ? [3, 2] : [0, 2, 1, 3]).forEach(function (d) { var L = latest.b.filter(function (x) { return x[0] === d && !x[5] && !x[6]; }), E = latest.b.filter(function (x) { return x[0] === d && !x[5] && x[6]; }), P = latest.b.filter(function (x) { return x[0] === d && x[5] && x[1] !== DY; }), Y = latest.b.filter(function (x) { return x[0] === d && x[5] && x[1] === DY; }); if (!L.length && !E.length && !P.length && !Y.length) return; text('tkd-h2', d === 2 ? T.toM : d ? T.toT + (d > 2 ? ' (Tohoku)' : '') : T.toO, C.col[d]);
          L.concat(E).slice(0, 5).forEach(function (x) { var at = x[3] <= 0; row(body, C.tcol[x[1]], trip(x[1], x[2], x[7]), (x[6] ? T.term : at ? T.stand : T.arr + ' ' + clock(x[3])) + plat(x[8]), x[6] ? wait(x[3]) : at ? T.dep + ' ' + wait(x[4]) : wait(x[3]), x[6] ? '' : T.dep + ' ' + clock(x[4])); });
          if (P.length) text('tkd-pass', kind(P[0][1], P[0][7]) + ' ' + T.pass + ', ' + wait(Math.max(0, P[0][3]))); if (Y.length) row(body, C.tcol[DY], trip(DY, Y[0][2]), T.pass, wait(Math.max(0, Y[0][3])), clock(Y[0][3])); });
        return;
      }
      if (!latest || !latest.t.length) { if (sel) { sel=null; follow=false; view='trains'; upd(); } text('tkd-empty', T.pick); return; }
      if (view === 'train') { var t = train(); if (t) { text('tkd-speed', t[6] + ' km/h'); text('tkd-h1', trip(t[1], t[12], t[13]), t[1] === DY ? '' : C.col[t[0]]); text('tkd-sub', (t[0]>1 ? (t[15] ? 'H5' : 'E5')+' \u00b7 ' : '') + (t[9]>=0 ? where(t) : (t[10]>=0 ? name(t[10])+' '+wait(t[11])+plat(t[14]) : '') + (t[8]?' · '+T.tun:'')) + (t[7] ? ' \u00b7 ' + T.shown : '')); if (t[1] === DY) { text('tkd-pic', '');
        row(body,'#efbf36',awards[lang][0],fill(T.dyNum,seenN),awardTitle(),'',openBadge); text('tkd-luck', T.dyLuck); if(!seenN) text('tkd-num',T.dyNone); } } else { sel = null; follow = false; view = 'trains'; upd(); } }
      if (view === 'trains') { var Q = sorted().filter(function (t) { return t[1] === DY; }); if (Q.length) { text('tkd-h2', T.dyRun); Q.forEach(trainRow); } }
      text('tkd-h2', T.near); sorted().filter(function (t) { return t[1] !== DY || view !== 'trains'; }).slice(0, 14).forEach(trainRow);
    }
    function upd() {
      full.title = options[lang][expanded?4:3]; full.setAttribute('aria-label',full.title);
      full.classList.toggle('restore',expanded);
      banner(); ttl.textContent = T.app; bF.textContent = T.fol; bC.textContent = T.cam; bA.textContent = T.all; bT.textContent = T.trains; bS.textContent = T.stations; bE.textContent = T.set; bE.classList.toggle('on', view === 'settings'); att.textContent = lite ? T.attr.split(' · ').pop() : T.attr.replace(' \u00b7', (dark ? T.edit : '') + ' \u00b7'); live = true; bF.classList.toggle('on', follow); bT.classList.toggle('on', view === 'trains' || view === 'train'); bS.classList.toggle('on', view === 'stations' || view === 'station'); }
    var lastWidth=0,lastHeight=0,OVER=0;
    function size() {
      var w=root.clientWidth,h=root.clientHeight;
      if (!w || !h || (lastWidth===w && lastHeight===h)) return;
      lastWidth=w; lastHeight=h;
      var wide=w>h*1.1 && w>=700;
      root.classList.toggle('tkd-wide',wide);
      root.classList.toggle('tkd-small-screen',w<540);
      root.style.fontSize=Math.max(11,Math.min(21,Math.min(w,h)/46,wide?w/67:w/32)).toFixed(1)+'px';
      W=map.clientWidth; H=map.clientHeight;
      OVER=Math.round(Math.max(W,H)*0.12); cb.width=W+2*OVER; cb.height=H+2*OVER; cb.style.left=cb.style.top=-OVER+'px'; cb.style.width=cb.width+'px'; cb.style.height=cb.height+'px'; cv.width=W; cv.height=H; widths={};
      U=Math.max(11,Math.min(w,h)/48);
      dirty=true; if (overview && W && H) fit();
    }
    function pos(e) { var r = map.getBoundingClientRect(); return [(e.clientX - r.left) * (r.width ? W / r.width : 1), (e.clientY - r.top) * (r.height ? H / r.height : 1)]; }
    function tap(p) { var b = null, m = U * 1.7, i, q, d; if (latest) for (i = 0; i < latest.t.length; i++) { q = px(latest.t[i][3], latest.t[i][4]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < m) { m = d; b = latest.t[i]; } } var c = -1, mc = U * 2; for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < mc) { mc = d; c = i; } } if (c >= 0 && (!b || mc <= m + U * 0.6)) pickStation(c, false); else if (b) pickTrain(b, false); upd(); }
    function onMap(e) { return e.target === cv || e.target === cb || e.target === lay || e.target === map; }
    map.addEventListener('mousedown', function (e) { if (!onMap(e)) return; if (zTo !== null) { zTo = null; dirty = true; } var p = pos(e); drag = [p[0], p[1], cx, cy, false]; });
    function move(e) { if (!drag) return; if (e.buttons === 0) { drag = null; return; } var p = pos(e), x = p[0] - drag[0], y = p[1] - drag[1]; if (!drag[4] && Math.abs(x) + Math.abs(y) > U * 0.5) { drag[4] = true; follow = false; upd(); } if (drag[4]) { overview = false; cx = drag[2] - x / sc(); cy = drag[3] - y / sc(); pan = true; } }
    function up(e) { var d = drag; drag = null; if (pan) dirty = true; if (d && !d[4] && onMap(e)) tap(pos(e)); }
    window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
    map.addEventListener('wheel', function (e) { if (!onMap(e)) return; e.preventDefault(); var p = pos(e); zoom(e.deltaY < 0 ? 0.5 : -0.5, p[0], p[1]); });
    upd(); var sized = 0;
    var pending=false, panelAt=0, followAt=0, themeAt=0;
    this.frame = function () {
      if (!open) return;
      var n=Date.now();
      if (n-sized>300) {
        sized=n; size();
        if (n-themeAt>1500) { themeAt=n; theme(false); }
        var ok=latest && n-latestAt<5000, st=ok?T.live:latest?T.lost:T.wait;
        if (stat.textContent!==st) stat.textContent=st;
        stat.classList.toggle('bad',!ok);
        var tm=clock(0); if (simClock.textContent!==tm) simClock.textContent=tm;
        if (seenAt && n-seenAt>=20000) {seenAt=0; banner();}
      }
      if (!W || !H) return;
      if (latest && latest!==seen) { seen=latest; recordSightings(); pending=true; live=true; banner(); }
      if (follow && !drag && zTo===null && n-followAt>=100) {
        followAt=n; var t=train();
        if (!t) {follow=false; sel=null; upd();}
        else {
          var a=mx(t[4]),b=my(t[3]);
          if ((Math.abs(a-base[0])+Math.abs(b-base[1]))*sc()>1) {cx=a;cy=b;dirty=true;}
        }
      }
      if ((pending || (view==='station' && n-latestAt<5000 && n-panelAt>=1000)) && n-panelAt>=250) {panelAt=n;pending=false;panel(false);}
      // While the map moves or zooms, the finished picture is only shifted and scaled, which costs next to nothing. It is drawn anew now and then, and once at rest
      glide(n); var moving = pan || zTo !== null, rest = Math.max(120, 12 * cost);
      if (!lite && (tilesNew || (missing && loading < 8)) && zTo === null && n - painted > 150) dirty = true;
      if (moving) {
        pan = false; late = true; if (!dirty && n - painted > rest) redraw(n, zTo !== null);
        else if (!dirty) { var S = sc(), k = Math.pow(2, z - base[2]); lay.style.transform = 'translate(' + ((base[0] - cx) * S + W / 2 * (1 - k)).toFixed(1) + 'px,' + ((base[1] - cy) * S + H / 2 * (1 - k)).toFixed(1) + 'px) scale(' + k.toFixed(4) + ')'; shifted = true; }
      } else if (late && !drag && n - painted > 140) dirty = true;
      if (dirty) { dirty = late = false; relabel = true; redraw(n, false); }
      if (hasConflict && n - labelAt > 3000) relabel = live = true;
      if (live && !shifted) { live = false; if (relabel && !late) names(U); paintLive(); }
    };
    var shifted = false, late = false, cost = 0;
    function redraw(n, gliding) { tilesNew = false; painted = n; var t0 = Date.now(); paint(gliding); cost = cost * 0.7 + (Date.now() - t0) * 0.3; live = true; if (shifted) { shifted = false; lay.style.transform = 'none'; } }
    this.close = function () { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); station = -1; };
    font(); theme(true); upd(); panel(true); self.pickStation = pickStation; self.pickTrain = pickTrain;
  }
  if (typeof window !== 'undefined') window.__tkdKarte = undefined;
  if (typeof window === 'undefined' || !window.EFB_API || typeof msfssdk === 'undefined') return;

  // ------------------------------------------------------------ frame that the EFB expects around the app
  var F = msfssdk.FSComponent;
  class ShinkansenMapView extends msfssdk.DisplayComponent {
    constructor(props) { super(props); this.root = F.createRef(); this.map = null; }
    render() { return F.buildComponent('div', { ref: this.root, class: 'tkd' }); }
    onAfterRender() { connect(); this.map = new Karte(this.root.instance); this.start(); }
    start() { open = true; ping(); if (!pingTimer) pingTimer = setInterval(ping, 2000); }
    stop() { open = false; if (pingTimer) { clearInterval(pingTimer); pingTimer = null; } }
    onUpdate() { if (this.map) this.map.frame(); }
    onOpen() { this.start(); }
    onResume() { this.start(); }
    onPause() { this.stop(); }
    onClose() { this.stop(); }
    routeGamepadInteractionEvent() { }
    handlePageKeyAction() { }
    destroy() { this.stop(); if (this.map) this.map.close(); this.map = null; if (super.destroy) super.destroy(); }
  }
  class ShinkansenMap {
    constructor() { this.available = msfssdk.Subject.create(true); this.BootMode = 0; this.SuspendMode = 0; this.options = {}; this._fav = -1; this._done = false; this._ready = false; }
    get internalName() { return ID; }
    get name() { return 'Shinkansen Map'; }
    get icon() { return ROOT + 'Assets/app-icon.svg'; }
    get compatibleAircraftModels() { return undefined; }
    get isReady() { return this._ready; }
    get favoriteIndex() { return this._fav; }
    set favoriteIndex(i) { this._fav = i; }
    get unitsSettingsManager() { return this._p.unitsSettingManager; }
    get efbSettingsManager() { return this._p.efbSettingsManager; }
    get notificationManager() { return this._p.notificationManager; }
    get onboardingManager() { return this._p.onboardingManager; }
    getVersion() { return VERSION; }
    getIsSearchable() { return true; }
    getIsFavoritable() { return true; }
    install() {
      var css = window.EFB_API.loadCss(ROOT + ID + '.css').catch(function (e) { console.warn('ShinkansenMap: style sheet', e); });
      var js = typeof RegisterCommBusListener === 'function' ? Promise.resolve() : window.EFB_API.loadJs('coui://html_ui/JS/Services/CommBus.js').catch(function (e) { console.warn('ShinkansenMap: CommBus.js', e); });
      return Promise.all([css, js]);
    }
    _install(p) {
      if (this._done) return Promise.reject('App already installed.'); this._done = true; this._p = p; this.bus = p.bus; this._fav = p.favoriteIndex === undefined ? -1 : p.favoriteIndex; this.options = p.options || {}; var s = this;
      return this.install(p).then(function () { s._ready = true; Coherent.trigger('EFB_APP_INSTALLED', s.name, s.internalName, '1.0.3', VERSION); });
    }
    render() { return F.buildComponent(ShinkansenMapView, { bus: this.bus }); }
  }
  window.EFB_API.use(ShinkansenMap);
})();
