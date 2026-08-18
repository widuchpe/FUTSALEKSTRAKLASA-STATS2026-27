"""
seed_players.py

Dodaje realnych zawodników do każdej z 16 drużyn Fogo Futsal Ekstraklasy
(sezon 2026/27), na podstawie publicznie dostępnych składów klubowych
(strony klubowe, futsalekstraklasa.pl, futsal-polska.pl - stan na
sierpień 2026). Dla części mniejszych klubów (GI Malepszy Leszno,
Wiara Lecha Poznań, Red Dragons Pniewy) publicznie dostępne były tylko
pojedyncze nazwiska - te drużyny mają więc krótsze listy.

Można uruchamiać wielokrotnie - pomija zawodników, którzy już są w bazie
(po imieniu i nazwisku w obrębie tej samej drużyny).

Uruchomienie:
    python3 seed_players.py
"""

from app import get_db, init_db

# pozycja: "bramkarz" / "obrońca" / "rozgrywający" / "skrzydłowy" / "pivot" / None (brak danych)
ROSTERS = {
    "Jagiellonia Białystok": [
        ("Kamil Dobreńko", None), ("Marcin Mianowicz", None), ("Yurii Kozachenko", None),
        ("Wiktor Kalinowski", None), ("Patryk Dziekoński", None), ("Kamil Surmiak", None),
        ("Mateusz Łabieniec", None), ("Helver Tachack", None), ("Dzianis Samsonov", None),
        ("Cristian Neme", None), ("Piotr Skiepko", None), ("Grzegorz Makal", None),
        ("Maciej Dmochowski", None), ("Mateusz Ostapczuk", None), ("Jacek Dzienis", None),
        ("Pedro Guaglianone", None), ("Kamil Kucharski", None), ("Oleksandr Kolesnykov", None),
        ("Olivier Ambrożej", None),
    ],
    "FC Reiter Toruń": [
        ("Marcel Falkowski", "bramkarz"), ("Kevin Kollar", "bramkarz"), ("Kamil Wróblewski", "bramkarz"),
        ("Dmytro Kameko", "rozgrywający"), ("Bartosz Maciejewski", "rozgrywający"),
        ("Patryk Szczepaniak", "rozgrywający"), ("Mateusz Duszyński", "rozgrywający"),
        ("Gilberth Titi Vindas", "rozgrywający"),
        ("Krystian Kraśniewski", "skrzydłowy"), ("Dmytro Fedyk", "skrzydłowy"),
        ("Kacper Zboralski", "skrzydłowy"), ("Maciej Jankowski", "skrzydłowy"),
        ("Jakub Sławkowski", "skrzydłowy"), ("Kacper Machałowski", "skrzydłowy"),
        ("Remigiusz Spychalski", "skrzydłowy"),
    ],
    "Piast Gliwice": [
        ("Łukasz Groszak", "bramkarz"), ("Michał Widuch", "bramkarz"),
        ("Zbigniew Mirga", None), ("Tomasz Czech", None), ("Robert Satora", None),
        ("Przemysław Dewucki", None), ("Taras Tarasowicz", None), ("Paweł Barański", None),
        ("Wojciech Działach", None), ("Michal Grecz", None), ("Mateusz Krzymiński", None),
        ("Amadeusz Pasierb", None), ("Maksym Pautiak", None), ("Krzysztof Piskorz", None),
        ("Sebastian Szadurski", None), ("Tomasz Szczurek", None),
    ],
    "Legia Warszawa": [
        ("Tomasz Warszawski", "bramkarz"), ("Michał Sobków", "bramkarz"), ("Mateusz Majewski", "bramkarz"),
        ("Yaroslav Zmiivskyi", None), ("Vladyslav Tkachenko", None), ("Erik Sylla", None),
        ("Mykyta Storozhuk", None), ("Luca Priori", None), ("Mykyta Mozheiko", None),
        ("Piotr Makowski", None), ("Sava Lutai", None), ("Hugo Cardoso Alves", None),
        ("Henri Alamikkotervo", None),
    ],
    "AZS UŚ Katowice": [
        ("Jakub Smoleń", "bramkarz"), ("Bruno Mazur", "bramkarz"), ("Paweł Mieszczanin", "bramkarz"),
        ("Marcin Jastrzembski", None), ("Dominik Wilk", None), ("Michał Kubik", None),
        ("Artur Popławski", None), ("Dominik Śmiałkowski", None), ("Adonis Poillion", None),
        ("Kacper Miozga", None), ("Milan Kapczyński", None), ("Bartłomiej Twarkowski", None),
        ("Marek Bugański", None), ("Sergey Lapa", None), ("Tomasz Lutecki", None),
        ("Patryk Widuch", None),
    ],
    "Futsal Świecie": [
        ("Brajan Olkiewicz", "bramkarz"), ("Daniel Semrau", "bramkarz"), ("Bartosz Piotrowski", "bramkarz"),
        ("Piotr Kaczkowski", None), ("Mateusz Cyman", None), ("Jakub Wiśniewski", None),
        ("Karol Czyszek", None), ("Aleksander Olszewski", None), ("Szymon Kocieniewski", None),
        ("Dmytro Dibrova", None), ("Noel Gómez", None), ("Mateusz Kosowski", None),
        ("Alexandre Miranda", None), ("Yadali Diaby", None), ("Marcin Mrówczyński", None),
        ("Davidson Silva", None), ("Matheus Inacio", None),
    ],
    "KKF Motus Kazimierza Wielka": [
        ("Karol Mignano", "bramkarz"),
        ("Igor Wójcik", None), ("Victor Dias", None), ("Sergiejs Motils", None),
        ("Sirius Coll Compte", None), ("Stojan Milovac", None), ("Tomasz Golly", None),
        ("Andrzej Musiał", None), ("Konrad Podobiński", None),
    ],
    "Constract Lubawa": [
        ("Kacper Sendlewski", None), ("Paweł Kaniewski", None), ("Adriano Lemos Da Silva", None),
        ("David Mataja", None), ("Savio Valadares", None), ("Szymon Licznerski", None),
        ("Jakub Raszkowski", None), ("Benjamin Tusar", None), ("Helder Semedo", None),
        ("Łukasz Frankiewicz", None), ("Sebastian Grubalski", None), ("Sebastian Leszczak", None),
        ("Tuukka Pikkarainen", "skrzydłowy"), ("Brian Mera", "pivot"), ("Sándor Hadházi", None),
    ],
    "GI Malepszy Leszno": [
        ("Dawid Lach", "bramkarz"), ("Renards Udris", "pivot"),
        ("Benjamin Alex Dorogi", "rozgrywający"), ("Albert Betowski", None),
    ],
    "BSF ABJ Bochnia": [
        ("Szymon Mocię", "bramkarz"), ("Rainers Mūrnieks", "bramkarz"),
        ("Rafał Aksamit", "bramkarz"), ("Oliwier Piwowarczyk", "bramkarz"),
        ("Mateusz Prokop", "rozgrywający"), ("Vesa Lilja", "rozgrywający"), ("Arkadiusz Budzyn", "rozgrywający"),
        ("Piotr Matras", "skrzydłowy"), ("Wojciech Przybył", "skrzydłowy"), ("Rafał Dziurdzia", "skrzydłowy"),
        ("Artur Majcher", "skrzydłowy"), ("Piotr Szemiot", "skrzydłowy"), ("Tian Uršič", "skrzydłowy"),
        ("Mikhael Almeida Carvalho", "skrzydłowy"),
        ("Wojciech Doroszkiewicz", "pivot"), ("Minor Cabalceta", "pivot"), ("Justus Kunnas", "pivot"),
    ],
    "We-Met FC Gmina Sierakowice": [
        ("Yaroslav Morykyshka", "bramkarz"), ("Krzysztof Jeliński", "bramkarz"), ("Jakub Kornat", "bramkarz"),
        ("Mateusz Madziąg", "obrońca"), ("Oleksandr Bondar", "obrońca"),
        ("Mateusz Wesserling", "rozgrywający"), ("Hugo Alexandre De Matos Freitas", "skrzydłowy"),
        ("Maksymilian Lis", "skrzydłowy"), ("Gabriel Stolc", "skrzydłowy"),
        ("Dmytro Rybitckyi", "skrzydłowy"), ("Marcin Choszcz", "skrzydłowy"),
        ("Maciej Jankowski", "skrzydłowy"),
        ("Kamil Roll", "pivot"), ("Bryan Mera Fernandez", "pivot"),
    ],
    "Wiara Lecha Poznań": [
        ("Jefferson Ortiz", "rozgrywający"),
    ],
    "Red Dragons Pniewy": [
        ("Łukasz Błaszczyk", "bramkarz"),
        ("Alvaro Caminero", "obrońca"), ("Oliwier Berger", "skrzydłowy"),
        ("Nikodem Krajewski", "skrzydłowy"), ("Aleksander Kozak", "skrzydłowy"),
    ],
    "Rekord Bielsko-Biała": [
        ("Jakub Florek", "bramkarz"), ("Michał Kałuża", "bramkarz"), ("Kacper Ślęzak", "bramkarz"),
        ("Paweł Budniak", None), ("Grzegorz Haraburda", None), ("Gustavo Henrique Steinwandter", None),
        ("Miguel Kenji", None), ("Miłosz Krzempek", None), ("Michał Marek", None),
        ("Kacper Pawlus", None), ("Edgar Varela", None), ("Piotr Wykręt", None),
        ("Mikołaj Zastawnik", None),
    ],
    "Jaxan Śląsk Wrocław": [
        ("Jesús Quiles", "bramkarz"), ("Gustavo Stefano", "bramkarz"), ("Cyprian Bukowski", "bramkarz"),
        ("Kamil Baranowski", None), ("Leo Santana", None), ("Filip Kapinos", None),
        ("Oskar Szczepański", None), ("Nicolas Tumkiewicz", None), ("Luiz Claudio Sampaio Filho", None),
        ("Lassi Lintula", None), ("Jose Joselito Fernandez", None), ("Łukasz Krawiec", None),
        ("Rafael Silva", None), ("Michał Kołodziejek", None), ("Lion Ribeiro", None),
        ("Jakub Janczak", None), ("Dominik Ostrák", "rozgrywający"), ("Gustavo da Costa Soares", None),
    ],
    "Texom Eurobus Przemyśl": [
        ("Roman Koltok", "bramkarz"), ("Artur Kuźma", "bramkarz"),
        ("Kamil Bała", None), ("Bruninho", None), ("Eryk Kiełbasa", None),
        ("Jaroslaw Lebid", None), ("Jonatan De Agostini Machado", None), ("Sebastian Pawlak", None),
        ("Mateusz Wanat", None), ("Victor Diego", None), ("Hrihorij Zanko", None),
        ("Ihor Korsun", None), ("Juan Carlos Sánchez Colchón", "pivot"),
        ("Aleks Pirttijoki", None), ("Everton de Souza Cardoso", None),
    ],
}

if __name__ == "__main__":
    init_db()
    conn = get_db()
    added, skipped_teams = 0, []
    for team_name, players in ROSTERS.items():
        team = conn.execute("SELECT team_id FROM teams WHERE team_name=?", (team_name,)).fetchone()
        if not team:
            skipped_teams.append(team_name)
            continue
        for name, position in players:
            exists = conn.execute(
                "SELECT 1 FROM players WHERE team_id=? AND player_name=?",
                (team["team_id"], name),
            ).fetchone()
            if not exists:
                conn.execute(
                    "INSERT INTO players (team_id, player_name, position) VALUES (?, ?, ?)",
                    (team["team_id"], name, position),
                )
                added += 1
    conn.commit()
    conn.close()
    print(f"Dodano {added} nowych zawodników.")
    if skipped_teams:
        print(f"Nie znaleziono w bazie drużyn: {', '.join(skipped_teams)}")
