// 1. STAV APLIKACE
let allSongs = [];
let currentSort = "artist"; // "artist" nebo "title"

// 2. NAPOJENÍ NA PRVKY V HTML
const listView = document.getElementById("list-view");
const songView = document.getElementById("song-view");
const searchInput = document.getElementById("search-input");
const songListEl = document.getElementById("song-list");
const songCountEl = document.getElementById("song-count");
const btnSortArtist = document.getElementById("sort-artist");
const btnSortTitle = document.getElementById("sort-title");
const backBtn = document.getElementById("back-btn");
const songTitleEl = document.getElementById("song-title");
const songArtistEl = document.getElementById("song-artist");
const songLyricsEl = document.getElementById("song-lyrics");

// Odstraní háčky, čárky a převede na malá písmena pro pohodlné vyhledávání
function normalizeText(text) {
  return (text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

// 3. NAČTENÍ DAT Z songs.json
async function loadSongs() {
  try {
    const response = await fetch("songs.json");
    if (!response.ok) {
      throw new Error("Soubor songs.json nebyl nalezen.");
    }
    allSongs = await response.json();
    renderList();
  } catch (error) {
    songCountEl.textContent = "Chyba při načítání: " + error.message;
    console.error(error);
  }
}

// 4. FILTROVÁNÍ, ŘAZENÍ A VYKRESLENÍ SEZNAMU
function renderList() {
  const query = normalizeText(searchInput.value.trim());

  const filtered = allSongs.filter((song) => {
    if (!query) return true;
    const searchable = normalizeText(`${song.artist} ${song.title}`);
    return searchable.includes(query);
  });

  filtered.sort((a, b) => {
    if (currentSort === "artist") {
      const artistDiff = a.artist.localeCompare(b.artist, "cs");
      return artistDiff !== 0 ? artistDiff : a.title.localeCompare(b.title, "cs");
    } else {
      const titleDiff = a.title.localeCompare(b.title, "cs");
      return titleDiff !== 0 ? titleDiff : a.artist.localeCompare(b.artist, "cs");
    }
  });

  songCountEl.textContent = `Zobrazeno ${filtered.length} z ${allSongs.length} písní`;
  songListEl.innerHTML = "";

  if (filtered.length === 0) {
    const emptyMsg = document.createElement("li");
    emptyMsg.className = "empty-state";
    emptyMsg.textContent = "Žádná píseň neodpovídá hledání.";
    songListEl.appendChild(emptyMsg);
    return;
  }

  const fragment = document.createDocumentFragment();

  filtered.forEach((song) => {
    const li = document.createElement("li");
    li.className = "song-item";

    const primary = document.createElement("div");
    primary.className = "song-primary";
    primary.textContent = currentSort === "artist" ? song.artist : song.title;

    const secondary = document.createElement("div");
    secondary.className = "song-secondary";
    secondary.textContent = currentSort === "artist" ? song.title : song.artist;

    li.appendChild(primary);
    li.appendChild(secondary);

    li.addEventListener("click", () => openSong(song));
    fragment.appendChild(li);
  });

  songListEl.appendChild(fragment);
}

// 5. DETAIL PÍSNĚ A NÁVRAT
function openSong(song) {
  songTitleEl.textContent = song.title;
  songArtistEl.textContent = song.artist;
  songLyricsEl.textContent = song.lyrics;

  listView.classList.add("hidden");
  songView.classList.remove("hidden");
  window.scrollTo(0, 0);
}

function closeSong() {
  songView.classList.add("hidden");
  listView.classList.remove("hidden");
}

// 6. REAKCE NA KLIKNUTÍ A PSANÍ
searchInput.addEventListener("input", renderList);

btnSortArtist.addEventListener("click", () => {
  currentSort = "artist";
  btnSortArtist.classList.add("active");
  btnSortTitle.classList.remove("active");
  renderList();
});

btnSortTitle.addEventListener("click", () => {
  currentSort = "title";
  btnSortTitle.classList.add("active");
  btnSortArtist.classList.remove("active");
  renderList();
});

backBtn.addEventListener("click", closeSong);

// Spuštění aplikace
loadSongs();