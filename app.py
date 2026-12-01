"""Grafická desktopová aplikácia pre Zadanie 2 – Python (Rostyslav Makhlai)."""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from calculations import (
    MACHINE_PRESETS,
    MATERIAL_PRESETS,
    VAT_MULTIPLIER,
    calc_cutting_force,
    calc_cutting_force_array,
    calc_operating_cost,
    calc_operating_cost_array,
    compute_statistics,
    export_dataset_csv,
    filter_pairs,
    generate_random_values,
    parse_float,
    parse_int,
    reverse_values,
    shuffle_values,
    sort_values,
)


def _enable_dpi_awareness() -> None:
    """Zapne podporu High-DPI na systéme Windows pre ostré písmo."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


_enable_dpi_awareness()

# Tmavá paleta "Obsidian & Emerald / Amber"
BG_MAIN = "#0F1419"
BG_SURFACE = "#171E26"
BG_ELEVATED = "#1F2937"
BG_PLOT = "#111827"
BG_ROW_ALT = "#1B2430"
COLOR_BORDER = "#2A3644"

COLOR_EMERALD = "#10B981"
COLOR_EMERALD_HOVER = "#059669"
COLOR_EMERALD_DARK = "#064E3B"

COLOR_AMBER = "#F59E0B"
COLOR_AMBER_HOVER = "#D97706"
COLOR_AMBER_DARK = "#451A03"

COLOR_CYAN = "#38BDF8"
COLOR_CYAN_DARK = "#0C4A6E"

COLOR_TEXT = "#F3F4F6"
COLOR_MUTED = "#9CA3AF"
COLOR_SUBTLE = "#6B7280"
COLOR_BTN_SECONDARY = "#253140"
COLOR_BTN_SECONDARY_HOVER = "#324154"


@dataclass(frozen=True)
class FormulaProfile:
    """Konfigurácia jedného vzorca z aplikácie Mendix pre Rostyslavy Makhlai."""

    key: str
    tab_label: str
    title: str
    mendix_expr: str
    math_formula: str
    description: str
    array_input_name: str
    array_input_unit: str
    default_low: str
    default_high: str
    fixed_a_label: str
    fixed_a_default: str
    fixed_b_label: str
    fixed_b_default: str
    preset_label: str
    presets: dict[str, float]
    output_name: str
    output_symbol: str
    output_unit: str
    quick_label: str
    quick_default: str
    full_labels: tuple[str, str, str]
    full_defaults: tuple[str, str, str]


FORMULA_PROFILES: dict[str, FormulaProfile] = {
    "cutting_force": FormulaProfile(
        key="cutting_force",
        tab_label="Rezná sila (Fc)",
        title="1. Rezná sila pri obrábaní (Fc)",
        mendix_expr="$Vypocet1/SirkaZaberu * $Vypocet1/HrubkaTriesky * $Vypocet1/ReznyOdpor",
        math_formula="Fc = b · h · kc  [N]",
        description=(
            "Výpočet hlavnej reznej sily na základe šírky záberu b, "
            "hrúbky triesky h a merného rezného odporu materiálu kc."
        ),
        array_input_name="Šírka záberu b",
        array_input_unit="mm",
        default_low="1.0",
        default_high="12.0",
        fixed_a_label="Hrúbka triesky h [mm]",
        fixed_a_default="0.25",
        fixed_b_label="Rezný odpor kc [N/mm²]",
        fixed_b_default="1800",
        preset_label="Predvoľba materiálu (kc)",
        presets=MATERIAL_PRESETS,
        output_name="Rezná sila Fc",
        output_symbol="Fc",
        output_unit="N",
        quick_label="Šírka záberu b [mm]",
        quick_default="6.5",
        full_labels=(
            "Šírka záberu b [mm]",
            "Hrúbka triesky h [mm]",
            "Rezný odpor kc [N/mm²]",
        ),
        full_defaults=("6.5", "0.25", "1800"),
    ),
    "operating_cost": FormulaProfile(
        key="operating_cost",
        tab_label="Náklady stroja (€)",
        title="2. Náklady na prevádzku stroja s DPH",
        mendix_expr="$Vypocet2/VykonStroja * $Vypocet2/CasPrevadzky * $Vypocet2/CenaZaKwh * 1.20",
        math_formula="Náklady = P · t · cena · 1.20  [€]",
        description=(
            "Výpočet celkových nákladov elektrickej energie CNC stroja vrátane "
            "20 % DPH (koeficient 1.20) podľa príkonu P, času t a ceny za kWh."
        ),
        array_input_name="Čas prevádzky t",
        array_input_unit="h",
        default_low="0.5",
        default_high="24.0",
        fixed_a_label="Výkon stroja P [kW]",
        fixed_a_default="15.0",
        fixed_b_label="Cena za kWh [€/kWh]",
        fixed_b_default="0.22",
        preset_label="Predvoľba stroja (P)",
        presets=MACHINE_PRESETS,
        output_name="Náklady s DPH",
        output_symbol="N",
        output_unit="€",
        quick_label="Čas prevádzky t [h]",
        quick_default="8.0",
        full_labels=(
            "Výkon stroja P [kW]",
            "Čas prevádzky t [h]",
            "Cena za kWh [€/kWh]",
        ),
        full_defaults=("15.0", "8.0", "0.22"),
    ),
}

CHART_STYLES: tuple[tuple[str, str], ...] = (
    ("line_area", "Čiara + plocha"),
    ("bar_line", "Stĺpce + čiara"),
    ("scatter_trend", "Body + trend"),
)

TABLE_FILTERS: tuple[tuple[str, str], ...] = (
    ("all", "Všetky"),
    ("above_mean", "Nad priemerom"),
    ("below_mean", "Pod priemerom"),
    ("top_10", "Top 10 max"),
    ("bottom_10", "Top 10 min"),
)


class CncAnalyticsApp:
    """Hlavná desktopová aplikácia CNC Analýza & Náklady pre Rostyslava Makhlai."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("CNC Analýza & Náklady | Rostyslav Makhlai – Zadanie 2")

        raw_dpi = self.root.winfo_fpixels("1i") / 96.0
        self.ui_scale = max(1.0, min(raw_dpi, 2.0))

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        init_w = min(int(1360 * self.ui_scale), max(640, screen_w - 60))
        init_h = min(int(860 * self.ui_scale), max(480, screen_h - 80))
        self.root.geometry(f"{init_w}x{init_h}")
        self.root.minsize(600, 440)
        self.root.configure(bg=BG_MAIN)

        self.active_mode: str = "cutting_force"
        self.order_state: str = "Náhodné"
        self.input_values: list[float] = []
        self.calculated_values: list[float] = []
        self.history_entries: list[tuple[str, str, str, str]] = []
        self._last_viewport_size: tuple[int, int] | None = None

        # Premenné ovládania
        self.count_var = tk.StringVar(value="60")
        self.low_var = tk.StringVar(value=FORMULA_PROFILES["cutting_force"].default_low)
        self.high_var = tk.StringVar(value=FORMULA_PROFILES["cutting_force"].default_high)
        self.fixed_a_var = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].fixed_a_default
        )
        self.fixed_b_var = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].fixed_b_default
        )
        self.preset_var = tk.StringVar(value="")

        self.chart_style_var = tk.StringVar(value="line_area")
        self.dual_axis_var = tk.BooleanVar(value=True)
        self.show_mean_var = tk.BooleanVar(value=True)

        self.table_filter_var = tk.StringVar(value="all")
        self.table_count_var = tk.StringVar(value="Zobrazené: 0")

        self.quick_input_var = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].quick_default
        )
        self.quick_result_var = tk.StringVar(value="-")

        self.full_var_1 = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].full_defaults[0]
        )
        self.full_var_2 = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].full_defaults[1]
        )
        self.full_var_3 = tk.StringVar(
            value=FORMULA_PROFILES["cutting_force"].full_defaults[2]
        )
        self.full_formula_preview_var = tk.StringVar(value="")
        self.full_result_var = tk.StringVar(value="-")

        # Kolekcie widgetov
        self.mode_buttons: dict[str, tk.Button] = {}
        self.chart_style_buttons: dict[str, tk.Button] = {}
        self.filter_buttons: dict[str, tk.Button] = {}
        self._button_palettes: dict[tk.Button, tuple[str, str]] = {}
        self.kpi_primary_labels: dict[str, tk.Label] = {}
        self.kpi_secondary_labels: dict[str, tk.Label] = {}

        self._configure_styles()
        self._build_scrollable_viewport()
        self._build_ui()
        self._bind_mousewheel()
        self.switch_mode("cutting_force")
        self._sync_viewport_scrollregion()

    # ------------------------------------------------------------------
    # Štýly a posuvný hlavný priestor
    # ------------------------------------------------------------------
    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Dark.TNotebook",
            background=BG_MAIN,
            borderwidth=0,
            tabmargins=(0, 0, 0, 0),
        )
        style.configure(
            "Dark.TNotebook.Tab",
            background=BG_SURFACE,
            foreground=COLOR_MUTED,
            font=("Segoe UI", 9, "bold"),
            padding=(14, 8),
            borderwidth=0,
        )
        style.map(
            "Dark.TNotebook.Tab",
            background=[("selected", BG_ELEVATED), ("active", BG_ELEVATED)],
            foreground=[("selected", COLOR_EMERALD), ("active", COLOR_TEXT)],
        )

        style.configure(
            "Dark.Treeview",
            font=("Consolas", 9),
            rowheight=26,
            background=BG_SURFACE,
            fieldbackground=BG_SURFACE,
            foreground=COLOR_TEXT,
            borderwidth=0,
        )
        style.configure(
            "Dark.Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background=BG_ELEVATED,
            foreground=COLOR_TEXT,
            relief=tk.FLAT,
            padding=(8, 6),
            borderwidth=0,
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", COLOR_EMERALD_DARK)],
            foreground=[("selected", COLOR_TEXT)],
        )

        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_ELEVATED,
            background=BG_ELEVATED,
            foreground=COLOR_TEXT,
            arrowcolor=COLOR_EMERALD,
            bordercolor=COLOR_BORDER,
            lightcolor=COLOR_BORDER,
            darkcolor=COLOR_BORDER,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", BG_ELEVATED)],
            selectbackground=[("readonly", BG_ELEVATED)],
            selectforeground=[("readonly", COLOR_TEXT)],
        )
        self.root.option_add("*TCombobox*Listbox.background", BG_ELEVATED)
        self.root.option_add("*TCombobox*Listbox.foreground", COLOR_TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", COLOR_EMERALD_DARK)
        self.root.option_add("*TCombobox*Listbox.selectForeground", COLOR_TEXT)

        style.configure(
            "Dark.Vertical.TScrollbar",
            background=BG_ELEVATED,
            troughcolor=BG_MAIN,
            bordercolor=BG_MAIN,
            arrowcolor=COLOR_MUTED,
        )
        style.configure(
            "Dark.Horizontal.TScrollbar",
            background=BG_ELEVATED,
            troughcolor=BG_MAIN,
            bordercolor=BG_MAIN,
            arrowcolor=COLOR_MUTED,
        )

    def _build_scrollable_viewport(self) -> None:
        container = tk.Frame(self.root, bg=BG_MAIN)
        container.pack(fill=tk.BOTH, expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.viewport_canvas = tk.Canvas(
            container, bg=BG_MAIN, highlightthickness=0, bd=0
        )
        self.v_scrollbar = ttk.Scrollbar(
            container,
            orient=tk.VERTICAL,
            command=self.viewport_canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.h_scrollbar = ttk.Scrollbar(
            container,
            orient=tk.HORIZONTAL,
            command=self.viewport_canvas.xview,
            style="Dark.Horizontal.TScrollbar",
        )
        self.viewport_canvas.configure(
            yscrollcommand=self.v_scrollbar.set,
            xscrollcommand=self.h_scrollbar.set,
        )

        self.viewport_canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.h_scrollbar.grid(row=1, column=0, sticky="ew")

        self.content_frame = tk.Frame(self.viewport_canvas, bg=BG_MAIN)
        self._canvas_window_id = self.viewport_canvas.create_window(
            (0, 0), window=self.content_frame, anchor="nw"
        )

        self.viewport_canvas.bind(
            "<Configure>", lambda _e: self._sync_viewport_scrollregion()
        )
        self.content_frame.bind(
            "<Configure>", lambda _e: self._sync_viewport_scrollregion()
        )

    def _sync_viewport_scrollregion(self) -> None:
        canvas_w = self.viewport_canvas.winfo_width()
        canvas_h = self.viewport_canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = self.root.winfo_width() or int(1360 * self.ui_scale)
        if canvas_h <= 1:
            canvas_h = self.root.winfo_height() or int(860 * self.ui_scale)

        min_w = max(int(1140 * self.ui_scale), self.content_frame.winfo_reqwidth())
        min_h = max(int(760 * self.ui_scale), self.content_frame.winfo_reqheight())

        target_w = max(canvas_w, min_w)
        target_h = max(canvas_h, min_h)

        if self._last_viewport_size == (target_w, target_h):
            return
        self._last_viewport_size = (target_w, target_h)

        self.viewport_canvas.itemconfigure(
            self._canvas_window_id, width=target_w, height=target_h
        )
        self.viewport_canvas.configure(scrollregion=(0, 0, target_w, target_h))

    def _is_inside_scrollable_child(self, widget: tk.Widget | None) -> bool:
        curr = widget
        while curr is not None:
            if curr in (getattr(self, "data_tree", None), getattr(self, "history_tree", None)):
                return True
            curr = getattr(curr, "master", None)
        return False

    def _wheel_step(self, delta: int) -> int:
        if delta == 0:
            return 0
        steps = int(-delta / 120)
        if steps == 0:
            return -1 if delta > 0 else 1
        return steps

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self._is_inside_scrollable_child(event.widget):
            return
        first, last = self.viewport_canvas.yview()
        if first > 0.0 or last < 1.0:
            step = self._wheel_step(event.delta)
            if step:
                self.viewport_canvas.yview_scroll(step, "units")

    def _on_shift_mousewheel(self, event: tk.Event) -> None:
        first, last = self.viewport_canvas.xview()
        if first > 0.0 or last < 1.0:
            step = self._wheel_step(event.delta)
            if step:
                self.viewport_canvas.xview_scroll(step, "units")

    def _bind_mousewheel(self) -> None:
        self.root.bind("<MouseWheel>", self._on_mousewheel, add="+")
        self.root.bind("<Shift-MouseWheel>", self._on_shift_mousewheel, add="+")

    # ------------------------------------------------------------------
    # Pomocné prvky používateľského rozhrania
    # ------------------------------------------------------------------
    def _set_button_palette(
        self, btn: tk.Button, normal_bg: str, hover_bg: str, fg: str
    ) -> None:
        self._button_palettes[btn] = (normal_bg, hover_bg)
        btn.configure(bg=normal_bg, fg=fg, activebackground=hover_bg, activeforeground=fg)

    def _make_button(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str,
        fg: str,
        hover_bg: str,
        font: tuple[str, int, str] | tuple[str, int] = ("Segoe UI", 9, "bold"),
        padx: int = 12,
        pady: int = 7,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=font,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            padx=padx,
            pady=pady,
        )
        self._set_button_palette(btn, bg, hover_bg, fg)
        btn.bind(
            "<Enter>",
            lambda _e, b=btn: b.configure(bg=self._button_palettes[b][1]),
        )
        btn.bind(
            "<Leave>",
            lambda _e, b=btn: b.configure(bg=self._button_palettes[b][0]),
        )
        return btn

    def _make_entry(
        self,
        parent: tk.Widget,
        textvariable: tk.StringVar,
        width: int = 14,
        accent: str = COLOR_EMERALD,
    ) -> tuple[tk.Frame, tk.Entry]:
        box = tk.Frame(
            parent,
            bg=BG_ELEVATED,
            highlightbackground=COLOR_BORDER,
            highlightcolor=accent,
            highlightthickness=1,
            padx=8,
            pady=5,
        )
        entry = tk.Entry(
            box,
            textvariable=textvariable,
            width=width,
            bd=0,
            highlightthickness=0,
            bg=BG_ELEVATED,
            fg=COLOR_TEXT,
            insertbackground=accent,
            font=("Consolas", 10),
        )
        entry.pack(fill=tk.X)
        entry.bind(
            "<FocusIn>",
            lambda _e, f=box, col=accent: f.configure(highlightbackground=col),
        )
        entry.bind(
            "<FocusOut>",
            lambda _e, f=box: f.configure(highlightbackground=COLOR_BORDER),
        )
        return box, entry

    def _make_card(
        self,
        parent: tk.Widget,
        title: str = "",
        accent_color: str | None = None,
        padx: int = 12,
        pady: int = 10,
        bottom_gap: int = 10,
    ) -> tk.Frame:
        wrapper = tk.Frame(
            parent,
            bg=BG_SURFACE,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
        )
        wrapper.pack(fill=tk.X, pady=(0, bottom_gap))
        if accent_color:
            tk.Frame(wrapper, bg=accent_color, height=3).pack(fill=tk.X)

        inner = tk.Frame(wrapper, bg=BG_SURFACE, padx=padx, pady=pady)
        inner.pack(fill=tk.BOTH, expand=True)
        if title:
            tk.Label(
                inner,
                text=title,
                bg=BG_SURFACE,
                fg=COLOR_TEXT,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 8))
        return inner

    # ------------------------------------------------------------------
    # Stavba hlavného rozloženia
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self._build_command_bar()
        self._build_kpi_strip()

        workspace = tk.Frame(self.content_frame, bg=BG_MAIN, padx=16, pady=10)
        workspace.pack(fill=tk.BOTH, expand=True)
        workspace.grid_columnconfigure(0, weight=7, minsize=int(720 * self.ui_scale))
        workspace.grid_columnconfigure(1, weight=3, minsize=int(360 * self.ui_scale))
        workspace.grid_rowconfigure(0, weight=1)

        stage_panel = tk.Frame(workspace, bg=BG_MAIN)
        stage_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._build_main_stage(stage_panel)

        drawer_panel = tk.Frame(workspace, bg=BG_MAIN)
        drawer_panel.grid(row=0, column=1, sticky="nsew")
        self._build_right_drawer(drawer_panel)

    def _build_command_bar(self) -> None:
        bar = tk.Frame(self.content_frame, bg=BG_SURFACE, padx=18, pady=11)
        bar.pack(fill=tk.X)
        tk.Frame(self.content_frame, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        left_box = tk.Frame(bar, bg=BG_SURFACE)
        left_box.pack(side=tk.LEFT)
        tk.Label(
            left_box,
            text="CNC Analýza & Náklady",
            bg=BG_SURFACE,
            fg=COLOR_TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(side=tk.LEFT)
        tk.Label(
            left_box,
            text="Rostyslav Makhlai · Zadanie 2",
            bg=COLOR_EMERALD_DARK,
            fg=COLOR_EMERALD,
            font=("Segoe UI", 8, "bold"),
            padx=9,
            pady=3,
        ).pack(side=tk.LEFT, padx=(10, 0))

        mode_box = tk.Frame(bar, bg=BG_MAIN, padx=4, pady=4)
        mode_box.pack(side=tk.LEFT, padx=(28, 12))
        for idx, (mode_key, profile) in enumerate(FORMULA_PROFILES.items()):
            btn = self._make_button(
                mode_box,
                text=profile.tab_label,
                command=lambda m=mode_key: self.switch_mode(m),
                bg=BG_MAIN,
                fg=COLOR_MUTED,
                hover_bg=BG_ELEVATED,
                font=("Segoe UI", 9, "bold"),
                padx=14,
                pady=6,
            )
            btn.pack(side=tk.LEFT, padx=(4 if idx > 0 else 0, 0))
            self.mode_buttons[mode_key] = btn

        util_box = tk.Frame(bar, bg=BG_SURFACE)
        util_box.pack(side=tk.RIGHT)
        self.export_csv_btn = self._make_button(
            util_box,
            text="Export CSV",
            command=self.export_csv_dialog,
            bg=COLOR_BTN_SECONDARY,
            fg=COLOR_TEXT,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            padx=11,
            pady=6,
        )
        self.export_csv_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.save_png_btn = self._make_button(
            util_box,
            text="Uložiť graf PNG",
            command=self.save_chart_png_dialog,
            bg=COLOR_BTN_SECONDARY,
            fg=COLOR_CYAN,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            padx=11,
            pady=6,
        )
        self.save_png_btn.pack(side=tk.LEFT)

    def _build_kpi_strip(self) -> None:
        strip = tk.Frame(self.content_frame, bg=BG_MAIN, padx=16, pady=10)
        strip.pack(fill=tk.X)

        kpi_specs = [
            ("count", "Počet hodnôt", COLOR_CYAN),
            ("min", "Minimum", COLOR_AMBER),
            ("max", "Maximum", COLOR_EMERALD),
            ("mean", "Priemer", COLOR_CYAN),
            ("median", "Medián & Rozpätie / Súčet", COLOR_EMERALD),
        ]
        for idx, (key, label, accent) in enumerate(kpi_specs):
            strip.columnconfigure(idx, weight=1, uniform="kpi")
            card = tk.Frame(
                strip,
                bg=BG_SURFACE,
                highlightbackground=COLOR_BORDER,
                highlightthickness=1,
            )
            card.grid(
                row=0,
                column=idx,
                sticky="nsew",
                padx=(0 if idx == 0 else 6, 0),
            )
            tk.Frame(card, bg=accent, height=3).pack(fill=tk.X)
            inner = tk.Frame(card, bg=BG_SURFACE, padx=10, pady=8)
            inner.pack(fill=tk.BOTH, expand=True)

            tk.Label(
                inner,
                text=label.upper(),
                bg=BG_SURFACE,
                fg=COLOR_MUTED,
                font=("Segoe UI", 7, "bold"),
                anchor="w",
            ).pack(fill=tk.X)

            p_lbl = tk.Label(
                inner,
                text="-",
                bg=BG_SURFACE,
                fg=COLOR_TEXT,
                font=("Consolas", 11, "bold"),
                anchor="w",
            )
            p_lbl.pack(fill=tk.X, pady=(3, 1))

            s_lbl = tk.Label(
                inner,
                text="-",
                bg=BG_SURFACE,
                fg=COLOR_MUTED,
                font=("Consolas", 8),
                anchor="w",
            )
            s_lbl.pack(fill=tk.X)

            self.kpi_primary_labels[key] = p_lbl
            self.kpi_secondary_labels[key] = s_lbl

    def _build_main_stage(self, parent: tk.Frame) -> None:
        self.notebook = ttk.Notebook(parent, style="Dark.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_chart = tk.Frame(self.notebook, bg=BG_SURFACE)
        self.tab_table = tk.Frame(self.notebook, bg=BG_SURFACE)
        self.tab_calc = tk.Frame(self.notebook, bg=BG_SURFACE)

        self.notebook.add(self.tab_chart, text="Porovnávací graf")
        self.notebook.add(self.tab_table, text="Tabuľka dát a filter")
        self.notebook.add(self.tab_calc, text="Kalkulačka & História")

        self._build_chart_tab()
        self._build_table_tab()
        self._build_calculator_tab()

    def _build_chart_tab(self) -> None:
        controls = tk.Frame(self.tab_chart, bg=BG_ELEVATED, padx=12, pady=8)
        controls.pack(fill=tk.X)
        tk.Frame(self.tab_chart, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        tk.Label(
            controls,
            text="Typ grafu:",
            bg=BG_ELEVATED,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        for idx, (style_key, style_label) in enumerate(CHART_STYLES):
            btn = self._make_button(
                controls,
                text=style_label,
                command=lambda s=style_key: self.set_chart_style(s),
                bg=BG_SURFACE,
                fg=COLOR_MUTED,
                hover_bg=COLOR_BTN_SECONDARY_HOVER,
                font=("Segoe UI", 8, "bold"),
                padx=10,
                pady=4,
            )
            btn.pack(side=tk.LEFT, padx=(4 if idx > 0 else 0, 0))
            self.chart_style_buttons[style_key] = btn

        right_opts = tk.Frame(controls, bg=BG_ELEVATED)
        right_opts.pack(side=tk.RIGHT)

        tk.Checkbutton(
            right_opts,
            text="Dve osi Y",
            variable=self.dual_axis_var,
            command=self.update_chart,
            bg=BG_ELEVATED,
            fg=COLOR_TEXT,
            selectcolor=BG_SURFACE,
            activebackground=BG_ELEVATED,
            activeforeground=COLOR_TEXT,
            font=("Segoe UI", 8, "bold"),
            highlightthickness=0,
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Checkbutton(
            right_opts,
            text="Zobraziť priemer",
            variable=self.show_mean_var,
            command=self.update_chart,
            bg=BG_ELEVATED,
            fg=COLOR_CYAN,
            selectcolor=BG_SURFACE,
            activebackground=BG_ELEVATED,
            activeforeground=COLOR_CYAN,
            font=("Segoe UI", 8, "bold"),
            highlightthickness=0,
        ).pack(side=tk.LEFT)

        plot_frame = tk.Frame(self.tab_chart, bg=BG_SURFACE, padx=8, pady=8)
        plot_frame.pack(fill=tk.BOTH, expand=True)

        self.figure = Figure(figsize=(7.2, 4.6), dpi=100, facecolor=BG_SURFACE)
        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().configure(bg=BG_SURFACE, highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        toolbar_frame = tk.Frame(plot_frame, bg=BG_SURFACE)
        toolbar_frame.pack(fill=tk.X, pady=(4, 0))
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self._style_matplotlib_toolbar()
        self.toolbar.update()

        self._refresh_chart_style_buttons()

    def _style_matplotlib_toolbar(self) -> None:
        try:
            self.toolbar.config(background=BG_SURFACE)
            self.toolbar._message_label.config(
                background=BG_SURFACE, foreground=COLOR_MUTED
            )
            for child in self.toolbar.winfo_children():
                try:
                    child.config(background=BG_SURFACE)
                except tk.TclError:
                    pass
        except tk.TclError:
            pass

    def _build_table_tab(self) -> None:
        filter_bar = tk.Frame(self.tab_table, bg=BG_ELEVATED, padx=12, pady=8)
        filter_bar.pack(fill=tk.X)
        tk.Frame(self.tab_table, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        tk.Label(
            filter_bar,
            text="Filter:",
            bg=BG_ELEVATED,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        for idx, (f_key, f_label) in enumerate(TABLE_FILTERS):
            btn = self._make_button(
                filter_bar,
                text=f_label,
                command=lambda k=f_key: self.set_table_filter(k),
                bg=BG_SURFACE,
                fg=COLOR_MUTED,
                hover_bg=COLOR_BTN_SECONDARY_HOVER,
                font=("Segoe UI", 8, "bold"),
                padx=9,
                pady=4,
            )
            btn.pack(side=tk.LEFT, padx=(4 if idx > 0 else 0, 0))
            self.filter_buttons[f_key] = btn

        tk.Label(
            filter_bar,
            textvariable=self.table_count_var,
            bg=BG_ELEVATED,
            fg=COLOR_CYAN,
            font=("Consolas", 8, "bold"),
        ).pack(side=tk.RIGHT)

        tree_frame = tk.Frame(self.tab_table, bg=BG_SURFACE, padx=10, pady=10)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        columns = ("idx", "input", "calc", "diff", "level")
        self.data_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            style="Dark.Treeview",
        )
        self.data_tree.heading("idx", text="#")
        self.data_tree.heading("input", text="Pôvodná hodnota")
        self.data_tree.heading("calc", text="Vypočítaná hodnota")
        self.data_tree.heading("diff", text="Odchýlka od priemeru")
        self.data_tree.heading("level", text="Úroveň")

        self.data_tree.column("idx", width=55, anchor="center", stretch=False)
        self.data_tree.column("input", width=155, anchor="e")
        self.data_tree.column("calc", width=165, anchor="e")
        self.data_tree.column("diff", width=155, anchor="e")
        self.data_tree.column("level", width=100, anchor="center")

        self.data_tree.tag_configure("even", background=BG_SURFACE)
        self.data_tree.tag_configure("odd", background=BG_ROW_ALT)

        tree_scroll = ttk.Scrollbar(
            tree_frame,
            orient=tk.VERTICAL,
            command=self.data_tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.data_tree.configure(yscrollcommand=tree_scroll.set)
        self.data_tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll.grid(row=0, column=1, sticky="ns")

        self._refresh_filter_buttons()

    def _build_calculator_tab(self) -> None:
        container = tk.Frame(self.tab_calc, bg=BG_SURFACE, padx=14, pady=12)
        container.pack(fill=tk.BOTH, expand=True)

        calc_card = self._make_card(
            container,
            title="Podrobná kalkulačka vzorca (ľubovoľné hodnoty)",
            accent_color=COLOR_EMERALD,
            bottom_gap=12,
        )

        grid = tk.Frame(calc_card, bg=BG_SURFACE)
        grid.pack(fill=tk.X, pady=(0, 10))
        grid.columnconfigure(0, weight=1, uniform="full_in")
        grid.columnconfigure(1, weight=1, uniform="full_in")
        grid.columnconfigure(2, weight=1, uniform="full_in")

        self.full_lbl_1 = tk.Label(
            grid, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.full_lbl_1.grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 3))
        self.full_lbl_2 = tk.Label(
            grid, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.full_lbl_2.grid(row=0, column=1, sticky="w", padx=6, pady=(0, 3))
        self.full_lbl_3 = tk.Label(
            grid, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.full_lbl_3.grid(row=0, column=2, sticky="w", padx=(6, 0), pady=(0, 3))

        box1, _ = self._make_entry(grid, self.full_var_1, accent=COLOR_EMERALD)
        box1.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        box2, _ = self._make_entry(grid, self.full_var_2, accent=COLOR_EMERALD)
        box2.grid(row=1, column=1, sticky="ew", padx=6)
        box3, _ = self._make_entry(grid, self.full_var_3, accent=COLOR_EMERALD)
        box3.grid(row=1, column=2, sticky="ew", padx=(6, 0))

        action_bar = tk.Frame(calc_card, bg=BG_SURFACE)
        action_bar.pack(fill=tk.X)
        self.full_calc_btn = self._make_button(
            action_bar,
            text="Vypočítať vzorec",
            command=self.calculate_full,
            bg=COLOR_EMERALD,
            fg="#052E16",
            hover_bg=COLOR_EMERALD_HOVER,
            font=("Segoe UI", 9, "bold"),
            padx=16,
            pady=7,
        )
        self.full_calc_btn.pack(side=tk.LEFT)

        res_box = tk.Frame(
            action_bar,
            bg=BG_ELEVATED,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
            padx=12,
            pady=6,
        )
        res_box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(12, 0))
        tk.Label(
            res_box,
            textvariable=self.full_formula_preview_var,
            bg=BG_ELEVATED,
            fg=COLOR_MUTED,
            font=("Consolas", 8),
            anchor="w",
        ).pack(fill=tk.X)
        tk.Label(
            res_box,
            textvariable=self.full_result_var,
            bg=BG_ELEVATED,
            fg=COLOR_EMERALD,
            font=("Consolas", 13, "bold"),
            anchor="w",
        ).pack(fill=tk.X)

        hist_head = tk.Frame(container, bg=BG_SURFACE)
        hist_head.pack(fill=tk.X, pady=(2, 6))
        tk.Label(
            hist_head,
            text="História ručných výpočtov",
            bg=BG_SURFACE,
            fg=COLOR_TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT)
        self.clear_hist_btn = self._make_button(
            hist_head,
            text="Vymazať históriu",
            command=self.clear_history,
            bg=COLOR_BTN_SECONDARY,
            fg=COLOR_MUTED,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=4,
        )
        self.clear_hist_btn.pack(side=tk.RIGHT)

        hist_wrap = tk.Frame(
            container,
            bg=BG_SURFACE,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
        )
        hist_wrap.pack(fill=tk.BOTH, expand=True)
        hist_wrap.grid_rowconfigure(0, weight=1)
        hist_wrap.grid_columnconfigure(0, weight=1)

        self.history_tree = ttk.Treeview(
            hist_wrap,
            columns=("time", "mode", "inputs", "result"),
            show="headings",
            style="Dark.Treeview",
        )
        self.history_tree.heading("time", text="Čas")
        self.history_tree.heading("mode", text="Vzorec")
        self.history_tree.heading("inputs", text="Vstupné parametre")
        self.history_tree.heading("result", text="Výsledok")

        self.history_tree.column("time", width=80, anchor="center", stretch=False)
        self.history_tree.column("mode", width=130, anchor="w", stretch=False)
        self.history_tree.column("inputs", width=260, anchor="w")
        self.history_tree.column("result", width=130, anchor="e")

        self.history_tree.tag_configure("even", background=BG_SURFACE)
        self.history_tree.tag_configure("odd", background=BG_ROW_ALT)

        h_scroll = ttk.Scrollbar(
            hist_wrap,
            orient=tk.VERTICAL,
            command=self.history_tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.history_tree.configure(yscrollcommand=h_scroll.set)
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        h_scroll.grid(row=0, column=1, sticky="ns")

    def _build_right_drawer(self, parent: tk.Frame) -> None:
        # Karta A: Aktívny vzorec z Mendixu
        formula_card = self._make_card(
            parent, title="Aktívny vzorec (Mendix)", accent_color=COLOR_CYAN
        )
        self.formula_title_lbl = tk.Label(
            formula_card,
            text="",
            bg=BG_SURFACE,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        )
        self.formula_title_lbl.pack(fill=tk.X, pady=(0, 5))

        code_box = tk.Frame(
            formula_card,
            bg=BG_PLOT,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
            padx=9,
            pady=7,
        )
        code_box.pack(fill=tk.X, pady=(0, 6))
        self.formula_math_lbl = tk.Label(
            code_box,
            text="",
            bg=BG_PLOT,
            fg=COLOR_EMERALD,
            font=("Consolas", 11, "bold"),
            anchor="w",
        )
        self.formula_math_lbl.pack(fill=tk.X)
        self.formula_mendix_lbl = tk.Label(
            code_box,
            text="",
            bg=BG_PLOT,
            fg=COLOR_CYAN,
            font=("Consolas", 7),
            anchor="w",
            wraplength=int(320 * self.ui_scale),
            justify=tk.LEFT,
        )
        self.formula_mendix_lbl.pack(fill=tk.X, pady=(3, 0))

        self.formula_desc_lbl = tk.Label(
            formula_card,
            text="",
            bg=BG_SURFACE,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
            justify=tk.LEFT,
            wraplength=int(325 * self.ui_scale),
            anchor="w",
        )
        self.formula_desc_lbl.pack(fill=tk.X)

        # Karta B: Generátor poľa & Parametre
        gen_card = self._make_card(
            parent, title="Generátor poľa & Parametre", accent_color=COLOR_EMERALD
        )
        row1 = tk.Frame(gen_card, bg=BG_SURFACE)
        row1.pack(fill=tk.X, pady=(0, 6))
        row1.columnconfigure(0, weight=1, uniform="g1")
        row1.columnconfigure(1, weight=1, uniform="g1")
        row1.columnconfigure(2, weight=1, uniform="g1")

        tk.Label(
            row1, text="Počet (≥ 50)", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=(0, 4), pady=(0, 2))
        tk.Label(
            row1, text="Min rozsah", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        ).grid(row=0, column=1, sticky="w", padx=4, pady=(0, 2))
        tk.Label(
            row1, text="Max rozsah", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        ).grid(row=0, column=2, sticky="w", padx=(4, 0), pady=(0, 2))

        c_box, _ = self._make_entry(row1, self.count_var, width=8, accent=COLOR_AMBER)
        c_box.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        l_box, _ = self._make_entry(row1, self.low_var, width=8, accent=COLOR_AMBER)
        l_box.grid(row=1, column=1, sticky="ew", padx=4)
        h_box, _ = self._make_entry(row1, self.high_var, width=8, accent=COLOR_AMBER)
        h_box.grid(row=1, column=2, sticky="ew", padx=(4, 0))

        row2 = tk.Frame(gen_card, bg=BG_SURFACE)
        row2.pack(fill=tk.X, pady=(0, 6))
        row2.columnconfigure(0, weight=1, uniform="g2")
        row2.columnconfigure(1, weight=1, uniform="g2")

        self.fixed_a_lbl = tk.Label(
            row2, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.fixed_a_lbl.grid(row=0, column=0, sticky="w", padx=(0, 4), pady=(0, 2))
        self.fixed_b_lbl = tk.Label(
            row2, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.fixed_b_lbl.grid(row=0, column=1, sticky="w", padx=(4, 0), pady=(0, 2))

        fa_box, _ = self._make_entry(row2, self.fixed_a_var, width=10, accent=COLOR_EMERALD)
        fa_box.grid(row=1, column=0, sticky="ew", padx=(0, 4))
        fb_box, _ = self._make_entry(row2, self.fixed_b_var, width=10, accent=COLOR_EMERALD)
        fb_box.grid(row=1, column=1, sticky="ew", padx=(4, 0))

        self.preset_lbl = tk.Label(
            gen_card, text="", bg=BG_SURFACE, fg=COLOR_MUTED, font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.preset_lbl.pack(fill=tk.X, pady=(2, 2))
        self.preset_combo = ttk.Combobox(
            gen_card,
            textvariable=self.preset_var,
            state="readonly",
            style="Dark.TCombobox",
            font=("Segoe UI", 9),
        )
        self.preset_combo.pack(fill=tk.X, pady=(0, 8))
        self.preset_combo.bind("<<ComboboxSelected>>", lambda _e: self.apply_preset())

        btn_row = tk.Frame(gen_card, bg=BG_SURFACE)
        btn_row.pack(fill=tk.X)
        btn_row.columnconfigure(0, weight=1, uniform="gb")
        btn_row.columnconfigure(1, weight=1, uniform="gb")

        self.generate_btn = self._make_button(
            btn_row,
            text="Vygenerovať pole",
            command=self.generate_array,
            bg=COLOR_EMERALD,
            fg="#052E16",
            hover_bg=COLOR_EMERALD_HOVER,
            font=("Segoe UI", 9, "bold"),
            pady=7,
        )
        self.generate_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.recalc_btn = self._make_button(
            btn_row,
            text="Prepočítať",
            command=self.recalculate_array,
            bg=COLOR_BTN_SECONDARY,
            fg=COLOR_EMERALD,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 9, "bold"),
            pady=7,
        )
        self.recalc_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # Karta C: Operácie s poľom
        ops_card = self._make_card(
            parent, title="Operácie s poľom", accent_color=COLOR_AMBER
        )
        ops_grid = tk.Frame(ops_card, bg=BG_SURFACE)
        ops_grid.pack(fill=tk.X)
        ops_grid.columnconfigure(0, weight=1, uniform="ops")
        ops_grid.columnconfigure(1, weight=1, uniform="ops")

        self.sort_asc_btn = self._make_button(
            ops_grid,
            text="Zoradiť ↑",
            command=lambda: self.sort_array(descending=False),
            bg=BG_ELEVATED,
            fg=COLOR_TEXT,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            pady=6,
        )
        self.sort_asc_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))

        self.sort_desc_btn = self._make_button(
            ops_grid,
            text="Zoradiť ↓",
            command=lambda: self.sort_array(descending=True),
            bg=BG_ELEVATED,
            fg=COLOR_TEXT,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            pady=6,
        )
        self.sort_desc_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 6))

        self.reverse_btn = self._make_button(
            ops_grid,
            text="Otočiť poradie",
            command=self.reverse_array,
            bg=BG_ELEVATED,
            fg=COLOR_AMBER,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            pady=6,
        )
        self.reverse_btn.grid(row=1, column=0, sticky="ew", padx=(0, 4))

        self.shuffle_btn = self._make_button(
            ops_grid,
            text="Premiešať",
            command=self.shuffle_array,
            bg=BG_ELEVATED,
            fg=COLOR_CYAN,
            hover_bg=COLOR_BTN_SECONDARY_HOVER,
            font=("Segoe UI", 8, "bold"),
            pady=6,
        )
        self.shuffle_btn.grid(row=1, column=1, sticky="ew", padx=(4, 0))

        # Karta D: Rýchly výpočet pre ľubovoľné číslo
        quick_card = self._make_card(
            parent,
            title="Rýchly výpočet (ľubovoľné číslo)",
            accent_color=COLOR_EMERALD,
            bottom_gap=0,
        )
        self.quick_input_lbl = tk.Label(
            quick_card,
            text="",
            bg=BG_SURFACE,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )
        self.quick_input_lbl.pack(fill=tk.X, pady=(0, 3))

        q_row = tk.Frame(quick_card, bg=BG_SURFACE)
        q_row.pack(fill=tk.X, pady=(0, 8))
        q_box, q_entry = self._make_entry(q_row, self.quick_input_var, accent=COLOR_EMERALD)
        q_box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        q_entry.bind("<Return>", lambda _e: self.calculate_quick())

        self.quick_calc_btn = self._make_button(
            q_row,
            text="Vypočítať",
            command=self.calculate_quick,
            bg=COLOR_EMERALD,
            fg="#052E16",
            hover_bg=COLOR_EMERALD_HOVER,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
        )
        self.quick_calc_btn.pack(side=tk.RIGHT)

        res_panel = tk.Frame(
            quick_card,
            bg=BG_PLOT,
            highlightbackground=COLOR_EMERALD_DARK,
            highlightthickness=1,
            padx=10,
            pady=7,
        )
        res_panel.pack(fill=tk.X)
        tk.Label(
            res_panel,
            text="Výsledok vzorca:",
            bg=BG_PLOT,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8),
            anchor="w",
        ).pack(fill=tk.X)
        tk.Label(
            res_panel,
            textvariable=self.quick_result_var,
            bg=BG_PLOT,
            fg=COLOR_EMERALD,
            font=("Consolas", 12, "bold"),
            anchor="w",
        ).pack(fill=tk.X)

    # ------------------------------------------------------------------
    # Stavové a vizuálne pomocníky
    # ------------------------------------------------------------------
    def _profile(self) -> FormulaProfile:
        return FORMULA_PROFILES[self.active_mode]

    @staticmethod
    def _fmt(value: float) -> str:
        abs_v = abs(value)
        if abs_v >= 10000:
            return f"{value:,.1f}".replace(",", " ")
        if abs_v >= 100:
            return f"{value:.2f}"
        return f"{value:.3f}"

    def _refresh_mode_buttons(self) -> None:
        for key, btn in self.mode_buttons.items():
            if key == self.active_mode:
                self._set_button_palette(
                    btn, COLOR_EMERALD, COLOR_EMERALD_HOVER, "#052E16"
                )
            else:
                self._set_button_palette(btn, BG_MAIN, BG_ELEVATED, COLOR_MUTED)

    def _refresh_chart_style_buttons(self) -> None:
        selected = self.chart_style_var.get()
        for key, btn in self.chart_style_buttons.items():
            if key == selected:
                self._set_button_palette(
                    btn, COLOR_EMERALD_DARK, COLOR_EMERALD_DARK, COLOR_EMERALD
                )
            else:
                self._set_button_palette(
                    btn, BG_SURFACE, COLOR_BTN_SECONDARY_HOVER, COLOR_MUTED
                )

    def _refresh_filter_buttons(self) -> None:
        selected = self.table_filter_var.get()
        for key, btn in self.filter_buttons.items():
            if key == selected:
                self._set_button_palette(
                    btn, COLOR_CYAN_DARK, COLOR_CYAN_DARK, COLOR_CYAN
                )
            else:
                self._set_button_palette(
                    btn, BG_SURFACE, COLOR_BTN_SECONDARY_HOVER, COLOR_MUTED
                )

    def _read_fixed_params(self) -> tuple[float, float]:
        val_a = parse_float(self.fixed_a_var.get())
        val_b = parse_float(self.fixed_b_var.get())
        return val_a, val_b

    def _compute_for_array(
        self, values: list[float], param_a: float, param_b: float
    ) -> list[float]:
        if self.active_mode == "cutting_force":
            return calc_cutting_force_array(values, param_a, param_b)
        return calc_operating_cost_array(param_a, values, param_b)

    def _append_history(self, inputs_desc: str, result_desc: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        mode_name = self._profile().tab_label
        entry = (timestamp, mode_name, inputs_desc, result_desc)
        self.history_entries.insert(0, entry)
        tag = "even" if len(self.history_entries) % 2 == 1 else "odd"
        self.history_tree.insert("", 0, values=entry, tags=(tag,))

    # ------------------------------------------------------------------
    # Hlavná logika prepínania a výpočtov
    # ------------------------------------------------------------------
    def switch_mode(self, mode: str) -> None:
        """Prepne aktívny vzorec a inicializuje parametre aj vstupné pole."""
        if mode not in FORMULA_PROFILES:
            raise ValueError(f"Neznámy režim: {mode}")
        self.active_mode = mode
        profile = self._profile()
        self._refresh_mode_buttons()

        self.formula_title_lbl.configure(text=profile.title)
        self.formula_math_lbl.configure(text=profile.math_formula)
        self.formula_mendix_lbl.configure(text=profile.mendix_expr)
        self.formula_desc_lbl.configure(text=profile.description)

        self.low_var.set(profile.default_low)
        self.high_var.set(profile.default_high)
        self.fixed_a_lbl.configure(text=profile.fixed_a_label)
        self.fixed_b_lbl.configure(text=profile.fixed_b_label)
        self.fixed_a_var.set(profile.fixed_a_default)
        self.fixed_b_var.set(profile.fixed_b_default)

        preset_names = list(profile.presets.keys())
        self.preset_lbl.configure(text=profile.preset_label)
        self.preset_combo.configure(values=preset_names)
        if preset_names:
            self.preset_var.set(preset_names[0])

        self.quick_input_lbl.configure(text=profile.quick_label)
        self.quick_input_var.set(profile.quick_default)

        self.full_lbl_1.configure(text=profile.full_labels[0])
        self.full_lbl_2.configure(text=profile.full_labels[1])
        self.full_lbl_3.configure(text=profile.full_labels[2])
        self.full_var_1.set(profile.full_defaults[0])
        self.full_var_2.set(profile.full_defaults[1])
        self.full_var_3.set(profile.full_defaults[2])

        self.data_tree.heading(
            "input", text=f"{profile.array_input_name} [{profile.array_input_unit}]"
        )
        self.data_tree.heading(
            "calc", text=f"{profile.output_name} [{profile.output_unit}]"
        )

        self.generate_array()
        self.calculate_quick(record_history=False)
        self.calculate_full(record_history=False)

    def apply_preset(self, preset_name: str | None = None) -> None:
        """Aplikuje vybranú predvoľbu materiálu alebo stroja a prepočíta pole."""
        name = preset_name if preset_name is not None else self.preset_var.get()
        profile = self._profile()
        if name not in profile.presets:
            return
        self.preset_var.set(name)
        preset_val = profile.presets[name]
        if self.active_mode == "cutting_force":
            self.fixed_b_var.set(f"{preset_val:g}")
        else:
            self.fixed_a_var.set(f"{preset_val:g}")
        self.recalculate_array()

    def generate_array(self) -> None:
        """Vygeneruje nové pole náhodných hodnôt (min. 50) a vypočíta výsledky."""
        try:
            count = parse_int(self.count_var.get())
            low = parse_float(self.low_var.get())
            high = parse_float(self.high_var.get())
            param_a, param_b = self._read_fixed_params()
            generated = generate_random_values(count, low, high, decimals=2)
            calculated = self._compute_for_array(generated, param_a, param_b)
        except ValueError as exc:
            messagebox.showerror("Chyba vstupu", str(exc))
            return

        self.input_values = generated
        self.calculated_values = calculated
        self.order_state = "Náhodné"
        self._refresh_all_views()

    def recalculate_array(self) -> None:
        """Prepočíta existujúce pole hodnôt podľa aktuálnych parametrov."""
        if not self.input_values:
            self.generate_array()
            return
        try:
            param_a, param_b = self._read_fixed_params()
            self.calculated_values = self._compute_for_array(
                self.input_values, param_a, param_b
            )
        except ValueError as exc:
            messagebox.showerror("Chyba vstupu", str(exc))
            return

        self._refresh_all_views()

    def sort_array(self, descending: bool = False) -> None:
        """Zoradí pole hodnôt (vzostupne alebo zostupne) a prepočíta výsledky."""
        if not self.input_values:
            return
        try:
            param_a, param_b = self._read_fixed_params()
            sorted_inputs = sort_values(self.input_values, descending=descending)
            self.calculated_values = self._compute_for_array(
                sorted_inputs, param_a, param_b
            )
            self.input_values = sorted_inputs
        except ValueError as exc:
            messagebox.showerror("Chyba prepočtu", str(exc))
            return

        self.order_state = "Zostupne ↓" if descending else "Vzostupne ↑"
        self._refresh_all_views()

    def reverse_array(self) -> None:
        """Obráti poradie prvkov v poli a zachová spárované výsledky."""
        if not self.input_values:
            return
        self.input_values = reverse_values(self.input_values)
        self.calculated_values = reverse_values(self.calculated_values)
        self.order_state = "Otočené"
        self._refresh_all_views()

    def shuffle_array(self) -> None:
        """Náhodne premieša poradie prvkov v poli."""
        if not self.input_values:
            return
        try:
            param_a, param_b = self._read_fixed_params()
            shuffled = shuffle_values(self.input_values)
            self.calculated_values = self._compute_for_array(
                shuffled, param_a, param_b
            )
            self.input_values = shuffled
        except ValueError as exc:
            messagebox.showerror("Chyba prepočtu", str(exc))
            return

        self.order_state = "Premiešané"
        self._refresh_all_views()

    def set_chart_style(self, style_key: str) -> None:
        """Prepne typ grafu a prekreslí porovnávaciu vizualizáciu."""
        self.chart_style_var.set(style_key)
        self._refresh_chart_style_buttons()
        self.update_chart()

    def set_table_filter(self, filter_key: str) -> None:
        """Nastaví filter tabuľky dát a aktualizuje riadky."""
        self.table_filter_var.set(filter_key)
        self._refresh_filter_buttons()
        self.update_table()

    def calculate_quick(self, record_history: bool = True) -> None:
        """Vypočíta aktívny vzorec pre ľubovoľné jedno číslo s aktívnymi parametrami."""
        profile = self._profile()
        try:
            quick_val = parse_float(self.quick_input_var.get())
            param_a, param_b = self._read_fixed_params()
            if self.active_mode == "cutting_force":
                result = calc_cutting_force(quick_val, param_a, param_b)
                inputs_text = (
                    f"b={quick_val:g} mm, h={param_a:g} mm, kc={param_b:g} N/mm²"
                )
            else:
                result = calc_operating_cost(param_a, quick_val, param_b)
                inputs_text = (
                    f"P={param_a:g} kW, t={quick_val:g} h, cena={param_b:g} €/kWh"
                )
        except ValueError as exc:
            if record_history:
                messagebox.showerror("Chyba výpočtu", str(exc))
            return

        formatted_res = f"{self._fmt(result)} {profile.output_unit}"
        self.quick_result_var.set(f"{profile.output_symbol} = {formatted_res}")
        if record_history:
            self._append_history(inputs_text, formatted_res)

    def calculate_full(self, record_history: bool = True) -> None:
        """Vypočíta aktívny vzorec pre ľubovoľné všetky tri vstupné premenné."""
        profile = self._profile()
        try:
            v1 = parse_float(self.full_var_1.get())
            v2 = parse_float(self.full_var_2.get())
            v3 = parse_float(self.full_var_3.get())
            if self.active_mode == "cutting_force":
                result = calc_cutting_force(v1, v2, v3)
                preview = f"Fc = {v1:g} · {v2:g} · {v3:g}"
                inputs_text = f"b={v1:g} mm, h={v2:g} mm, kc={v3:g} N/mm²"
            else:
                result = calc_operating_cost(v1, v2, v3)
                preview = f"Náklady = {v1:g} · {v2:g} · {v3:g} · {VAT_MULTIPLIER:.2f}"
                inputs_text = f"P={v1:g} kW, t={v2:g} h, cena={v3:g} €/kWh"
        except ValueError as exc:
            if record_history:
                messagebox.showerror("Chyba výpočtu", str(exc))
            return

        formatted_res = f"{result:.2f} {profile.output_unit}"
        self.full_formula_preview_var.set(preview)
        self.full_result_var.set(f"{profile.output_symbol} = {formatted_res}")
        if record_history:
            self._append_history(inputs_text, formatted_res)

    def clear_history(self) -> None:
        """Vymaže históriu ručných výpočtov."""
        self.history_entries.clear()
        for item_id in self.history_tree.get_children():
            self.history_tree.delete(item_id)

    # ------------------------------------------------------------------
    # Aktualizácia KPI, tabuľky a grafu
    # ------------------------------------------------------------------
    def _refresh_all_views(self) -> None:
        self.update_kpis()
        self.update_table()
        self.update_chart()

    def update_kpis(self) -> None:
        """Aktualizuje horný pruh s KPI kartami."""
        if not self.input_values or not self.calculated_values:
            return
        profile = self._profile()
        in_stats = compute_statistics(self.input_values)
        calc_stats = compute_statistics(self.calculated_values)

        self.kpi_primary_labels["count"].configure(
            text=f"{int(in_stats['count'])} prvkov"
        )
        self.kpi_secondary_labels["count"].configure(
            text=f"Poradie: {self.order_state}"
        )

        self.kpi_primary_labels["min"].configure(
            text=f"{self._fmt(calc_stats['min'])} {profile.output_unit}"
        )
        self.kpi_secondary_labels["min"].configure(
            text=f"Vstup: {self._fmt(in_stats['min'])} {profile.array_input_unit}"
        )

        self.kpi_primary_labels["max"].configure(
            text=f"{self._fmt(calc_stats['max'])} {profile.output_unit}"
        )
        self.kpi_secondary_labels["max"].configure(
            text=f"Vstup: {self._fmt(in_stats['max'])} {profile.array_input_unit}"
        )

        self.kpi_primary_labels["mean"].configure(
            text=f"{self._fmt(calc_stats['mean'])} {profile.output_unit}"
        )
        self.kpi_secondary_labels["mean"].configure(
            text=f"Vstup: {self._fmt(in_stats['mean'])} {profile.array_input_unit}"
        )

        self.kpi_primary_labels["median"].configure(
            text=f"Med: {self._fmt(calc_stats['median'])} {profile.output_unit}"
        )
        self.kpi_secondary_labels["median"].configure(
            text=f"Δ={self._fmt(calc_stats['range'])} · ∑={self._fmt(calc_stats['total'])}"
        )

    def update_table(self) -> None:
        """Aktualizuje tabuľku hodnôt podľa aktívneho filtra."""
        for item_id in self.data_tree.get_children():
            self.data_tree.delete(item_id)

        if not self.input_values or not self.calculated_values:
            self.table_count_var.set("Zobrazené: 0")
            return

        stats = compute_statistics(self.calculated_values)
        calc_mean = stats["mean"]
        calc_min = stats["min"]
        calc_span = stats["range"]

        rows = filter_pairs(
            self.input_values, self.calculated_values, self.table_filter_var.get()
        )
        for pos, (orig_idx, in_val, calc_val) in enumerate(rows):
            diff = calc_val - calc_mean
            ratio = ((calc_val - calc_min) / calc_span) if calc_span > 0 else 0.5
            if ratio < 0.33:
                level = "Nízka"
            elif ratio < 0.67:
                level = "Stredná"
            else:
                level = "Vysoká"

            tag = "even" if pos % 2 == 0 else "odd"
            self.data_tree.insert(
                "",
                tk.END,
                values=(
                    orig_idx,
                    f"{in_val:.2f}",
                    f"{calc_val:.2f}",
                    f"{diff:+.2f}",
                    level,
                ),
                tags=(tag,),
            )

        self.table_count_var.set(
            f"Zobrazené: {len(rows)} z {len(self.calculated_values)} riadkov"
        )

    def update_chart(self) -> None:
        """Vykreslí porovnávací tmavý graf pôvodných a vypočítaných hodnôt."""
        self.figure.clear()
        if not self.input_values or not self.calculated_values:
            self.canvas.draw_idle()
            return

        profile = self._profile()
        style_key = self.chart_style_var.get()
        dual_axis = self.dual_axis_var.get()
        show_mean = self.show_mean_var.get()

        x = np.arange(1, len(self.input_values) + 1)
        in_arr = np.array(self.input_values, dtype=float)
        calc_arr = np.array(self.calculated_values, dtype=float)

        ax1 = self.figure.add_subplot(111)
        ax1.set_facecolor(BG_PLOT)
        ax1.grid(True, color=COLOR_BORDER, linestyle="--", linewidth=0.6, alpha=0.65)
        ax1.set_axisbelow(True)
        for spine_name in ("top",):
            ax1.spines[spine_name].set_visible(False)
        ax1.spines["bottom"].set_color(COLOR_BORDER)
        ax1.spines["left"].set_color(COLOR_AMBER if dual_axis else COLOR_BORDER)
        ax1.spines["right"].set_color(COLOR_EMERALD if dual_axis else COLOR_BORDER)
        ax1.tick_params(axis="x", colors=COLOR_MUTED, labelsize=8.5)
        ax1.tick_params(
            axis="y",
            colors=COLOR_AMBER if dual_axis else COLOR_TEXT,
            labelsize=8.5,
        )
        ax1.set_xlabel("Poradové číslo hodnoty (index)", color=COLOR_MUTED, fontsize=9)

        in_label = f"Pôvodné: {profile.array_input_name} [{profile.array_input_unit}]"
        calc_label = f"Vypočítané: {profile.output_name} [{profile.output_unit}]"

        target_ax2 = ax1.twinx() if dual_axis else ax1
        if dual_axis:
            target_ax2.patch.set_visible(False)
            target_ax2.grid(False)
            target_ax2.spines["top"].set_visible(False)
            target_ax2.spines["bottom"].set_visible(False)
            target_ax2.spines["left"].set_visible(False)
            target_ax2.spines["right"].set_color(COLOR_EMERALD)
            target_ax2.tick_params(axis="y", colors=COLOR_EMERALD, labelsize=8.5)

        if style_key == "line_area":
            ax1.plot(
                x,
                in_arr,
                color=COLOR_AMBER,
                linewidth=1.8,
                marker="o",
                markersize=2.8,
                label=in_label,
                zorder=3,
            )
            ax1.fill_between(x, in_arr, color=COLOR_AMBER, alpha=0.14, zorder=2)

            target_ax2.plot(
                x,
                calc_arr,
                color=COLOR_EMERALD,
                linewidth=2.2,
                marker="s",
                markersize=3.0,
                label=calc_label,
                zorder=4,
            )
            target_ax2.fill_between(
                x, calc_arr, color=COLOR_EMERALD, alpha=0.16, zorder=2
            )
        elif style_key == "bar_line":
            ax1.bar(
                x,
                in_arr,
                width=0.62,
                color=COLOR_AMBER,
                alpha=0.50,
                label=in_label,
                zorder=2,
            )
            target_ax2.plot(
                x,
                calc_arr,
                color=COLOR_EMERALD,
                linewidth=2.3,
                marker="o",
                markersize=3.2,
                label=calc_label,
                zorder=4,
            )
        else:
            ax1.scatter(
                x,
                in_arr,
                s=28,
                color=COLOR_AMBER,
                alpha=0.82,
                label=in_label,
                zorder=3,
            )
            target_ax2.scatter(
                x,
                calc_arr,
                s=32,
                color=COLOR_EMERALD,
                alpha=0.88,
                label=calc_label,
                zorder=4,
            )
            if len(x) >= 2 and np.ptp(x) > 0:
                slope, intercept = np.polyfit(x, calc_arr, 1)
                trend_y = slope * x + intercept
                target_ax2.plot(
                    x,
                    trend_y,
                    color=COLOR_CYAN,
                    linewidth=2.0,
                    linestyle="-.",
                    label=f"Trend ({profile.output_symbol})",
                    zorder=5,
                )

        if show_mean:
            in_mean = float(np.mean(in_arr))
            calc_mean = float(np.mean(calc_arr))
            ax1.axhline(
                in_mean,
                color=COLOR_AMBER,
                linestyle=":",
                linewidth=1.3,
                alpha=0.85,
                label=f"Priemer vstupu ({self._fmt(in_mean)})",
            )
            target_ax2.axhline(
                calc_mean,
                color=COLOR_CYAN,
                linestyle="--",
                linewidth=1.4,
                alpha=0.90,
                label=f"Priemer výpočtu ({self._fmt(calc_mean)})",
            )

        if dual_axis:
            ax1.set_ylabel(
                f"{profile.array_input_name} [{profile.array_input_unit}]",
                color=COLOR_AMBER,
                fontsize=9,
                fontweight="bold",
            )
            target_ax2.set_ylabel(
                f"{profile.output_name} [{profile.output_unit}]",
                color=COLOR_EMERALD,
                fontsize=9,
                fontweight="bold",
            )
        else:
            ax1.set_ylabel(
                f"Hodnota ({profile.array_input_unit} / {profile.output_unit})",
                color=COLOR_TEXT,
                fontsize=9,
                fontweight="bold",
            )

        handles_1, labels_1 = ax1.get_legend_handles_labels()
        if dual_axis:
            handles_2, labels_2 = target_ax2.get_legend_handles_labels()
            all_handles = handles_1 + handles_2
            all_labels = labels_1 + labels_2
        else:
            all_handles = handles_1
            all_labels = labels_1

        ax1.set_title(
            f"Porovnanie pôvodných a vypočítaných hodnôt – {profile.tab_label} ({self.order_state})",
            color=COLOR_TEXT,
            fontsize=10.5,
            fontweight="bold",
            pad=12,
        )

        legend = ax1.legend(
            all_handles,
            all_labels,
            loc="upper left",
            facecolor=BG_ELEVATED,
            edgecolor=COLOR_BORDER,
            fontsize=8,
            framealpha=0.92,
        )
        for text in legend.get_texts():
            text.set_color(COLOR_TEXT)

        self.figure.tight_layout(pad=1.3)
        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # Export dát a grafu
    # ------------------------------------------------------------------
    def export_csv_to_path(self, filepath: str) -> None:
        """Exportuje aktuálne pôvodné a vypočítané dáta do zadaného CSV súboru."""
        profile = self._profile()
        export_dataset_csv(
            filepath=filepath,
            formula_title=f"{profile.title} | {profile.math_formula}",
            input_header=f"{profile.array_input_name} [{profile.array_input_unit}]",
            output_header=f"{profile.output_name} [{profile.output_unit}]",
            input_values=self.input_values,
            calc_values=self.calculated_values,
        )

    def export_csv_dialog(self) -> None:
        """Otvorí dialóg na uloženie CSV exportu."""
        if not self.input_values:
            messagebox.showwarning("Export CSV", "Nie sú k dispozícii žiadne dáta.")
            return
        filepath = filedialog.asksaveasfilename(
            title="Exportovať dáta do CSV",
            defaultextension=".csv",
            initialfile=f"rostyslav_makhlai_{self.active_mode}.csv",
            filetypes=[("CSV súbor", "*.csv"), ("Všetky súbory", "*.*")],
        )
        if not filepath:
            return
        try:
            self.export_csv_to_path(filepath)
        except OSError as exc:
            messagebox.showerror("Chyba exportu", str(exc))
            return
        messagebox.showinfo("Export CSV", f"Dáta boli uložené do:\n{filepath}")

    def save_chart_png_dialog(self) -> None:
        """Otvorí dialóg na uloženie porovnávacieho grafu ako PNG obrázok."""
        filepath = filedialog.asksaveasfilename(
            title="Uložiť graf ako PNG",
            defaultextension=".png",
            initialfile=f"rostyslav_makhlai_{self.active_mode}_graf.png",
            filetypes=[("PNG obrázok", "*.png"), ("Všetky súbory", "*.*")],
        )
        if not filepath:
            return
        try:
            self.figure.savefig(filepath, dpi=180, facecolor=BG_SURFACE)
        except OSError as exc:
            messagebox.showerror("Chyba uloženia grafu", str(exc))
            return
        messagebox.showinfo("Uložiť graf PNG", f"Graf bol uložený do:\n{filepath}")


def main() -> None:
    root = tk.Tk()
    CncAnalyticsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
