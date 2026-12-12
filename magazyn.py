import random
import pandas as pd

DOMYSLNE_TOWARY: list[str] = [
    "Mąka pszenna typ 500",
    "Cukier biały 1 kg",
    "Makaron świderki 500 g",
    "Ryż biały 1 kg",
    "Olej rzepakowy 1 l",
    "Konserwa groszek konserwowy",
    "Kawa mielona 500 g",
]

KOLUMNY: list[str] = [
    "nazwa",
    "liczba",
    "wydane",
    "cena_zakupu",
    "marza_proc",
    "vat_proc",
    "cena_netto",
    "cena_brutto",
    "wartosc_zakupu",
    "wartosc_brutto",
]


def _sprawdz_ilosc(n: int) -> int:
    """Sprawdza, czy liczba sztuk jest dodatnią liczbą całkowitą."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość musi być liczbą całkowitą większą od zera.")
    return n


def _sprawdz_parametry_cenowe(
    cena_zakupu: float, marza_proc: float, vat_proc: float
) -> tuple[float, float, float]:
    """Waliduje cenę zakupu, marżę (%) oraz stawkę VAT (%)."""
    for nazwa_pola, wartosc in [
        ("Cena zakupu", cena_zakupu),
        ("Marża (%)", marza_proc),
        ("Stawka VAT (%)", vat_proc),
    ]:
        if isinstance(wartosc, bool) or not isinstance(wartosc, (int, float)) or wartosc < 0:
            raise ValueError(f"{nazwa_pola} musi być liczbą nieujemną.")
    return float(cena_zakupu), float(marza_proc), float(vat_proc)


def _przelicz_finanse(df: pd.DataFrame) -> pd.DataFrame:
    """Przelicza ceny jednostkowe oraz łączną wartość zapasu dla każdego wiersza."""
    wynik = df.copy()
    wynik["cena_netto"] = (
        wynik["cena_zakupu"] * (1.0 + wynik["marza_proc"] / 100.0)
    ).round(2)
    wynik["cena_brutto"] = (
        wynik["cena_netto"] * (1.0 + wynik["vat_proc"] / 100.0)
    ).round(2)
    wynik["wartosc_zakupu"] = (wynik["liczba"] * wynik["cena_zakupu"]).round(2)
    wynik["wartosc_brutto"] = (wynik["liczba"] * wynik["cena_brutto"]).round(2)
    return wynik


def posortuj_po_sprzedazy(df: pd.DataFrame) -> pd.DataFrame:
    """Sortuje towary malejąco po liczbie wydań (najlepiej rotujące na górze)."""
    if df.empty:
        return df.copy()
    return df.sort_values(
        by=["wydane", "liczba", "nazwa"],
        ascending=[False, True, True],
    ).reset_index(drop=True)


def generuj_towary(seed: int = 42, domyslny_vat: float = 5.0) -> pd.DataFrame:
    """Generuje powtarzalną tabelę towarów spożywczych wraz z cenami i rotacją."""
    _, _, vat = _sprawdz_parametry_cenowe(0.0, 0.0, domyslny_vat)
    rng = random.Random(seed)
    wiersze = []

    for nazwa in DOMYSLNE_TOWARY:
        liczba = int(rng.randint(2, 24))
        wydane = int(rng.randint(0, 35))
        cena_zakupu = round(rng.uniform(2.5, 28.0), 2)
        marza_proc = round(rng.uniform(12.0, 40.0), 1)
        wiersze.append(
            {
                "nazwa": nazwa,
                "liczba": liczba,
                "wydane": wydane,
                "cena_zakupu": cena_zakupu,
                "marza_proc": marza_proc,
                "vat_proc": vat,
                "cena_netto": 0.0,
                "cena_brutto": 0.0,
                "wartosc_zakupu": 0.0,
                "wartosc_brutto": 0.0,
            }
        )

    df = pd.DataFrame(wiersze, columns=KOLUMNY)
    df["nazwa"] = df["nazwa"].astype(str)
    df["liczba"] = df["liczba"].astype(int)
    df["wydane"] = df["wydane"].astype(int)
    for kol in [
        "cena_zakupu",
        "marza_proc",
        "vat_proc",
        "cena_netto",
        "cena_brutto",
        "wartosc_zakupu",
        "wartosc_brutto",
    ]:
        df[kol] = df[kol].astype(float)

    df = _przelicz_finanse(df)
    return posortuj_po_sprzedazy(df)


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    cena_zakupu: float | None = None,
    marza_proc: float | None = None,
    vat_proc: float | None = None,
) -> pd.DataFrame:
    """Rejestruje przyjęcie n sztuk towaru, aktualizuje parametry cenowe i zwraca nowy DataFrame."""
    ilosc = _sprawdz_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if maska.any():
        stary_stan = int(wynik.loc[maska, "liczba"].iloc[0])
        nowa_zakupu = (
            float(wynik.loc[maska, "cena_zakupu"].iloc[0])
            if cena_zakupu is None
            else cena_zakupu
        )
        nowa_marza = (
            float(wynik.loc[maska, "marza_proc"].iloc[0])
            if marza_proc is None
            else marza_proc
        )
        nowy_vat = (
            float(wynik.loc[maska, "vat_proc"].iloc[0])
            if vat_proc is None
            else vat_proc
        )
        nowa_zakupu, nowa_marza, nowy_vat = _sprawdz_parametry_cenowe(
            nowa_zakupu, nowa_marza, nowy_vat
        )

        wynik.loc[maska, "liczba"] = stary_stan + ilosc
        wynik.loc[maska, "cena_zakupu"] = round(nowa_zakupu, 2)
        wynik.loc[maska, "marza_proc"] = round(nowa_marza, 2)
        wynik.loc[maska, "vat_proc"] = round(nowy_vat, 2)
    else:
        zakupu_val = 10.0 if cena_zakupu is None else cena_zakupu
        marza_val = 20.0 if marza_proc is None else marza_proc
        vat_val = 5.0 if vat_proc is None else vat_proc
        zakupu_val, marza_val, vat_val = _sprawdz_parametry_cenowe(
            zakupu_val, marza_val, vat_val
        )

        nowy_wiersz = pd.DataFrame(
            [
                {
                    "nazwa": nazwa_czyszczona,
                    "liczba": int(ilosc),
                    "wydane": 0,
                    "cena_zakupu": round(zakupu_val, 2),
                    "marza_proc": round(marza_val, 2),
                    "vat_proc": round(vat_val, 2),
                    "cena_netto": 0.0,
                    "cena_brutto": 0.0,
                    "wartosc_zakupu": 0.0,
                    "wartosc_brutto": 0.0,
                }
            ],
            columns=KOLUMNY,
        )
        wynik = pd.concat([wynik, nowy_wiersz], ignore_index=True)

    wynik = _przelicz_finanse(wynik)
    return posortuj_po_sprzedazy(wynik)


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje wydanie n sztuk towaru i zwiększa licznik wydań; rzuca ValueError przy braku."""
    ilosc = _sprawdz_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czyszczona}' nie istnieje w magazynie.")

    obecny_stan = int(wynik.loc[maska, "liczba"].iloc[0])
    if ilosc > obecny_stan:
        raise ValueError(
            f"Za mało towaru '{nazwa_czyszczona}': dostępnych jest {obecny_stan} szt., "
            f"próba wydania {ilosc} szt."
        )

    obecne_wydane = int(wynik.loc[maska, "wydane"].iloc[0])
    wynik.loc[maska, "liczba"] = obecny_stan - ilosc
    wynik.loc[maska, "wydane"] = obecne_wydane + ilosc

    wynik = _przelicz_finanse(wynik)
    return posortuj_po_sprzedazy(wynik)


def podsumowanie_magazynu(df: pd.DataFrame) -> dict[str, float | int]:
    """Zwraca kluczowe wskaźniki magazynowe i finansowe dla bieżącego stanu."""
    if df.empty:
        return {
            "suma_sztuk": 0,
            "suma_wydane": 0,
            "wartosc_zakupu": 0.0,
            "wartosc_brutto": 0.0,
            "szacowany_zysk_netto": 0.0,
        }

    suma_sztuk = int(df["liczba"].sum())
    suma_wydane = int(df["wydane"].sum())
    wartosc_zakupu = round(float(df["wartosc_zakupu"].sum()), 2)
    wartosc_brutto = round(float(df["wartosc_brutto"].sum()), 2)
    wartosc_netto = float((df["liczba"] * df["cena_netto"]).sum())
    szacowany_zysk_netto = round(wartosc_netto - wartosc_zakupu, 2)

    return {
        "suma_sztuk": suma_sztuk,
        "suma_wydane": suma_wydane,
        "wartosc_zakupu": wartosc_zakupu,
        "wartosc_brutto": wartosc_brutto,
        "szacowany_zysk_netto": szacowany_zysk_netto,
    }


def towary_do_uzupelnienia(
    df: pd.DataFrame, prog: int = 5, stan_docelowy: int = 15
) -> pd.DataFrame:
    """Zwraca towary o stanie <= prog wraz z wyliczoną ilością do zamówienia do stanu docelowego."""
    if isinstance(prog, bool) or not isinstance(prog, int) or prog < 0:
        raise ValueError("Próg musi być liczbą całkowitą większą lub równą 0.")
    if isinstance(stan_docelowy, bool) or not isinstance(stan_docelowy, int) or stan_docelowy < 1:
        raise ValueError("Stan docelowy musi być liczbą całkowitą większą lub równą 1.")

    maska = df["liczba"] <= prog
    niskie = posortuj_po_sprzedazy(df.loc[maska].copy())
    if niskie.empty:
        niskie["do_zamowienia"] = pd.Series(dtype=int)
        niskie["koszt_zamowienia"] = pd.Series(dtype=float)
        return niskie

    niskie["do_zamowienia"] = (stan_docelowy - niskie["liczba"]).clip(lower=1).astype(int)
    niskie["koszt_zamowienia"] = (niskie["do_zamowienia"] * niskie["cena_zakupu"]).round(2)
    return niskie
