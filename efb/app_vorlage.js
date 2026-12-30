/* Shinkansen Live Map - EFB app for Microsoft Flight Simulator 2024. Classic script, uses the globals EFB_API and msfssdk of the EFB.
   Track data (c) OpenStreetMap contributors (ODbL). Map tiles: Geospatial Information Authority of Japan (GSI). */
(function () {
  'use strict';
  var ID = 'ShinkansenMap', ROOT = 'coui://html_ui/efb_ui/efb_apps/' + ID + '/', VERSION = '1.3.0';
  var R = /*STRECKE*/;
  var TYPE = ['Nozomi', 'Hikari', 'Hikari', 'Hikari', 'Kodama', 'Doctor Yellow'], DY = 5, TCOL = ['#b8860b', '#c0392b', '#c0392b', '#c0392b', '#1f6fb2', '#f2c200'], COL = ['#0b5cad', '#c2410c'], INK = '#17242e', GRN = '#0f7b4f';
  var DAY = { bg: '#e9eef1', rim: '#ffffff', line: '#33434f', ink: '#17242e', halo: '#ffffff', st: '#ffffff', stR: '#17242e', grn: '#0f7b4f', area: 'rgba(15,123,79,0.08)', col: COL, tcol: TCOL };
  var NIGHT = { bg: '#0e161d', rim: '#0e161d', line: '#a9bccb', ink: '#e6edf2', halo: '#0b1218', st: '#0e161d', stR: '#d5e0e8', grn: '#35c48a', area: 'rgba(53,196,138,0.10)', col: ['#4d9ff0', '#ff8a4c'], tcol: ['#e8b93a', '#ff6b5e', '#ff6b5e', '#ff6b5e', '#5fa8ee', '#ffd21f'] };
  var TX = {
    en: { app: 'Shinkansen Live Map', lang: 'DE', wait: 'Waiting for the trains. Start a flight first.', live: 'Live, trains appear around your camera', lost: 'No new data. Is the simulator paused?', all: 'Whole line', cam: 'My camera', fol: 'Follow', near: 'Trains near you', stations: 'Stations', trains: 'Trains', to: 'to ', in: 'in ', now: 'now', min: ' min', h: ' h ', at: 'standing at ', next: 'next stop ', end: 'arriving', tun: 'in a tunnel', shown: 'in the sim', dep: 'departs', arr: 'arrives', board: 'Next trains', none: 'No train in the next hours', pass: 'passes without stopping', term: 'ends here', local: 'Simulator time', pick: 'Tap a station or a train', dyRun: 'Doctor Yellow is on the line', dyTap: 'Tap to see it', dySeen: 'You spotted Doctor Yellow! Sighting no. ', dyLuck: 'In Japan, seeing Doctor Yellow is said to bring good luck.', dyNum: 'Your sightings: ', dyNone: 'Not spotted yet. Get within 3 km of it.', toO: 'Towards Hakata', toT: 'Towards Tokyo', stand: 'at the platform', day: 'Night: off', night: 'Night: on', auto: 'Night: auto', edit: ' (colours changed)', attr: 'Map: GSI Japan \u00b7 Track: \u00a9 OpenStreetMap contributors' },
    de: { app: 'Shinkansen Live-Karte', lang: 'EN', wait: 'Warte auf die Z\u00fcge. Starte zuerst einen Flug.', live: 'Live, Z\u00fcge erscheinen rund um deine Kamera', lost: 'Keine neuen Daten. Ist der Simulator pausiert?', all: 'Ganze Strecke', cam: 'Meine Kamera', fol: 'Verfolgen', near: 'Z\u00fcge in deiner N\u00e4he', stations: 'Bahnh\u00f6fe', trains: 'Z\u00fcge', to: 'nach ', in: 'in ', now: 'jetzt', min: ' min', h: ' h ', at: 'h\u00e4lt in ', next: 'n\u00e4chster Halt ', end: 'Ankunft', tun: 'im Tunnel', shown: 'im Simulator', dep: 'Abfahrt', arr: 'Ankunft', board: 'N\u00e4chste Z\u00fcge', none: 'Kein Zug in den n\u00e4chsten Stunden', pass: 'f\u00e4hrt ohne Halt durch', term: 'endet hier', local: 'Simulatorzeit', pick: 'Tippe einen Bahnhof oder einen Zug an', dyRun: 'Doctor Yellow ist unterwegs', dyTap: 'Antippen zum Anzeigen', dySeen: 'Doctor Yellow gesichtet! Sichtung Nr. ', dyLuck: 'Wer Doctor Yellow sieht, hat Gl\u00fcck, sagt man in Japan.', dyNum: 'Deine Sichtungen: ', dyNone: 'Noch nicht gesichtet. Komm bis auf 3 km heran.', toO: 'Richtung Hakata', toT: 'Richtung Tokio', stand: 'am Bahnsteig', day: 'Nacht: aus', night: 'Nacht: an', auto: 'Nacht: Auto', edit: ' (Farben ge\u00e4ndert)', attr: 'Karte: GSI Japan \u00b7 Strecke: \u00a9 OpenStreetMap-Mitwirkende' }
  };
  function mx(o) { return (o + 180) / 360; }
  function my(a) { return 0.5 - Math.log(Math.tan(Math.PI / 4 + a * Math.PI / 360)) / 2 / Math.PI; }
  function km(a, b) { var k = Math.PI / 180, x = (b[1] - a[1]) * Math.cos((a[0] + b[0]) / 2 * k), y = b[0] - a[0]; return Math.sqrt(x * x + y * y) * 111.195; }
  function el(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); }
  // the line once in map units, thinned for every second zoom step, so that far out only a few points are drawn
  var LINE = [], FIT = [9, -9, 9, -9];
  (function () {
    var P = R.p.map(function (p) { return [mx(p[1]), my(p[0])]; }); P.forEach(function (q) { FIT[0] = Math.min(FIT[0], q[0]); FIT[1] = Math.max(FIT[1], q[0]); FIT[2] = Math.min(FIT[2], q[1]); FIT[3] = Math.max(FIT[3], q[1]); });
    for (var k = 5; k <= 19; k += 2) { var e = 1.2 / 256 / Math.pow(2, k + 1), o = [], l = null; P.forEach(function (q, i) { if (!l || i === P.length - 1 || Math.abs(q[0] - l[0]) + Math.abs(q[1] - l[1]) > e) { o.push(q[0], q[1]); l = q; } }); LINE.push(o); }
  })();
  // which ways of changing colours does this browser know? Tried once on a tiny canvas; without them the map is only covered with a dark tint
  var MODES = null;
  function modes() {
    if (MODES) return MODES; MODES = {};
    try { var c = document.createElement('canvas'); c.width = c.height = 2; var g = c.getContext('2d'); [['difference', '#ffffff', '#c0d0e0', [63, 47, 31]], ['color', '#5f86ad', '#404040', null], ['lighter', '#101820', '#202020', [48, 56, 64]]].forEach(function (m) { g.globalCompositeOperation = 'source-over'; g.fillStyle = m[2]; g.fillRect(0, 0, 2, 2); g.globalCompositeOperation = m[0]; if (g.globalCompositeOperation !== m[0]) return; g.fillStyle = m[1]; g.fillRect(0, 0, 2, 2); var p = g.getImageData(0, 0, 1, 1).data; MODES[m[0]] = m[3] ? Math.abs(p[0] - m[3][0]) + Math.abs(p[1] - m[3][1]) + Math.abs(p[2] - m[3][2]) < 12 : p[2] > p[0] + 8 && p[2] < 160; }); } catch (e) { MODES = {}; }
    return MODES;
  }
  function two(n) { return (n < 10 ? '0' : '') + n; }

  // ------------------------------------------------------------ link to the module
  var bus = null, latest = null, latestAt = 0, station = -1, open = false, pingTimer = null;
  function ping() { if (bus && open) { try { bus.callWasm('N700S_EFB_PING', String(station)); } catch (e) { console.warn('ShinkansenMap: ping failed', e); } } }
  function connect() {
    if (bus) return;
    try {
      if (typeof RegisterCommBusListener === 'function') bus = RegisterCommBusListener(ping);
      else if (typeof RegisterViewListener === 'function') { var raw = RegisterViewListener('JS_LISTENER_COMM_BUS', ping); bus = { callWasm: function (n, t) { raw.call('CALL_WASM', n, t); }, on: function (n, f) { raw.on(n, f); } }; }
      if (bus) bus.on('N700S_EFB_STATE', function (t) { try { latest = JSON.parse(String(t).replace(/\0+$/, '')); latestAt = Date.now(); } catch (e) { console.warn('ShinkansenMap: bad data', e); } });
    } catch (e) { console.warn('ShinkansenMap: no connection to the module', e); }
  }

  // ------------------------------------------------------------ map and panel, plain DOM inside one element
  function Karte(root) {
    var self = this, lang = 'en'; try { if (typeof GetStoredData === 'function' && GetStoredData('N700S_EFB_LANG') === 'de') lang = 'de'; } catch (e) { /* default */ }
    var T = TX[lang], W = 0, H = 0, z = 7, cx = 0, cy = 0, sel = null, follow = false, view = 'trains', fitted = false, dirty = true, live = true, seen = 0, tiles = {}, count = 0, loading = 0, stamp = 0, drag = null, sig = '', painted = 0, pan = false, mode = 'auto', dark = false, C = DAY;
    try { if (typeof GetStoredData === 'function') { var gm = GetStoredData('N700S_EFB_MODE'); if (gm === 'day' || gm === 'night') mode = gm; } } catch (e) { /* default */ }
    clear(root); root.className = 'tkd';
    var map = el('div', 'tkd-map', null, root), lay = el('div', 'tkd-lay', null, map), cb = el('canvas', 'tkd-cv', null, lay), cv = el('canvas', 'tkd-cv', null, lay), gb = cb.getContext('2d'), gt = cv.getContext('2d'), g = gb, ctl = el('div', 'tkd-ctl', null, map), att = el('div', 'tkd-att', '', map), ban = el('div', 'tkd-ban', null, map), banT = el('div', 'tkd-bant', '', ban), ring = el('div', 'tkd-ring', null, lay); el('div', 'tkd-run', null, ban); el('div', 'tkd-puls', null, ring); el('div', 'tkd-puls tkd-puls2', null, ring);
    ban.addEventListener('click', function (e) { e.stopPropagation(); var q = latest && sorted().filter(function (t) { return t[1] === DY; })[0]; if (q) { pickTrain(q, true); upd(); } });
    // a sighting: Doctor Yellow stands in the simulator, outside a tunnel, within 3 km of the camera. Counted once per trip and kept
    var seenN = 0, seenKey = '', seenAt = 0; try { if (typeof GetStoredData === 'function') { var sd = String(GetStoredData('N700S_EFB_DY') || '').split(';'); seenN = parseInt(sd[0], 10) || 0; seenKey = sd[1] || ''; } } catch (e) { /* default */ }
    function banner() {
      var q = latest && latest.t.filter(function (t) { return t[1] === DY; }) || []; q.forEach(function (t) { if (t[7] && !t[8] && key(t) !== seenKey && km(latest.cam, [t[3], t[4]]) < 3) { seenN++; seenKey = key(t); seenAt = Date.now(); try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_DY', seenN + ';' + seenKey); } catch (e) { /* not kept */ } } });
      var now = seenAt && Date.now() - seenAt < 20000, s = q.length && now ? T.dySeen + seenN : q.length && view !== 'train' ? T.dyRun + '. ' + T.dyTap : ''; if (banT.textContent !== s) { banT.textContent = s; ban.classList.toggle('on', !!s); } }
    var side = el('div', 'tkd-side', null, root), head = el('div', 'tkd-head', null, side), ttl = el('div', 'tkd-title', '', head), stat = el('div', 'tkd-stat', '', head), tabs = el('div', 'tkd-tabs', null, side), body = el('div', 'tkd-body', null, side);
    function btn(p, cls, f) { var b = el('div', 'tkd-btn ' + cls, '', p); b.addEventListener('click', function (e) { e.stopPropagation(); f(); }); return b; }
    var bF = btn(ctl, '', function () { if (!follow && !sel && latest && latest.t.length) pickTrain(sorted()[0], true); follow = !follow && !!sel; upd(); });
    var bC = btn(ctl, '', function () { follow = false; if (latest) go(latest.cam[0], latest.cam[1], 11); upd(); }), bA = btn(ctl, '', function () { follow = false; fit(); upd(); });
    var bP = btn(ctl, 'tkd-sq', function () { zoom(1); }), bM = btn(ctl, 'tkd-sq', function () { zoom(-1); }); bP.textContent = '+'; bM.textContent = '\u2212';
    var bT = btn(tabs, 'tkd-tab', function () { view = 'trains'; setStation(-1); panel(true); }), bS = btn(tabs, 'tkd-tab', function () { view = 'stations'; setStation(-1); panel(true); }), bL = btn(tabs, 'tkd-tab tkd-lang', function () { lang = lang === 'en' ? 'de' : 'en'; T = TX[lang]; try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_LANG', lang); } catch (e) { /* not kept */ } upd(); panel(true); }), bN = btn(tabs, 'tkd-tab tkd-mode', function () { mode = mode === 'auto' ? 'night' : mode === 'night' ? 'day' : 'auto'; try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_MODE', mode); } catch (e) { /* not kept */ } theme(true); upd(); panel(true); });
    // day or night colours; "auto" follows the sun in the simulator
    function theme(force) {
      var n = dark; if (mode === 'auto') { try { var v = SimVar.GetSimVarValue('E:TIME OF DAY', 'Enum'); if (typeof v === 'number' && v >= 0 && v <= 3) n = v >= 2; } catch (e) { n = false; } } else n = mode === 'night';
      if (n === dark && !force) return; dark = n; C = dark ? NIGHT : DAY; root.classList.toggle('tkd-night', dark); dirty = live = true; if (!force) { upd(); panel(true); }
    }
    function sc() { return 256 * Math.pow(2, z); }
    function px(a, o) { return [(mx(o) - cx) * sc() + W / 2, (my(a) - cy) * sc() + H / 2]; }
    function key(t) { return t[0] + ':' + t[2]; }
    function name(i) { return i < 0 ? '' : (lang === 'de' && R.s[i][0] === 'Tokyo') ? 'Tokio' : R.s[i][0]; }
    function wait(s) { if (s < 30) return T.now; var m = Math.round(s / 60); if (m < 1) m = 1; return T.in + (m < 60 ? m + T.min : Math.floor(m / 60) + T.h + two(m % 60) + T.min); }
    function clock(s) { var t = 0; try { t = SimVar.GetSimVarValue('E:LOCAL TIME', 'seconds'); } catch (e) { return ''; } if (typeof t !== 'number' || !isFinite(t)) return ''; var m = Math.floor((((t + s) % 86400) + 86400) % 86400 / 60); return two(Math.floor(m / 60)) + ':' + two(m % 60); }
    function train() { if (!sel || !latest) return null; for (var i = 0; i < latest.t.length; i++) if (key(latest.t[i]) === sel) return latest.t[i]; return null; }
    function sorted() { var c = latest.cam, L = latest.t.slice(); L.sort(function (a, b) { return km(c, [a[3], a[4]]) - km(c, [b[3], b[4]]); }); return L; }
    function go(a, o, zz) { cx = mx(o); cy = my(a); if (zz && z < zz) z = zz; dirty = true; }
    function fit() { cx = (FIT[0] + FIT[1]) / 2; cy = (FIT[2] + FIT[3]) / 2; z = Math.max(5, Math.min(13, Math.log(Math.min((W * 0.88) / (FIT[1] - FIT[0]), (H * 0.8) / (FIT[3] - FIT[2])) / 256) / Math.LN2)); dirty = true; }
    function zoom(d, x, y) { if (x === undefined) { x = W / 2; y = H / 2; } var a = cx + (x - W / 2) / sc(), b = cy + (y - H / 2) / sc(); z = Math.max(5, Math.min(18, z + d)); cx = a - (x - W / 2) / sc(); cy = b - (y - H / 2) / sc(); dirty = true; }
    function setStation(i) { if (station !== i) { station = i; ping(); } }
    function pickTrain(t, center) { sel = key(t); view = 'train'; setStation(-1); if (center) go(t[3], t[4], 12); panel(true); dirty = true; }
    function pickStation(i, center) { sel = null; follow = false; view = 'station'; setStation(i); if (center) go(R.s[i][1], R.s[i][2], 12); upd(); panel(true); dirty = true; }
    // a tile is only loaded while it is in view, eight at a time; the least recently used ones go first
    function tile(Z, x, y, load) {
      var k = Z + '/' + x + '/' + y, t = tiles[k]; if (t && t.bad && Date.now() - t.bad > 15000) { delete tiles[k]; count--; t = null; }
      if (!t) { if (!load || loading >= 8) { if (load) more = true; return null; } t = new Image(); tiles[k] = t; count++; loading++; t.onload = function () { loading--; t.ok = true; tilesNew = true; }; t.onerror = function () { loading--; t.bad = Date.now(); tilesNew = true; }; t.src = 'https://cyberjapandata.gsi.go.jp/xyz/pale/' + k + '.png'; }
      t.used = stamp; return t.ok ? t : null;
    }
    var more = false, tilesNew = false;
    function sweep() { if (count <= 200) return; Object.keys(tiles).filter(function (k) { return tiles[k].used < stamp && (tiles[k].ok || tiles[k].bad); }).sort(function (a, b) { return tiles[a].used - tiles[b].used; }).slice(0, count - 150).forEach(function (k) { delete tiles[k]; count--; }); }
    function dot(x, y, r, f, s, w) { g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.fillStyle = f; g.fill(); if (w) { g.lineWidth = w; g.strokeStyle = s; g.stroke(); } }
    function label(t, x, y, u) { g.font = 'bold ' + Math.round(u * 1.05) + 'px Arial, sans-serif'; g.lineJoin = 'round'; g.lineWidth = u * 0.32; g.strokeStyle = C.halo; g.strokeText(t, x, y); g.fillStyle = C.ink; g.fillText(t, x, y); }
    var U = 14;
    // lower canvas: map, line, stations, names. Only drawn again when the view or a tile changes
    function paint() {
      var u = U; g = gb; stamp++; more = false; g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.fillStyle = dark ? '#ffffff' : C.bg; g.fillRect(0, 0, W, H);
      var Z = Math.max(5, Math.min(18, Math.round(z))), n = Math.pow(2, Z), s = sc() / n, x0 = cx * n - W / 2 / s, y0 = cy * n - H / 2 / s, x, y, i, t, q, S = sc(), ox = W / 2 - cx * S, oy = H / 2 - cy * S;
      for (x = Math.floor(x0); x <= x0 + W / s; x++) for (y = Math.floor(y0); y <= y0 + H / s; y++) {
        if (x < 0 || y < 0 || x >= n || y >= n) continue; var X = (x - x0) * s, Y = (y - y0) * s; t = tile(Z, x, y, true); if (t) { g.drawImage(t, X, Y, s + 0.6, s + 0.6); continue; }
        for (i = 1; i < 4 && Z - i >= 5; i++) { var f = Math.pow(2, i), px_ = Math.floor(x / f), py_ = Math.floor(y / f); t = tile(Z - i, px_, py_, false); if (t) { g.drawImage(t, (x - px_ * f) * 256 / f, (y - py_ * f) * 256 / f, 256 / f, 256 / f, X, Y, s + 0.6, s + 0.6); break; } }
      }
      if (dark) {
        var M = modes(); if (M.difference && M.lighter) { g.globalCompositeOperation = 'difference'; g.fillStyle = '#ffffff'; g.fillRect(0, 0, W, H); if (M.color) { g.globalCompositeOperation = 'color'; g.fillStyle = '#5f86ad'; g.fillRect(0, 0, W, H); } g.globalCompositeOperation = 'lighter'; g.fillStyle = C.bg; g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'source-over'; g.fillStyle = 'rgba(8,14,20,0.25)'; g.fillRect(0, 0, W, H); }
        else { g.fillStyle = 'rgba(8,14,20,0.80)'; g.fillRect(0, 0, W, H); }
      }
      var L = LINE[Math.max(0, Math.min(LINE.length - 1, Math.floor((z - 5) / 2)))], on = false, ax = 0, ay = 0, bx, by, m = u; g.beginPath();
      for (i = 0; i < L.length; i += 2) { bx = L[i] * S + ox; by = L[i + 1] * S + oy; if (i) { if (Math.max(ax, bx) < -m || Math.min(ax, bx) > W + m || Math.max(ay, by) < -m || Math.min(ay, by) > H + m) on = false; else { if (!on) g.moveTo(ax, ay); g.lineTo(bx, by); on = true; } } ax = bx; ay = by; }
      g.lineJoin = 'round'; g.lineWidth = u * 0.5; g.strokeStyle = C.rim; g.stroke(); g.lineWidth = u * 0.25; g.strokeStyle = C.line; g.stroke();
      for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); if (q[0] < -99 || q[1] < -99 || q[0] > W + 99 || q[1] > H + 99) continue; var sl = station === i; dot(q[0], q[1], u * (sl ? 0.62 : 0.42), sl ? C.stR : C.st, sl ? C.st : C.stR, u * 0.16); }
      base = [cx, cy]; sweep();
    }
    // upper canvas: camera and trains, drawn again with every message of the module
    function paintLive() {
      var u = U; g = gt; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); ring.style.display = 'none'; if (latest) trains(u); names(u); }
    function trains(u) {
      var i, t, q;
      q = px(latest.cam[0], latest.cam[1]); var r = latest.r / 40075016.7 / Math.cos(latest.cam[0] * Math.PI / 180) * sc(); if (r < 6 * (W + H)) { g.beginPath(); g.arc(q[0], q[1], r, 0, 6.2832); g.fillStyle = C.area; g.fill(); g.lineWidth = u * 0.12; g.strokeStyle = C.grn; g.stroke(); } dot(q[0], q[1], u * 0.5, C.grn, C.halo, u * 0.18);
      var order = latest.t.slice().sort(function (a, b) { return (a[1] === DY) - (b[1] === DY); });      // Doctor Yellow lies on top, larger, yellow and with its name
      for (i = 0; i < order.length; i++) { t = order[i]; q = px(t[3], t[4]); if (q[0] < -30 || q[1] < -30 || q[0] > W + 30 || q[1] > H + 30) continue; var dy = t[1] === DY, o2 = key(t) === sel, rr = u * (o2 ? 0.75 : 0.5) * (dy ? 1.35 : 1); g.save(); g.translate(q[0], q[1]); g.rotate(t[5] * Math.PI / 180); g.beginPath(); g.moveTo(0, -rr * 2); g.lineTo(rr * 0.75, -rr * 0.6); g.lineTo(-rr * 0.75, -rr * 0.6); g.fillStyle = dy ? C.tcol[DY] : C.col[t[0]]; if (dy) { g.lineWidth = u * 0.4; g.lineJoin = 'round'; g.strokeStyle = '#1b4fa0'; g.stroke(); } g.fill(); g.restore(); dot(q[0], q[1], rr, dy ? C.tcol[DY] : C.col[t[0]], dy ? '#1b4fa0' : t[7] ? C.ink : C.halo, u * (dy || t[7] ? 0.24 : 0.14)); if (dy) { ring.style.left = q[0].toFixed(1) + 'px'; ring.style.top = q[1].toFixed(1) + 'px'; ring.style.display = 'block'; } if (dy) label(TYPE[DY], Math.max(4, Math.min(W - u * 8, q[0] + rr * 2.2)), q[1] + u * 1.9, u * 1.1); }
    }
    function names(u) {
      var used = [], rank = [0, 34, 16, 12, 27, 21, 33, 15, 2, 19, 23, 30, 7, 9, 17, 3, 14, 10, 5, 4, 1, 6, 18, 8, 11, 13, 20, 29, 22, 28, 24, 32, 31, 25, 26]; if (station >= 0) rank.unshift(station);
      rank.forEach(function (i) { var q = px(R.s[i][1], R.s[i][2]), w = R.s[i][0].length * u * 0.62, b = [q[0] + u * 0.8, q[1] - u * 1.9, w, u * 1.3]; if (q[0] < 0 || q[1] < 0 || q[0] > W || q[1] > H) return; if (b[0] + w > W) b[0] = q[0] - u * 0.8 - w; for (var k = 0; k < used.length; k++) { var c = used[k]; if (b[0] < c[0] + c[2] && c[0] < b[0] + b[2] && b[1] < c[1] + c[3] && c[1] < b[1] + b[3]) return; } used.push(b); label(name(i), b[0], q[1] - u * 0.8, u); });
    }
    var base = [0, 0];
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
          if (rows[i]) { body.replaceChild(n, rows[i].e); } else body.appendChild(n); rows[i] = e;
        }
        q.t.forEach(function (v, j) { put(e, j, v); }); if (e.c !== q.c) { e.c = q.c; if (e.d) e.d.style.background = q.c; else e.e.style.color = q.c; }
        if (q.k === 'row' && !!q.f !== !!e.f) e.e.classList.toggle('tkd-tap', !!q.f); e.f = q.f || null;
      }
      while (rows.length > spec.length) body.removeChild(rows.pop().e); if (top !== null) body.scrollTop = top;
    }
    function row(p, color, big, small, right, rs, f) { spec.push({ k: 'row', t: [big, small, right, rs || ''], c: color, f: f || null }); }
    function where(t) { return t[9] >= 0 ? T.at + name(t[9]) : t[6] + ' km/h' + (t[10] >= 0 ? ', ' + name(t[10]) + ' ' + wait(t[11]) : '') + (t[8] ? ', ' + T.tun : ''); }
    function trainRow(t) { var d = km(latest.cam, [t[3], t[4]]); row(body, t[1] === DY ? C.tcol[DY] : C.col[t[0]], TYPE[t[1]] + ' ' + T.to + name(t[12]), where(t), (d < 10 ? d.toFixed(1) : Math.round(d)) + ' km', t[7] ? T.shown : '', function () { pickTrain(t, true); }); }
    function panel(force) {
      var s = view + station + sel + lang + dark; banner(); spec = []; build(); show(force && s !== sig ? 0 : null); sig = s;
    }
    function build() {
      if (view === 'stations') { R.s.forEach(function (s, i) { row(body, C.ink, name(i), T.board, latest ? Math.round(km(latest.cam, [s[1], s[2]])) + ' km' : '', '', function () { pickStation(i, true); }); }); return; }
      if (view === 'station') {
        text('tkd-h1', name(station)); text('tkd-sub', T.board + (clock(0) ? ' \u00b7 ' + T.local + ' ' + clock(0) : '')); if (!latest || latest.s !== station) return;
        [0, 1].forEach(function (d) { var L = latest.b.filter(function (x) { return x[0] === d && !x[5] && !x[6]; }), E = latest.b.filter(function (x) { return x[0] === d && !x[5] && x[6]; }), P = latest.b.filter(function (x) { return x[0] === d && x[5] && x[1] !== DY; }), Y = latest.b.filter(function (x) { return x[0] === d && x[5] && x[1] === DY; }); if (!L.length && !E.length) return; text('tkd-h2', d ? T.toT : T.toO, C.col[d]);
          L.concat(E).slice(0, 5).forEach(function (x) { var at = x[3] <= 0; row(body, C.tcol[x[1]], TYPE[x[1]] + ' ' + T.to + name(x[2]), x[6] ? T.term : at ? T.stand : T.arr + ' ' + clock(x[3]), x[6] ? wait(x[3]) : at ? T.dep + ' ' + wait(x[4]) : wait(x[3]), x[6] ? '' : T.dep + ' ' + clock(x[4])); });
          if (P.length) text('tkd-pass', TYPE[P[0][1]] + ' ' + T.pass + ', ' + wait(Math.max(0, P[0][3]))); if (Y.length) row(body, C.tcol[DY], TYPE[DY] + ' ' + T.to + name(Y[0][2]), T.pass, wait(Math.max(0, Y[0][3])), clock(Y[0][3])); });
        return;
      }
      if (!latest) { text('tkd-empty', T.pick); return; }
      if (view === 'train') { var t = train(); if (t) { text('tkd-h1', TYPE[t[1]] + ' ' + T.to + name(t[12]), t[1] === DY ? '' : C.col[t[0]]); text('tkd-sub', where(t) + (t[7] ? ' \u00b7 ' + T.shown : '')); if (t[1] === DY) { text('tkd-pic', ''); text('tkd-luck', T.dyLuck); text('tkd-num', seenN ? T.dyNum + seenN : T.dyNone); } } else { sel = null; follow = false; view = 'trains'; upd(); } }
      if (view === 'trains') { var Q = sorted().filter(function (t) { return t[1] === DY; }); if (Q.length) { text('tkd-h2', T.dyRun); Q.forEach(trainRow); } }
      text('tkd-h2', T.near); sorted().filter(function (t) { return t[1] !== DY || view !== 'trains'; }).slice(0, 14).forEach(trainRow);
    }
    function upd() { ttl.textContent = T.app; bF.textContent = T.fol; bC.textContent = T.cam; bA.textContent = T.all; bT.textContent = T.trains; bS.textContent = T.stations; bL.textContent = T.lang; bN.textContent = T[mode]; att.textContent = T.attr.replace(' \u00b7', (dark ? T.edit : '') + ' \u00b7'); live = true; bF.classList.toggle('on', follow); bT.classList.toggle('on', view === 'trains' || view === 'train'); bS.classList.toggle('on', view === 'stations' || view === 'station'); }
    function size() { var w = root.clientWidth, h = root.clientHeight; if (!w || !h) return; root.classList.toggle('tkd-wide', w > h * 1.1); root.style.fontSize = Math.max(11, Math.min(w, h) / (w > h * 1.1 ? 52 : 46)).toFixed(1) + 'px'; var a = map.clientWidth, b = map.clientHeight; if (a !== W || b !== H) { W = a; H = b; cb.width = cv.width = a; cb.height = cv.height = b; U = Math.max(11, Math.min(w, h) / 48); dirty = true; if (!fitted) { fitted = true; fit(); } } }
    function pos(e) { var r = map.getBoundingClientRect(); return [(e.clientX - r.left) * (r.width ? W / r.width : 1), (e.clientY - r.top) * (r.height ? H / r.height : 1)]; }
    function tap(p) { var b = null, m = U * 1.7, i, q, d; if (latest) for (i = 0; i < latest.t.length; i++) { q = px(latest.t[i][3], latest.t[i][4]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < m) { m = d; b = latest.t[i]; } } var c = -1, mc = U * 2; for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < mc) { mc = d; c = i; } } if (c >= 0 && (!b || mc <= m + U * 0.6)) pickStation(c, false); else if (b) pickTrain(b, false); upd(); }
    cv.addEventListener('mousedown', function (e) { var p = pos(e); drag = [p[0], p[1], cx, cy, false]; });
    function move(e) { if (!drag) return; if (e.buttons === 0) { drag = null; return; } var p = pos(e), x = p[0] - drag[0], y = p[1] - drag[1]; if (!drag[4] && Math.abs(x) + Math.abs(y) > U * 0.5) { drag[4] = true; follow = false; upd(); } if (drag[4]) { cx = drag[2] - x / sc(); cy = drag[3] - y / sc(); pan = true; } }
    function up(e) { var d = drag; drag = null; if (pan) dirty = true; if (d && !d[4] && e.target === cv) tap(pos(e)); }
    window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
    cv.addEventListener('wheel', function (e) { e.preventDefault(); var p = pos(e); zoom(e.deltaY < 0 ? 0.5 : -0.5, p[0], p[1]); });
    upd(); var sized = 0;
    this.frame = function () {
      if (!open) return; var n = Date.now(); if (n - sized > 300) { sized = n; size(); theme(false); var ok = latest && n - latestAt < 5000, st = ok ? T.live : latest ? T.lost : T.wait; if (stat.textContent !== st) stat.textContent = st; stat.classList.toggle('bad', !ok); }
      if (latestAt !== seen) { seen = latestAt; var t = train(); if (follow && t && !drag) { var a = mx(t[4]), b = my(t[3]); if ((Math.abs(a - base[0]) + Math.abs(b - base[1])) * sc() > 1) { cx = a; cy = b; dirty = true; } } panel(false); live = true; }
      if (!W) return;
      if (tilesNew && n - painted > 150) { tilesNew = false; dirty = true; }
      if (pan && !dirty) { if (n - painted > 140) dirty = true; else { var s = sc(); lay.style.transform = 'translate(' + ((base[0] - cx) * s).toFixed(1) + 'px,' + ((base[1] - cy) * s).toFixed(1) + 'px)'; shifted = true; pan = false; late = true; } }
      if (late && !pan && !dirty && n - painted > 140) dirty = true;
      if (dirty) { dirty = pan = late = false; painted = n; paint(); live = true; if (shifted) { shifted = false; lay.style.transform = 'none'; } }
      if (live && !late) { live = false; paintLive(); }
    }; var shifted = false, late = false;
    this.close = function () { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); station = -1; };
    theme(true); upd(); panel(true); self.pickStation = pickStation; self.pickTrain = pickTrain;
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
