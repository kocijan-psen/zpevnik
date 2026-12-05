// 1. STAV APLIKACE A NAČTENÍ ULOŽENÝCH PŘEDVOLEB
let allSongs = [];
let currentSort = "artist"; // "artist" nebo "title"
let savedScrollY = 0;       // Pamatuje si pozici v seznamu před otevřením písně
let wakeLock = null;        // Zámek proti zhasínání displeje

const MIN_FONT = 13;
const MAX_FONT = 32;
let fontSize = Number(localStorage.getItem("zpevnik_fontSize")) || 18;
let isDarkMode = localStorage.getItem("zpevnik_darkMode") === "true";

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
const btnFontDecrease = document.getElementById("font-decrease");
const btnFontIncrease = document.getElementById("font-increase");
const themeButtons = [
  document.getElementById("theme-toggle-list"),
  document.getElementById("theme-toggle-song"),
];

// Odstraní háčky, čárky a převede na malá písmena
function normalizeText(text) {
  return (text || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

// 3. TMAVÝ REŽIM A VELIKOST PÍSMA (s uložením do localStorage)
function applyTheme() {
  document.body.classList.toggle("dark-mode", isDarkMode);
  const icon = isDarkMode ? "☀️" : "🌙";
  themeButtons.forEach((btn) => {
    btn.textContent = icon;
  });
}

function toggleTheme() {
  isDarkMode = !isDarkMode;
  localStorage.setItem("zpevnik_darkMode", isDarkMode);
  applyTheme();
}

function applyFontSize() {
  fontSize = Math.min(MAX_FONT, Math.max(MIN_FONT, fontSize));
  songLyricsEl.style.fontSize = `${fontSize}px`;
  localStorage.setItem("zpevnik_fontSize", fontSize);
}

// 4. ZÁMEK DISPLEJE (Screen Wake Lock API)
async function enableWakeLock() {
  if (!("wakeLock" in navigator)) return;
  try {
    wakeLock = await navigator.wakeLock.request("screen");
  } catch (err) {
    // Prohlížeč může zámek odmítnout např. při úsporném režimu baterie
    console.warn("Wake Lock nebyl povolen:", err.message);
  }
}

async function releaseWakeLock() {
  if (wakeLock) {
    try {
      await wakeLock.release();
    } finally {
      wakeLock = null;
    }
  }
}

// Když se uživatel vrátí do prohlížeče z jiné aplikace, zámek znovu zapneme
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && !songView.classList.contains("hidden")) {
    enableWakeLock();
  }
});

// 5. NAČTENÍ DAT Z songs.json
async function loadSongs() {
  try {
    const response = await fetch("songs.json");
    if (!response.ok) {
      throw new Error("Soubor songs.json nebyl nalezen.");
    }
    const rawSongs = await response.json();

    // Předpočítáme normalizované texty jednou při startu -> hledání v textech je okamžité
    allSongs = rawSongs.map((song, index) => ({
      ...song,
      _key: song.id || `song-${index}`,
      _normHeader: normalizeText(`${song.artist || ""} ${song.title || ""}`),
      _normLyrics: normalizeText(song.lyrics || ""),
    }));

    renderList();
  } catch (error) {
    songCountEl.textContent = "Chyba při načítání: " + error.message;
    console.error(error);
  }
}

// 6. FILTROVÁNÍ (včetně textu písní), ŘAZENÍ A VYKRESLENÍ SEZNAMU
function renderList() {
  const query = normalizeText(searchInput.value.trim());

  const matches = allSongs
    .map((song) => {
      if (!query) return { song, lyricsOnly: false };
      const inHeader = song._normHeader.includes(query);
      const inLyrics = !inHeader && song._normLyrics.includes(query);
      if (!inHeader && !inLyrics) return null;
      return { song, lyricsOnly: inLyrics };
    })
    .filter(Boolean);

  matches.sort((a, b) => {
    const songA = a.song;
    const songB = b.song;
    if (currentSort === "artist") {
      const artistDiff = (songA.artist || "").localeCompare(songB.artist || "", "cs");
      return artistDiff !== 0
        ? artistDiff
        : (songA.title || "").localeCompare(songB.title || "", "cs");
    } else {
      const titleDiff = (songA.title || "").localeCompare(songB.title || "", "cs");
      return titleDiff !== 0
        ? titleDiff
        : (songA.artist || "").localeCompare(songB.artist || "", "cs");
    }
  });

  songCountEl.textContent = `Zobrazeno ${matches.length} z ${allSongs.length} písní`;
  songListEl.innerHTML = "";

  if (matches.length === 0) {
    const emptyMsg = document.createElement("li");
    emptyMsg.className = "empty-state";
    emptyMsg.textContent = "Žádná píseň neodpovídá hledání.";
    songListEl.appendChild(emptyMsg);
    return;
  }

  const fragment = document.createDocumentFragment();

  matches.forEach(({ song, lyricsOnly }) => {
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

    if (lyricsOnly) {
      const badge = document.createElement("span");
      badge.className = "match-badge";
      badge.textContent = "Shoda v textu";
      li.appendChild(badge);
    }

    li.addEventListener("click", () => openSong(song));
    fragment.appendChild(li);
  });

  songListEl.appendChild(fragment);
}

// 7. DETAIL PÍSNĚ A PRÁCE S TLAČÍTKEM ZPĚT
function openSong(song) {
  savedScrollY = window.scrollY;

  songTitleEl.textContent = song.title;
  songArtistEl.textContent = song.artist;
  songLyricsEl.textContent = song.lyrics;

  listView.classList.add("hidden");
  songView.classList.remove("hidden");
  window.scrollTo(0, 0);

  // Zapíšeme krok do historie prohlížeče, aby fungovalo tlačítko Zpět na mobilu
  history.pushState({ songOpen: true }, "", `#${song._key}`);
  enableWakeLock();
}

function closeSongView() {
  songView.classList.add("hidden");
  listView.classList.remove("hidden");
  window.scrollTo(0, savedScrollY);
  releaseWakeLock();
}

// 8. OVLÁDACÍ PRVKY (Event Listeners)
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

themeButtons.forEach((btn) => btn.addEventListener("click", toggleTheme));

btnFontDecrease.addEventListener("click", () => {
  fontSize -= 2;
  applyFontSize();
});

btnFontIncrease.addEventListener("click", () => {
  fontSize += 2;
  applyFontSize();
});

backBtn.addEventListener("click", () => {
  if (history.state && history.state.songOpen) {
    history.back();
  } else {
    closeSongView();
  }
});

// Zachytí stisknutí systémového tlačítka Zpět na mobilu
window.addEventListener("popstate", () => {
  if (!songView.classList.contains("hidden")) {
    closeSongView();
  }
});

// Spuštění při otevření stránky
applyTheme();
applyFontSize();
loadSongs();

// 9. REGISTRACE SERVICE WORKERU (Offline PWA)
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register("./sw.js")
      .then((reg) => console.log("Service Worker zaregistrován:", reg.scope))
      .catch((err) => console.error("Chyba registrace Service Workeru:", err));
  });
}