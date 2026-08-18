"""
seed_teams.py

Dodaje do bazy wszystkie drużyny Fogo Futsal Ekstraklasy (sezon 2026/27).
Można uruchamiać wielokrotnie - pomija drużyny, które już są w bazie.

Uruchomienie:
    python3 seed_teams.py
"""

from app import get_db, init_db

TEAMS = [
    "Jagiellonia Białystok",
    "FC Reiter Toruń",
    "Piast Gliwice",
    "Legia Warszawa",
    "AZS UŚ Katowice",
    "Futsal Świecie",
    "KKF Motus Kazimierza Wielka",
    "Constract Lubawa",
    "GI Malepszy Leszno",
    "BSF ABJ Bochnia",
    "We-Met FC Gmina Sierakowice",
    "Wiara Lecha Poznań",
    "Red Dragons Pniewy",
    "Rekord Bielsko-Biała",
    "Jaxan Śląsk Wrocław",
    "Texom Eurobus Przemyśl",
]

if __name__ == "__main__":
    init_db()
    conn = get_db()
    added = 0
    for name in TEAMS:
        exists = conn.execute(
            "SELECT 1 FROM teams WHERE team_name=?", (name,)
        ).fetchone()
        if not exists:
            conn.execute("INSERT INTO teams (team_name) VALUES (?)", (name,))
            added += 1
    conn.commit()
    conn.close()
    print(f"Dodano {added} nowych drużyn (pominięto {len(TEAMS) - added} już istniejących).")
