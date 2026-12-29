/* Shinkansen Live Map - EFB app for Microsoft Flight Simulator 2024. Classic script, uses the globals EFB_API and msfssdk of the EFB.
   Track data (c) OpenStreetMap contributors (ODbL). Map tiles: Geospatial Information Authority of Japan (GSI). */
(function () {
  'use strict';
  var ID = 'ShinkansenMap', ROOT = 'coui://html_ui/efb_ui/efb_apps/' + ID + '/', VERSION = '1.0.0';
  var R = /*STRECKE*/;
  var TYPE = ['Nozomi', 'Hikari', 'Hikari', 'Hikari', 'Kodama'], TCOL = ['#b8860b', '#c0392b', '#c0392b', '#c0392b', '#1f6fb2'], COL = ['#0b5cad', '#c2410c'], INK = '#17242e', GRN = '#0f7b4f';
  var TX = {
    en: { app: 'Shinkansen Live Map', lang: 'DE', wait: 'Waiting for the trains. Start a flight first.', live: 'Live, trains appear around your camera', lost: 'No new data. Is the simulator paused?', all: 'Whole line', cam: 'My camera', fol: 'Follow', near: 'Trains near you', stations: 'Stations', trains: 'Trains', to: 'to ', in: 'in ', now: 'now', min: ' min', h: ' h ', at: 'standing at ', next: 'next stop ', end: 'arriving', tun: 'in a tunnel', shown: 'in the sim', dep: 'departs', arr: 'arrives', board: 'Next trains', none: 'No train in the next hours', pass: 'passes without stopping', term: 'ends here', local: 'Simulator time', pick: 'Tap a station or a train', toO: 'Towards Okayama', toT: 'Towards Tokyo', stand: 'at the platform', attr: 'Map: GSI Japan \u00b7 Track: \u00a9 OpenStreetMap contributors' },
    de: { app: 'Shinkansen Live-Karte', lang: 'EN', wait: 'Warte auf die Z\u00fcge. Starte zuerst einen Flug.', live: 'Live, Z\u00fcge erscheinen rund um deine Kamera', lost: 'Keine neuen Daten. Ist der Simulator pausiert?', all: 'Ganze Strecke', cam: 'Meine Kamera', fol: 'Verfolgen', near: 'Z\u00fcge in deiner N\u00e4he', stations: 'Bahnh\u00f6fe', trains: 'Z\u00fcge', to: 'nach ', in: 'in ', now: 'jetzt', min: ' min', h: ' h ', at: 'h\u00e4lt in ', next: 'n\u00e4chster Halt ', end: 'Ankunft', tun: 'im Tunnel', shown: 'im Simulator', dep: 'Abfahrt', arr: 'Ankunft', board: 'N\u00e4chste Z\u00fcge', none: 'Kein Zug in den n\u00e4chsten Stunden', pass: 'f\u00e4hrt ohne Halt durch', term: 'endet hier', local: 'Simulatorzeit', pick: 'Tippe einen Bahnhof oder einen Zug an', toO: 'Richtung Okayama', toT: 'Richtung Tokio', stand: 'am Bahnsteig', attr: 'Karte: GSI Japan \u00b7 Strecke: \u00a9 OpenStreetMap-Mitwirkende' }
  };
  function mx(o) { return (o + 180) / 360; }
  function my(a) { return 0.5 - Math.log(Math.tan(Math.PI / 4 + a * Math.PI / 360)) / 2 / Math.PI; }
  function km(a, b) { var k = Math.PI / 180, x = (b[1] - a[1]) * Math.cos((a[0] + b[0]) / 2 * k), y = b[0] - a[0]; return Math.sqrt(x * x + y * y) * 111.195; }
  function el(tag, cls, text, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; if (parent) parent.appendChild(e); return e; }
  function clear(e) { while (e.firstChild) e.removeChild(e.firstChild); }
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
    var T = TX[lang], W = 0, H = 0, z = 7, cx = 0, cy = 0, sel = null, follow = false, view = 'trains', fitted = false, dirty = true, seen = 0, tiles = {}, order = [], drag = null, sig = '';
    clear(root); root.className = 'tkd';
    var map = el('div', 'tkd-map', null, root), cv = el('canvas', 'tkd-cv', null, map), g = cv.getContext('2d'), ctl = el('div', 'tkd-ctl', null, map), att = el('div', 'tkd-att', '', map);
    var side = el('div', 'tkd-side', null, root), head = el('div', 'tkd-head', null, side), ttl = el('div', 'tkd-title', '', head), stat = el('div', 'tkd-stat', '', head), tabs = el('div', 'tkd-tabs', null, side), body = el('div', 'tkd-body', null, side);
    function btn(p, cls, f) { var b = el('div', 'tkd-btn ' + cls, '', p); b.addEventListener('click', function (e) { e.stopPropagation(); f(); }); return b; }
    var bF = btn(ctl, '', function () { if (!follow && !sel && latest && latest.t.length) pickTrain(sorted()[0], true); follow = !follow && !!sel; upd(); });
    var bC = btn(ctl, '', function () { follow = false; if (latest) go(latest.cam[0], latest.cam[1], 11); upd(); }), bA = btn(ctl, '', function () { follow = false; fit(); upd(); });
    var bP = btn(ctl, 'tkd-sq', function () { zoom(1); }), bM = btn(ctl, 'tkd-sq', function () { zoom(-1); }); bP.textContent = '+'; bM.textContent = '\u2212';
    var bT = btn(tabs, 'tkd-tab', function () { view = 'trains'; setStation(-1); panel(true); }), bS = btn(tabs, 'tkd-tab', function () { view = 'stations'; setStation(-1); panel(true); }), bL = btn(tabs, 'tkd-tab tkd-lang', function () { lang = lang === 'en' ? 'de' : 'en'; T = TX[lang]; try { if (typeof SetStoredData === 'function') SetStoredData('N700S_EFB_LANG', lang); } catch (e) { /* not kept */ } upd(); panel(true); });
    function sc() { return 256 * Math.pow(2, z); }
    function px(a, o) { return [(mx(o) - cx) * sc() + W / 2, (my(a) - cy) * sc() + H / 2]; }
    function key(t) { return t[0] + ':' + t[2]; }
    function name(i) { return i < 0 ? '' : (lang === 'de' && R.s[i][0] === 'Tokyo') ? 'Tokio' : R.s[i][0]; }
    function wait(s) { if (s < 30) return T.now; var m = Math.round(s / 60); if (m < 1) m = 1; return T.in + (m < 60 ? m + T.min : Math.floor(m / 60) + T.h + two(m % 60) + T.min); }
    function clock(s) { var t = 0; try { t = SimVar.GetSimVarValue('E:LOCAL TIME', 'seconds'); } catch (e) { return ''; } if (typeof t !== 'number' || !isFinite(t)) return ''; var m = Math.floor((((t + s) % 86400) + 86400) % 86400 / 60); return two(Math.floor(m / 60)) + ':' + two(m % 60); }
    function train() { if (!sel || !latest) return null; for (var i = 0; i < latest.t.length; i++) if (key(latest.t[i]) === sel) return latest.t[i]; return null; }
    function sorted() { var c = latest.cam, L = latest.t.slice(); L.sort(function (a, b) { return km(c, [a[3], a[4]]) - km(c, [b[3], b[4]]); }); return L; }
    function go(a, o, zz) { cx = mx(o); cy = my(a); if (zz && z < zz) z = zz; dirty = true; }
    function fit() { var a = 9, b = -9, c = 9, d = -9; R.p.forEach(function (p) { var x = mx(p[1]), y = my(p[0]); a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); }); cx = (a + b) / 2; cy = (c + d) / 2; z = Math.max(5, Math.min(13, Math.log(Math.min((W * 0.88) / (b - a), (H * 0.8) / (d - c)) / 256) / Math.LN2)); dirty = true; }
    function zoom(d, x, y) { if (x === undefined) { x = W / 2; y = H / 2; } var a = cx + (x - W / 2) / sc(), b = cy + (y - H / 2) / sc(); z = Math.max(5, Math.min(18, z + d)); cx = a - (x - W / 2) / sc(); cy = b - (y - H / 2) / sc(); dirty = true; }
    function setStation(i) { if (station !== i) { station = i; ping(); } }
    function pickTrain(t, center) { sel = key(t); view = 'train'; setStation(-1); if (center) go(t[3], t[4], 12); panel(true); dirty = true; }
    function pickStation(i, center) { sel = null; follow = false; view = 'station'; setStation(i); if (center) go(R.s[i][1], R.s[i][2], 12); upd(); panel(true); dirty = true; }
    function tile(Z, x, y) { var k = Z + '/' + x + '/' + y, t = tiles[k]; if (!t) { t = new Image(); t.onload = function () { t.ok = true; dirty = true; }; t.src = 'https://cyberjapandata.gsi.go.jp/xyz/pale/' + k + '.png'; tiles[k] = t; order.push(k); if (order.length > 260) { var o = order.shift(); tiles[o].onload = null; delete tiles[o]; } } return t; }
    function dot(x, y, r, f, s, w) { g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.fillStyle = f; g.fill(); if (w) { g.lineWidth = w; g.strokeStyle = s; g.stroke(); } }
    function label(t, x, y, u) { g.font = 'bold ' + Math.round(u * 1.05) + 'px Arial, sans-serif'; g.lineJoin = 'round'; g.lineWidth = u * 0.32; g.strokeStyle = '#ffffff'; g.strokeText(t, x, y); g.fillStyle = INK; g.fillText(t, x, y); }
    var U = 14;
    function paint() {
      var u = U; g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#e9eef1'; g.fillRect(0, 0, W, H);
      var Z = Math.max(5, Math.min(18, Math.round(z))), n = Math.pow(2, Z), s = sc() / n, x0 = cx * n - W / 2 / s, y0 = cy * n - H / 2 / s, x, y, i, t, q;
      for (x = Math.floor(x0); x <= x0 + W / s; x++) for (y = Math.floor(y0); y <= y0 + H / s; y++) { if (x < 0 || y < 0 || x >= n || y >= n) continue; t = tile(Z, x, y); if (t.ok) g.drawImage(t, (x - x0) * s, (y - y0) * s, s + 0.6, s + 0.6); }
      [[0.5, '#ffffff'], [0.25, '#33434f']].forEach(function (k) { g.beginPath(); R.p.forEach(function (p, i) { var q = px(p[0], p[1]); if (i) g.lineTo(q[0], q[1]); else g.moveTo(q[0], q[1]); }); g.lineWidth = u * k[0]; g.strokeStyle = k[1]; g.lineJoin = 'round'; g.stroke(); });
      if (latest) { q = px(latest.cam[0], latest.cam[1]); var r = latest.r / 40075016.7 / Math.cos(latest.cam[0] * Math.PI / 180) * sc(); g.beginPath(); g.arc(q[0], q[1], r, 0, 6.2832); g.fillStyle = 'rgba(15,123,79,0.08)'; g.fill(); g.lineWidth = u * 0.12; g.strokeStyle = GRN; g.stroke(); dot(q[0], q[1], u * 0.5, GRN, '#ffffff', u * 0.18); }
      var used = [];
      for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); if (q[0] < -99 || q[1] < -99 || q[0] > W + 99 || q[1] > H + 99) continue; var on = station === i; dot(q[0], q[1], u * (on ? 0.62 : 0.42), on ? INK : '#ffffff', on ? '#ffffff' : INK, u * 0.16); }
      if (latest) for (i = 0; i < latest.t.length; i++) { t = latest.t[i]; q = px(t[3], t[4]); if (q[0] < -30 || q[1] < -30 || q[0] > W + 30 || q[1] > H + 30) continue; var o2 = key(t) === sel, rr = u * (o2 ? 0.75 : 0.5); g.save(); g.translate(q[0], q[1]); g.rotate(t[5] * Math.PI / 180); g.beginPath(); g.moveTo(0, -rr * 2); g.lineTo(rr * 0.75, -rr * 0.6); g.lineTo(-rr * 0.75, -rr * 0.6); g.fillStyle = COL[t[0]]; g.fill(); g.restore(); dot(q[0], q[1], rr, COL[t[0]], t[7] ? INK : '#ffffff', u * (t[7] ? 0.24 : 0.14)); }
      var rank = [0, 16, 12, 21, 15, 2, 19, 7, 9, 17, 3, 14, 10, 5, 4, 1, 6, 18, 8, 11, 13, 20]; if (station >= 0) rank.unshift(station);
      rank.forEach(function (i) { var q = px(R.s[i][1], R.s[i][2]), w = R.s[i][0].length * u * 0.62, b = [q[0] + u * 0.8, q[1] - u * 1.9, w, u * 1.3]; if (q[0] < 0 || q[1] < 0 || q[0] > W || q[1] > H) return; if (b[0] + w > W) b[0] = q[0] - u * 0.8 - w; for (var k = 0; k < used.length; k++) { var c = used[k]; if (b[0] < c[0] + c[2] && c[0] < b[0] + b[2] && b[1] < c[1] + c[3] && c[1] < b[1] + b[3]) return; } used.push(b); label(name(i), b[0], q[1] - u * 0.8, u); });
    }
    function row(p, color, big, small, right, rs, f) { var r = el('div', 'tkd-row' + (f ? ' tkd-tap' : ''), null, p), d = el('div', 'tkd-dot', null, r); d.style.background = color; var m = el('div', 'tkd-mid', null, r); el('div', 'tkd-big', big, m); el('div', 'tkd-small', small, m); var e = el('div', 'tkd-right', null, r); el('div', 'tkd-big', right, e); el('div', 'tkd-small', rs || '', e); if (f) r.addEventListener('click', f); return r; }
    function where(t) { return t[9] >= 0 ? T.at + name(t[9]) : t[6] + ' km/h' + (t[10] >= 0 ? ', ' + name(t[10]) + ' ' + wait(t[11]) : '') + (t[8] ? ', ' + T.tun : ''); }
    function trainRow(t) { var d = km(latest.cam, [t[3], t[4]]); row(body, COL[t[0]], TYPE[t[1]] + ' ' + T.to + name(t[12]), where(t), (d < 10 ? d.toFixed(1) : Math.round(d)) + ' km', t[7] ? T.shown : '', function () { pickTrain(t, true); }); }
    function panel(force) {
      var top = force ? 0 : body.scrollTop, s = JSON.stringify([view, station, sel, lang, latest && latest.t, latest && latest.b, clock(0)]); if (!force && s === sig) return; sig = s; clear(body);
      if (view === 'stations') { R.s.forEach(function (s, i) { row(body, INK, name(i), T.board, latest ? Math.round(km(latest.cam, [s[1], s[2]])) + ' km' : '', '', function () { pickStation(i, true); }); }); body.scrollTop = top; return; }
      if (view === 'station') {
        el('div', 'tkd-h1', name(station), body); el('div', 'tkd-sub', T.board + (clock(0) ? ' \u00b7 ' + T.local + ' ' + clock(0) : ''), body); if (!latest || latest.s !== station) return;
        [0, 1].forEach(function (d) { var L = latest.b.filter(function (x) { return x[0] === d && !x[5] && !x[6]; }), E = latest.b.filter(function (x) { return x[0] === d && !x[5] && x[6]; }), P = latest.b.filter(function (x) { return x[0] === d && x[5]; }); if (!L.length && !E.length) return; el('div', 'tkd-h2', d ? T.toT : T.toO, body).style.color = COL[d];
          L.concat(E).slice(0, 5).forEach(function (x) { var at = x[3] <= 0; row(body, TCOL[x[1]], TYPE[x[1]] + ' ' + T.to + name(x[2]), x[6] ? T.term : at ? T.stand : T.arr + ' ' + clock(x[3]), x[6] ? wait(x[3]) : at ? T.dep + ' ' + wait(x[4]) : wait(x[3]), x[6] ? '' : T.dep + ' ' + clock(x[4])); });
          if (P.length) el('div', 'tkd-pass', TYPE[P[0][1]] + ' ' + T.pass + ', ' + wait(Math.max(0, P[0][3])), body); });
        body.scrollTop = top; return;
      }
      if (!latest) { el('div', 'tkd-empty', T.pick, body); return; }
      if (view === 'train') { var t = train(); if (t) { el('div', 'tkd-h1', TYPE[t[1]] + ' ' + T.to + name(t[12]), body).style.color = COL[t[0]]; el('div', 'tkd-sub', where(t) + (t[7] ? ' \u00b7 ' + T.shown : ''), body); } else { sel = null; follow = false; view = 'trains'; upd(); } }
      el('div', 'tkd-h2', T.near, body); sorted().slice(0, 14).forEach(trainRow); body.scrollTop = top;
    }
    function upd() { ttl.textContent = T.app; bF.textContent = T.fol; bC.textContent = T.cam; bA.textContent = T.all; bT.textContent = T.trains; bS.textContent = T.stations; bL.textContent = T.lang; att.textContent = T.attr; bF.classList.toggle('on', follow); bT.classList.toggle('on', view === 'trains' || view === 'train'); bS.classList.toggle('on', view === 'stations' || view === 'station'); }
    function size() { var w = root.clientWidth, h = root.clientHeight; if (!w || !h) return; root.classList.toggle('tkd-wide', w > h * 1.1); root.style.fontSize = Math.max(11, Math.min(w, h) / (w > h * 1.1 ? 52 : 46)).toFixed(1) + 'px'; var a = map.clientWidth, b = map.clientHeight; if (a !== W || b !== H) { W = a; H = b; cv.width = a; cv.height = b; U = Math.max(11, Math.min(w, h) / 48); dirty = true; if (!fitted) { fitted = true; fit(); } } }
    function pos(e) { var r = cv.getBoundingClientRect(); return [(e.clientX - r.left) * (r.width ? W / r.width : 1), (e.clientY - r.top) * (r.height ? H / r.height : 1)]; }
    function tap(p) { var b = null, m = U * 1.7, i, q, d; if (latest) for (i = 0; i < latest.t.length; i++) { q = px(latest.t[i][3], latest.t[i][4]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < m) { m = d; b = latest.t[i]; } } var c = -1, mc = U * 2; for (i = 0; i < R.s.length; i++) { q = px(R.s[i][1], R.s[i][2]); d = Math.sqrt(Math.pow(q[0] - p[0], 2) + Math.pow(q[1] - p[1], 2)); if (d < mc) { mc = d; c = i; } } if (c >= 0 && (!b || mc <= m + U * 0.6)) pickStation(c, false); else if (b) pickTrain(b, false); upd(); }
    cv.addEventListener('mousedown', function (e) { var p = pos(e); drag = [p[0], p[1], cx, cy, false]; });
    function move(e) { if (!drag) return; if (e.buttons === 0) { drag = null; return; } var p = pos(e), x = p[0] - drag[0], y = p[1] - drag[1]; if (!drag[4] && Math.abs(x) + Math.abs(y) > U * 0.5) { drag[4] = true; follow = false; upd(); } if (drag[4]) { cx = drag[2] - x / sc(); cy = drag[3] - y / sc(); dirty = true; } }
    function up(e) { var d = drag; drag = null; if (d && !d[4] && e.target === cv) tap(pos(e)); }
    window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
    cv.addEventListener('wheel', function (e) { e.preventDefault(); var p = pos(e); zoom(e.deltaY < 0 ? 0.5 : -0.5, p[0], p[1]); });
    upd(); var sized = 0;
    this.frame = function () {
      var n = Date.now(); if (n - sized > 300) { sized = n; size(); var ok = latest && n - latestAt < 5000; stat.textContent = ok ? T.live : latest ? T.lost : T.wait; stat.classList.toggle('bad', !ok); }
      if (latestAt !== seen) { seen = latestAt; var t = train(); if (follow && t) { cx = mx(t[4]); cy = my(t[3]); } panel(false); upd(); dirty = true; }
      if (dirty && W) { dirty = false; paint(); }
    };
    this.close = function () { window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); station = -1; };
    panel(true); self.pickStation = pickStation; self.pickTrain = pickTrain;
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
