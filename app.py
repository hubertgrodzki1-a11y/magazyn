from pathlib import Path
import sys
import streamlit as st

st.set_page_config(page_title="Magazyn spożywczy – Panel operacyjny", layout="wide")

KATALOG_APLIKACJI = str(Path(__file__).resolve().parent)
if KATALOG_APLIKACJI not in sys.path:
    sys.path.insert(0, KATALOG_APLIKACJI)

try:
    from magazyn import (
        generuj_towary,
        podsumowanie_magazynu,
        posortuj_po_sprzedazy,
        przyjecie,
        towary_do_uzupelnienia,
        wydanie,
    )
except ImportError as exc:
    st.error(
        "Nie udało się załadować modułu `magazyn.py`. "
        "Sprawdź, czy plik `magazyn.py` znajduje się w tym samym folderze co `app.py` "
        "w repozytorium na GitHubie oraz kliknij 'Reboot app'."
    )
    st.exception(exc)
    st.stop()

if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

col_tytul, col_reset = st.columns([4, 1])
with col_tytul:
    st.title("Magazyn towarów spożywczych – panel operacyjny")
    st.caption("Dane tylko w pamięci sesji – bez zapisu na dysk i bez bazy danych.")
with col_reset:
    st.write("")
    if st.button("Resetuj sesję (seed=42)", use_container_width=True):
        st.session_state["towary"] = generuj_towary(seed=42)
        st.rerun()

df_aktualny = posortuj_po_sprzedazy(st.session_state["towary"])
kpi = podsumowanie_magazynu(df_aktualny)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Stan łączny", f"{kpi['suma_sztuk']} szt.")
k2.metric("Wartość zapasu (zakup)", f"{kpi['wartosc_zakupu']:.2f} zł")
k3.metric("Wartość zapasu (brutto)", f"{kpi['wartosc_brutto']:.2f} zł")
k4.metric("Potencjalny zysk netto", f"{kpi['szacowany_zysk_netto']:.2f} zł")

st.divider()

lista_towarow = df_aktualny["nazwa"].tolist()

with st.form("formularz_magazynowy"):
    towar = st.selectbox(
        "Towar",
        options=lista_towarow,
        index=0 if lista_towarow else None,
        accept_new_options=True,
        help="Wybierz istniejący produkt lub wpisz nazwę nowego produktu.",
    )

    col1, col2 = st.columns(2)
    with col1:
        ilosc = st.number_input("Ilość (szt.)", min_value=1, step=1, value=1)
    with col2:
        operacja = st.radio(
            "Operacja",
            options=["Przyjęcie", "Wydanie"],
            horizontal=True,
        )

    st.markdown("**Parametry cenowe (używane przy przyjęciu / aktualizacji towaru):**")
    col_c1, col_c2, col_c3 = st.columns(3)
    with col_c1:
        cena_zakupu = st.number_input(
            "Cena zakupu (PLN)", min_value=0.0, step=0.5, value=10.0, format="%.2f"
        )
    with col_c2:
        marza_proc = st.number_input(
            "Marża (%)", min_value=0.0, step=1.0, value=20.0, format="%.1f"
        )
    with col_c3:
        vat_proc = st.number_input(
            "VAT (%)", min_value=0.0, step=1.0, value=5.0, format="%.1f"
        )

    zatwierdz = st.form_submit_button("Zatwierdź operację")

if zatwierdz:
    nazwa_produktu = (towar or "").strip()
    try:
        if operacja == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"],
                nazwa_produktu,
                int(ilosc),
                cena_zakupu=float(cena_zakupu),
                marza_proc=float(marza_proc),
                vat_proc=float(vat_proc),
            )
            st.success(
                f"Przyjęto {int(ilosc)} szt.: {nazwa_produktu} "
                f"(zakup: {float(cena_zakupu):.2f} zł, marża: {float(marza_proc):.1f}%)."
            )
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"],
                nazwa_produktu,
                int(ilosc),
            )
            st.success(f"Wydano {int(ilosc)} szt.: {nazwa_produktu}.")
    except ValueError as blad:
        st.error(str(blad))

df_widok = posortuj_po_sprzedazy(st.session_state["towary"])

st.subheader("Lista towarów (od największej sprzedaży/wydań na górze)")
szukaj = st.text_input("Filtruj po nazwie towaru", placeholder="np. mąka, cukier, olej...")
if szukaj.strip():
    df_tabela = df_widok[
        df_widok["nazwa"].str.contains(szukaj.strip(), case=False, na=False)
    ].reset_index(drop=True)
else:
    df_tabela = df_widok

st.dataframe(
    df_tabela,
    use_container_width=True,
    hide_index=True,
    column_config={
        "nazwa": "Towar",
        "liczba": "Stan (szt.)",
        "wydane": "Wydano (szt.)",
        "cena_zakupu": st.column_config.NumberColumn("Zakup (zł)", format="%.2f zł"),
        "marza_proc": st.column_config.NumberColumn("Marża (%)", format="%.1f%%"),
        "vat_proc": st.column_config.NumberColumn("VAT (%)", format="%.1f%%"),
        "cena_netto": st.column_config.NumberColumn("Netto (zł)", format="%.2f zł"),
        "cena_brutto": st.column_config.NumberColumn("Brutto (zł)", format="%.2f zł"),
        "wartosc_zakupu": st.column_config.NumberColumn("Wartość zakupu", format="%.2f zł"),
        "wartosc_brutto": st.column_config.NumberColumn("Wartość brutto", format="%.2f zł"),
    },
)

col_wyk1, col_wyk2 = st.columns(2)
with col_wyk1:
    st.subheader("Aktualne stany magazynowe (szt.)")
    st.bar_chart(df_widok.set_index("nazwa")[["liczba"]])

with col_wyk2:
    st.subheader("Sprzedaż / wydania (szt.)")
    st.bar_chart(df_widok.set_index("nazwa")[["wydane"]])

col_p1, col_p2 = st.columns(2)
with col_p1:
    prog = st.slider("Próg niskiego stanu (szt.)", min_value=0, max_value=25, value=5)
with col_p2:
    stan_docelowy = st.slider(
        "Stan docelowy przy zamówieniu (szt.)", min_value=1, max_value=40, value=15
    )

df_niskie = towary_do_uzupelnienia(df_widok, prog=prog, stan_docelowy=stan_docelowy)

st.subheader(f"Towary do uzupełnienia (stan ≤ {prog} szt.)")
if df_niskie.empty:
    st.info("Brak towarów na poziomie lub poniżej wybranego progu.")
else:
    st.dataframe(
        df_niskie[
            ["nazwa", "liczba", "do_zamowienia", "cena_zakupu", "koszt_zamowienia"]
        ],
        use_container_width=True,
        hide_index=True,
        column_config={
            "nazwa": "Towar",
            "liczba": "Stan (szt.)",
            "do_zamowienia": "Zamów (szt.)",
            "cena_zakupu": st.column_config.NumberColumn("Cena zakupu", format="%.2f zł"),
            "koszt_zamowienia": st.column_config.NumberColumn("Koszt zamówienia", format="%.2f zł"),
        },
    )
