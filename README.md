# Futsal Ekstraklasa - Zawodnicy

Aplikacja webowa (Flask + SQLite + pandas + python-docx) do zarządzania
drużynami i zawodnikami Fogo Futsal Ekstraklasy oraz generowania raportów
Word (statystyki zawodnika / drużyny, analiza ofensywno-defensywna,
najbliższe mecze).

## Uruchomienie

```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

Aplikacja wystartuje pod adresem http://127.0.0.1:5000

`reports.db` jest dołączony do repozytorium i ma już wczytane wszystkie
16 drużyn Ekstraklasy 2026/27, ich zawodników, oficjalne statystyki ligowe
i terminarz. Jeśli chcesz zresetować/dosiać dane od nowa, usuń
`reports.db` i uruchom kolejno:

```bash
python3 seed_teams.py
python3 seed_players.py
python3 seed_team_stats.py
python3 seed_fixtures.py
```

## Uwaga o czcionce w raportach Word

Wygenerowane pliki `.docx` mają ustawioną czcionkę "Helvetica Neue". Na
Windowsie ta czcionka zwykle nie jest zainstalowana - Word i tak otworzy
plik poprawnie, tylko podstawi inną czcionkę do wyświetlenia.
