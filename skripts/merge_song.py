import json
import re
import unicodedata
from pathlib import Path

DOCX_JSON = Path("raw_data/songs_docx.json")
TXT_JSON = Path("raw_data/songs_txt.json")
OUTPUT_JSON = Path("public/songs.json")


def normalize_key(text: str) -> str:
    """Převede text na srovnávací klíč bez diakritiky, interpunkce a členu 'the'."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    ascii_text = re.sub(r"^the\s+", "", ascii_text.strip())
    return re.sub(r"[^a-z0-9]+", "", ascii_text)


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def czech_sort_key(text: str) -> str:
    """Základní klíč pro abecední řazení včetně českých znaků."""
    order = "aábcčdďeéěfghiíjklmnňoópqrřsštťuúůvwxyýzž"
    lowered = text.lower()
    return "".join(f"{order.find(ch):02d}" if ch in order else ch for ch in lowered)


def main():
    docx_songs = json.loads(DOCX_JSON.read_text(encoding="utf-8"))
    txt_songs = json.loads(TXT_JSON.read_text(encoding="utf-8"))

    merged: dict[str, dict] = {}
    duplicates: list[str] = []

    # 1. Načtení písní z .docx (mají přednost)
    for song in docx_songs:
        key = f"{normalize_key(song['artist'])}|{normalize_key(song['title'])}"
        merged[key] = {
            "id": slugify(f"{song['artist']}-{song['title']}"),
            "artist": song["artist"].strip(),
            "title": song["title"].strip(),
            "lyrics": song["lyrics"].strip(),
        }

    # 2. Přidání unikátních písní z .txt
    for song in txt_songs:
        key = f"{normalize_key(song['artist'])}|{normalize_key(song['title'])}"
        if key in merged:
            duplicates.append(f"{song['artist']} - {song['title']}")
            # Pokud by verze z .docx měla prázdný text, nahradíme ji verzí z .txt
            if not merged[key]["lyrics"] and song["lyrics"].strip():
                merged[key]["lyrics"] = song["lyrics"].strip()
        else:
            merged[key] = {
                "id": slugify(f"{song['artist']}-{song['title']}"),
                "artist": song["artist"].strip(),
                "title": song["title"].strip(),
                "lyrics": song["lyrics"].strip(),
            }

    # 3. Seřazení podle interpreta a názvu
    final_songs = sorted(
        merged.values(),
        key=lambda s: (czech_sort_key(s["artist"]), czech_sort_key(s["title"])),
    )

    # Kontrola duplicitních ID (pro jistotu)
    seen_ids = set()
    for s in final_songs:
        base_id = s["id"]
        counter = 2
        while s["id"] in seen_ids:
            s["id"] = f"{base_id}-{counter}"
            counter += 1
        seen_ids.add(s["id"])

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(final_songs, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"Písní z .docx: {len(docx_songs)}")
    print(f"Písní z .txt:  {len(txt_songs)}")
    print(f"Odstraněno duplicit: {len(duplicates)}")
    for dup in sorted(duplicates):
        print(f"  - {dup}")
    print(f"\nCelkem unikátních písní v {OUTPUT_JSON}: {len(final_songs)}")

    # 4. Kontrola stejného názvu písně pod různými interprety (např. 'Neznámý interpret')
    by_title: dict[str, list[str]] = {}
    for s in final_songs:
        t_key = normalize_key(s["title"])
        by_title.setdefault(t_key, []).append(f"{s['artist']} - {s['title']}")

    suspicious = [entries for entries in by_title.values() if len(entries) > 1]
    if suspicious:
        print("\nPodezřelé shody (stejný název, jiný interpret) ke kontrole:")
        for group in suspicious:
            print(f"  * {'  <-->  '.join(group)}")


if __name__ == "__main__":
    main()