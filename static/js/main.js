// Dipakai semua halaman: format angka, kartu poster, menu ponsel, dan modal detail anime.
const A = (window.Anitopia = {});

A.esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
A.angka = (n) => (n == null ? "-" : n.toLocaleString("id-ID"));
A.desimal = (x, d = 2) => (x == null ? "-" : x.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d }));
A.ringkas = (n) => {
  if (n == null) return "-";
  if (n >= 1e6) return (n / 1e6).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " jt";
  if (n >= 1e3) return (n / 1e3).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " rb";
  return String(n);
};
A.titik = (era) => (era ? `<span class="titik" data-era="${A.esc(era)}" aria-hidden="true"></span>` : "");
A.poster = (url) =>
  `<span class="poster">${url ? `<img src="${A.esc(url)}" alt="" width="225" height="320" loading="lazy" onerror="this.remove()">` : ""}</span>`;
A.kartu = (a, ekor = "") => `
  <button class="kartu" type="button" data-id="${a.id}">
    ${A.poster(a.poster)}
    <span class="kartu__judul">${A.esc(a.judul_en || a.judul)}</span>
    <span class="kartu__meta">${A.titik(a.era)}<span>${a.tahun ?? ""}</span><span>${A.esc(a.tipe ?? "")}</span>${
      ekor || (a.skor ? `<span class="skor" title="Skor MyAnimeList">${A.desimal(a.skor)}</span>` : "")
    }</span>
  </button>`;
// Kerangka kartu selama data dimuat. aria-hidden: pembaca layar cukup mendengar teks status.
A.kerangka = (n) =>
  `<div class="kartu kartu--kerangka" aria-hidden="true"><span class="poster"></span><span class="kerangka-baris"></span><span class="kerangka-baris"></span></div>`.repeat(n);

// ---------------------------------------------------------------- muncul saat digulir
// [data-muncul] muncul sendiri; anak dari [data-muncul-anak] muncul bergantian.
// Kelas .gerak di <html> (dipasang di base.html) yang menentukan animasinya aktif atau tidak.
const gerak = document.documentElement.classList.contains("gerak");

function hitungNaik(el) {
  const target = Number(el.dataset.hitung);
  const desimal = Number(el.dataset.desimal || 0);
  const mulai = performance.now();
  const langkah = (t) => {
    const p = Math.min((t - mulai) / 1400, 1);
    const nilai = target * (1 - Math.pow(1 - p, 3));
    el.textContent = nilai.toLocaleString("id-ID", { minimumFractionDigits: desimal, maximumFractionDigits: desimal });
    if (p < 1) requestAnimationFrame(langkah);
  };
  requestAnimationFrame(langkah);
}

const pengamatMuncul = gerak
  ? new IntersectionObserver(
      (entri) => {
        entri.filter((e) => e.isIntersecting).forEach((e, urutan) => {
          e.target.style.setProperty("--i", Math.min(urutan, 8)); // yang masuk bersamaan, muncul bergantian
          e.target.classList.add("tampak");
          e.target.querySelectorAll("[data-hitung]").forEach(hitungNaik);
          pengamatMuncul.unobserve(e.target);
        });
      },
      { rootMargin: "0px 0px -10% 0px", threshold: 0.12 },
    )
  : null;

A.amati = (akar = document) => {
  akar.querySelectorAll("[data-muncul-anak]").forEach((induk) => [...induk.children].forEach((c) => (c.dataset.muncul ??= "")));
  if (akar.matches?.("[data-muncul-anak]")) [...akar.children].forEach((c) => (c.dataset.muncul ??= ""));
  akar.querySelectorAll(".batang, .langkah").forEach((daftar) =>
    [...daftar.children].forEach((li, i) => li.style.setProperty("--i", i)),
  );
  akar.querySelectorAll("[data-muncul]:not(.tampak)").forEach((el) =>
    pengamatMuncul ? pengamatMuncul.observe(el) : el.classList.add("tampak"),
  );
};
A.amati();

// ---------------------------------------------------------------- menu di layar kecil
const tombolMenu = document.querySelector(".tombol-menu");
const navigasi = document.getElementById("navigasi");
tombolMenu?.addEventListener("click", () => {
  const buka = navigasi.classList.toggle("buka");
  tombolMenu.setAttribute("aria-expanded", String(buka));
});

// ---------------------------------------------------------------- modal detail
const dialog = document.getElementById("detail");
const isiDialog = document.getElementById("detail-isi");

function fakta(label, isi) {
  return isi ? `<div><dt>${label}</dt><dd>${isi}</dd></div>` : "";
}

function renderDetail(a) {
  const musim = a.musim ? ` ${a.musim[0].toUpperCase()}${a.musim.slice(1)}` : "";
  const mirip = a.mirip.map((m) => A.kartu(m, `<span class="skor">Cocok ${m.cocok}%</span>`)).join("");
  return `
    <div class="modal__isi">
      ${A.poster(a.poster)}
      <div>
        <h2 id="detail-judul">${A.esc(a.judul)}</h2>
        ${a.judul_en && a.judul_en !== a.judul ? `<p class="modal__en">${A.esc(a.judul_en)}</p>` : ""}
        <ul class="tag">${a.genre.map((g) => `<li>${A.esc(g)}</li>`).join("")}</ul>
        <dl class="fakta">
          ${fakta("Rilis", `${A.titik(a.era)}${a.tahun ?? "-"}${A.esc(musim)}`)}
          ${fakta("Tipe", A.esc(`${a.tipe ?? "-"}${a.episode ? `, ${a.episode} episode` : ""}`))}
          ${fakta("Studio", A.esc(a.studio.join(", ") || "-"))}
          ${fakta("Skor MyAnimeList", a.skor ? A.desimal(a.skor) : "Belum ada")}
          ${fakta("Perkiraan AI", `${A.desimal(a.skor_ai)} ${A.esc(a.tier_ai ?? "")}`)}
          ${fakta("Status", A.esc(a.status))}
          ${fakta("Anggota", A.ringkas(a.anggota))}
          ${fakta("Favorit", A.ringkas(a.favorit))}
          ${fakta("Rating", A.esc(a.rating))}
        </dl>
        <div class="modal__sinopsis">
          <p>${A.esc(a.sinopsis || "Sinopsis belum tersedia")}</p>
          <p class="keterangan" style="margin-top: 8px">Sinopsis dari MyAnimeList, berbahasa Inggris</p>
        </div>
        <p class="tonton"><span>Cari tontonan</span>${a.tonton
          .map(([nama, url]) => `<a class="tautan" href="${A.esc(url)}" target="_blank" rel="noopener">${nama}</a>`)
          .join("")}</p>
      </div>
      ${mirip ? `<div class="modal__bawah"><p class="panel__judul">Mirip dengan ini menurut model</p><div class="rel">${mirip}</div></div>` : ""}
    </div>`;
}

async function bukaDetail(id) {
  isiDialog.innerHTML = `<p class="modal__memuat">Memuat detail</p>`;
  if (!dialog.open) dialog.showModal();
  try {
    const r = await fetch(`/api/anime/${id}`);
    if (!r.ok) throw new Error(r.status);
    isiDialog.innerHTML = renderDetail(await r.json());
  } catch {
    isiDialog.innerHTML = `<p class="modal__memuat">Detail anime tidak bisa dimuat. Coba lagi sebentar lagi.</p>`;
  }
  dialog.scrollTop = 0;
}

document.addEventListener("click", (e) => {
  const pemicu = e.target.closest("[data-id]");
  if (pemicu) {
    e.preventDefault();
    bukaDetail(Number(pemicu.dataset.id));
  }
});
dialog.querySelector("[data-tutup]").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (e) => {
  if (e.target === dialog) dialog.close(); // klik di luar kotak
});
