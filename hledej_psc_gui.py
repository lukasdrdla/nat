#!/usr/bin/env python3
"""
GUI aplikace pro hledání osob podle PSČ z HTML tabulky.
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import re
import json
import threading
import urllib.request
import urllib.error
from datetime import datetime, date
from bs4 import BeautifulSoup

class PSCHledacApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hledač PSČ - Morava")
        self.root.geometry("900x700")
        self.root.minsize(600, 500)

        self.vysledky = []
        self.setup_ui()

    def setup_ui(self):
        # Hlavní frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Vstupní sekce ---
        input_label = ttk.Label(main_frame, text="Vlož HTML kód tabulky:", font=("Arial", 11, "bold"))
        input_label.pack(anchor=tk.W, pady=(0, 5))

        # Frame pro vstupní text
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Scrollbar pro vstup
        input_scroll = ttk.Scrollbar(input_frame)
        input_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.input_text = tk.Text(input_frame, height=12, wrap=tk.WORD,
                                   yscrollcommand=input_scroll.set, font=("Consolas", 10))
        self.input_text.pack(fill=tk.BOTH, expand=True)
        input_scroll.config(command=self.input_text.yview)

        # --- PSČ filtry ---
        filter_frame = ttk.LabelFrame(main_frame, text="Filtr PSČ (začíná na)", padding="5")
        filter_frame.pack(fill=tk.X, pady=(0, 10))

        self.psc_75 = tk.BooleanVar(value=True)
        self.psc_76 = tk.BooleanVar(value=True)
        self.psc_68 = tk.BooleanVar(value=True)

        ttk.Checkbutton(filter_frame, text="75x xx (Přerov, Olomouc)", variable=self.psc_75).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(filter_frame, text="76x xx (Zlín, Kroměříž)", variable=self.psc_76).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(filter_frame, text="68x xx (Hodonín, Uherské Hradiště)", variable=self.psc_68).pack(side=tk.LEFT, padx=10)

        # --- Filtr datumu ---
        date_frame = ttk.LabelFrame(main_frame, text="Filtr Datum od", padding="5")
        date_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(date_frame, text="Od:").pack(side=tk.LEFT, padx=(10, 5))
        self.datum_od = ttk.Entry(date_frame, width=12)
        self.datum_od.pack(side=tk.LEFT, padx=(0, 20))

        ttk.Label(date_frame, text="Do:").pack(side=tk.LEFT, padx=(0, 5))
        self.datum_do = ttk.Entry(date_frame, width=12)
        self.datum_do.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(date_frame, text="(formát: DD.MM.YYYY)").pack(side=tk.LEFT, padx=(10, 0))

        # --- Filtr věku přes ARES ---
        age_frame = ttk.LabelFrame(main_frame, text="Filtr věku přes ARES (živnostenský rejstřík)", padding="5")
        age_frame.pack(fill=tk.X, pady=(0, 10))

        self.filtr_vek = tk.BooleanVar(value=False)
        ttk.Checkbutton(age_frame, text="Filtrovat věk", variable=self.filtr_vek).pack(side=tk.LEFT, padx=10)

        ttk.Label(age_frame, text="Max. věk:").pack(side=tk.LEFT, padx=(10, 5))
        self.max_vek = ttk.Entry(age_frame, width=5)
        self.max_vek.insert(0, "30")
        self.max_vek.pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(age_frame, text="let (pomalejší — dotazuje ARES pro každé IČO)").pack(side=tk.LEFT, padx=(5, 0))

        # --- Tlačítka ---
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))

        process_btn = ttk.Button(button_frame, text="🔍 Zpracovat", command=self.zpracuj_html)
        process_btn.pack(side=tk.LEFT, padx=(0, 10))

        clear_btn = ttk.Button(button_frame, text="🗑️ Vymazat vše", command=self.vymaz_vse)
        clear_btn.pack(side=tk.LEFT)

        # --- Výstupní sekce ---
        output_label = ttk.Label(main_frame, text="Výsledky:", font=("Arial", 11, "bold"))
        output_label.pack(anchor=tk.W, pady=(0, 5))

        # Frame pro výstupní text
        output_frame = ttk.Frame(main_frame)
        output_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Scrollbar pro výstup
        output_scroll = ttk.Scrollbar(output_frame)
        output_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.output_text = tk.Text(output_frame, height=12, wrap=tk.WORD,
                                    yscrollcommand=output_scroll.set, font=("Arial", 11),
                                    state=tk.DISABLED, bg="#f5f5f5", fg="black")
        self.output_text.pack(fill=tk.BOTH, expand=True)
        output_scroll.config(command=self.output_text.yview)

        # --- Progress bar ---
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        self.progress_bar.pack_forget()  # Skrytý dokud není potřeba

        # --- Statistiky ---
        self.stats_label = ttk.Label(main_frame, text="Celkem: 0 osob", font=("Arial", 10))
        self.stats_label.pack(anchor=tk.W, pady=(0, 10))

        # --- Export tlačítka ---
        export_frame = ttk.Frame(main_frame)
        export_frame.pack(fill=tk.X)

        copy_btn = ttk.Button(export_frame, text="📋 Kopírovat do schránky", command=self.kopiruj_do_schranky)
        copy_btn.pack(side=tk.LEFT, padx=(0, 10))

        excel_btn = ttk.Button(export_frame, text="📊 Export do Excelu", command=self.export_excel)
        excel_btn.pack(side=tk.LEFT, padx=(0, 10))

        csv_btn = ttk.Button(export_frame, text="📄 Export do CSV", command=self.export_csv)
        csv_btn.pack(side=tk.LEFT)

    def zjisti_vek_ares(self, ico):
        """Zjistí věk osoby přes ARES živnostenský rejstřík. Vrací věk nebo None."""
        try:
            url = f'https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty-rzp/{ico}'
            req = urllib.request.Request(url, headers={
                'Accept': 'application/json',
                'User-Agent': 'Mozilla/5.0'
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
                for zaznam in data.get('zaznamy', []):
                    osoba = zaznam.get('osobaPodnikatel', {})
                    datum_str = osoba.get('datumNarozeni')
                    if datum_str:
                        narozeni = datetime.strptime(datum_str, "%Y-%m-%d").date()
                        dnes = date.today()
                        vek = dnes.year - narozeni.year - (
                            (dnes.month, dnes.day) < (narozeni.month, narozeni.day)
                        )
                        return vek
        except Exception:
            pass
        return None

    def zpracuj_html(self):
        """Zpracuje vložené HTML a najde osoby podle PSČ."""
        html = self.input_text.get("1.0", tk.END).strip()

        if not html:
            messagebox.showwarning("Upozornění", "Vlož prosím HTML kód!")
            return

        try:
            soup = BeautifulSoup(html, 'html.parser')
            rows = soup.find_all('tr')

            prefixes = []

            if self.psc_75.get():
                prefixes.append('75')
            if self.psc_76.get():
                prefixes.append('76')
            if self.psc_68.get():
                prefixes.append('68')

            if not prefixes:
                messagebox.showwarning("Upozornění", "Vyber alespoň jeden filtr PSČ!")
                return

            # Parsování filtrů datumu
            datum_od_str = self.datum_od.get().strip()
            datum_do_str = self.datum_do.get().strip()
            datum_od_val = None
            datum_do_val = None

            try:
                if datum_od_str:
                    datum_od_val = datetime.strptime(datum_od_str, "%d.%m.%Y")
                if datum_do_str:
                    datum_do_val = datetime.strptime(datum_do_str, "%d.%m.%Y")
            except ValueError:
                messagebox.showwarning("Upozornění", "Neplatný formát datumu! Použij DD.MM.YYYY")
                return

            # Filtr věku
            pouzit_ares = self.filtr_vek.get()
            max_vek = 30
            if pouzit_ares:
                try:
                    max_vek = int(self.max_vek.get().strip())
                except ValueError:
                    messagebox.showwarning("Upozornění", "Neplatný maximální věk!")
                    return

            # Najdi kandidáty (jméno + IČO)
            kandidati = []
            for row in rows:
                cells = row.find_all('td')

                if len(cells) >= 7:
                    psc = cells[4].get_text(strip=True)
                    if any(psc.startswith(p) for p in prefixes):
                        # Filtr datumu
                        datum_text = cells[6].get_text(strip=True)
                        try:
                            datum_val = datetime.strptime(datum_text, "%d.%m.%Y")
                        except ValueError:
                            continue

                        if datum_od_val and datum_val < datum_od_val:
                            continue
                        if datum_do_val and datum_val > datum_do_val:
                            continue

                        link = cells[1].find('a')
                        if link:
                            jmeno = link.get_text(strip=True)
                            ico = cells[0].get_text(strip=True)
                            kandidati.append((jmeno, ico))

            if pouzit_ares and kandidati:
                # Spustit ARES kontrolu v pozadí aby GUI nezamrzlo
                self.progress_bar.pack(fill=tk.X, pady=(0, 5), before=self.stats_label)
                self.progress_var.set(0)
                self.stats_label.config(text=f"Kontroluji věk přes ARES: 0/{len(kandidati)}...")
                threading.Thread(
                    target=self._ares_filtr_thread,
                    args=(kandidati, max_vek),
                    daemon=True
                ).start()
            else:
                self.vysledky = sorted([jmeno for jmeno, ico in kandidati])
                self.zobraz_vysledky()

        except Exception as e:
            messagebox.showerror("Chyba", f"Nastala chyba při zpracování:\n{str(e)}")

    def _ares_filtr_thread(self, kandidati, max_vek):
        """Vlákno pro kontrolu věku přes ARES."""
        vysledky = []
        celkem = len(kandidati)
        bez_udaju = 0

        for i, (jmeno, ico) in enumerate(kandidati):
            vek = self.zjisti_vek_ares(ico)
            if vek is not None:
                if vek <= max_vek:
                    vysledky.append(f"{jmeno} (věk: {vek})")
            else:
                bez_udaju += 1
                vysledky.append(f"{jmeno} (věk: neznámý)")

            # Aktualizuj progress v hlavním vlákně
            self.root.after(0, self._aktualizuj_progress, i + 1, celkem)

        self.vysledky = sorted(vysledky)
        self.root.after(0, self._dokonci_ares, bez_udaju)

    def _aktualizuj_progress(self, hotovo, celkem):
        """Aktualizuje progress bar."""
        self.progress_var.set((hotovo / celkem) * 100)
        self.stats_label.config(text=f"Kontroluji věk přes ARES: {hotovo}/{celkem}...")

    def _dokonci_ares(self, bez_udaju):
        """Dokončí zpracování po ARES kontrole."""
        self.progress_bar.pack_forget()
        self.zobraz_vysledky()
        if bez_udaju > 0:
            self.stats_label.config(
                text=f"{self.stats_label.cget('text')} (u {bez_udaju} osob nebyl věk nalezen)"
            )

    def zobraz_vysledky(self):
        """Zobrazí výsledky v textovém poli."""
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete("1.0", tk.END)

        if self.vysledky:
            for i, jmeno in enumerate(self.vysledky, 1):
                self.output_text.insert(tk.END, f"{i}. {jmeno}\n")
        else:
            self.output_text.insert(tk.END, "Nebyly nalezeny žádné osoby odpovídající filtrům.")

        self.output_text.config(state=tk.DISABLED)
        self.stats_label.config(text=f"Celkem: {len(self.vysledky)} osob")

    def vymaz_vse(self):
        """Vymaže vstup i výstup."""
        self.input_text.delete("1.0", tk.END)
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.config(state=tk.DISABLED)
        self.vysledky = []
        self.stats_label.config(text="Celkem: 0 osob")

    def kopiruj_do_schranky(self):
        """Zkopíruje výsledky do schránky."""
        if not self.vysledky:
            messagebox.showinfo("Info", "Nejsou žádné výsledky ke kopírování.")
            return

        text = "\n".join(self.vysledky)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo("Hotovo", f"Zkopírováno {len(self.vysledky)} jmen do schránky!")

    def export_excel(self):
        """Exportuje výsledky do Excel souboru."""
        if not self.vysledky:
            messagebox.showinfo("Info", "Nejsou žádné výsledky k exportu.")
            return

        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            messagebox.showerror("Chyba",
                "Pro Excel export je potřeba knihovna 'openpyxl'.\n\n"
                "Nainstaluj ji příkazem:\npip install openpyxl")
            return

        # Dialog pro uložení souboru
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel soubory", "*.xlsx")],
            initialfile="vysledky_psc.xlsx"
        )

        if not filepath:
            return

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Výsledky PSČ"

            # Hlavička
            ws['A1'] = "Č."
            ws['B1'] = "Jméno a příjmení"
            ws['A1'].font = Font(bold=True)
            ws['B1'].font = Font(bold=True)

            # Data
            for i, jmeno in enumerate(self.vysledky, 1):
                ws[f'A{i+1}'] = i
                ws[f'B{i+1}'] = jmeno

            # Nastavit šířku sloupců
            ws.column_dimensions['A'].width = 8
            ws.column_dimensions['B'].width = 35
            

            wb.save(filepath)
            messagebox.showinfo("Hotovo", f"Exportováno do:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se uložit soubor:\n{str(e)}")

    def export_csv(self):
        """Exportuje výsledky do CSV souboru."""
        if not self.vysledky:
            messagebox.showinfo("Info", "Nejsou žádné výsledky k exportu.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV soubory", "*.csv")],
            initialfile="vysledky_psc.csv"
        )

        if not filepath:
            return

        try:
            with open(filepath, 'w', encoding='utf-8-sig') as f:
                f.write("Č.;Jméno a příjmení\n")
                for i, jmeno in enumerate(self.vysledky, 1):
                    f.write(f"{i};{jmeno}\n")

            messagebox.showinfo("Hotovo", f"Exportováno do:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Chyba", f"Nepodařilo se uložit soubor:\n{str(e)}")


def main():
    root = tk.Tk()
    app = PSCHledacApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
