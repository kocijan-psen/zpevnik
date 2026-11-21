import json
import re
import unicodedata
from pathlib import Path

# Cesty k souborům (spouštěj z kořenové složky projektu)
INPUT_TXT = Path("raw_data/texty-ja.txt")
CLEAN_TXT_PREVIEW = Path("raw_data/texty-ja-clean.txt")
OUTPUT_JSON = Path("raw_data/songs_txt.json")

# Slovník oprav pro problematické hlavičky: "Původní hlavička": ("Správný interpret", "Správný název")
HEADER_FIXES = {
    "Argema - Jarošovký pivovar": ("Argema", "Jarošovský pivovar"),
    "Beatles-I wanna hold your hand": ("The Beatles", "I Wanna Hold Your Hand"),
    "Beatles-Let it be": ("The Beatles", "Let It Be"),
    "Beatles-Hard day's night": ("The Beatles", "A Hard Day's Night"),
    "Cash Johny-folsom prison blues": ("Johnny Cash", "Folsom Prison Blues"),
    "Cash Johny-ring of fire": ("Johnny Cash", "Ring of Fire"),
    "Crannberries-Zombie": ("The Cranberries", "Zombie"),
    "Dropkick Murphys-Johny I hardly knew ya": ("Dropkick Murphys", "Johnny I Hardly Knew Ya"),
    "Dropkick Murphys-Rose tattoo": ("Dropkick Murphys", "Rose Tattoo"),
    "Fools Garden-Lemon tree": ("Fools Garden", "Lemon Tree"),
    "Gott Karel-Trezor": ("Karel Gott", "Trezor"),
    "Guns'n'roses-Knocking on heavens door": ("Guns N' Roses", "Knockin' on Heaven's Door"),
    "Guns'n'roses-Sweet child o mine": ("Guns N' Roses", "Sweet Child O' Mine"),
    "Green day-Time of your life": ("Green Day", "Time of Your Life"),
    "Green day-Holiday": ("Green Day", "Holiday"),
    "Hlas Ivan-Jednou mi fort povídá": ("Ivan Hlas", "Jednou mi fotr povídá"),
    "Hlas Ivan-Na kolena": ("Ivan Hlas", "Na kolena"),
    "Hustej Wimpy-Karel z ústí": ("Hustej Wimpy", "Karel z Ústí"),
    "Hustej Wimpy-Ked si dala Baranovi": ("Hustej Wimpy", "Keď si dala baranovi"),
    "Klus Tomáš-Panenka": ("Tomáš Klus", "Panenka"),
    "Klus Tomáš-Marie": ("Tomáš Klus", "Marie"),
    "Kryl Karel-Morituri te salutant": ("Karel Kryl", "Morituri te salutant"),
    "Kryl Karel-Karavana Mraků": ("Karel Kryl", "Karavana mraků"),
    "Kryl Karel-Anděl": ("Karel Kryl", "Anděl"),
    "Landa Daniel-Jó ulice": ("Daniel Landa", "Jó, ulice"),
    "Landa Daniel-Holky a Mašiny": ("Daniel Landa", "Holky a mašiny"),
    "Landa Daniel-Andílek": ("Daniel Landa", "Andílek"),
    "Landa Daniel-Tajemství": ("Daniel Landa", "Tajemství"),
    "Landa Daniel-Přízraky": ("Daniel Landa", "Přízraky"),
    "Malomocnost Prázdnoty-Špinavej Titanic": ("Malomocnost prázdnoty", "Špinavej Titanic"),
    "Malomocnost prázdnoty-Maruška Brečí": ("Malomocnost prázdnoty", "Maruška brečí"),
    "Matuška Waldemar-Eldorádo": ("Waldemar Matuška", "Eldorádo"),
    "Mládek Ivan-Jožin z Bažin": ("Ivan Mládek", "Jožin z bažin"),
    "Mládek Ivan-Neopatrný křeček": ("Ivan Mládek", "Neopatrný křeček"),
    "Daněk Wabi-Montgomery": ("Wabi Daněk", "Montgomery"),
    "Nohavica Jarek-To umí každý debil": ("Jarek Nohavica", "To umí každý debil"),
    "Nohavica Jarek-Zatanči": ("Jarek Nohavica", "Zatanči"),
    "Nohavica Jarek-Dežo": ("Jarek Nohavica", "Dežo"),
    "Nohavica Jarek-Tři čuníci": ("Jarek Nohavica", "Tři čuníci"),
    "Nohavica Jarek-Hlídač krav": ("Jarek Nohavica", "Hlídač krav"),
    "Nohavica Jarek-Pochod Marodů": ("Jarek Nohavica", "Pochod marodů"),
    "Nohavica Jarek-Kozel": ("Jarek Nohavica", "Kozel"),
    "Novák Petr-Já budu chodit po špičkách": ("Petr Novák", "Já budu chodit po špičkách"),
    "One republic-Apologize": ("OneRepublic", "Apologize"),
    "Red hot chilli peppers-Otherside": ("Red Hot Chili Peppers", "Otherside"),
    "Rolling Stones-Paint it black": ("The Rolling Stones", "Paint It Black"),
    "Soul asylum-Runaway train": ("Soul Asylum", "Runaway Train"),
    "Tři sestry-Sovy v Mazutu": ("Tři sestry", "Sovy v mazutu"),
    "Vision Days-Cesta do hlubin punkáčkovi duše": ("Vision Days", "Cesta do hlubin punkáčkovy duše"),
}


def slugify(text: str) -> str:
    """Vytvoří bezpečné ASCII ID (např. 'karel-gott-trezor')."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def parse_header(raw_header: str) -> tuple[str, str]:
    """Rozdělí a opraví řádek 'Interpret - Název'."""
    cleaned = raw_header.strip()
    if cleaned in HEADER_FIXES:
        return HEADER_FIXES[cleaned]
    if "-" in cleaned:
        artist, title = cleaned.split("-", 1)
        return artist.strip(), title.strip()
    return "Neznámý interpret", cleaned


def clean_lyrics(raw_lines: list[str]) -> str:
    """Odstraní webový balast, sjednotí značky slok/refrénů a vyčistí prázdné řádky."""
    cleaned_lines = []
    skip_counter = 0

    for line in raw_lines:
        stripped = line.strip()

        # 1. Odstranění bloku 'You might also like' + 6 doporučených řádků z webu Genius
        if stripped.lower() == "you might also like":
            skip_counter = 6
            continue

        if skip_counter > 0:
            # Kdyby blok výjimečně končil dříve značkou sloky, přestaneme přeskakovat
            if stripped.startswith("["):
                skip_counter = 0
            else:
                if stripped != "":
                    skip_counter -= 1
                continue

        # 2. Odstranění hranatých závorek se značkami ([Verse 1], [Chorus], [Sloka 1]...)
        if re.match(r"^\[.*\]$", stripped):
            continue

        # 3. Sjednocení značek refrénu na jednotné 'Ref:' (zachová případný text na stejném řádku)
        stripped = re.sub(r"^(2x\s*)?(REF\.?:|Rf\.?:|Ref\.?:|R:)\s*", r"\1Ref: ", stripped)

        # 4. Oprava slepených vět za tečkou (např. 'pivovar.Bíla' -> 'pivovar. Bíla')
        stripped = re.sub(r"\.([A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ])", r". \1", stripped)

        cleaned_lines.append(stripped)

    # Sloučení a redukce více než dvou prázdných řádků za sebou
    text = "\n".join(cleaned_lines).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def main():
    raw_content = INPUT_TXT.read_text(encoding="utf-8")

    # Rozdělení podle oddělovače ___ (3 a více podtržítek na samostatném řádku)
    blocks = re.split(r"(?m)^_{3,}\s*$", raw_content)

    songs = []
    clean_txt_blocks = []

    for block in blocks:
        lines = [line for line in block.strip().splitlines()]
        if not lines:
            continue

        artist, title = parse_header(lines[0])
        lyrics = clean_lyrics(lines[1:])
        song_id = slugify(f"{artist}-{title}")

        songs.append({
            "id": song_id,
            "artist": artist,
            "title": title,
            "lyrics": lyrics,
        })
        clean_txt_blocks.append(f"___\n{artist} - {title}\n{lyrics}")

    # Uložení vyčištěného TXT pro snadnou kontrolu očima
    CLEAN_TXT_PREVIEW.write_text("\n\n".join(clean_txt_blocks) + "\n", encoding="utf-8")

    # Uložení do JSONu
    OUTPUT_JSON.write_text(json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8")

    # Kontrolní výpis do terminálu
    artists = sorted({s["artist"] for s in songs}, key=lambda x: x.lower())
    print(f"Hotovo! Zpracováno písní: {len(songs)}")
    print(f"Unikátních interpretů ({len(artists)}): {', '.join(artists)}")


if __name__ == "__main__":
    main()