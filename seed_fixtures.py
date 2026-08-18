"""
seed_fixtures.py

Dodaje terminarz pierwszych kolejek sezonu 2026/27 Fogo Futsal
Ekstraklasy (źródło: futsalekstraklasa.pl - "Terminarz fazy zasadniczej
sezonu 2026/27"). Sezon zaczyna się 29-30 sierpnia 2026, więc w chwili
seedowania są to najbliższe/nierozegrane jeszcze mecze każdej drużyny.

Można uruchamiać wielokrotnie - czyści starą listę tej samej rundy
i wpisuje ją na nowo (żeby nie duplikować meczów).

Uruchomienie:
    python3 seed_fixtures.py
"""

from app import get_db, init_db

SEASON = "2026/27"

# (round, "data (etykieta rundy)", drużyna gospodarzy, drużyna gości)
FIXTURES = [
    (1, "29-30.08.2026", "Jagiellonia Białystok", "FC Reiter Toruń"),
    (1, "29-30.08.2026", "Piast Gliwice", "Legia Warszawa"),
    (1, "29-30.08.2026", "AZS UŚ Katowice", "Futsal Świecie"),
    (1, "29-30.08.2026", "KKF Motus Kazimierza Wielka", "Constract Lubawa"),
    (1, "29-30.08.2026", "GI Malepszy Leszno", "BSF ABJ Bochnia"),
    (1, "29-30.08.2026", "We-Met FC Gmina Sierakowice", "Texom Eurobus Przemyśl"),
    (1, "29-30.08.2026", "Wiara Lecha Poznań", "Jaxan Śląsk Wrocław"),
    (1, "29-30.08.2026", "Red Dragons Pniewy", "Rekord Bielsko-Biała"),
    (2, "05-06.09.2026", "FC Reiter Toruń", "Rekord Bielsko-Biała"),
    (2, "05-06.09.2026", "Jaxan Śląsk Wrocław", "Red Dragons Pniewy"),
    (2, "05-06.09.2026", "Texom Eurobus Przemyśl", "Wiara Lecha Poznań"),
    (2, "05-06.09.2026", "BSF ABJ Bochnia", "We-Met FC Gmina Sierakowice"),
    (2, "05-06.09.2026", "Constract Lubawa", "GI Malepszy Leszno"),
    (2, "05-06.09.2026", "Futsal Świecie", "KKF Motus Kazimierza Wielka"),
    (2, "05-06.09.2026", "Legia Warszawa", "AZS UŚ Katowice"),
    (2, "05-06.09.2026", "Jagiellonia Białystok", "Piast Gliwice"),
]

if __name__ == "__main__":
    init_db()
    conn = get_db()

    rounds = sorted({r for r, *_ in FIXTURES})
    conn.execute(
        f"DELETE FROM fixtures WHERE season=? AND round IN ({','.join('?' * len(rounds))})",
        (SEASON, *rounds),
    )

    added, missing_teams = 0, set()
    for round_no, date_label, home_name, away_name in FIXTURES:
        home = conn.execute("SELECT team_id FROM teams WHERE team_name=?", (home_name,)).fetchone()
        away = conn.execute("SELECT team_id FROM teams WHERE team_name=?", (away_name,)).fetchone()
        if not home:
            missing_teams.add(home_name)
        if not away:
            missing_teams.add(away_name)
        if not home or not away:
            continue
        conn.execute(
            "INSERT INTO fixtures (season, round, match_date, home_team_id, away_team_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (SEASON, round_no, date_label, home["team_id"], away["team_id"]),
        )
        added += 1
    conn.commit()
    conn.close()
    print(f"Dodano {added} meczów.")
    if missing_teams:
        print(f"Nie znaleziono w bazie drużyn: {', '.join(missing_teams)}")
