import json
import re
import unicodedata
from pathlib import Path
from docx import Document

INPUT_DIR = Path("raw_data/lyrics_word")
OUTPUT_JSON = Path("raw_data/songs_docx.json")
PREVIEW_35_TXT = Path("raw_data/kontrola_35.txt")

# Opravy konkrétních souborů bez pomlčky nebo s nestandardním názvem (klíč = název souboru bez .docx)
FILENAME_OVERRIDES = {
    "Come out ye black and tans": ("The Wolfe Tones", "Come Out, Ye Black and Tans"),
    "Dropkick - Johnny": ("Dropkick Murphys", "Johnny I Hardly Knew Ya"),
    "Dropkick - Rose tattoo": ("Dropkick Murphys", "Rose Tattoo"),
    "Dům u vycházejícího slunce": ("Neznámý interpret", "Dům u vycházejícího slunce"),
    "Filmové": ("Různí interpreti", "Filmové melodie (medley)"),
    "Foo fighters - Learn to fly_od D": ("Foo Fighters", "Learn to Fly"),
    "Ivan Mládek medley": ("Ivan Mládek", "Medley"),
    "Kam jdeš s tou pilou": ("Lidová", "Kam jdeš s tou pilou"),
    "Když se načančám": ("Heidi Janků", "Když se načančám"),
    "Ozzy Osbourne - Mama I_m coming home": ("Ozzy Osbourne", "Mama, I'm Coming Home"),
    "Shores of Botany Bay": ("The Dubliners", "Shores of Botany Bay"),
    "Spancil -- Fairmount Hill": ("Irská lidová", "Spancil Hill / Fairmount Hill"),
    "Život je jen náhoda": ("Voskovec a Werich", "Život je jen náhoda"),
}

# Sjednocení jmen interpretů
ARTIST_FIXES = {
    "beatles": "The Beatles",
    "brichta aleš": "Aleš Brichta",
    "ccr": "Creedence Clearwater Revival",
    "daněk wabi": "Wabi Daněk",
    "depeche mode": "Depeche Mode",
    "foo fighters": "Foo Fighters",
    "gott karel": "Karel Gott",
    "hlas ivan": "Ivan Hlas",
    "klus tomáš": "Tomáš Klus",
    "kryl karel": "Karel Kryl",
    "landa daniel": "Daniel Landa",
    "matuška waldemar": "Waldemar Matuška",
    "mládek ivan": "Ivan Mládek",
    "motorhead": "Motörhead",
    "nohavica jarek": "Jarek Nohavica",
    "nohavica jaromír": "Jarek Nohavica",
    "jaromír nohavica": "Jarek Nohavica",
    "novák petr": "Petr Novák",
    "plíhal karel": "Karel Plíhal",
    "redl vlasta": "Vlasta Redl",
    "rolling stones": "The Rolling Stones",
    "schelinger jiří": "Jiří Schelinger",
    "smoljak ladislav": "Ladislav Smoljak",
    "soul asylum": "Soul Asylum",
    "svěrák zdeněk": "Zdeněk Svěrák",
    "tři sestry": "Tři sestry",
    "vypsaná fixa": "Vypsaná fiXa",
}

# Rozšířený regulární výraz pro složitější akordy (např. A7sus4, Cmaj7, D/F#, Hmi7b5)
CHORD_TOKEN_RE = re.compile(
    r"^\(?[A-H](?:#|b)?(?:mi|m|maj|min|dim|aug|sus|add|[0-9])*(?:/[A-H](?:#|b)?)?\)?$"
)


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def normalize_artist(artist: str) -> str:
    cleaned = artist.strip()
    return ARTIST_FIXES.get(cleaned.lower(), cleaned)


def split_header(raw_header: str) -> tuple[str, str] | None:
    match = re.match(r"^(.+?)\s*[-–—]{1,2}\s*(.+)$", raw_header.strip())
    if match:
        artist = normalize_artist(match.group(1))
        title = match.group(2).strip()
        return artist, title
    return None


def is_chord_only_line(line: str) -> bool:
    """Zjistí, zda řádek obsahuje výhradně akordy (případně značky jako Intro:)."""
    cleaned = re.sub(r"^(Intro|Outro|Bridge|Solo|Mezihra)\s*:\s*", "", line.strip(), flags=re.IGNORECASE)
    tokens = cleaned.split()
    if not tokens:
        return False

    # Samostatné písmeno 'A' nebo 'E' bez modifikátoru neodstraňujeme, aby nezmizela spojka
    if len(tokens) == 1 and len(tokens[0]) == 1:
        return False

    return all(CHORD_TOKEN_RE.match(tok) for tok in tokens)


def extract_song_from_docx(docx_path: Path) -> tuple[dict, bool]:
    doc = Document(docx_path)
    has_superscript = False
    raw_lines = []

    for para in doc.paragraphs:
        parts = []
        for run in para.runs:
            if run.font.superscript:
                has_superscript = True
                continue
            parts.append(run.text)

        para_text = "".join(parts)
        for subline in para_text.split("\n"):
            raw_lines.append(subline)

    stem = docx_path.stem.strip()
    artist, title = None, None
    needs_review = not has_superscript

    # 1. Kontrola ručních výjimek podle názvu souboru
    if stem in FILENAME_OVERRIDES:
        artist, title = FILENAME_OVERRIDES[stem]

    # 2. Odstranění úvodní hlavičky z prvního neprázdného řádku dokumentu, pokud tam je
    first_non_empty_idx = next((i for i, l in enumerate(raw_lines) if l.strip()), None)
    if first_non_empty_idx is not None:
        parsed_first = split_header(raw_lines[first_non_empty_idx])
        if parsed_first:
            if not artist or not title:
                artist, title = parsed_first
            raw_lines = raw_lines[first_non_empty_idx + 1 :]

    # 3. Záložní rozdělení z názvu souboru
    if not artist or not title:
        fallback = split_header(stem)
        if fallback:
            artist, title = fallback
        else:
            artist = "Neznámý interpret"
            title = stem
            needs_review = True

    cleaned_lines = []
    for line in raw_lines:
        line = re.sub(r"[ \t]{2,}", " ", line).strip()

        if is_chord_only_line(line):
            continue

        if re.match(r"^\[.*\]$", line):
            continue

        line = re.sub(r"^(2x\s*)?(®:|REF\.?:|Rf\.?:|Ref\.?:|R:)\s*", r"\1Ref: ", line)
        line = re.sub(r",([^\s\d\"')\]])", r", \1", line)
        line = re.sub(r"(?<!\.)\.([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", r". \1", line)

        cleaned_lines.append(line)

    lyrics = "\n".join(cleaned_lines).strip()
    lyrics = re.sub(r"\n{3,}", "\n\n", lyrics)

    song = {
        "id": slugify(f"{artist}-{title}"),
        "artist": artist,
        "title": title,
        "lyrics": lyrics,
    }
    return song, needs_review


def main():
    docx_files = sorted(
        f for f in INPUT_DIR.rglob("*.docx") if not f.name.startswith("~$")
    )

    songs = []
    review_blocks = []

    for file_path in docx_files:
        song, needs_review = extract_song_from_docx(file_path)
        songs.append(song)
        if needs_review:
            review_blocks.append(
                f"=== SOUBOR: {file_path.name} -> {song['artist']} - {song['title']} ===\n{song['lyrics']}"
            )

    OUTPUT_JSON.write_text(
        json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    PREVIEW_35_TXT.write_text(
        "\n\n" + ("\n\n" + "-" * 60 + "\n\n").join(review_blocks) + "\n",
        encoding="utf-8",
    )

    print(f"Zpracováno celkem: {len(songs)} písní")
    print(f"Náhled ke kontrole ({len(review_blocks)} písní) uložen do: {PREVIEW_35_TXT}")


if __name__ == "__main__":
    main()