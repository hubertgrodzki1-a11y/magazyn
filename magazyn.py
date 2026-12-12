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
]


def _sprawdz_ilosc(n: int) -> int:
    """Sprawdza, czy liczba sztuk jest dodatnią liczbą całkowitą."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość musi być liczbą całkowitą większą od zera.")
    return n


def _sprawdz_ceny_i_marze(
    cena_zakupu: float, marza_proc: float, vat_proc: float
) -> tuple[float, float, float]:
    """Waliduje cenę zakupu, marżę (%) oraz stawkę VAT (%)."""
    if isinstance(cena_zakupu, bool) or not isinstance(cena_zakupu, (int, float)) or cena_zakupu < 0:
        raise ValueError("Cena zakupu musi być liczbą nieujemną.")
    if isinstance(marza_proc, bool) or not isinstance(marza_proc, (int, float)) or marza_proc < 0:
        raise ValueError("Marża (%) musi być liczbą nieujemną.")
    if isinstance(vat_proc, bool) or not isinstance(vat_proc, (int, float)) or vat_proc < 0:
        raise ValueError("Stawka VAT (%) musi być liczbą nieujemną.")
    return float(cena_zakupu), float(marza_proc), float(vat_proc)


def _przelicz_ceny(df: pd.DataFrame) -> pd.DataFrame:
    """Przelicza kolumny cena_netto oraz cena_brutto na podstawie ceny zakupu, marży i VAT."""
    wynik = df.copy()
    wynik["cena_netto"] = (
        wynik["cena_zakupu"] * (1.0 + wynik["marza_proc"] / 100.0)
    ).round(2)
    wynik["cena_brutto"] = (
        wynik["cena_netto"] * (1.0 + wynik["vat_proc"] / 100.0)
    ).round(2)
    return wynik


def posortuj_po_sprzedazy(df: pd.DataFrame) -> pd.DataFrame:
    """Zwraca tabelę posortowaną od największej sprzedaży/wydań na górze do najmniejszej na dole."""
    if df.empty:
        return df.copy()
    return df.sort_values(by=["wydane", "nazwa"], ascending=[False, True]).reset_index(drop=True)


def generuj_towary(seed: int = 42, domyslny_vat: float = 5.0) -> pd.DataFrame:
    """Generuje powtarzalną tabelę towarów spożywczych wraz z cenami i historią wydań."""
    _, _, vat = _sprawdz_ceny_i_marze(0.0, 0.0, domyslny_vat)
    rng = random.Random(seed)
    wiersze = []

    for nazwa in DOMYSLNE_TOWARY:
        liczba = int(rng.randint(4, 25))
        wydane = int(rng.randint(0, 30))
        cena_zakupu = round(rng.uniform(2.5, 28.0), 2)
        marza_proc = round(rng.uniform(10.0, 45.0), 1)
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
            }
        )

    df = pd.DataFrame(wiersze, columns=KOLUMNY)
    df["nazwa"] = df["nazwa"].astype(str)
    df["liczba"] = df["liczba"].astype(int)
    df["wydane"] = df["wydane"].astype(int)
    for kol in ["cena_zakupu", "marza_proc", "vat_proc", "cena_netto", "cena_brutto"]:
        df[kol] = df[kol].astype(float)

    df = _przelicz_ceny(df)
    return posortuj_po_sprzedazy(df)


def przyjecie(
    df: pd.DataFrame,
    nazwa: str,
    n: int,
    cena_zakupu: float | None = None,
    marza_proc: float | None = None,
    vat_proc: float | None = None,
) -> pd.DataFrame:
    """Rejestruje przyjęcie n sztuk towaru, aktualizuje ceny/marżę i zwraca nowy DataFrame."""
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
        nowa_zakupu, nowa_marza, nowy_vat = _sprawdz_ceny_i_marze(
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
        zakupu_val, marza_val, vat_val = _sprawdz_ceny_i_marze(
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
                }
            ],
            columns=KOLUMNY,
        )
        wynik = pd.concat([wynik, nowy_wiersz], ignore_index=True)

    wynik = _przelicz_ceny(wynik)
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
    return posortuj_po_sprzedazy(wynik)


def towary_do_uzupelnienia(df: pd.DataFrame, prog: int = 5) -> pd.DataFrame:
    """Zwraca kopię tabeli z towarami, których stan jest mniejszy lub równy progowi."""
    if isinstance(prog, bool) or not isinstance(prog, int) or prog < 0:
        raise ValueError("Próg musi być liczbą całkowitą większą lub równą 0.")
    maska = df["liczba"] <= prog
    return posortuj_po_sprzedazy(df.loc[maska].copy())
