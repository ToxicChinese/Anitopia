// Katalog: tab kategori, saringan, dan muat lebih banyak lewat /api/anime.
// Saringan disimpan di URL (?tab=&q=&genre=...), jadi link bisa dibagikan dan tetap sama saat dimuat ulang.
const { kartu, kerangka, angka, amati } = window.Anitopia;
const form = document.getElementById("saring");
const kisi = document.getElementById("kisi");
const ringkasan = document.getElementById("ringkasan");
const tombolMuat = document.getElementById("muat-lagi");
const subEra = document.getElementById("sub-era");
const jumlahGenre = document.getElementById("jumlah-genre");
const PER = 24;
const URUT_TAB = { skor: "skor", disukai: "disukai", ditonton: "ditonton", masanya: "ditonton" };
const TAB = [...document.querySelectorAll("[data-tab]")].map((b) => b.dataset.tab);
const ERA = [...document.querySelectorAll("[data-era-pilih]")].map((b) => b.dataset.eraPilih);

// ---------------------------------------------------------------- baca saringan dari URL
const awal = new URLSearchParams(location.search);
let tab = TAB.includes(awal.get("tab")) ? awal.get("tab") : "semua";
let era = ERA.includes(awal.get("era")) ? awal.get("era") : ERA[0];
const pilihJikaAda = (select, nilai) => {
  if (nilai && [...select.options].some((o) => o.value === nilai)) select.value = nilai;
};
form.q.value = awal.get("q") || "";
pilihJikaAda(form.tahun, awal.get("tahun"));
pilihJikaAda(form.urut, awal.get("urut"));
const genreAwal = awal.getAll("genre");
form.querySelectorAll("[name=genre]").forEach((c) => (c.checked = genreAwal.includes(c.value)));
if (genreAwal.length) form.querySelector(".saring__genre").open = true;

let halaman = 1;
let permintaan = 0; // abaikan jawaban lama kalau saringan sudah berubah lagi
let jedaKerangka;

function tandai(selektor, atribut, nilai) {
  document.querySelectorAll(selektor).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset[atribut] === nilai)));
}

// replaceState, bukan pushState: mengetik di kolom cari tidak memenuhi riwayat tombol Back
function simpanKeUrl(genre) {
  const p = new URLSearchParams();
  if (tab !== "semua") p.set("tab", tab);
  if (tab === "masanya") p.set("era", era);
  if (tab !== "trending") {
    if (form.q.value) p.set("q", form.q.value);
    if (form.tahun.value) p.set("tahun", form.tahun.value);
    if (form.urut.value !== (URUT_TAB[tab] || "ditonton")) p.set("urut", form.urut.value);
    genre.forEach((g) => p.append("genre", g));
  }
  const kueri = p.toString();
  history.replaceState(null, "", kueri ? `?${kueri}` : location.pathname);
}

function pilihTab(baru) {
  tab = baru;
  tandai("[data-tab]", "tab", tab);
  subEra.hidden = tab !== "masanya";
  form.querySelectorAll("input, select, button").forEach((el) => (el.disabled = tab === "trending"));
  if (URUT_TAB[tab]) form.urut.value = URUT_TAB[tab];
  muat();
}

function selesai() {
  clearTimeout(jedaKerangka);
  kisi.removeAttribute("aria-busy");
}

async function muat(tambah = false) {
  halaman = tambah ? halaman + 1 : 1;
  const nomor = ++permintaan;
  const genre = [...form.querySelectorAll("[name=genre]:checked")].map((c) => c.value);
  jumlahGenre.textContent = genre.length ? `${genre.length} dipilih` : "";
  if (!tambah) {
    simpanKeUrl(genre);
    ringkasan.textContent = "Memuat";
    kisi.setAttribute("aria-busy", "true");
    // Kerangka langsung muncul kalau kisi masih kosong. Kalau sudah berisi, tunggu 300 ms dulu,
    // supaya jawaban yang cepat tidak membuat kisi berkedip.
    clearTimeout(jedaKerangka);
    jedaKerangka = setTimeout(() => (kisi.innerHTML = kerangka(14)), kisi.children.length ? 300 : 0);
  }

  if (tab === "trending") {
    try {
      const r = await (await fetch("/api/trending")).json();
      if (nomor !== permintaan) return;
      selesai();
      kisi.innerHTML = r.data.map((a) => kartu(a)).join("");
      amati(kisi);
      ringkasan.textContent = r.sumber === "live"
        ? `${r.data.length} anime yang sedang tayang, live dari Jikan API`
        : "Jikan API sedang tidak terjangkau, menampilkan anime terbaru di dataset";
    } catch {
      if (nomor !== permintaan) return;
      selesai();
      kisi.innerHTML = "";
      ringkasan.textContent = "Trending tidak bisa dimuat. Coba muat ulang halaman";
    }
    tombolMuat.hidden = true;
    return;
  }

  const p = new URLSearchParams({ q: form.q.value, urut: form.urut.value, halaman, per: PER });
  if (form.tahun.value) p.set("tahun", form.tahun.value);
  if (tab === "masanya") p.set("era", era);
  genre.forEach((g) => p.append("genre", g));

  try {
    const r = await (await fetch(`/api/anime?${p}`)).json();
    if (nomor !== permintaan) return;
    selesai();
    const html = r.data.map((a) => kartu(a)).join("");
    if (tambah) kisi.insertAdjacentHTML("beforeend", html);
    else kisi.innerHTML = html || `<p class="keterangan">Tidak ada anime yang cocok dengan saringan ini</p>`;
    amati(kisi);
    const tampil = Math.min(halaman * PER, r.total);
    ringkasan.textContent = r.total ? `Menampilkan ${angka(tampil)} dari ${angka(r.total)} anime` : "0 anime";
    tombolMuat.hidden = tampil >= r.total;
  } catch {
    if (nomor !== permintaan) return;
    selesai();
    if (!tambah) kisi.innerHTML = "";
    ringkasan.textContent = "Katalog tidak bisa dimuat. Coba muat ulang halaman";
  }
}

let jeda;
form.addEventListener("input", (e) => {
  if (e.target.name === "urut" && URUT_TAB[tab] && tab !== "masanya") {
    tab = "semua";
    tandai("[data-tab]", "tab", tab);
  }
  clearTimeout(jeda);
  jeda = setTimeout(muat, e.target.name === "q" ? 250 : 0);
});
form.addEventListener("reset", () => setTimeout(() => pilihTab("semua")));
document.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => pilihTab(b.dataset.tab)));
document.querySelectorAll("[data-era-pilih]").forEach((b) =>
  b.addEventListener("click", () => {
    era = b.dataset.eraPilih;
    tandai("[data-era-pilih]", "eraPilih", era);
    muat();
  }),
);
tombolMuat.addEventListener("click", () => muat(true));

tandai("[data-era-pilih]", "eraPilih", era);
pilihTab(tab);
