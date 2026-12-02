"""GES quvvati kalkulyatori.

N = H · Q · g · η_gen · η_tur  (kVt)

Hisob-kitob funksiyalari oynadan mustaqil, shuning uchun ularni alohida
sinash mumkin (test_ges.py). Oyna faqat run_gui() ichida yaratiladi.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:  # tkinter bo‘lmagan muhitda (masalan, testlarda) hisob ishlayveradi
    tk = ttk = None

TITLE = "GES quvvati kalkulyatori"
FORMULA = "N = H · Q · g · η gen · η tur"
G_STANDARD = 9.81
UNITS = {"kVt": 1.0, "MVt": 1000.0}


# --------------------------------------------------------------------------
# Og‘ish darajalari va ehtimoliy sabablar
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Level:
    limit: float  # |og‘ish| ning yuqori chegarasi, %
    title: str
    note: str
    color: str


LEVELS = (
    Level(2, "Me’yorda",
          "Haqiqiy quvvat hisoblanganga mos keladi.", "#1fa463"),
    Level(5, "Kichik og‘ish",
          "Odatda o‘lchash aniqligi doirasida, lekin kuzatib borish foydali.", "#d99100"),
    Level(10, "Sezilarli og‘ish",
          "Sabablarini tekshirish tavsiya etiladi.", "#e8780c"),
    Level(math.inf, "Katta og‘ish",
          "Shoshilinch tekshirish kerak: o‘lchov asboblari va agregat holatini ko‘rib chiqing.",
          "#e5484d"),
)

CAUSES_BELOW = (
    "haqiqiy FIK kiritilganidan past (yeyilish, kavitatsiya)",
    "napor yo‘qotishlari (suv o‘tkazgich, panjara tiqilishi); H brutto olingan bo‘lishi mumkin",
    "Q yuqori baholangan yoki yo‘naltiruvchi apparat to‘liq ochilmagan",
)
CAUSES_ABOVE = (
    "haqiqiy FIK kiritilganidan yuqori",
    "H yoki Q o‘lchovi past baholangan",
    "kiritilgan FIK ehtiyotkorlik bilan past olingan",
)
CAUSES_MIN_DEVIATION = 2  # shundan kichik og‘ishda sabablar ko‘rsatilmaydi, %


# --------------------------------------------------------------------------
# Kiritishni o‘qish va tekshirish
# --------------------------------------------------------------------------
def parse_number(text: str) -> float | None:
    """'1 250,5' -> 1250.5. Bo‘sh matn -> None. Noto‘g‘ri matn -> ValueError."""
    cleaned = text.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if not cleaned:
        return None
    value = float(cleaned)
    if not math.isfinite(value):
        raise ValueError("cheksiz yoki NaN")
    return value


def normalize_efficiency(value: float) -> float:
    """FIK ni 0–1 oralig‘iga keltiradi: 96 -> 0.96. Chegaradan chiqsa ValueError."""
    eta = value / 100 if value > 1 else value
    if not 0 < eta <= 1:
        raise ValueError("FIK 0 dan katta va 100 % dan oshmasligi kerak")
    return eta


# --------------------------------------------------------------------------
# Hisob-kitob
# --------------------------------------------------------------------------
def calculate_power(head: float, flow: float, g: float,
                    eta_gen: float, eta_tur: float) -> float:
    """Quvvat, kVt. H [m], Q [m³/s], g [m/s²]; η lar 0–1 oralig‘ida."""
    if head <= 0 or flow <= 0 or g <= 0:
        raise ValueError("H, Q va g noldan katta bo‘lishi kerak")
    return head * flow * g * eta_gen * eta_tur


@dataclass(frozen=True)
class Comparison:
    calculated: float         # hisoblangan quvvat, kVt
    actual: float             # joriy (haqiqiy) quvvat, kVt
    difference: float         # actual - calculated, kVt
    percent: float            # og‘ish, hisoblanganga nisbatan, %
    level: Level
    causes: tuple             # ehtimoliy sabablar (kichik og‘ishda bo‘sh)
    assumed_efficiency: float  # kiritilgan umumiy FIK (0–1)
    real_efficiency: float     # joriy quvvatdan kelib chiqqan umumiy FIK (0–1)


def pick_level(percent: float) -> Level:
    deviation = abs(percent)
    return next(level for level in LEVELS if deviation <= level.limit)


def compare(head: float, flow: float, g: float,
            eta_gen: float, eta_tur: float, actual_kw: float) -> Comparison:
    calculated = calculate_power(head, flow, g, eta_gen, eta_tur)
    difference = actual_kw - calculated
    percent = difference / calculated * 100
    causes = ()
    if abs(percent) > CAUSES_MIN_DEVIATION:
        causes = CAUSES_BELOW if difference < 0 else CAUSES_ABOVE
    return Comparison(
        calculated=calculated,
        actual=actual_kw,
        difference=difference,
        percent=percent,
        level=pick_level(percent),
        causes=causes,
        assumed_efficiency=eta_gen * eta_tur,
        real_efficiency=actual_kw / (head * flow * g),
    )


# --------------------------------------------------------------------------
# Matn ko‘rinishi
# --------------------------------------------------------------------------
def fmt(number: float, digits: int = 3) -> str:
    text = f"{number:,.{digits}f}".replace(",", " ")
    return text.rstrip("0").rstrip(".") if "." in text else text


def format_power(power_kw: float, eta_total: float) -> str:
    return (f"N = {fmt(power_kw)} kVt\n"
            f"{fmt(power_kw / 1000)} MVt\n"
            f"η umumiy = {fmt(eta_total)}")


def format_comparison(c: Comparison) -> str:
    sign = "+" if c.difference > 0 else ("−" if c.difference < 0 else "")
    lines = [
        f"{c.level.title}: {sign}{fmt(abs(c.difference))} kVt "
        f"({sign}{fmt(abs(c.percent), 2)} %)",
        f"Hisoblangan: {fmt(c.calculated)} kVt, joriy: {fmt(c.actual)} kVt",
        "",
        c.level.note,
    ]
    if c.causes:
        title = ("Quvvat kam bo‘lishining ehtimoliy sabablari:" if c.difference < 0
                 else "Quvvat ko‘p bo‘lishining ehtimoliy sabablari:")
        lines += ["", title, *("• " + cause for cause in c.causes)]
    lines += ["", f"Haqiqiy umumiy FIK = {fmt(c.real_efficiency * 100, 2)} % "
                  f"(kiritilgan: {fmt(c.assumed_efficiency * 100, 2)} %)"]
    if c.real_efficiency > 1:
        lines.append("FIK 100 % dan oshdi, kiritilgan ma’lumotlarni tekshiring.")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Oyna
# --------------------------------------------------------------------------
FIELDS = (
    ("H", "H — sathlar farqi (napor), m", ""),
    ("Q", "Q — suv sarfi, m³/s", ""),
    ("g", "g — erkin tushish tezlanishi, m/s²", str(G_STANDARD)),
    ("eg", "η generator (0–1 yoki %)", "0.96"),
    ("et", "η turbina (0–1 yoki %)", "0.90"),
)
FONT = "Segoe UI"


def run_gui() -> None:
    root = tk.Tk()
    root.title(TITLE)
    root.geometry("520x760")
    root.minsize(420, 620)

    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)

    ttk.Label(frame, text=f"⚡ {TITLE}", font=(FONT, 15, "bold")).grid(sticky="w")
    ttk.Label(frame, text=FORMULA, foreground="#1a8fd6").grid(sticky="w", pady=(0, 8))

    variables = {}
    for key, label, default in FIELDS:
        ttk.Label(frame, text=label).grid(sticky="w", pady=(8, 0))
        variables[key] = tk.StringVar(value=default)
        ttk.Entry(frame, textvariable=variables[key], font=(FONT, 12)).grid(sticky="ew")

    ttk.Label(frame, text="N joriy — haqiqiy quvvat (ixtiyoriy)").grid(sticky="w", pady=(8, 0))
    actual_row = ttk.Frame(frame)
    actual_row.grid(sticky="ew")
    actual_row.columnconfigure(0, weight=1)
    variables["actual"] = tk.StringVar()
    ttk.Entry(actual_row, textvariable=variables["actual"],
              font=(FONT, 12)).grid(row=0, column=0, sticky="ew")
    unit = tk.StringVar(value="kVt")
    ttk.Combobox(actual_row, textvariable=unit, values=list(UNITS), width=6,
                 state="readonly").grid(row=0, column=1, padx=(6, 0))

    result = ttk.Label(frame, text="Natija shu yerda chiqadi",
                       font=(FONT, 13, "bold"), justify="center")
    deviation = tk.Label(frame, text="", justify="left", anchor="w", font=(FONT, 10))

    def read(key: str, label: str, required: bool = True):
        try:
            value = parse_number(variables[key].get())
        except ValueError:
            raise ValueError(f"“{label}” maydonida noto‘g‘ri son") from None
        if value is None and required:
            raise ValueError(f"“{label}” maydonini to‘ldiring")
        return value

    def on_calculate(_event=None) -> None:
        deviation.config(text="")
        try:
            head, flow, g, eg, et = (read(key, label) for key, label, _ in FIELDS)
            eta_gen, eta_tur = normalize_efficiency(eg), normalize_efficiency(et)
            power = calculate_power(head, flow, g, eta_gen, eta_tur)
            result.config(text=format_power(power, eta_gen * eta_tur))
            actual = read("actual", "N joriy", required=False)
            if actual is not None:
                comparison = compare(head, flow, g, eta_gen, eta_tur,
                                     actual * UNITS[unit.get()])
                deviation.config(text=format_comparison(comparison),
                                 fg=comparison.level.color)
        except ValueError as error:
            result.config(text=str(error))

    ttk.Button(frame, text="Hisoblash", command=on_calculate).grid(
        sticky="ew", pady=(14, 8), ipady=6)
    result.grid(sticky="ew")
    deviation.grid(sticky="ew", pady=(8, 0))

    frame.bind("<Configure>",
               lambda e: deviation.config(wraplength=max(200, e.width - 32)))
    root.bind("<Return>", on_calculate)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
