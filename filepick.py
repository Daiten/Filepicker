import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os, random, subprocess, sys
from pathlib import Path
from typing import Optional, List

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

IMAGE_EXTENSIONS = {'.jpg','.jpeg','.png','.gif','.bmp','.webp','.tiff','.tif','.ico'}
VIDEO_EXTENSIONS = {'.mp4','.avi','.mkv','.mov','.wmv','.flv','.m4v','.webm','.mpg','.mpeg'}

BG, SURFACE, SURFACE2 = "#1e1e2e", "#2a2a3e", "#33334a"
ACCENT, ACCENT2       = "#7c6af7", "#a78bfa"
TEXT, SUBTEXT         = "#e2e2f0", "#9090a8"
SUCCESS               = "#4ade80"
PREVIEW_BG            = "#12121e"
THUMB_W, THUMB_H      = 380, 230

FILTER_EXTS = {
    "Images only":    IMAGE_EXTENSIONS,
    "Videos only":    VIDEO_EXTENSIONS,
    "Documents only": {'.pdf','.doc','.docx','.txt','.xls','.xlsx','.ppt','.pptx','.odt','.csv'},
    "Audio only":     {'.mp3','.wav','.flac','.aac','.ogg','.m4a','.wma','.opus'},
}
EXT_ICONS = {
    **{e:"image" for e in IMAGE_EXTENSIONS},
    **{e:"video" for e in VIDEO_EXTENSIONS},
    **{e:"audio" for e in {'.mp3','.wav','.flac','.aac','.ogg','.m4a','.wma','.opus'}},
    '.pdf':"doc",'.doc':"doc",'.docx':"doc",'.txt':"doc",
    '.xls':"sheet",'.xlsx':"sheet",'.csv':"sheet",
    '.zip':"archive",'.rar':"archive",'.7z':"archive",
    '.exe':"exe",'.py':"code",'.js':"code",'.html':"code",
}
ICON_MAP = {"image":"🖼️","video":"🎬","audio":"🎵","doc":"📄",
            "sheet":"📊","archive":"🗜️","exe":"⚙️","code":"📜"}

def fmt_size(n):
    for u in ("B","KB","MB","GB"):
        if n < 1024: return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"

def btn(parent, text, cmd, bg=SURFACE, fg=TEXT, font=("Segoe UI",9),
        padx=10, pady=4, state=tk.NORMAL):
    return tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, font=font,
                     relief=tk.FLAT, bd=0, padx=padx, pady=pady,
                     activebackground=ACCENT, activeforeground="white",
                     state=state, cursor="hand2")

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Random File Picker")
        self.root.geometry("540x730")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)
        self.current_file: Optional[str] = None
        self.photo_ref = None
        self._all_files: List[str] = []
        self._build()

    def _build(self):
        # Header
        h = tk.Frame(self.root, bg=BG)
        h.pack(fill=tk.X, padx=18, pady=(16,4))
        tk.Label(h, text="🎲 Random File Picker", font=("Segoe UI",17,"bold"),
                 bg=BG, fg=ACCENT2).pack(anchor="w")
        tk.Label(h, text="Pick a random file across one or more folders",
                 font=("Segoe UI",9), bg=BG, fg=SUBTEXT).pack(anchor="w")
        ttk.Separator(self.root).pack(fill=tk.X, padx=18, pady=(8,0))

        # Folder list
        tk.Label(self.root, text="Folders", font=("Segoe UI",9,"bold"),
                 bg=BG, fg=SUBTEXT).pack(anchor="w", padx=18, pady=(8,2))

        lf = tk.Frame(self.root, bg=SURFACE, highlightbackground=SURFACE2, highlightthickness=1)
        lf.pack(fill=tk.X, padx=18)
        self.lb = tk.Listbox(lf, bg=SURFACE, fg=TEXT, selectbackground=ACCENT,
                             selectforeground="white", font=("Segoe UI",9),
                             relief=tk.FLAT, bd=0, height=4, activestyle="none")
        self.lb.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4, pady=4)
        sb = tk.Scrollbar(lf, orient=tk.VERTICAL, command=self.lb.yview)
        self.lb.config(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        # Folder buttons row
        fr = tk.Frame(self.root, bg=BG)
        fr.pack(fill=tk.X, padx=18, pady=(5,2))
        btn(fr, "➕  Add Folder",      self._add_folder,    bg=SURFACE, fg=ACCENT2).pack(side=tk.LEFT)
        tk.Frame(fr, bg=BG, width=6).pack(side=tk.LEFT)
        btn(fr, "➖  Remove Selected", self._remove_folder, bg=SURFACE, fg=SUBTEXT).pack(side=tk.LEFT)
        self.count_lbl = tk.Label(fr, text="", font=("Segoe UI",9), bg=BG, fg=SUBTEXT)
        self.count_lbl.pack(side=tk.RIGHT)

        ttk.Separator(self.root).pack(fill=tk.X, padx=18, pady=(8,0))

        # Filter
        frow = tk.Frame(self.root, bg=BG)
        frow.pack(fill=tk.X, padx=18, pady=(8,6))
        tk.Label(frow, text="Filter", font=("Segoe UI",9,"bold"),
                 bg=BG, fg=SUBTEXT, width=6, anchor="w").pack(side=tk.LEFT)
        self.filter_var = tk.StringVar(value="All files")
        ttk.Combobox(frow, textvariable=self.filter_var, state="readonly",
                     values=["All files","Images only","Videos only","Documents only","Audio only"],
                     width=18, font=("Segoe UI",9)).pack(side=tk.LEFT, padx=4)

        # Generate
        btn(self.root, "⚡  Generate Random File", self._generate,
            bg=ACCENT, fg="white", font=("Segoe UI",12,"bold"),
            padx=0, pady=10).pack(fill=tk.X, padx=18, pady=(2,10))

        # Preview
        pf = tk.Frame(self.root, bg=PREVIEW_BG, highlightbackground=SURFACE2, highlightthickness=1)
        pf.pack(padx=18, pady=(0,8))
        self.preview = tk.Label(pf, bg=PREVIEW_BG, width=THUMB_W, height=THUMB_H,
                                text="No file selected yet", font=("Segoe UI",10), fg=SUBTEXT)
        self.preview.pack()

        # File info
        inf = tk.Frame(self.root, bg=SURFACE)
        inf.pack(fill=tk.X, padx=18, pady=(0,8))
        self.name_lbl = tk.Label(inf, text="—", font=("Segoe UI",10,"bold"),
                                  bg=SURFACE, fg=TEXT, anchor="w", wraplength=480)
        self.name_lbl.pack(fill=tk.X, padx=10, pady=(8,2))
        self.meta_lbl = tk.Label(inf, text="", font=("Segoe UI",8),
                                  bg=SURFACE, fg=SUBTEXT, anchor="w", wraplength=480)
        self.meta_lbl.pack(fill=tk.X, padx=10, pady=(0,8))

        # Action buttons
        br = tk.Frame(self.root, bg=BG)
        br.pack(fill=tk.X, padx=18, pady=(0,14))

        self.open_btn = btn(br, "📂  Open File", self._open,
                            bg=SUCCESS, fg="#0a0a0a",
                            font=("Segoe UI",10,"bold"), pady=8, state=tk.DISABLED)
        self.open_btn.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Frame(br, bg=BG, width=6).pack(side=tk.LEFT)

        self.locate_btn = btn(br, "📁  Show in Folder", self._locate,
                              bg=SURFACE2, fg=TEXT,
                              font=("Segoe UI",10), pady=8, state=tk.DISABLED)
        self.locate_btn.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Frame(br, bg=BG, width=6).pack(side=tk.LEFT)

        self.copy_btn = btn(br, "📋  Copy Path", self._copy,
                            bg=SURFACE, fg=TEXT,
                            font=("Segoe UI",10), pady=8, state=tk.DISABLED)
        self.copy_btn.pack(side=tk.LEFT, fill=tk.X, expand=True)

    # ── Folders ───────────────────────────────────────────────────────────────

    def _add_folder(self):
        f = filedialog.askdirectory(title="Add Folder")
        if not f or f in self.lb.get(0, tk.END):
            return
        self.lb.insert(tk.END, f)
        self._rescan()

    def _remove_folder(self):
        sel = self.lb.curselection()
        if sel:
            self.lb.delete(sel[0])
            self._rescan()

    def _rescan(self):
        files = []
        for folder in self.lb.get(0, tk.END):
            for dp, _, fns in os.walk(folder):
                for f in fns:
                    files.append(os.path.join(dp, f))
        self._all_files = files
        self.count_lbl.config(text=f"{len(files):,} files")

    # ── Generate ──────────────────────────────────────────────────────────────

    def _generate(self):
        if not self.lb.size():
            messagebox.showerror("No folders", "Add at least one folder first.")
            return
        if not self._all_files:
            self._rescan()
        filt = self.filter_var.get()
        pool = self._all_files if filt == "All files" else [
            f for f in self._all_files if Path(f).suffix.lower() in FILTER_EXTS.get(filt, set())]
        if not pool:
            messagebox.showinfo("Empty", "No matching files found.")
            return
        self.current_file = random.choice(pool)
        self._show(self.current_file)

    # ── Display ───────────────────────────────────────────────────────────────

    def _show(self, fp):
        name = Path(fp).name
        ext  = Path(fp).suffix.upper() or "FILE"
        try:    size = fmt_size(os.path.getsize(fp))
        except: size = "?"
        self.name_lbl.config(text=name)
        self.meta_lbl.config(text=f"{ext}  ·  {size}  ·  {fp}")
        for b in (self.open_btn, self.locate_btn, self.copy_btn):
            b.config(state=tk.NORMAL)
        self._thumbnail(fp)

    def _thumbnail(self, fp):
        ext   = Path(fp).suffix.lower()
        photo = None

        if ext in IMAGE_EXTENSIONS and PIL_AVAILABLE:
            photo = self._img_thumb(fp)
        elif ext in VIDEO_EXTENSIONS and CV2_AVAILABLE:
            photo = self._vid_thumb(fp)

        if photo:
            self.preview.config(image=photo, text="")
            self.photo_ref = photo
        else:
            kind = EXT_ICONS.get(ext, "other")
            icon = ICON_MAP.get(kind, "📁")
            note = ""
            if ext in VIDEO_EXTENSIONS and not CV2_AVAILABLE:
                note = "\n\npip install opencv-python\nfor video previews"
            self.preview.config(image="", text=f"{icon}\n{ext or 'FILE'}{note}",
                                font=("Segoe UI",22), fg=SUBTEXT)
            self.photo_ref = None

    def _img_thumb(self, fp):
        try:
            img = Image.open(fp)
            if img.mode == "P":      img = img.convert("RGBA")
            elif img.mode != "RGB":  img = img.convert("RGB")
            img.thumbnail((THUMB_W, THUMB_H), Image.LANCZOS)
            return self._compose(img)
        except Exception as e:
            print(f"[img] {e}"); return None

    def _vid_thumb(self, fp):
        try:
            cap   = cv2.VideoCapture(fp)                                    # pylint: disable=no-member
            total = cap.get(cv2.CAP_PROP_FRAME_COUNT)                       # pylint: disable=no-member
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(total * 0.05)))     # pylint: disable=no-member
            ret, frame = cap.read(); cap.release()
            if not ret: return None
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))   # pylint: disable=no-member
            img.thumbnail((THUMB_W, THUMB_H), Image.LANCZOS)
            return self._compose(img)
        except Exception as e:
            print(f"[vid] {e}"); return None

    def _compose(self, img):
        r,g,b = int(PREVIEW_BG[1:3],16), int(PREVIEW_BG[3:5],16), int(PREVIEW_BG[5:7],16)
        canvas = Image.new("RGB", (THUMB_W, THUMB_H), (r,g,b))
        ox = (THUMB_W - img.width)  // 2
        oy = (THUMB_H - img.height) // 2
        if img.mode == "RGBA":
            canvas.paste(img, (ox,oy), mask=img.split()[3])
        else:
            canvas.paste(img, (ox,oy))
        return ImageTk.PhotoImage(canvas)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _open(self):
        if not self.current_file or not os.path.exists(self.current_file):
            messagebox.showerror("Not found", "File no longer exists."); return
        if sys.platform == "win32":   os.startfile(self.current_file)
        elif sys.platform == "darwin": subprocess.run(["open", self.current_file], check=False)
        else:                          subprocess.run(["xdg-open", self.current_file], check=False)

    def _locate(self):
        if not self.current_file or not os.path.exists(self.current_file):
            messagebox.showerror("Not found", "File no longer exists."); return
        if sys.platform == "win32":
            path = os.path.normpath(self.current_file)
            subprocess.Popen(f'explorer /select,"{path}"')
        elif sys.platform == "darwin":
            subprocess.run(["open", "-R", self.current_file], check=False)
        else:
            subprocess.run(["xdg-open", os.path.dirname(self.current_file)], check=False)

    def _copy(self):
        if self.current_file:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.current_file)
            self.copy_btn.config(text="✅  Copied!")
            self.root.after(1500, lambda: self.copy_btn.config(text="📋  Copy Path"))

def main():
    root = tk.Tk()
    root.configure(bg=BG)
    try: root.iconbitmap(default="")
    except: pass
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()