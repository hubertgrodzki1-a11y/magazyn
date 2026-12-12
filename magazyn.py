import random
import pandas as pd

# 7 przykładowych towarów spożywczych dla wariantu magazynowego
DOMYSLNE_TOWARY: list[str] = [
    "Mąka pszenna typ 500",
    "Cukier biały 1 kg",
    "Makaron świderki 500 g",
    "Ryż biały 1 kg",
    "Olej rzepakowy 1 l",
    "Konserwa groszek konserwowy",
    "Kawa mielona 500 g",
]


def _sprawdz_ilosc(n: int) -> int:
    """Sprawdza, czy podana ilość jest dodatnią liczbą całkowitą."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("Ilość musi być liczbą całkowitą większą od zera.")
    return n


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje powtarzalną tabelę stanów magazynowych dla zadanego ziarna (seed)."""
    rng = random.Random(seed)
    wiersze = [
        {"nazwa": nazwa, "liczba": int(rng.randint(1, 25))}
        for nazwa in DOMYSLNE_TOWARY
    ]
    df = pd.DataFrame(wiersze, columns=["nazwa", "liczba"])
    df["nazwa"] = df["nazwa"].astype(str)
    df["liczba"] = df["liczba"].astype(int)
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje dostawę (przyjęcie) n sztuk towaru i zwraca nowy DataFrame."""
    ilosc = _sprawdz_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    # Pracujemy wyłącznie na kopii, aby nie zmieniać wejściowego DataFrame
    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if maska.any():
        stary_stan = int(wynik.loc[maska, "liczba"].iloc[0])
        wynik.loc[maska, "liczba"] = stary_stan + ilosc
    else:
        nowy_wiersz = pd.DataFrame(
            [{"nazwa": nazwa_czyszczona, "liczba": int(ilosc)}],
            columns=["nazwa", "liczba"],
        )
        wynik = pd.concat([wynik, nowy_wiersz], ignore_index=True)

    return wynik


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje wydanie n sztuk towaru; zgłasza ValueError przy braku lub niedoborze."""
    ilosc = _sprawdz_ilosc(n)
    nazwa_czyszczona = nazwa.strip()
    if not nazwa_czyszczona:
        raise ValueError("Nazwa towaru nie może być pusta.")

    # Pracujemy wyłącznie na kopii wejściowego DataFrame
    wynik = df.copy()
    maska = wynik["nazwa"] == nazwa_czyszczona

    if not maska.any():
        raise ValueError(f"Towar '{nazwa_czyszczona}' nie istnieje w magazynie.")

    stary_stan = int(wynik.loc[maska, "liczba"].iloc[0])
    if ilosc > stary_stan:
        raise ValueError(
            f"Za mało towaru '{nazwa_czyszczona}': stan wynosi {stary_stan} szt., "
            f"a próba wydania to {ilosc} szt."
        )

    wynik.loc[maska, "liczba"] = stary_stan - ilosc
    return wynik


def towary_do_uzupelnienia(df: pd.DataFrame, prog: int = 5) -> pd.DataFrame:
    """Zwraca kopię tabeli z towarami, których stan jest mniejszy lub równy progowi."""
    if isinstance(prog, bool) or not isinstance(prog, int) or prog < 0:
        raise ValueError("Próg musi być liczbą całkowitą większą lub równą 0.")
    maska = df["liczba"] <= prog
    return df.loc[maska, ["nazwa", "liczba"]].copy().reset_index(drop=True)
