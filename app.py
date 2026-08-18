
from flask import Flask, request, redirect, url_for, render_template, send_file
import sqlite3
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import datetime
import io
import os

app = Flask(__name__)
DB_PATH = "reports.db"
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

NAVY = RGBColor(0x0C, 0x2A, 0x4E)
MUTED = RGBColor(0x64, 0x74, 0x8B)
FONT_NAME = "Helvetica Neue"

# herby drużyn (static/logos/) - pobrane z oficjalnej strony futsalekstraklasa.pl
TEAM_LOGOS = {
    "Jagiellonia Białystok": "jagiellonia-bialystok.png",
    "FC Reiter Toruń": "fc-reiter-torun.png",
    "Piast Gliwice": "piast-gliwice.png",
    "Legia Warszawa": "legia-warszawa.png",
    "AZS UŚ Katowice": "azs-us-katowice.png",
    "Futsal Świecie": "futsal-swiecie.png",
    "KKF Motus Kazimierza Wielka": "kkf-motus-kazimierza-wielka.png",
    "Constract Lubawa": "constract-lubawa.png",
    "GI Malepszy Leszno": "gi-malepszy-leszno.png",
    "BSF ABJ Bochnia": "bsf-abj-bochnia.png",
    "We-Met FC Gmina Sierakowice": "we-met-sierakowice.png",
    "Wiara Lecha Poznań": "wiara-lecha-poznan.png",
    "Red Dragons Pniewy": "red-dragons-pniewy.png",
    "Rekord Bielsko-Biała": "rekord-bielsko-biala.png",
    "Jaxan Śląsk Wrocław": "jaxan-slask-wroclaw.png",
    "Texom Eurobus Przemyśl": "texom-eurobus-przemysl.png",
}
app.jinja_env.globals["team_logo"] = lambda team_name: TEAM_LOGOS.get(team_name)


# ---------------------------------------------------------------
# BAZA DANYCH - odpowiednik schema.sql, tylko w SQLite zamiast Oracle
# ---------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()

    # migracja: stara wersja apki (klienci/projekty) miała tabelę
    # generated_reports z kolumną project_id - trzeba ją odłożyć na bok,
    # zanim stworzymy nową wersję z kolumną player_id
    old_table = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='generated_reports'"
    ).fetchone()
    if old_table and "player_id" not in old_table["sql"]:
        conn.execute("ALTER TABLE generated_reports RENAME TO generated_reports_old")
        conn.commit()

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS teams (
        team_id       INTEGER PRIMARY KEY AUTOINCREMENT,
        team_name     TEXT NOT NULL,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS players (
        player_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id       INTEGER NOT NULL,
        player_name   TEXT NOT NULL,
        position      TEXT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    );

    CREATE TABLE IF NOT EXISTS player_stats (
        stat_id       INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id     INTEGER NOT NULL,
        matches       INTEGER,
        goals         INTEGER,
        assists       INTEGER,
        entered_at    TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (player_id) REFERENCES players(player_id)
    );

    CREATE TABLE IF NOT EXISTS generated_reports (
        report_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        player_id     INTEGER NOT NULL,
        file_name     TEXT NOT NULL,
        file_blob     BLOB,
        generated_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (player_id) REFERENCES players(player_id)
    );

    CREATE TABLE IF NOT EXISTS team_reports (
        team_report_id INTEGER PRIMARY KEY AUTOINCREMENT,
        team_id       INTEGER NOT NULL,
        file_name     TEXT NOT NULL,
        file_blob     BLOB,
        generated_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    );

    CREATE TABLE IF NOT EXISTS team_official_stats (
        team_id       INTEGER PRIMARY KEY,
        season        TEXT NOT NULL,
        position      INTEGER,
        matches       INTEGER,
        wins          INTEGER,
        draws         INTEGER,
        losses        INTEGER,
        goals_for     INTEGER,
        goals_against INTEGER,
        points        INTEGER,
        note          TEXT,
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    );

    CREATE TABLE IF NOT EXISTS fixtures (
        fixture_id    INTEGER PRIMARY KEY AUTOINCREMENT,
        season        TEXT NOT NULL,
        round         INTEGER NOT NULL,
        match_date    TEXT NOT NULL,
        home_team_id  INTEGER NOT NULL,
        away_team_id  INTEGER NOT NULL,
        FOREIGN KEY (home_team_id) REFERENCES teams(team_id),
        FOREIGN KEY (away_team_id) REFERENCES teams(team_id)
    );
    """)
    conn.commit()
    conn.close()


def get_upcoming_fixtures(conn, team_id, limit=3):
    """Najbliższe mecze drużyny (dom i wyjazd), posortowane wg kolejki."""
    rows = conn.execute(
        "SELECT f.round, f.match_date, "
        "       CASE WHEN f.home_team_id=? THEN 'dom' ELSE 'wyjazd' END AS venue, "
        "       CASE WHEN f.home_team_id=? THEN ta.team_name ELSE th.team_name END AS opponent "
        "FROM fixtures f "
        "JOIN teams th ON th.team_id = f.home_team_id "
        "JOIN teams ta ON ta.team_id = f.away_team_id "
        "WHERE f.home_team_id=? OR f.away_team_id=? "
        "ORDER BY f.round ASC LIMIT ?",
        (team_id, team_id, team_id, team_id, limit),
    ).fetchall()
    return rows


# ---------------------------------------------------------------
# GENEROWANIE RAPORTU (Word) - statystyki zawodnika liczone w pandas,
# a wynikowy plik trafia jako BLOB do bazy. Wspólny wygląd (czcionka
# Helvetica, granatowe nagłówki, cieniowane tabele) trzymają poniższe
# funkcje pomocnicze, żeby oba raporty (zawodnika i drużyny) wyglądały
# jak jeden spójny, firmowy dokument.
# ---------------------------------------------------------------

def _configure_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0x16, 0x23, 0x3A)
    for level, size in ((1, 20), (2, 13)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = FONT_NAME
        style.font.bold = True
        style.font.color.rgb = NAVY
        style.font.size = Pt(size)
    return doc


def _add_letterhead(doc, title, subtitle_lines, logo_filename=None):
    """Herb drużyny (jeśli jest) + tytuł + linijki podtytułu (np. drużyna,
    data wygenerowania) - stała "główka" na początku każdego raportu."""
    if logo_filename:
        logo_path = os.path.join(STATIC_DIR, "logos", logo_filename)
        if os.path.exists(logo_path):
            doc.add_picture(logo_path, width=Inches(0.7))
    doc.add_heading(title, level=1)
    for line in subtitle_lines:
        p = doc.add_paragraph(line)
        p.runs[0].font.color.rgb = MUTED
        p.runs[0].font.size = Pt(10)


def _shade_cell(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _add_table(doc, headers, data_rows, numeric_cols=()):
    """Buduje stylizowaną tabelę: granatowy nagłówek z białym, pogrubionym
    tekstem, czcionka Helvetica w każdej komórce, kolumny liczbowe
    wyrównane do prawej - tak jak w prawdziwych raportach biznesowych."""
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, label in enumerate(headers):
        table.rows[0].cells[i].text = str(label)
    _shade_cell_row(table.rows[0], "0C2A4E")
    for cell in table.rows[0].cells:
        run = cell.paragraphs[0].runs[0]
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.bold = True
        run.font.name = FONT_NAME
        run.font.size = Pt(10)

    for row_values in data_rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_values):
            cells[i].text = "-" if value in (None, "") else str(value)
            para = cells[i].paragraphs[0]
            if i in numeric_cols:
                para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if para.runs:
                para.runs[0].font.name = FONT_NAME
                para.runs[0].font.size = Pt(10)
    return table


def _shade_cell_row(row, hex_color):
    for cell in row.cells:
        _shade_cell(cell, hex_color)


def _add_footer_note(doc):
    p = doc.add_paragraph(
        f"Wygenerowano automatycznie · {datetime.now().strftime('%Y-%m-%d %H:%M')} "
        "· system raportowania zawodników futsalu"
    )
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].font.size = Pt(8.5)
    p.runs[0].font.italic = True
    p.runs[0].font.color.rgb = MUTED


def build_report_bytes(team_name, player_name, position, matches, goals, assists):
    df = pd.DataFrame([{"matches": matches, "goals": goals, "assists": assists}])
    df["points"] = df["goals"] + df["assists"]
    df["goals_per_match"] = (df["goals"] / df["matches"]).round(2) if matches else 0
    df["assists_per_match"] = (df["assists"] / df["matches"]).round(2) if matches else 0

    doc = Document()
    _configure_document(doc)

    subtitle = [f"Drużyna: {team_name}" + (f" · Pozycja: {position}" if position else "")]
    _add_letterhead(doc, f"Raport zawodnika: {player_name}", subtitle, TEAM_LOGOS.get(team_name))

    doc.add_heading("Statystyki", level=2)
    labels = {
        "matches": "Mecze",
        "goals": "Gole",
        "assists": "Asysty",
        "points": "Punkty (G+A)",
        "goals_per_match": "Gole / mecz",
        "assists_per_match": "Asysty / mecz",
    }
    data_rows = [(labels.get(col, col), df[col].iloc[0]) for col in df.columns]
    _add_table(doc, ["Wskaźnik", "Wartość"], data_rows, numeric_cols={1})

    _add_footer_note(doc)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


def build_team_report_bytes(team_name, rows, official_stats=None, league_avg=None, fixtures=None):
    """rows: lista wierszy (player_name, position, matches, goals, assists) -
    najnowsze statystyki każdego zawodnika drużyny. Pandas liczy wskaźniki
    i ranking, python-docx generuje szczegółowy raport zbiorczy.

    official_stats: wiersz z team_official_stats (oficjalna tabela ligowa)
    lub None. league_avg: dict ze średnią ligową goals_for/match i
    goals_against/match (do porównania drużyny z resztą ligi).
    fixtures: lista najbliższych meczów (round, match_date, venue, opponent)."""
    df = pd.DataFrame(rows, columns=["player_name", "position", "matches", "goals", "assists"])
    df[["matches", "goals", "assists"]] = df[["matches", "goals", "assists"]].fillna(0).astype(int)
    df["points"] = df["goals"] + df["assists"]
    df["goals_per_match"] = (df["goals"] / df["matches"].replace(0, pd.NA)).fillna(0).round(2)
    df = df.sort_values(["points", "goals"], ascending=False).reset_index(drop=True)

    with_stats = df[df["matches"] > 0]
    total_matches = int(df["matches"].sum())
    total_goals = int(df["goals"].sum())
    total_assists = int(df["assists"].sum())
    avg_goals_per_match = round(total_goals / total_matches, 2) if total_matches else 0

    doc = Document()
    _configure_document(doc)

    subtitle = [
        f"Zawodnicy w kadrze: {len(df)} (z wprowadzonymi statystykami: {len(with_stats)})",
    ]
    _add_letterhead(doc, f"Raport drużyny: {team_name}", subtitle, TEAM_LOGOS.get(team_name))

    doc.add_heading("Oficjalne statystyki ligowe", level=2)
    has_official = bool(official_stats and official_stats["matches"])
    if has_official:
        goal_diff = official_stats["goals_for"] - official_stats["goals_against"]
        official_rows = [
            ("Sezon", official_stats["season"]),
            ("Miejsce w tabeli", official_stats["position"]),
            ("Mecze", official_stats["matches"]),
            ("Bilans W-R-P", f"{official_stats['wins']}-{official_stats['draws']}-{official_stats['losses']}"),
            ("Bramki strzelone", official_stats["goals_for"]),
            ("Bramki stracone", official_stats["goals_against"]),
            ("Różnica bramek", f"{'+' if goal_diff >= 0 else ''}{goal_diff}"),
            ("Punkty", official_stats["points"]),
        ]
        _add_table(doc, ["Wskaźnik", "Wartość"], official_rows, numeric_cols={1})
    else:
        note = (official_stats["note"] if official_stats and official_stats["note"]
                else "Brak oficjalnych statystyk ligowych dla tej drużyny.")
        doc.add_paragraph(note)

    doc.add_heading("Najbliższe mecze", level=2)
    if fixtures:
        fixture_rows = [(f["round"], f["match_date"], f["opponent"], f["venue"]) for f in fixtures]
        _add_table(doc, ["Kolejka", "Termin", "Rywal", "Dom/wyjazd"], fixture_rows, numeric_cols={0})
    else:
        doc.add_paragraph("Brak terminarza dla tej drużyny w bazie.")

    next_opponent = fixtures[0]["opponent"] if fixtures else None

    doc.add_heading("Analiza ofensywno-defensywna", level=2)
    if has_official:
        gf_per_match = round(official_stats["goals_for"] / official_stats["matches"], 2)
        ga_per_match = round(official_stats["goals_against"] / official_stats["matches"], 2)
        atk_vs_league = round(gf_per_match - league_avg["avg_gf_per_match"], 2)
        def_vs_league = round(ga_per_match - league_avg["avg_ga_per_match"], 2)
        atk_label = "powyżej średniej ligowej" if atk_vs_league >= 0 else "poniżej średniej ligowej"
        def_label = "poniżej średniej ligowej (lepsza obrona)" if def_vs_league <= 0 else "powyżej średniej ligowej (słabsza obrona)"
        coverage = round(100 * total_goals / official_stats["goals_for"], 1) if official_stats["goals_for"] else 0

        scored_label = (f"Prognoza bramek strzelonych w meczu z {next_opponent}"
                         if next_opponent else "Prognoza bramek strzelonych w kolejnym meczu")
        conceded_label = (f"Prognoza bramek straconych w meczu z {next_opponent}"
                           if next_opponent else "Prognoza bramek straconych w kolejnym meczu")

        analysis_rows = [
            ("Śr. bramek strzelonych / mecz (sezon)", gf_per_match),
            ("Śr. bramek straconych / mecz (sezon)", ga_per_match),
            (scored_label, gf_per_match),
            (conceded_label, ga_per_match),
            ("Atak vs. średnia ligowa", f"{'+' if atk_vs_league >= 0 else ''}{atk_vs_league} ({atk_label})"),
            ("Obrona vs. średnia ligowa", f"{'+' if def_vs_league >= 0 else ''}{def_vs_league} ({def_label})"),
            ("Pokrycie goli sezonu wpisanymi statystykami zawodników",
             f"{coverage}% ({total_goals} z {official_stats['goals_for']})"),
        ]
        _add_table(doc, ["Wskaźnik", "Wartość"], analysis_rows, numeric_cols={1})
        note = doc.add_paragraph(
            "Prognoza to prosta projekcja oparta na średniej sezonowej (bramki "
            "strzelone/stracone na mecz) - nie uwzględnia siły konkretnego rywala ani formy bieżącej."
        )
        note.runs[0].font.italic = True
        note.runs[0].font.size = Pt(9)
        note.runs[0].font.color.rgb = MUTED
    else:
        doc.add_paragraph(
            "Bez oficjalnych statystyk ligowych (mecze/bramki) nie da się policzyć "
            "prognozy strzeleckiej ani porównać drużyny ze średnią ligową."
        )

    doc.add_heading("Statystyki zbiorcze", level=2)
    top_scorer = "brak danych"
    top_assist = "brak danych"
    if not with_stats.empty:
        top_scorer_row = with_stats.loc[with_stats["goals"].idxmax()]
        top_scorer = f"{top_scorer_row['player_name']} ({int(top_scorer_row['goals'])})"
        top_assist_row = with_stats.loc[with_stats["assists"].idxmax()]
        top_assist = f"{top_assist_row['player_name']} ({int(top_assist_row['assists'])})"

    summary_rows = [
        ("Łączne mecze (suma zawodników)", total_matches),
        ("Łączne gole drużyny", total_goals),
        ("Łączne asysty drużyny", total_assists),
        ("Śr. goli na mecz (wszyscy zawodnicy)", avg_goals_per_match),
        ("Najlepszy strzelec", top_scorer),
        ("Najwięcej asyst", top_assist),
    ]
    _add_table(doc, ["Wskaźnik", "Wartość"], summary_rows, numeric_cols={1})

    doc.add_heading("Ranking zawodników", level=2)
    ranking_rows = [
        (i + 1, r["player_name"], r["position"] or "-", r["matches"], r["goals"], r["assists"], r["points"])
        for i, r in df.iterrows()
    ]
    _add_table(
        doc, ["#", "Zawodnik", "Pozycja", "Mecze", "Gole", "Asysty", "Punkty (G+A)"],
        ranking_rows, numeric_cols={0, 3, 4, 5, 6},
    )

    _add_footer_note(doc)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------
# WIDOKI (strony interfejsu)
# ---------------------------------------------------------------

@app.route("/")
def index():
    conn = get_db()
    teams = conn.execute(
        "SELECT t.*, COUNT(p.player_id) AS player_count FROM teams t "
        "LEFT JOIN players p ON p.team_id = t.team_id "
        "GROUP BY t.team_id ORDER BY t.team_name"
    ).fetchall()
    conn.close()
    return render_template("index.html", teams=teams)


@app.route("/team/add", methods=["POST"])
def add_team():
    name = request.form["team_name"].strip()
    if name:
        conn = get_db()
        conn.execute("INSERT INTO teams (team_name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
    return redirect(url_for("index"))


@app.route("/team/<int:team_id>")
def team_detail(team_id):
    conn = get_db()
    team = conn.execute("SELECT * FROM teams WHERE team_id=?", (team_id,)).fetchone()
    players = conn.execute(
        "SELECT * FROM players WHERE team_id=? ORDER BY player_name", (team_id,)
    ).fetchall()
    team_reports = conn.execute(
        "SELECT * FROM team_reports WHERE team_id=? ORDER BY generated_at DESC", (team_id,)
    ).fetchall()
    official_stats = conn.execute(
        "SELECT * FROM team_official_stats WHERE team_id=?", (team_id,)
    ).fetchone()
    fixtures = get_upcoming_fixtures(conn, team_id)
    conn.close()
    return render_template(
        "client.html", team=team, players=players, team_reports=team_reports,
        official_stats=official_stats, fixtures=fixtures,
    )


@app.route("/team/<int:team_id>/player/add", methods=["POST"])
def add_player(team_id):
    name = request.form["player_name"].strip()
    position = request.form.get("position", "").strip()
    if name:
        conn = get_db()
        conn.execute(
            "INSERT INTO players (team_id, player_name, position) VALUES (?, ?, ?)",
            (team_id, name, position),
        )
        conn.commit()
        conn.close()
    return redirect(url_for("team_detail", team_id=team_id))


@app.route("/team/<int:team_id>/generate", methods=["POST"])
def generate_team_report(team_id):
    """Raport całej drużyny: dla każdego zawodnika bierze jego NAJNOWSZY
    wpis statystyk (player_stats), pandas liczy wskaźniki i ranking,
    wynik trafia jako BLOB do tabeli team_reports."""
    conn = get_db()
    team = conn.execute("SELECT * FROM teams WHERE team_id=?", (team_id,)).fetchone()
    rows = conn.execute(
        "SELECT p.player_name, p.position, ps.matches, ps.goals, ps.assists "
        "FROM players p "
        "LEFT JOIN player_stats ps ON ps.stat_id = ("
        "    SELECT stat_id FROM player_stats "
        "    WHERE player_id = p.player_id ORDER BY entered_at DESC, stat_id DESC LIMIT 1"
        ") "
        "WHERE p.team_id=? ORDER BY p.player_name",
        (team_id,),
    ).fetchall()
    official_stats = conn.execute(
        "SELECT * FROM team_official_stats WHERE team_id=?", (team_id,)
    ).fetchone()

    # średnia ligowa (bramki strzelone/stracone na mecz) liczona pandas po
    # wszystkich drużynach, które mają pełne oficjalne statystyki sezonu
    league_rows = conn.execute(
        "SELECT goals_for, goals_against, matches FROM team_official_stats WHERE matches IS NOT NULL"
    ).fetchall()
    league_df = pd.DataFrame(league_rows, columns=["goals_for", "goals_against", "matches"])
    league_avg = {
        "avg_gf_per_match": round((league_df["goals_for"] / league_df["matches"]).mean(), 2),
        "avg_ga_per_match": round((league_df["goals_against"] / league_df["matches"]).mean(), 2),
    } if not league_df.empty else {"avg_gf_per_match": 0, "avg_ga_per_match": 0}

    fixtures = get_upcoming_fixtures(conn, team_id)

    file_bytes = build_team_report_bytes(team["team_name"], rows, official_stats, league_avg, fixtures)
    file_name = f"{team['team_name']}_druzyna_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

    conn.execute(
        "INSERT INTO team_reports (team_id, file_name, file_blob) VALUES (?, ?, ?)",
        (team_id, file_name, file_bytes),
    )
    conn.commit()
    conn.close()

    return redirect(url_for("team_detail", team_id=team_id))


@app.route("/team_report/<int:team_report_id>/download")
def download_team_report(team_report_id):
    conn = get_db()
    report = conn.execute(
        "SELECT * FROM team_reports WHERE team_report_id=?", (team_report_id,)
    ).fetchone()
    conn.close()
    return send_file(
        io.BytesIO(report["file_blob"]),
        as_attachment=True,
        download_name=report["file_name"],
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.route("/player/<int:player_id>")
def player_detail(player_id):
    conn = get_db()
    player = conn.execute(
        "SELECT pl.*, t.team_name FROM players pl "
        "JOIN teams t ON t.team_id = pl.team_id "
        "WHERE pl.player_id=?", (player_id,)
    ).fetchone()
    reports = conn.execute(
        "SELECT * FROM generated_reports WHERE player_id=? ORDER BY generated_at DESC",
        (player_id,),
    ).fetchall()
    conn.close()
    return render_template("project.html", player=player, reports=reports)


@app.route("/player/<int:player_id>/generate", methods=["POST"])
def generate(player_id):
    """To jest guzik 'Generuj':
    - bierze statystyki wpisane w formularzu
    - woła Pythona (pandas), który liczy wskaźniki i tworzy plik Word
    - insertuje go do tabeli generated_reports
    """
    matches = int(request.form["matches"])
    goals = int(request.form["goals"])
    assists = int(request.form["assists"])

    conn = get_db()
    player = conn.execute(
        "SELECT pl.*, t.team_name FROM players pl "
        "JOIN teams t ON t.team_id = pl.team_id "
        "WHERE pl.player_id=?", (player_id,)
    ).fetchone()

    # zapisz wpisane statystyki (player_stats)
    conn.execute(
        "INSERT INTO player_stats (player_id, matches, goals, assists) VALUES (?, ?, ?, ?)",
        (player_id, matches, goals, assists),
    )

    # wygeneruj plik Word w Pythonie (pandas)
    file_bytes = build_report_bytes(player["team_name"], player["player_name"],
                                     player["position"], matches, goals, assists)
    file_name = f"{player['player_name']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

    # insert do tabeli generated_reports (BLOB)
    conn.execute(
        "INSERT INTO generated_reports (player_id, file_name, file_blob) VALUES (?, ?, ?)",
        (player_id, file_name, file_bytes),
    )
    conn.commit()
    conn.close()

    return redirect(url_for("player_detail", player_id=player_id))


@app.route("/report/<int:report_id>/download")
def download(report_id):
    conn = get_db()
    report = conn.execute(
        "SELECT * FROM generated_reports WHERE report_id=?", (report_id,)
    ).fetchone()
    conn.close()
    return send_file(
        io.BytesIO(report["file_blob"]),
        as_attachment=True,
        download_name=report["file_name"],
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
