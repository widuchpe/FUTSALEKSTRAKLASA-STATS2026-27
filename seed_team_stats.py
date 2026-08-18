"""
seed_team_stats.py

Dodaje oficjalne statystyki ligowe (tabela końcowa sezonu 2025/26 Fogo
Futsal Ekstraklasy) dla każdej drużyny: liczba meczów, bilans W-R-P,
bramki strzelone/stracone, punkty i miejsce w tabeli. Źródło: końcowa
tabela ligi (futsal-polska.pl) - stan na sierpień 2026.

Cztery drużyny (Jagiellonia Białystok, KKF Motus Kazimierza Wielka,
Wiara Lecha Poznań, Jaxan Śląsk Wrocław) to beniaminkowie sezonu 2026/27,
awansowani z I ligi - nie grały w sezonie 2025/26 w Ekstraklasie, więc
nie mają oficjalnych statystyk na tym poziomie rozgrywek. Dla BSF ABJ
Bochnia znane jest tylko końcowe miejsce (12.) - szczegółowy bilans
bramkowy nie był publicznie dostępny.

Można uruchamiać wielokrotnie - nadpisuje poprzednie dane tej samej
drużyny (INSERT OR REPLACE).

Uruchomienie:
    python3 seed_team_stats.py
"""

from app import get_db, init_db

SEASON = "2025/26"

# team_name -> (position, matches, wins, draws, losses, goals_for, goals_against, points, note)
STATS = {
    "Texom Eurobus Przemyśl":      (1, 30, 26, 0, 4, 167, 47, 78, None),
    "Piast Gliwice":                (2, 30, 23, 5, 2, 158, 44, 74, None),
    "Constract Lubawa":             (3, 30, 21, 4, 5, 142, 57, 67, None),
    "GI Malepszy Leszno":           (4, 30, 20, 2, 8, 128, 77, 62, None),
    "Rekord Bielsko-Biała":         (5, 30, 16, 6, 8, 102, 59, 54, None),
    "Legia Warszawa":               (6, 30, 13, 6, 11, 113, 119, 45, None),
    "We-Met FC Gmina Sierakowice":  (7, 30, 12, 7, 11, 102, 84, 43, None),
    "AZS UŚ Katowice":              (8, 30, 13, 1, 16, 87, 144, 40, None),
    "FC Reiter Toruń":              (9, 30, 12, 3, 15, 90, 119, 39, None),
    "Red Dragons Pniewy":           (10, 30, 10, 6, 14, 99, 111, 36, None),
    "Futsal Świecie":               (11, 30, 9, 4, 17, 93, 131, 31, None),
    "BSF ABJ Bochnia":              (12, None, None, None, None, None, None, None,
                                      "Utrzymanie wywalczone w ostatniej kolejce - szczegółowy "
                                      "bilans bramkowy niepublikowany."),
    "Jagiellonia Białystok":        (None, None, None, None, None, None, None, None,
                                      "Beniaminek Ekstraklasy 2026/27 (awans/powrót) - "
                                      "brak statystyk na tym poziomie rozgrywek."),
    "KKF Motus Kazimierza Wielka":  (None, None, None, None, None, None, None, None,
                                      "Beniaminek Ekstraklasy 2026/27 (historyczny awans z I ligi) - "
                                      "brak statystyk na tym poziomie rozgrywek."),
    "Wiara Lecha Poznań":           (None, None, None, None, None, None, None, None,
                                      "Beniaminek Ekstraklasy 2026/27 (debiut) - "
                                      "brak statystyk na tym poziomie rozgrywek."),
    "Jaxan Śląsk Wrocław":          (None, None, None, None, None, None, None, None,
                                      "Beniaminek Ekstraklasy 2026/27 (awans z I ligi) - "
                                      "brak statystyk na tym poziomie rozgrywek."),
}

if __name__ == "__main__":
    init_db()
    conn = get_db()
    updated, skipped_teams = 0, []
    for team_name, values in STATS.items():
        team = conn.execute("SELECT team_id FROM teams WHERE team_name=?", (team_name,)).fetchone()
        if not team:
            skipped_teams.append(team_name)
            continue
        position, matches, wins, draws, losses, gf, ga, points, note = values
        conn.execute(
            "INSERT OR REPLACE INTO team_official_stats "
            "(team_id, season, position, matches, wins, draws, losses, goals_for, goals_against, points, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (team["team_id"], SEASON, position, matches, wins, draws, losses, gf, ga, points, note),
        )
        updated += 1
    conn.commit()
    conn.close()
    print(f"Zapisano statystyki dla {updated} drużyn.")
    if skipped_teams:
        print(f"Nie znaleziono w bazie drużyn: {', '.join(skipped_teams)}")
