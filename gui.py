"""A window for trying the methods on any image.

Run:  python gui.py            or  python gui.py photo.jpg
It uses the same functions as main.py, so the results are identical.
"""

import ctypes
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from types import SimpleNamespace

import cv2
import numpy as np

from dip.frequency import SHAPES, magnitude_spectrum
from dip.intensity import histogram
from dip.io_utils import read_gray, write_image
from dip.metrics import psnr, ssim
from dip.pipeline import run_pipeline
from main import METHODS

TITLE = "Exam Page Restorer"

# Parameters: label, default, and either (lowest, highest, step) or a list of choices.
# Sigma 0 means "derive it from the size", as main.py does without --sigma.
PARAMETERS = {
    "gamma": ("Gamma", 0.5, (0.1, 3.0, 0.1)),
    "low_percent": ("Black point (%)", 1.0, (0.0, 20.0, 0.5)),
    "high_percent": ("White point (%)", 99.0, (80.0, 100.0, 0.5)),
    "window": ("Window (pixels)", 25, (3, 101, 2)),
    "ksize": ("Window size", 3, (3, 15, 2)),
    "sigma": ("Sigma", 0.0, (0.0, 5.0, 0.1)),
    "border": ("Border", "reflect", ["reflect", "replicate", "constant"]),
    "cutoff": ("Cutoff", 0.2, (0.01, 0.5, 0.01)),
    "shape": ("Shape", "gaussian", list(SHAPES)),
    "order": ("Order (Butterworth)", 2, (1, 8, 1)),
}
# Every method of main.py: its name on screen and the parameters it uses.
STEPS = {
    "stretch": ("Contrast stretch", ["low_percent", "high_percent"]),
    "median": ("Median filter", ["ksize"]),
    "flatten": ("Flatten lighting", ["window"]),
    "gamma": ("Gamma correction", ["gamma"]),
    "equalize": ("Histogram equalization", []),
    "mean": ("Mean filter", ["ksize", "border"]),
    "gaussian": ("Gaussian filter", ["ksize", "sigma", "border"]),
    "lowpass": ("Low-pass (frequency)", ["cutoff", "shape", "order"]),
    "highpass": ("High-pass (frequency)", ["cutoff", "shape", "order"]),
}
FINAL_PIPELINE = ["stretch", "median", "flatten"]

BACKGROUND, CARD, LINE = "#eef1f5", "#ffffff", "#d5dbe3"
TEXT, MUTED, ACCENT, DARK = "#1d2733", "#5d6b7a", "#2463b4", "#1a4b8c"
VIEW = "#dde2e9"


def default_settings(method):
    return {name: PARAMETERS[name][1] for name in STEPS[method][1]}


def build_functions(chosen):
    """Turn [(method, settings), ...] into the (name, function) steps to run."""
    steps = []
    for method, settings in chosen:
        values = dict(settings)
        if values.get("sigma") == 0:
            values["sigma"] = None
        arguments = SimpleNamespace(**values)
        steps.append((method, lambda image, m=METHODS[method], a=arguments: m(image, a)))
    return steps


def match_size(image, shape):
    """Resize `image` to `shape` (rows, columns)."""
    method = cv2.INTER_AREA if image.shape[0] > shape[0] else cv2.INTER_LINEAR
    return cv2.resize(image, (shape[1], shape[0]), interpolation=method)


class Step:
    """One chosen method and its own settings."""

    def __init__(self, method):
        self.method = method
        self.settings = default_settings(method)


class App:
    def __init__(self, root, path=None):
        self.root = root
        self.scale = root.winfo_fpixels("1i") / 96
        self.steps = [Step(method) for method in FINAL_PIPELINE]
        self.path = self.image = self.reference = None
        self.results = []  # (name, image) pairs; the first one is the input
        self.shown = 0  # index of the result on the right
        self.zoom, self.centre = 1.0, [0.5, 0.5]
        self.photos = {}
        self.resized = False  # the clean page was resized, so its scores are rough
        self.show_spectrum, self.spectra = False, {}
        self.note = ""  # what a button just did, shown in the status line
        self.messages = queue.Queue()
        self.run_number, self.timer, self.working = 0, None, False

        root.title(TITLE)
        root.configure(bg=BACKGROUND)
        width = min(self.px(1280), root.winfo_screenwidth() - 40)
        height = min(self.px(800), root.winfo_screenheight() - 100)
        root.geometry(f"{width}x{height}+20+20")
        root.minsize(self.px(900), self.px(560))
        self.make_style()
        self.make_toolbar()
        self.make_status()
        self.make_sidebar()
        self.make_views()
        self.draw_steps()
        self.update_buttons()
        root.bind("<Control-o>", lambda event: self.open_image())
        root.bind("<Control-s>", lambda event: self.save_result())
        root.after(50, self.read_messages)
        if path:
            root.after(100, lambda: self.load(path))

    def px(self, value):
        return round(value * self.scale)

    # ---- building the window ----

    def make_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10), background=BACKGROUND, foreground=TEXT)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Card.TLabel", background=CARD)
        style.configure("Muted.TLabel", background=BACKGROUND, foreground=MUTED)
        style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 11))
        style.configure("CardTitle.TLabel", background=CARD, font=("Segoe UI Semibold", 10))
        pad = (self.px(12), self.px(6))
        style.configure("TButton", padding=pad, background=CARD, bordercolor=LINE,
                        lightcolor=CARD, darkcolor=CARD, focuscolor=ACCENT)
        style.map("TButton", background=[("active", "#e4ecf7")],
                  foreground=[("disabled", "#9aa5b1")])
        style.configure("Accent.TButton", background=ACCENT, foreground="white",
                        bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
        style.map("Accent.TButton", background=[("disabled", "#a9bedb"), ("active", DARK)],
                  foreground=[("disabled", "white")])
        style.configure("Small.TButton", padding=(self.px(5), 0), width=2)
        style.configure("Step.TRadiobutton", padding=(self.px(8), self.px(3)), background=CARD,
                        indicatorsize=0, bordercolor=LINE, relief="flat")
        style.layout("Step.TRadiobutton", [("Radiobutton.padding", {
            "sticky": "nswe", "children": [("Radiobutton.label", {"sticky": "nswe"})]})])
        style.map("Step.TRadiobutton", background=[("selected", ACCENT), ("active", "#e4ecf7")],
                  foreground=[("selected", "white")])
        style.configure("TMenubutton", padding=pad, background=CARD, bordercolor=LINE,
                        lightcolor=CARD, darkcolor=CARD, arrowcolor=MUTED)
        style.configure("Card.Horizontal.TScale", background=ACCENT, troughcolor="#e3e8ef",
                        bordercolor=LINE, lightcolor=ACCENT, darkcolor=ACCENT)
        style.configure("Vertical.TScrollbar", background="#c3ccd7", troughcolor=BACKGROUND,
                        bordercolor=BACKGROUND, lightcolor="#c3ccd7", darkcolor="#c3ccd7",
                        arrowcolor=MUTED, gripcount=0)
        style.configure("TCombobox", fieldbackground=CARD, background=CARD, bordercolor=LINE,
                        arrowcolor=MUTED)
        style.map("TCombobox", fieldbackground=[("readonly", CARD)],
                  selectbackground=[("readonly", CARD)], selectforeground=[("readonly", TEXT)])

    def make_toolbar(self):
        bar = ttk.Frame(self.root, padding=(self.px(14), self.px(12)))
        bar.pack(side="top", fill="x")
        ttk.Button(bar, text="Open image…", style="Accent.TButton",
                   command=self.open_image).pack(side="left")
        self.save_button = ttk.Button(bar, text="Save result…", command=self.save_result)
        self.save_button.pack(side="left", padx=(self.px(8), 0))
        self.save_all_button = ttk.Button(bar, text="Save all steps…", command=self.save_all)
        self.save_all_button.pack(side="left", padx=(self.px(8), 0))
        self.reference_button = ttk.Button(bar, text="Compare with clean page…",
                                           command=self.toggle_reference)
        self.reference_button.pack(side="left", padx=(self.px(8), 0))
        self.spectrum_button = ttk.Button(bar, text="Show spectrum", command=self.toggle_spectrum)
        self.spectrum_button.pack(side="left", padx=(self.px(8), 0))
        self.file_label = ttk.Label(bar, style="Muted.TLabel", anchor="e")
        self.file_label.pack(side="right", fill="x", expand=True, padx=(self.px(12), 0))

    def make_status(self):
        bar = ttk.Frame(self.root, padding=(self.px(14), self.px(6)))
        bar.pack(side="bottom", fill="x")
        self.status = ttk.Label(bar, style="Muted.TLabel",
                                text="Open a photo or scan of an exam page to start.")
        self.status.pack(side="left")
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=self.px(140))
        ttk.Label(bar, style="Muted.TLabel",
                  text="Mouse wheel: zoom    Drag: move    Double-click: fit").pack(side="right")

    def make_sidebar(self):
        side = ttk.Frame(self.root, width=self.px(310), padding=(self.px(14), 0, 0, 0))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="Steps, in order", style="Title.TLabel").pack(anchor="w")

        buttons = ttk.Frame(side)
        buttons.pack(side="bottom", fill="x", pady=(self.px(8), 0))
        add = ttk.Menubutton(buttons, text="+  Add step")
        menu = tk.Menu(add, tearoff=False, font=("Segoe UI", 10), bg=CARD, fg=TEXT,
                       activebackground=ACCENT, activeforeground="white", bd=0)
        for method, (label, _) in STEPS.items():
            menu.add_command(label=label, command=lambda m=method: self.add_step(m))
        add["menu"] = menu
        add.pack(side="left")
        self.final_button = ttk.Button(buttons, command=self.reset_steps)
        self.final_button.pack(side="right")

        holder = ttk.Frame(side)
        holder.pack(fill="both", expand=True, pady=(self.px(6), 0))
        self.step_canvas = tk.Canvas(holder, bg=BACKGROUND, highlightthickness=0)
        bar = ttk.Scrollbar(holder, command=self.step_canvas.yview)
        self.step_canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.step_canvas.pack(side="left", fill="both", expand=True)
        self.step_frame = ttk.Frame(self.step_canvas)
        inside = self.step_canvas.create_window(0, 0, anchor="nw", window=self.step_frame)
        self.step_frame.bind("<Configure>", lambda event: self.step_canvas.configure(
            scrollregion=self.step_canvas.bbox("all")))
        self.step_canvas.bind("<Configure>", lambda event: self.step_canvas.itemconfigure(
            inside, width=event.width))

    def make_views(self):
        area = ttk.Frame(self.root, padding=(self.px(14), 0))
        area.pack(side="left", fill="both", expand=True)
        area.rowconfigure(1, weight=1)
        area.columnconfigure((0, 1), weight=1, uniform="view")
        gap = self.px(6)

        ttk.Label(area, text="Before", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        self.tabs = ttk.Frame(area)
        self.tabs.grid(row=0, column=1, sticky="w", padx=(gap, 0), pady=(0, gap))
        self.views, self.histograms, self.captions = [], [], []
        for column in (0, 1):
            padx = (0, gap) if column == 0 else (gap, 0)
            view = tk.Canvas(area, bg=VIEW, highlightthickness=1, highlightbackground=LINE,
                             width=10, height=10)
            view.grid(row=1, column=column, sticky="nsew", padx=padx)
            view.bind("<Configure>", lambda event: self.draw_images())
            view.bind("<MouseWheel>", self.on_wheel)
            view.bind("<ButtonPress-1>", self.on_press)
            view.bind("<B1-Motion>", self.on_drag)
            view.bind("<Double-Button-1>", lambda event: self.fit())
            caption = ttk.Label(area, style="Muted.TLabel")
            caption.grid(row=2, column=column, sticky="w", padx=padx, pady=(gap, 0))
            chart = tk.Canvas(area, bg=CARD, highlightthickness=1, highlightbackground=LINE,
                              width=10, height=self.px(90))
            chart.grid(row=3, column=column, sticky="ew", padx=padx, pady=(gap, 0))
            chart.bind("<Configure>", lambda event: self.draw_histograms())
            self.views.append(view)
            self.captions.append(caption)
            self.histograms.append(chart)
        ttk.Label(area, style="Muted.TLabel",
                  text="Histograms: black on the left, white on the right. "
                       "The height is logarithmic, so thin ink is visible."
                  ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(self.px(4), 0))

    # ---- the list of steps ----

    def draw_steps(self):
        for child in self.step_frame.winfo_children():
            child.destroy()
        if not self.steps:
            ttk.Label(self.step_frame, style="Muted.TLabel", wraplength=self.px(250),
                      text="No steps. Add one below.").pack(anchor="w", pady=self.px(10))
        for index, step in enumerate(self.steps):
            self.draw_step(index, step)
        # The wheel scrolls the list from anywhere inside it.
        pending = [self.step_canvas, self.step_frame]
        while pending:
            widget = pending.pop()
            widget.bind("<MouseWheel>", self.scroll_steps)
            pending.extend(widget.winfo_children())

    def scroll_steps(self, event):
        if self.step_frame.winfo_height() > self.step_canvas.winfo_height():
            self.step_canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"  # and never changes a drop-down list by accident

    def draw_step(self, index, step):
        border = tk.Frame(self.step_frame, bg=LINE, padx=1, pady=1)
        border.pack(fill="x", pady=(0, self.px(8)), padx=(0, self.px(6)))
        card = ttk.Frame(border, style="Card.TFrame", padding=self.px(8))
        card.pack(fill="x")
        card.columnconfigure(0, weight=1)
        label, names = STEPS[step.method]
        ttk.Label(card, text=f"{index + 1}. {label}", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w")
        actions = ttk.Frame(card, style="Card.TFrame")
        actions.grid(row=0, column=1, sticky="e")
        for text, command, enabled in (
            ("↑", lambda: self.move_step(index, -1), index > 0),
            ("↓", lambda: self.move_step(index, 1), index < len(self.steps) - 1),
            ("✕", lambda: self.remove_step(index), True),
        ):
            button = ttk.Button(actions, text=text, style="Small.TButton", command=command)
            button.state(["!disabled" if enabled else "disabled"])
            button.pack(side="left", padx=(self.px(2), 0))
        for row, name in enumerate(names):
            self.draw_parameter(card, 2 * row + 1, step, name)

    def draw_parameter(self, card, row, step, name):
        label, _, values = PARAMETERS[name]
        ttk.Label(card, text=label, style="CardMuted.TLabel").grid(
            row=row, column=0, sticky="w", pady=(self.px(6), 0))
        if isinstance(values, list):
            box = ttk.Combobox(card, values=values, state="readonly", width=11)
            box.set(step.settings[name])
            box.grid(row=row, column=1, sticky="e", pady=(self.px(6), 0))

            def choose(event):
                step.settings[name] = box.get()
                box.selection_clear()
                self.schedule()

            box.bind("<<ComboboxSelected>>", choose)
            return

        low, high, size = values
        shown = ttk.Label(card, style="Card.TLabel", text=self.format(name, step.settings[name]))
        shown.grid(row=row, column=1, sticky="e", pady=(self.px(6), 0))

        def change(position):
            value = low + round((float(position) - low) / size) * size
            value = value if isinstance(size, int) else round(value, 2)
            if value != step.settings[name]:
                step.settings[name] = value
                shown.configure(text=self.format(name, value))
                self.schedule()

        slider = ttk.Scale(card, from_=low, to=high, value=step.settings[name],
                           command=change, style="Card.Horizontal.TScale")
        slider.grid(row=row + 1, column=0, columnspan=2, sticky="ew", pady=(self.px(2), 0))

    @staticmethod
    def format(name, value):
        if name == "sigma" and value == 0:
            return "automatic"
        if name in ("window", "ksize"):
            return f"{value} × {value}"
        return f"{value:g}"

    def steps_changed(self):
        self.draw_steps()
        self.shown = len(self.steps)
        self.schedule()

    def add_step(self, method):
        self.steps.append(Step(method))
        self.steps_changed()
        self.root.update_idletasks()
        self.step_canvas.yview_moveto(1)

    def remove_step(self, index):
        del self.steps[index]
        self.steps_changed()

    def move_step(self, index, change):
        self.steps.insert(index + change, self.steps.pop(index))
        self.steps_changed()

    def is_final(self):
        return ([(step.method, step.settings) for step in self.steps]
                == [(method, default_settings(method)) for method in FINAL_PIPELINE])

    def reset_steps(self):
        """Go back to the steps and settings chosen in experiment 4."""
        names = ", ".join(STEPS[method][0].lower() for method in FINAL_PIPELINE)
        if self.is_final():
            self.note = f"These already are the final steps: {names}."
        else:
            self.note = f"Back to the final steps: {names}."
        self.status.configure(text=self.note)
        self.steps = [Step(method) for method in FINAL_PIPELINE]
        self.steps_changed()
        self.step_canvas.yview_moveto(0)

    # ---- opening and saving ----

    def ask_for_image(self, title):
        return filedialog.askopenfilename(title=title, filetypes=[
            ("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp"), ("All files", "*.*")])

    def open_image(self):
        path = self.ask_for_image("Open a page")
        if path:
            self.load(path)

    def load(self, path):
        try:
            image = read_gray(path)
        except (OSError, ValueError) as error:
            messagebox.showerror(TITLE, str(error))
            return
        self.path, self.image, self.reference = Path(path), image, None
        self.note = ""
        self.results, self.shown = [("input", image)], len(self.steps)
        self.spectra = {}
        self.zoom, self.centre = 1.0, [0.5, 0.5]
        rows, columns = image.shape
        self.file_label.configure(text=f"{self.path.name}   {columns} × {rows}")
        self.refresh()
        self.schedule(0)

    def toggle_reference(self):
        """Load a clean version of the same page to measure PSNR and SSIM, or remove it."""
        if self.reference is not None:
            self.reference = None
            self.refresh()
            return
        path = self.ask_for_image("Choose the clean version of this page")
        if not path:
            return
        try:
            reference = read_gray(path)
        except (OSError, ValueError) as error:
            messagebox.showerror(TITLE, str(error))
            return
        if min(*reference.shape, *self.image.shape) < 11:
            messagebox.showerror(TITLE, "Both images must be at least 11 × 11 pixels.")
            return
        self.resized = reference.shape != self.image.shape
        if self.resized:
            rows, columns = self.image.shape
            message = (f"The sizes are different.\n\nOpen image: {columns} × {rows}\n"
                       f"Clean page: {reference.shape[1]} × {reference.shape[0]}\n\n"
                       "PSNR and SSIM compare the two images pixel by pixel. They are only "
                       "useful when both show the same page in the same position. For two "
                       "different pages the numbers mean nothing.\n\n"
                       "Resize the clean page and compare anyway?")
            if not messagebox.askyesno(TITLE, message, icon="warning", default="no"):
                return
            reference = match_size(reference, self.image.shape)
        self.reference = reference
        self.refresh()

    def toggle_spectrum(self):
        """Switch both views between the page and its centred magnitude spectrum."""
        self.show_spectrum = not self.show_spectrum
        self.refresh()

    def save_result(self):
        if not self.can_save():
            return
        name, image = self.results[self.shown]
        path = filedialog.asksaveasfilename(
            title="Save the image on the right", defaultextension=".png",
            initialfile=f"{self.path.stem}_{name}.png",
            filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg")])
        if path:
            self.write([(Path(path), image)], f"Saved {path}")

    def save_all(self):
        if not self.can_save():
            return
        chosen = filedialog.askdirectory(title="Choose where to make the results folder")
        if chosen:
            folder = Path(chosen) / f"{self.path.stem}_steps"
            self.write([(folder / f"{index:02d}_{name}.png", image)
                        for index, (name, image) in enumerate(self.results)],
                       f"Saved {len(self.results)} images in {folder}")

    def write(self, files, message):
        try:
            for path, image in files:
                write_image(path, image)
        except (OSError, ValueError, cv2.error) as error:
            messagebox.showerror(TITLE, f"Could not save the image.\n{error}")
            return
        self.status.configure(text=message)

    def can_save(self):
        return self.image is not None and not self.working

    # ---- running the steps in the background, so the window never freezes ----

    def schedule(self, delay=250):
        """Run soon; wait a moment so that moving a slider does not start many runs."""
        self.update_buttons()
        if self.image is None:
            return
        self.run_number += 1
        self.working = True
        if not self.is_final():
            self.note = ""
        self.update_buttons()
        if self.timer:
            self.root.after_cancel(self.timer)
        self.timer = self.root.after(delay, self.start)

    def start(self):
        self.timer = None
        self.status.configure(text="Working…")
        self.progress.pack(side="left", padx=self.px(10))
        self.progress.start(12)
        functions = build_functions([(step.method, step.settings) for step in self.steps])
        threading.Thread(target=self.work, args=(self.run_number, self.image, functions),
                         daemon=True).start()

    def work(self, number, image, functions):
        start = time.perf_counter()
        try:
            results, error = run_pipeline(image, functions), None
        except Exception as problem:  # shown to the user instead of a silent failure
            results, error = None, problem
        self.messages.put((number, results, error, time.perf_counter() - start))

    def read_messages(self):
        while not self.messages.empty():
            number, results, error, seconds = self.messages.get()
            if number != self.run_number:
                continue  # the steps changed while this run was working
            self.working = False
            self.progress.stop()
            self.progress.pack_forget()
            if error:
                self.status.configure(text=f"Could not process the image: {error}")
            else:
                self.results, self.spectra = results, {}
                self.shown = min(self.shown, len(results) - 1)
                self.status.configure(text=f"{self.note} Done in {seconds:.2f} seconds.".strip())
            self.refresh()
        self.root.after(50, self.read_messages)

    # ---- showing the results ----

    def refresh(self):
        self.update_buttons()
        self.draw_tabs()
        self.draw_images()
        self.draw_histograms()
        self.draw_captions()

    def update_buttons(self):
        state = ["!disabled" if self.can_save() else "disabled"]
        self.save_button.state(state)
        self.save_all_button.state(state)
        opened = ["!disabled" if self.image is not None else "disabled"]
        self.reference_button.state(opened)
        self.spectrum_button.state(opened)
        self.spectrum_button.configure(
            text="Show page" if self.show_spectrum else "Show spectrum")
        self.final_button.configure(
            text="✓ Final pipeline" if self.is_final() else "Back to final pipeline")
        self.reference_button.configure(
            text="Remove clean page" if self.reference is not None else "Compare with clean page…")

    def draw_tabs(self):
        """One button for each step, to see the page after it."""
        for child in self.tabs.winfo_children():
            child.destroy()
        ttk.Label(self.tabs, text="After", style="Title.TLabel").pack(side="left")
        choice = tk.IntVar(value=self.shown)

        def choose():
            self.shown = choice.get()
            self.draw_images()
            self.draw_histograms()
            self.draw_captions()

        short = len(self.results) > 6  # no room for the names
        for index, (name, _) in enumerate(self.results[1:], 1):
            ttk.Radiobutton(self.tabs, text=index if short else f"{index} {name}", value=index, variable=choice,
                            style="Step.TRadiobutton", command=choose).pack(
                side="left", padx=(self.px(6), 0))
        self.tabs.choice = choice  # keep it alive while the buttons exist

    def pair(self):
        if not self.results:
            return []
        return [self.results[0][1], self.results[min(self.shown, len(self.results) - 1)][1]]

    def visible_pair(self):
        """What the two views show: the pages or, on one brightness scale, their spectra."""
        pair = self.pair()
        if not self.show_spectrum or not pair:
            return pair
        for image in pair:
            if id(image) not in self.spectra:
                self.spectra[id(image)] = magnitude_spectrum(image)
        before, after = (self.spectra[id(image)] for image in pair)
        top = max(before.max(), 1)
        return [np.clip(255 * s / top, 0, 255).astype(np.uint8) for s in (before, after)]

    def view_scale(self, view):
        rows, columns = self.image.shape
        fit = min(view.winfo_width() / columns, view.winfo_height() / rows)
        return fit * self.zoom

    def draw_images(self):
        for view, image in zip(self.views, self.visible_pair()):
            width, height = view.winfo_width(), view.winfo_height()
            if width < 20 or height < 20:
                continue
            scale = self.view_scale(view)
            rows, columns = image.shape
            # Cut out the visible part first, so that zooming in stays fast.
            x, y = self.centre[0] * columns, self.centre[1] * rows
            left = int(max(0, np.floor(x - width / 2 / scale)))
            right = int(min(columns, np.ceil(x + width / 2 / scale)))
            top = int(max(0, np.floor(y - height / 2 / scale)))
            bottom = int(min(rows, np.ceil(y + height / 2 / scale)))
            size = (max(1, round((right - left) * scale)), max(1, round((bottom - top) * scale)))
            method = cv2.INTER_AREA if scale < 1 else cv2.INTER_NEAREST
            visible = cv2.resize(image[top:bottom, left:right], size, interpolation=method)
            data = b"P5 %d %d 255\n" % size + visible.tobytes()
            self.photos[view] = tk.PhotoImage(master=self.root, data=data, format="ppm")
            view.delete("all")
            view.create_image(round(width / 2 + (left - x) * scale),
                              round(height / 2 + (top - y) * scale),
                              anchor="nw", image=self.photos[view])

    def draw_histograms(self):
        for chart, image in zip(self.histograms, self.pair()):
            width, height = chart.winfo_width(), chart.winfo_height()
            heights = np.log1p(histogram(image))
            heights = heights / heights.max() * (height - 10)
            points = [0, height]
            for level, value in enumerate(heights):
                points += [level * width / 256, height - value,
                           (level + 1) * width / 256, height - value]
            chart.delete("all")
            chart.create_polygon(*points, width, height, fill="#4a86cf", outline="")

    def draw_captions(self):
        for caption, image in zip(self.captions, self.pair()):
            text = f"Grey levels {image.min()}–{image.max()}, mean {image.mean():.0f}"
            if self.reference is not None:
                text += (f"     PSNR {psnr(self.reference, image):.2f} dB"
                         f"     SSIM {ssim(self.reference, image):.3f}")
                text += "  (rough, resized)" if self.resized else ""
            caption.configure(text=text)

    # ---- zooming and moving; both views move together ----

    def keep_inside(self):
        rows, columns = self.image.shape
        view = self.views[0]
        scale = self.view_scale(view)
        for axis, (length, window) in enumerate(((columns, view.winfo_width()),
                                                 (rows, view.winfo_height()))):
            half = window / 2 / scale / length
            self.centre[axis] = 0.5 if half >= 0.5 else min(max(self.centre[axis], half), 1 - half)

    def fit(self):
        self.zoom, self.centre = 1.0, [0.5, 0.5]
        self.draw_images()

    def on_wheel(self, event):
        if self.image is None:
            return
        rows, columns = self.image.shape
        # Keep the point under the mouse in the same place.
        offset = (event.x - event.widget.winfo_width() / 2,
                  event.y - event.widget.winfo_height() / 2)
        before = self.view_scale(event.widget)
        self.zoom = min(max(self.zoom * (1.25 if event.delta > 0 else 0.8), 1.0), 40.0)
        change = 1 / before - 1 / self.view_scale(event.widget)
        self.centre[0] += offset[0] * change / columns
        self.centre[1] += offset[1] * change / rows
        self.keep_inside()
        self.draw_images()

    def on_press(self, event):
        self.dragged_from = event.x, event.y

    def on_drag(self, event):
        if self.image is None:
            return
        rows, columns = self.image.shape
        scale = self.view_scale(event.widget)
        self.centre[0] -= (event.x - self.dragged_from[0]) / scale / columns
        self.centre[1] -= (event.y - self.dragged_from[1]) / scale / rows
        self.dragged_from = event.x, event.y
        self.keep_inside()
        self.draw_images()


def main():
    if sys.platform == "win32":
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on scaled screens
    root = tk.Tk()
    App(root, sys.argv[1] if len(sys.argv) > 1 else None)
    root.mainloop()


if __name__ == "__main__":
    main()
