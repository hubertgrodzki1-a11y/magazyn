import streamlit as st
from magazyn import generuj_towary, przyjecie, towary_do_uzupelnienia, wydanie

st.set_page_config(page_title="Magazyn spożywczy – Etap 1", layout="centered")

# Generujemy dane tylko raz na sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

st.title("Magazyn towarów spożywczych (Etap 1)")
st.caption("Dane tylko w pamięci sesji – bez zapisu na dysk i bez bazy danych.")

df_aktualny = st.session_state["towary"]
lista_towarow = df_aktualny["nazwa"].tolist()

with st.form("formularz_magazynowy"):
    towar = st.selectbox(
        "Towar",
        options=lista_towarow,
        index=0 if lista_towarow else None,
        accept_new_options=True,
        help="Wybierz produkt spożywczy z listy lub wpisz nazwę nowego produktu.",
    )
    ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
    operacja = st.radio(
        "Operacja",
        options=["Przyjęcie", "Wydanie"],
        horizontal=True,
    )
    zatwierdz = st.form_submit_button("Zatwierdź")

if zatwierdz:
    nazwa_produktu = (towar or "").strip()
    try:
        if operacja == "Przyjęcie":
            st.session_state["towary"] = przyjecie(
                st.session_state["towary"], nazwa_produktu, int(ilosc)
            )
            st.success(f"Przyjęto {int(ilosc)} szt.: {nazwa_produktu}.")
        else:
            st.session_state["towary"] = wydanie(
                st.session_state["towary"], nazwa_produktu, int(ilosc)
            )
            st.success(f"Wydano {int(ilosc)} szt.: {nazwa_produktu}.")
    except ValueError as blad:
        st.error(str(blad))

st.subheader("Stan magazynu")
st.dataframe(st.session_state["towary"], use_container_width=True, hide_index=True)

prog = st.slider("Próg niskiego stanu (szt.)", min_value=0, max_value=25, value=5)
df_niskie = towary_do_uzupelnienia(st.session_state["towary"], prog=prog)

st.subheader(f"Produkty do zamówienia (stan ≤ {prog} szt.)")
if df_niskie.empty:
    st.info("Żaden produkt nie jest na poziomie lub poniżej wybranego progu.")
else:
    st.dataframe(df_niskie, use_container_width=True, hide_index=True)
