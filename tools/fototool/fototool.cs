// Shinkansen Fototool: stops all trains of the add-on for screenshots, lets them run on, places extra trains.
// Talks to the module through two text files in the work folder of the package, see drive/fototool.h. Tokaido and Sanyo line: module 0.8.0 or newer; Tohoku line: package 1.7.2 or newer (status line "strecken").
// C# 5, built by build.cmd with the compiler that every Windows has.
using System; using System.Collections.Generic; using System.Drawing; using System.Drawing.Drawing2D; using System.IO; using System.Reflection; using System.Runtime.InteropServices; using System.Text; using System.Threading; using System.Windows.Forms;
[assembly: AssemblyTitle("Shinkansen Fototool")] [assembly: AssemblyProduct("Shinkansen Fototool")] [assembly: AssemblyVersion("1.1.0.0")] [assembly: AssemblyFileVersion("1.1.0.0")]

class Folder { public string Path; public long Beat = -1; public long At = 0; public Dictionary<string, string> Last = new Dictionary<string, string>(); }

// the large button, drawn by hand: red stops, green lets the trains run on
class BigButton : Button {
    public bool Held; bool down;
    public BigButton() { SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer, true); }
    protected override void OnMouseDown(MouseEventArgs e) { down = true; Invalidate(); base.OnMouseDown(e); }
    protected override void OnMouseUp(MouseEventArgs e) { down = false; Invalidate(); base.OnMouseUp(e); }
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias; g.Clear(Parent.BackColor);
        Color c = !Enabled ? Color.FromArgb(170, 175, 182) : Held ? Color.FromArgb(0, 125, 70) : Color.FromArgb(190, 30, 30); if (down) c = Color.FromArgb(c.R * 8 / 10, c.G * 8 / 10, c.B * 8 / 10);
        int r = Height / 5, w = Width - 1, h = Height - 1;
        using (GraphicsPath p = new GraphicsPath()) using (Brush b = new SolidBrush(c)) { p.AddArc(0, 0, r, r, 180, 90); p.AddArc(w - r, 0, r, r, 270, 90); p.AddArc(w - r, h - r, r, r, 0, 90); p.AddArc(0, h - r, r, r, 90, 90); p.CloseFigure(); g.FillPath(b, p); }
        TextRenderer.DrawText(g, Text, Font, ClientRectangle, Color.White, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine);
        if (Focused && ShowFocusCues) ControlPaint.DrawFocusRectangle(g, Rectangle.Inflate(ClientRectangle, -4, -4));
    }
}

class Tool : Form {
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint vk);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindow(string cls, string title);
    [DllImport("kernel32.dll")] static extern ulong GetTickCount64();
    const string TITLE = "Shinkansen Fototool"; const int K_HALT = 1, K_ZUG = 2, K_WEG = 3;
    // names and the numbers of the module (TOOLTYPE in drive/fototool.h)
    static readonly string[][] NAMES = { new[] { "Nozomi", "Hikari", "Kodama", "Mizuho", "Sakura", "Tsubame", "Doctor Yellow" }, new[] { "Hayabusa (E5)", "Hayabusa (H5)", "Yamabiko", "Nasuno" } };
    static readonly int[][] CODES = { new[] { 0, 1, 2, 8, 9, 10, 3 }, new[] { 4, 5, 6, 7 } };
    static readonly string[][] DIRS = { new[] { "nach Hakata", "nach Tokio" }, new[] { "nach Omiya", "nach Tokio" } };
    readonly List<Folder> folders = new List<Folder>(); readonly List<string> cmds = new List<string>();
    long nr, beat, lastWrite = 0, lastScan = -1, started; bool dirty = false, connected = false, held = false, planOn = true; int extras = 0, lines = 0; string own = "";
    readonly bool[] keys = new bool[4];
    Label state, msg, hint; BigButton halt; ComboBox line, type, dir, place; Button zug, weg; CheckBox plan, top; System.Windows.Forms.Timer timer;

    static long Now() { return (long)GetTickCount64(); }
    static string Env(string n) { return Environment.GetEnvironmentVariable(n) ?? ""; }
    // folders called "work" that hold the log of the module
    static void Scan(string dir, int depth, List<string> res) {
        string[] sub; try { sub = Directory.GetDirectories(dir); } catch (Exception) { return; }
        foreach (string p in sub) { if (string.Equals(Path.GetFileName(p), "work", StringComparison.OrdinalIgnoreCase)) { if (File.Exists(p + "\\n700s.log")) res.Add(p); } else if (depth > 0) Scan(p, depth - 1, res); }
    }
    void FindFolders() {
        List<string> v = new List<string>();
        try { foreach (string p in Directory.GetDirectories(Env("LOCALAPPDATA") + "\\Packages", "Microsoft.Limitless_*")) Scan(p + "\\LocalState\\WASM", 2, v); } catch (Exception) { }      // Microsoft Store
        Scan(Env("APPDATA") + "\\Microsoft Flight Simulator 2024\\WASM", 2, v);                                                                                                               // Steam
        foreach (string p in v) if (!folders.Exists(x => x.Path == p)) { folders.Add(new Folder { Path = p }); dirty = true; }
    }
    void WriteAll() {
        StringBuilder t = new StringBuilder("N7T1 " + (++beat) + "\n"); foreach (string c in cmds) t.Append(c + "\n"); t.Append("ende\n"); byte[] b = Encoding.ASCII.GetBytes(t.ToString()); lastWrite = Now(); dirty = false;
        foreach (Folder f in folders) try { using (FileStream s = new FileStream(f.Path + "\\n700s_tool.txt", FileMode.Create, FileAccess.Write, FileShare.ReadWrite | FileShare.Delete)) s.Write(b, 0, b.Length); } catch (Exception) { dirty = true; }
    }
    void Send(string c) { own = ""; cmds.Add((++nr) + " " + c); if (cmds.Count > 8) cmds.RemoveAt(0); WriteAll(); }
    // Last keeps the last complete status, At the time it last changed
    static void ReadStatus(Folder f) {
        string t; try { using (FileStream s = new FileStream(f.Path + "\\n700s_status.txt", FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) using (StreamReader r = new StreamReader(s, Encoding.UTF8)) t = r.ReadToEnd(); } catch (Exception) { return; }
        if (!t.StartsWith("N7S1 ", StringComparison.Ordinal) || t.IndexOf("\nende", StringComparison.Ordinal) < 0) return;       // the module is just writing
        string[] l = t.Split('\n'); long x; if (!long.TryParse(l[0].Substring(5).Trim(), out x) || x == f.Beat) return; if (f.Beat != -1) f.At = Now(); f.Beat = x;      // the first one may be left over from an earlier flight
        f.Last = new Dictionary<string, string>(); foreach (string z in l) { int q = z.IndexOf('='); if (q > 0) f.Last[z.Substring(0, q)] = z.Substring(q + 1).TrimEnd('\r'); }
    }
    static void Put(Control c, string t) { if (c.Text != t) c.Text = t; }
    void Refresh_(string s, Color col, string m) {
        halt.Enabled = zug.Enabled = plan.Enabled = connected; weg.Enabled = connected && extras > 0; if (halt.Held != held) { halt.Held = held; halt.Invalidate(); } Put(halt, held ? "Weiterfahren" : "Alle Züge anhalten"); plan.Checked = planOn;
        if (state.ForeColor != col) state.ForeColor = col; Put(state, s); Put(msg, own != "" ? own : m);
    }
    void Tick() {
        long now = Now(); if (lastScan < 0 || now - lastScan > 5000) { lastScan = now; FindFolders(); } if (dirty || now - lastWrite > 2000) WriteAll();
        Dictionary<string, string> m = null; foreach (Folder f in folders) { ReadStatus(f); if (f.At != 0 && now - f.At < 4000) m = f.Last; }
        connected = m != null; string s, t = ""; Color c;
        if (connected) {
            Func<string, long> I = k => { string v; long n; return m.TryGetValue(k, out v) && long.TryParse(v, out n) ? n : 0; }; long done = I("fertig"); if (done >= nr || cmds.Count == 0) { held = I("halt") != 0; planOn = I("plan") != 0; } extras = (int)I("gesetzt"); lines = (int)I("strecken");
            if (I("flug") == 0) { s = "Verbunden, warte auf einen geladenen Flug"; c = Color.FromArgb(180, 110, 0); }
            else { long z = I("zuege"); s = (I("pause") != 0 ? "Simulator pausiert." : held ? "Alle Züge stehen." : "Verbunden.") + "  " + z + (z == 1 ? " Zug" : " Züge") + " in der Nähe" + (I("aufgebaut") < z ? ", Wagen werden aufgebaut" : extras > 0 ? ", davon " + extras + " gesetzt" : ""); c = held ? Color.FromArgb(190, 30, 30) : Color.FromArgb(0, 120, 60); }
            string q; t = cmds.Count == 0 ? "" : done < nr ? "Wird gesendet ..." : m.TryGetValue("meldung", out q) ? q : "";
        } else {
            held = false; planOn = true; extras = 0; own = ""; c = Color.FromArgb(120, 120, 120);
            s = folders.Count == 0 ? "Kein Fahrmodul gefunden. Simulator mit den Zügen einmal starten." : now - started < 5000 ? "Suche das Fahrmodul ..." : "Keine Antwort. Läuft ein Flug mit den Zügen?";
        }
        Refresh_(s, c, t);
    }
    void DoHalt() { if (!connected) return; held = !held; Send(held ? "halt" : "weiter"); Tick(); }
    void DoZug() {
        if (!connected) return; int l = line.SelectedIndex;
        if (l == 1 && lines < 2) { own = "Für die Tohoku-Strecke ist Japan Shinkansen 1.7.2 oder neuer nötig"; Tick(); return; }
        Send("zug " + CODES[l][type.SelectedIndex] + " " + (dir.SelectedIndex + 2 * l) + " " + place.SelectedIndex); Tick();
    }
    void Fill() { int d = Math.Max(0, dir.SelectedIndex); type.Items.Clear(); type.Items.AddRange(NAMES[line.SelectedIndex]); type.SelectedIndex = 0; dir.Items.Clear(); dir.Items.AddRange(DIRS[line.SelectedIndex]); dir.SelectedIndex = d; }

    T Add<T>(T c, string name, string text, int x, int y, int w, int h, Font f) where T : Control { c.Name = name; c.Text = text; c.SetBounds(x, y, w, h); c.Font = f; Controls.Add(c); return c; }
    ComboBox Box(string name, string label, int y, Font f) { Add(new Label(), "l_" + name, label, 16, y + 4, 74, 20, f); ComboBox b = new ComboBox(); b.DropDownStyle = ComboBoxStyle.DropDownList; return Add(b, name, "", 90, y, 294, 25, f); }
    Tool() {
        started = Now(); beat = nr = (long)(DateTime.UtcNow - new DateTime(1970, 1, 1)).TotalMilliseconds;       // numbers always grow, also from one start to the next
        AutoScaleDimensions = new SizeF(96, 96); AutoScaleMode = AutoScaleMode.Dpi; SuspendLayout(); ClientSize = new Size(400, 438); BackColor = Color.FromArgb(246, 247, 249); ForeColor = Color.FromArgb(30, 30, 30); FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; Text = TITLE;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }
        Font fn = new Font("Segoe UI", 10.5f), fb = new Font("Segoe UI Semibold", 14.25f), fs = new Font("Segoe UI", 9f);
        state = Add(new Label(), "state", "", 16, 12, 368, 22, fn); state.AutoEllipsis = true; state.UseMnemonic = false;
        halt = Add(new BigButton(), "halt", "Alle Züge anhalten", 16, 40, 368, 56, fb); halt.Click += delegate { DoHalt(); };
        line = Box("line", "Strecke", 112, fn); type = Box("type", "Zug", 146, fn); dir = Box("dir", "Richtung", 180, fn); place = Box("place", "Ort", 214, fn);
        line.Items.AddRange(new object[] { "Tokaido und Sanyo (Tokio – Hakata)", "Tohoku (Tokio – Ueno – Omiya)" }); place.Items.AddRange(new object[] { "direkt an der Kamera", "fährt in 20 Sekunden vorbei", "am nächsten Bahnsteig, Türen offen" }); place.SelectedIndex = 0; line.SelectedIndex = 0; Fill(); line.SelectedIndexChanged += delegate { Fill(); };
        zug = Add(new Button(), "zug", "Zug setzen", 16, 254, 180, 34, fn); zug.Click += delegate { DoZug(); }; weg = Add(new Button(), "weg", "Gesetzte Züge entfernen", 204, 254, 180, 34, fn); weg.Click += delegate { if (connected) Send("weg"); };
        msg = Add(new Label(), "msg", "", 16, 298, 368, 42, fn); msg.UseMnemonic = false;
        plan = Add(new CheckBox(), "plan", "Fahrplanzüge zeigen", 16, 340, 180, 24, fn); plan.AutoCheck = false; plan.Checked = true; plan.Click += delegate { if (!connected) return; planOn = !planOn; Send(planOn ? "plan 1" : "plan 0"); Tick(); };
        top = Add(new CheckBox(), "top", "Immer im Vordergrund", 204, 340, 184, 24, fn); top.CheckedChanged += delegate { TopMost = top.Checked; };
        hint = Add(new Label(), "hint", "", 16, 380, 368, 42, fs); hint.ForeColor = Color.FromArgb(110, 110, 110); ResumeLayout(false);
        timer = new System.Windows.Forms.Timer(); timer.Interval = 250; timer.Tick += delegate { Tick(); }; timer.Start();
    }
    protected override void OnHandleCreated(EventArgs e) {
        base.OnHandleCreated(e); for (int i = 1; i < 4; i++) keys[i] = RegisterHotKey(Handle, i, 0x4006, (uint)(0x78 + i - 1));      // Ctrl, Shift, no repeat; F9 to F11
        hint.Text = "Tasten, auch im Simulator (Strg+Umschalt+...):\n" + (keys[K_HALT] ? "F9 anhalten/weiter" : "F9 belegt") + (keys[K_ZUG] ? ",  F10 Zug setzen" : ",  F10 belegt") + (keys[K_WEG] ? ",  F11 entfernen" : ",  F11 belegt"); Tick();
    }
    protected override void OnHandleDestroyed(EventArgs e) { for (int i = 1; i < 4; i++) if (keys[i]) UnregisterHotKey(Handle, i); base.OnHandleDestroyed(e); }
    protected override void WndProc(ref Message m) { if (m.Msg == 0x312) { int k = (int)m.WParam; if (k == K_HALT) DoHalt(); else if (k == K_ZUG) DoZug(); else if (k == K_WEG && connected) Send("weg"); return; } base.WndProc(ref m); }
    protected override void OnFormClosing(FormClosingEventArgs e) { if (connected && (!planOn || held)) { if (!planOn) cmds.Add((++nr) + " plan 1"); if (held) cmds.Add((++nr) + " weiter"); WriteAll(); } base.OnFormClosing(e); }       // nobody could let the trains run on without the tool

    [STAThread] static void Main() {
        bool first; using (Mutex mu = new Mutex(true, "ShinkansenFototool", out first)) {
            if (!first) { IntPtr o = FindWindow(null, TITLE); if (o != IntPtr.Zero) { ShowWindow(o, 9); SetForegroundWindow(o); } return; }
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false); Application.Run(new Tool());
        }
    }
}
