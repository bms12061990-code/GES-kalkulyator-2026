name: Build EXE
on: [push, workflow_dispatch]
jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - name: Create program
        shell: bash
        run: |
          cat > ges_kalkulyator.py <<'EOF'
          import tkinter as tk
          from tkinter import ttk


          def num(s):
              s = s.strip().replace(" ", "").replace(",", ".")
              return float(s) if s else None


          def eta(x):
              return x / 100 if x > 1 else x


          def fmt(n):
              s = f"{n:,.3f}".replace(",", " ")
              if "." in s:
                  s = s.rstrip("0").rstrip(".")
              return s


          def analyze(H, Q, g, eg, et, nf=None):
              """Returns (result_text, deviation_text, deviation_color)."""
              N = H * Q * g * eg * et
              res = f"N = {fmt(N)} kVt\n{fmt(N / 1000)} MVt\nη umumiy = {fmt(eg * et)}"
              if nf is None:
                  return res, None, None
              if N <= 0:
                  return res, "Solishtirib bo‘lmaydi: hisoblangan quvvat nolga teng.", "#d99100"
              d = nf - N
              a = abs(d / N * 100)
              sign = "+" if d > 0 else ("−" if d < 0 else "")
              if a <= 2:
                  color, head = "#1fa463", "Me’yorda"
                  note = "Haqiqiy quvvat hisoblanganga mos keladi."
              elif a <= 5:
                  color, head = "#d99100", "Kichik og‘ish"
                  note = "Odatda o‘lchash aniqligi doirasida, lekin kuzatib borish foydali."
              elif a <= 10:
                  color, head = "#e8780c", "Sezilarli og‘ish"
                  note = "Sabablarini tekshirish tavsiya etiladi."
              else:
                  color, head = "#e5484d", "Katta og‘ish"
                  note = "Shoshilinch tekshirish kerak: o‘lchov asboblari va agregat holatini ko‘rib chiqing."
              lines = [f"{head}: {sign}{fmt(abs(d))} kVt ({sign}{fmt(a)} %)",
                       f"Hisoblangan: {fmt(N)} kVt, joriy: {fmt(nf)} kVt", "", note]
              if a > 2:
                  if d < 0:
                      lines += ["", "Quvvat kam bo‘lishining ehtimoliy sabablari:",
                                "• haqiqiy FIK kiritilganidan past (yeyilish, kavitatsiya)",
                                "• napor yo‘qotishlari (suv o‘tkazgich, panjara tiqilishi); H brutto olingan bo‘lishi mumkin",
                                "• Q yuqori baholangan yoki yo‘naltiruvchi apparat to‘liq ochilmagan"]
                  else:
                      lines += ["", "Quvvat ko‘p bo‘lishining ehtimoliy sabablari:",
                                "• haqiqiy FIK kiritilganidan yuqori",
                                "• H yoki Q o‘lchovi past baholangan",
                                "• kiritilgan FIK ehtiyotkorlik bilan past olingan"]
              nb = H * Q * g
              if nb > 0:
                  er = nf / nb
                  lines += ["", f"Haqiqiy umumiy FIK = {fmt(er * 100)} % (kiritilgan: {fmt(eg * et * 100)} %)"]
                  if er > 1:
                      lines.append("FIK 100 % dan oshdi, kiritilgan ma’lumotlarni tekshiring.")
              return res, "\n".join(lines), color


          def main():
              root = tk.Tk()
              root.title("GES quvvati kalkulyatori")
              root.geometry("520x720")
              f = ttk.Frame(root, padding=16)
              f.pack(fill="both", expand=True)
              f.columnconfigure(0, weight=1)

              ttk.Label(f, text="⚡ GES quvvati kalkulyatori", font=("Segoe UI", 15, "bold")).grid(sticky="w")
              ttk.Label(f, text="N = H · Q · g · η gen · η tur", foreground="#1a8fd6").grid(sticky="w", pady=(0, 8))

              ent = {}

              def field(key, label, default=""):
                  ttk.Label(f, text=label).grid(sticky="w", pady=(8, 0))
                  v = tk.StringVar(value=default)
                  ttk.Entry(f, textvariable=v, font=("Segoe UI", 12)).grid(sticky="ew")
                  ent[key] = v

              field("H", "H — sathlar farqi (napor), m")
              field("Q", "Q — suv sarfi, m³/s")
              field("g", "g — erkin tushish tezlanishi, m/s²", "9.81")
              field("eg", "η generator (0–1 yoki %)", "0.96")
              field("et", "η turbina (0–1 yoki %)", "0.90")

              ttk.Label(f, text="N joriy — haqiqiy quvvat (ixtiyoriy)").grid(sticky="w", pady=(8, 0))
              row = ttk.Frame(f)
              row.grid(sticky="ew")
              row.columnconfigure(0, weight=1)
              ent["nf"] = tk.StringVar()
              ttk.Entry(row, textvariable=ent["nf"], font=("Segoe UI", 12)).grid(row=0, column=0, sticky="ew")
              unit = tk.StringVar(value="kVt")
              ttk.Combobox(row, textvariable=unit, values=["kVt", "MVt"], width=6, state="readonly").grid(row=0, column=1, padx=(6, 0))

              res = ttk.Label(f, text="Natija shu yerda chiqadi", font=("Segoe UI", 13, "bold"), justify="center")
              dev = tk.Label(f, text="", justify="left", anchor="w", wraplength=470, font=("Segoe UI", 10))

              def calc(event=None):
                  try:
                      vals = [num(ent[k].get()) for k in ("H", "Q", "g", "eg", "et")]
                      if any(v is None for v in vals):
                          raise ValueError
                      H, Q, g, eg, et = vals
                      nf = num(ent["nf"].get())
                  except ValueError:
                      res.config(text="Barcha maydonlarni to‘g‘ri to‘ldiring")
                      dev.config(text="")
                      return
                  if nf is not None and unit.get() == "MVt":
                      nf *= 1000
                  r, d, color = analyze(H, Q, g, eta(eg), eta(et), nf)
                  res.config(text=r)
                  dev.config(text=d or "", fg=color or "black")

              ttk.Button(f, text="Hisoblash", command=calc).grid(sticky="ew", pady=(14, 8), ipady=6)
              res.grid(sticky="ew")
              dev.grid(sticky="ew", pady=(8, 0))
              root.bind("<Return>", calc)
              root.mainloop()


          if __name__ == "__main__":
              main()
          EOF
      - run: pip install pyinstaller
      - run: pyinstaller --onefile --windowed --name GES-kalkulyator ges_kalkulyator.py
      - uses: actions/upload-artifact@v4
        with: { name: GES-kalkulyator-exe, path: dist/GES-kalkulyator.exe }
