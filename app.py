import streamlit as st
from bs4 import BeautifulSoup
import pandas as pd
from io import BytesIO
import openpyxl
from openpyxl.styles import Font

st.set_page_config(page_title="Vyhledávání podle PSČ", page_icon="🔍")

st.title("Vyhledávání podle PSČ")
st.caption("Filtrování vázaných zástupců podle PSČ")

# Textové pole pro vložení HTML
html = st.text_area("Vlož HTML kód z ČNB:", height=200, placeholder="Zkopíruj HTML kód ze stránky ČNB a vlož ho sem...")

if html.strip():
    soup = BeautifulSoup(html, 'html.parser')
    rows = soup.find_all('tr')

    data = []
    for row in rows:
        cells = row.find_all('td')
        if len(cells) >= 6:
            ico = cells[0].get_text(strip=True)
            link = cells[1].find('a')
            jmeno = link.get_text(strip=True) if link else cells[1].get_text(strip=True)
            ulice = cells[2].get_text(strip=True) if len(cells) > 2 else ""
            mesto = cells[3].get_text(strip=True) if len(cells) > 3 else ""
            psc = cells[4].get_text(strip=True) if len(cells) > 4 else ""
            datum = cells[6].get_text(strip=True) if len(cells) > 6 else ""

            if psc:
                data.append({
                    "Jméno": jmeno,
                    "IČO": ico,
                    "Ulice": ulice,
                    "Město": mesto,
                    "PSČ": psc,
                    "Datum od": datum
                })

    if data:
        # Filtr podle PSČ
        st.sidebar.header("Filtr")
        psc_prefix = st.sidebar.text_input("PSČ začíná na:", value="75 76 68", help="Např. 75, 76, 68 nebo více oddělených mezerou")

        # Filtrování
        if psc_prefix:
            prefixes = [p.strip() for p in psc_prefix.replace(",", " ").split()]
            filtered = [d for d in data if any(d["PSČ"].startswith(p) for p in prefixes)]
        else:
            filtered = data

        # Zobrazení výsledků
        st.metric("Nalezeno osob", len(filtered))

        if filtered:
            filtered_sorted = sorted(filtered, key=lambda x: x["Jméno"])

            st.dataframe(
                filtered_sorted,
                width="stretch",
                hide_index=True
            )

            # Export tlačítka
            df = pd.DataFrame(filtered_sorted)

            col1, col2 = st.columns(2)

            # Export do Excelu
            with col1:
                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Výsledky PSČ"

                # Hlavička
                headers = ["Č.", "Jméno a příjmení", "IČO", "Ulice", "Město", "PSČ", "Datum od"]
                for col_idx, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col_idx, value=header)
                    cell.font = Font(bold=True)

                # Data
                for row_idx, row_data in enumerate(filtered_sorted, 2):
                    ws.cell(row=row_idx, column=1, value=row_idx - 1)
                    ws.cell(row=row_idx, column=2, value=row_data["Jméno"])
                    ws.cell(row=row_idx, column=3, value=row_data["IČO"])
                    ws.cell(row=row_idx, column=4, value=row_data["Ulice"])
                    ws.cell(row=row_idx, column=5, value=row_data["Město"])
                    ws.cell(row=row_idx, column=6, value=row_data["PSČ"])
                    ws.cell(row=row_idx, column=7, value=row_data["Datum od"])

                # Nastavit šířku sloupců
                ws.column_dimensions['A'].width = 8
                ws.column_dimensions['B'].width = 35
                ws.column_dimensions['C'].width = 12
                ws.column_dimensions['D'].width = 25
                ws.column_dimensions['E'].width = 20
                ws.column_dimensions['F'].width = 10
                ws.column_dimensions['G'].width = 12

                excel_buffer = BytesIO()
                wb.save(excel_buffer)
                excel_buffer.seek(0)

                st.download_button(
                    "📊 Stáhnout Excel",
                    excel_buffer,
                    "vysledky_psc.xlsx",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

            # Export do CSV
            with col2:
                csv = df.to_csv(index=False, sep=';').encode('utf-8-sig')
                st.download_button(
                    "📄 Stáhnout CSV",
                    csv,
                    "vysledky_psc.csv",
                    "text/csv"
                )

            # Sekce pro kopírování
            st.markdown("---")
            st.subheader("📋 Kopírování")

            copy_option = st.radio(
                "Co chceš kopírovat:",
                ["Pouze jména", "Jména s čísly", "Vše (tabulka)"],
                horizontal=True
            )

            if copy_option == "Pouze jména":
                text_to_copy = "\n".join([d["Jméno"] for d in filtered_sorted])
            elif copy_option == "Jména s čísly":
                text_to_copy = "\n".join([f"{i}. {d['Jméno']}" for i, d in enumerate(filtered_sorted, 1)])
            else:
                lines = []
                for i, d in enumerate(filtered_sorted, 1):
                    lines.append(f"{i}. {d['Jméno']} | {d['IČO']} | {d['Ulice']}, {d['Město']} {d['PSČ']}")
                text_to_copy = "\n".join(lines)

            st.text_area("Označ vše (Ctrl+A) a zkopíruj (Ctrl+C):", value=text_to_copy, height=200)
        else:
            st.warning("Žádné výsledky pro zadané PSČ")

        st.sidebar.markdown("---")
        st.sidebar.info(f"Celkem v databázi: {len(data)} osob")
    else:
        st.warning("V textu nebyly nalezeny žádné záznamy. Zkontroluj, že jsi vložil správný HTML kód.")
