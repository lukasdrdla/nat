#!/usr/bin/env python3
import re
from bs4 import BeautifulSoup

# Načti HTML soubor
with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

# Najdi všechny řádky tabulky
rows = soup.find_all('tr')

vysledky = []

for row in rows:
    cells = row.find_all('td')

    if len(cells) >= 6:
        # PSČ je v 5. sloupci (index 4), jméno ve 2. sloupci (index 1)
        psc = cells[4].get_text(strip=True)
        if psc.startswith('75') or psc.startswith('76') or psc.startswith('68'):
            link = cells[1].find('a')
            if link:
                jmeno = link.get_text(strip=True)
                vysledky.append(jmeno)

# Výpis
print("## Jméno a příjmení\n")
for jmeno in sorted(vysledky):
    print(f"- {jmeno}")

print(f"\n**Celkem: {len(vysledky)} osob**")
