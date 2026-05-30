import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import os, re, shutil
from datetime import datetime
from pathlib import Path

# ── Palette ────────────────────────────────────────────────────────────────
BG       = "#0e0e16"   # near-black canvas
PANEL    = "#13131f"   # card surface
PANEL2   = "#1a1a2c"   # slightly lighter card
BORDER   = "#252540"   # subtle border
ACCENT   = "#ff5f57"   # tomato red — action / danger
AMBER    = "#ffc04a"   # warm amber — warning / highlight
TEAL     = "#3be8b0"   # mint teal — success
BLUE     = "#4d8fff"   # cool blue — labels / step numbers
MUTED    = "#4a4a6a"   # muted purple-grey for dividers
TEXT     = "#e8e8f0"   # primary text
SUBTEXT  = "#6a6a8a"   # secondary/meta text
FOOTER   = "#22223a"   # footer strip

# ── Fonts ──────────────────────────────────────────────────────────────────
FONT_HERO  = ("Segoe UI", 20, "bold")
FONT_SUB   = ("Segoe UI", 9)
FONT_STEP  = ("Segoe UI", 9, "bold")
FONT_LABEL = ("Segoe UI", 10)
FONT_MONO  = ("Consolas", 9)
FONT_BTN   = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 8)

PLACEHOLDER = (
    'vehicle_addon_accessory : _nameless.204.0f24.fbd0 {\n'
    '    offset : 4\n'
    '    paint_color : (5, 5, 5)\n'
    '    data_path : "/def/vehicle/trailer_wheel/r_cover/cover_120_01_paint.sii"\n'
    '    refund : 450\n'
    '}\n'
    'vehicle_addon_accessory : _nameless.204.0f24.ee50 {\n'
    '    offset : 4\n'
    '    paint_color : (1, 0, 0)\n'
    '    data_path : "/def/vehicle/trailer_wheel/r_hub/hub_120_01_paint.sii"\n'
    '    refund : 705\n'
    '}\n'
    'vehicle_addon_accessory : _nameless.204.0f24.f330 {\n'
    '    offset : 4\n'
    '    paint_color : (0, 0, 0)\n'
    '    data_path : "/def/vehicle/trailer_wheel/r_nuts/nuts_raven_120.sii"\n'
    '    refund : 630\n'
    '}'
)


# ── Logic ──────────────────────────────────────────────────────────────────

def find_ets2_saves():
    candidates = []
    docs = Path.home() / "Documents" / "Euro Truck Simulator 2" / "save"
    if docs.exists():
        for folder in sorted(docs.iterdir()):
            if folder.is_dir():
                sii = folder / "game.sii"
                if sii.exists():
                    candidates.append(str(sii))
    return candidates


def parse_accessories(raw_text):
    blocks = []
    pattern = re.compile(r'vehicle_addon_accessory\s*:\s*(\S+)\s*\{([^}]+)\}', re.DOTALL)
    for match in pattern.finditer(raw_text):
        name = match.group(1).strip()
        body = match.group(2)

        def extract(field, b=body):
            m = re.search(rf'{field}\s*:\s*(.+)', b)
            return m.group(1).strip() if m else ""

        blocks.append({
            "name":        name,
            "offset":      extract("offset"),
            "paint_color": extract("paint_color"),
            "data_path":   extract("data_path"),
            "refund":      extract("refund"),
            "raw":         match.group(0).strip(),
        })
    return blocks


def inject_into_save(save_path, blocks, log_fn):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = save_path + f".backup_{ts}"
    shutil.copy2(save_path, backup)
    log_fn(f"  ✔  Backup: {os.path.basename(backup)}", TEAL)
    with open(save_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    inject_text = "\n\n" + "\n\n".join(b["raw"] for b in blocks) + "\n\n"
    marker = re.search(r'\ngarage\s*:', content)
    if marker:
        pos = marker.start()
        new_content = content[:pos] + inject_text + content[pos:]
        log_fn("  ✔  Inserted before 'garage' section.", TEXT)
    else:
        new_content = content + inject_text
        log_fn("  ⚠  'garage' not found — appended to end of file.", AMBER)
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    log_fn(f"  ✔  {len(blocks)} block(s) written → {os.path.basename(save_path)}", TEAL)
    return backup


def save_snippet(blocks, log_fn):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(
        os.path.expanduser("~"), "Documents", f"ets2_accessories_snippet_{ts}.sii"
    )
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# ETS2 vehicle_addon_accessory snippet\n")
        f.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        for b in blocks:
            f.write(b["raw"] + "\n\n")
    log_fn(f"  ✔  Snippet saved: {out_path}", TEAL)
    return out_path


# ── Widgets ────────────────────────────────────────────────────────────────

class FlatButton(tk.Button):
    """Flat button with hover colour shift."""

    def __init__(self, parent, text, command, bg=BLUE, fg=TEXT,
                 hover_bg=None, padx=14, pady=7, font=FONT_BTN, **kw):
        self._bg      = bg
        self._hover   = hover_bg or self._lighten(bg)
        super().__init__(
            parent, text=text, command=command,
            bg=bg, fg=fg, activebackground=self._hover,
            activeforeground=TEXT, relief="flat", bd=0,
            padx=padx, pady=pady, font=font, cursor="hand2", **kw
        )
        self.bind("<Enter>", lambda _: self.config(bg=self._hover))
        self.bind("<Leave>", lambda _: self.config(bg=self._bg))

    @staticmethod
    def _lighten(hex_color):
        hex_color = hex_color.lstrip("#")
        r, g, b = [min(255, int(hex_color[i:i+2], 16) + 28) for i in (0, 2, 4)]
        return f"#{r:02x}{g:02x}{b:02x}"


class SectionHeader(tk.Frame):
    """Step label + horizontal rule."""

    def __init__(self, parent, number, title, **kw):
        super().__init__(parent, bg=BG, **kw)
        badge = tk.Label(self, text=f" {number} ", font=("Segoe UI", 8, "bold"),
                         bg=BLUE, fg=BG, padx=4, pady=2)
        badge.pack(side="left")
        tk.Label(self, text=f"  {title}", font=FONT_STEP,
                 bg=BG, fg=TEXT).pack(side="left")
        tk.Frame(self, bg=MUTED, height=1).pack(
            side="left", fill="x", expand=True, padx=(10, 0), pady=6
        )


# ── Application ────────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ETS2 Accessory Injector")
        self.geometry("900x760")
        self.minsize(720, 600)
        self.configure(bg=BG)
        self.resizable(True, True)

        self.save_path_var = tk.StringVar()
        self.blocks = []

        self._style_ttk()
        self._build_ui()
        self._auto_detect()

    # ── TTK style ──────────────────────────────────────────────────────────

    def _style_ttk(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("TCombobox",
                      fieldbackground=PANEL2, background=PANEL2,
                      foreground=TEXT, selectbackground=PANEL2,
                      selectforeground=TEXT, bordercolor=BORDER,
                      insertcolor=TEXT, arrowcolor=SUBTEXT)
        st.map("TCombobox",
               fieldbackground=[("readonly", PANEL2)],
               background=[("readonly", PANEL2)],
               foreground=[("readonly", TEXT)])
        st.configure("Vertical.TScrollbar",
                      background=PANEL2, troughcolor=PANEL,
                      bordercolor=PANEL, arrowcolor=SUBTEXT)

    # ── Build UI ───────────────────────────────────────────────────────────

    def _build_ui(self):
        self._make_header()

        # scrollable body
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(outer, bg=BG, bd=0, highlightthickness=0)
        vscroll = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        body = tk.Frame(canvas, bg=BG, padx=22, pady=16)
        body_win = canvas.create_window((0, 0), window=body, anchor="nw")

        def _on_resize(event):
            canvas.itemconfig(body_win, width=event.width)
        canvas.bind("<Configure>", _on_resize)

        def _on_frame_configure(_):
            canvas.configure(scrollregion=canvas.bbox("all"))
        body.bind("<Configure>", _on_frame_configure)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self._make_body(body)
        self._make_footer()

    # ── Header ─────────────────────────────────────────────────────────────

    def _make_header(self):
        hdr = tk.Frame(self, bg=PANEL, padx=22, pady=14)
        hdr.pack(fill="x")

        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left")

        # truck icon glyph via unicode
        tk.Label(left, text="🚛", font=("Segoe UI", 22),
                 bg=PANEL, fg=TEXT).pack(side="left", padx=(0, 10))

        title_stack = tk.Frame(left, bg=PANEL)
        title_stack.pack(side="left")
        tk.Label(title_stack, text="ETS2 Accessory Injector",
                 font=FONT_HERO, bg=PANEL, fg=TEXT).pack(anchor="w")
        tk.Label(title_stack, text="Euro Truck Simulator 2  ·  Save-file mod tool",
                 font=FONT_SUB, bg=PANEL, fg=SUBTEXT).pack(anchor="w")

        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right")
        tk.Label(right, text="by TInky", font=("Segoe UI", 9, "italic"),
                 bg=PANEL, fg=MUTED).pack(anchor="e")

        # thin accent bar beneath header
        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x")

    # ── Main body ──────────────────────────────────────────────────────────

    def _make_body(self, body):
        # ── Step 1 ─────────────────────────────────────────────────────────
        SectionHeader(body, "01", "Paste your vehicle_addon_accessory blocks").pack(
            fill="x", pady=(0, 6))

        paste_card = tk.Frame(body, bg=PANEL, highlightthickness=1,
                              highlightbackground=BORDER)
        paste_card.pack(fill="x", pady=(0, 4))

        self.paste_box = scrolledtext.ScrolledText(
            paste_card, height=9, font=FONT_MONO,
            bg=PANEL, fg=TEXT, insertbackground=TEAL,
            relief="flat", bd=8,
            selectbackground=BLUE, selectforeground=TEXT
        )
        self.paste_box.pack(fill="x")
        self.paste_box.insert("1.0", PLACEHOLDER)

        btn_row = tk.Frame(body, bg=BG)
        btn_row.pack(fill="x", pady=(6, 14))
        FlatButton(btn_row, "⚙  Parse Blocks", self._parse,
                   bg=BLUE).pack(side="left")
        FlatButton(btn_row, "✕  Clear", lambda: self.paste_box.delete("1.0", "end"),
                   bg=PANEL2, hover_bg=BORDER, padx=10).pack(side="left", padx=(8, 0))

        # ── Step 2 ─────────────────────────────────────────────────────────
        SectionHeader(body, "02", "Parsed blocks preview").pack(fill="x", pady=(0, 6))

        self.preview_frame = tk.Frame(body, bg=PANEL, highlightthickness=1,
                                      highlightbackground=BORDER)
        self.preview_frame.pack(fill="x", pady=(0, 14))

        self.preview_label = tk.Label(
            self.preview_frame,
            text="No blocks parsed yet — paste your text above and click  ⚙ Parse Blocks.",
            font=FONT_SMALL, bg=PANEL, fg=SUBTEXT, anchor="w", padx=12, pady=10
        )
        self.preview_label.pack(fill="x")

        # ── Step 3 ─────────────────────────────────────────────────────────
        SectionHeader(body, "03", "Select ETS2 save file  (game.sii)").pack(
            fill="x", pady=(0, 6))

        save_card = tk.Frame(body, bg=PANEL, highlightthickness=1,
                             highlightbackground=BORDER)
        save_card.pack(fill="x", pady=(0, 2))

        inner = tk.Frame(save_card, bg=PANEL, padx=8, pady=8)
        inner.pack(fill="x")

        self.save_combo = ttk.Combobox(
            inner, textvariable=self.save_path_var,
            font=FONT_MONO, state="normal"
        )
        self.save_combo.pack(side="left", fill="x", expand=True)
        FlatButton(inner, "📂  Browse", self._browse,
                   bg=PANEL2, hover_bg=BORDER, padx=10).pack(side="right", padx=(8, 0))

        tk.Label(body,
                 text="Auto-detected saves listed above. Use Browse if yours isn't shown.",
                 font=FONT_SMALL, bg=BG, fg=SUBTEXT).pack(anchor="w", pady=(2, 16))

        # ── Inject button ──────────────────────────────────────────────────
        inject_btn = FlatButton(
            body,
            text="🚀   INJECT INTO SAVE  +  SAVE SNIPPET",
            command=self._run,
            bg=ACCENT,
            hover_bg="#ff7a72",
            pady=13,
            font=("Segoe UI", 11, "bold"),
        )
        inject_btn.pack(fill="x", pady=(0, 16))

        # ── Log ────────────────────────────────────────────────────────────
        SectionHeader(body, "LOG", "Output").pack(fill="x", pady=(0, 6))

        log_card = tk.Frame(body, bg=PANEL, highlightthickness=1,
                            highlightbackground=BORDER)
        log_card.pack(fill="both", expand=True)

        self.log = scrolledtext.ScrolledText(
            log_card, height=8, font=FONT_MONO,
            bg="#0a0a14", fg=TEXT, state="disabled",
            relief="flat", bd=8,
            selectbackground=BLUE, selectforeground=TEXT
        )
        self.log.pack(fill="both", expand=True)
        self.log.tag_config("teal",   foreground=TEAL)
        self.log.tag_config("amber",  foreground=AMBER)
        self.log.tag_config("red",    foreground=ACCENT)
        self.log.tag_config("blue",   foreground=BLUE)
        self.log.tag_config("white",  foreground=TEXT)
        self.log.tag_config("muted",  foreground=SUBTEXT)

        self._log("ETS2 Accessory Injector  ·  by TInky  ·  ready.", "blue")

    # ── Footer ─────────────────────────────────────────────────────────────

    def _make_footer(self):
        tk.Frame(self, bg=MUTED, height=1).pack(fill="x")
        footer = tk.Frame(self, bg=FOOTER, padx=16, pady=6)
        footer.pack(fill="x", side="bottom")
        tk.Label(footer, text="ETS2 Accessory Injector  ·  by TInky",
                 font=FONT_SMALL, bg=FOOTER, fg=SUBTEXT).pack(side="left")
        tk.Label(footer, text="Always backup your saves before modding!",
                 font=FONT_SMALL, bg=FOOTER, fg=AMBER).pack(side="right")

    # ── Helpers ────────────────────────────────────────────────────────────

    def _log(self, msg, color_key="white"):
        self.log.configure(state="normal")
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.insert("end", f"[{ts}] ", "muted")
        self.log.insert("end", msg + "\n", color_key)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _auto_detect(self):
        saves = find_ets2_saves()
        if saves:
            self.save_combo["values"] = saves
            self.save_path_var.set(saves[0])
            self._log(f"Auto-detected {len(saves)} save file(s).", "teal")
        else:
            self._log("No ETS2 saves auto-detected. Use Browse to find yours.", "amber")

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select ETS2 game.sii",
            filetypes=[("SII files", "*.sii"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~/Documents/Euro Truck Simulator 2/save"),
        )
        if path:
            self.save_path_var.set(path)
            self._log(f"Selected: {path}", "white")

    def _parse(self):
        raw = self.paste_box.get("1.0", "end")
        self.blocks = parse_accessories(raw)

        for w in self.preview_frame.winfo_children():
            w.destroy()

        if not self.blocks:
            tk.Label(self.preview_frame,
                     text="  ⚠  No valid blocks found — check your pasted text.",
                     font=FONT_SMALL, bg=PANEL, fg=AMBER,
                     anchor="w", padx=12, pady=10).pack(fill="x")
            self._log("No blocks found. Check pasted text.", "amber")
            return

        for i, b in enumerate(self.blocks):
            row_bg = PANEL if i % 2 == 0 else PANEL2
            row = tk.Frame(self.preview_frame, bg=row_bg, pady=5)
            row.pack(fill="x")

            tk.Label(row, text=f"  ◆ {b['name']}",
                     font=("Consolas", 9, "bold"),
                     bg=row_bg, fg=ACCENT).pack(side="left", padx=(6, 0))
            tk.Label(row, text=f"   {b['data_path']}",
                     font=FONT_MONO, bg=row_bg, fg=TEAL).pack(side="left")
            tk.Label(row,
                     text=f"   refund={b['refund']}   color={b['paint_color']}",
                     font=FONT_MONO, bg=row_bg, fg=SUBTEXT).pack(side="left")

        self._log(f"Parsed {len(self.blocks)} block(s) successfully.", "teal")

    def _run(self):
        if not self.blocks:
            self._parse()
        if not self.blocks:
            messagebox.showerror("No blocks", "Parse at least one block first.")
            return

        save_path = self.save_path_var.get().strip()
        if not save_path:
            messagebox.showerror("No save file", "Please select your game.sii file.")
            return
        if not os.path.isfile(save_path):
            messagebox.showerror("File not found", f"Cannot find:\n{save_path}")
            return

        try:
            inject_into_save(save_path, self.blocks, self._log)
            save_snippet(self.blocks, self._log)
            messagebox.showinfo(
                "Done!",
                f"{len(self.blocks)} block(s) injected!\n\n"
                "Backup + snippet saved to your Documents folder.\n\n"
                "Load your save in ETS2 to see the accessories!"
            )
        except PermissionError:
            self._log("Permission denied — make sure ETS2 is fully closed.", "red")
            messagebox.showerror(
                "Permission denied",
                "Close Euro Truck Simulator 2 first, then try again."
            )
        except Exception as e:
            self._log(f"Error: {e}", "red")
            messagebox.showerror("Error", str(e))


if __name__ == "__main__":
    App().mainloop()
