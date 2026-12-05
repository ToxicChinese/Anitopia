// Home: trending live, papan stasiun era yang berganti saat digulir, dan grafik anime per tahun.
const { kartu, kerangka, amati } = window.Anitopia;
const hemat = !document.documentElement.classList.contains("gerak");

// ---------------------------------------------------------------- hero ikut bergerak saat digulir
const hero = document.querySelector(".hero");
if (!hemat) {
  let antre = false;
  addEventListener("scroll", () => {
    if (antre) return;
    antre = true;
    requestAnimationFrame(() => {
      hero.style.setProperty("--gulir", Math.min(scrollY / hero.offsetHeight, 1).toFixed(3));
      antre = false;
    });
  }, { passive: true });
}

// ---------------------------------------------------------------- trending hari ini
(async () => {
  const wadah = document.getElementById("trending");
  const sumber = document.getElementById("sumber-trending");
  wadah.innerHTML = kerangka(8);
  try {
    const r = await fetch("/api/trending");
    const { sumber: asal, data } = await r.json();
    wadah.innerHTML = data.map((a) => kartu(a)).join("");
    amati(wadah);
    sumber.dataset.sumber = asal;
    sumber.textContent = asal === "live"
      ? "Live dari Jikan API, diperbarui tiap 30 menit"
      : "Jikan API sedang tidak terjangkau, menampilkan anime terbaru di dataset";
  } catch {
    wadah.innerHTML = `<p class="rel__kosong">Trending tidak bisa dimuat. Muat ulang halaman untuk mencoba lagi.</p>`;
    sumber.textContent = "Gagal memuat";
  }
  wadah.removeAttribute("aria-busy");
})();

// ---------------------------------------------------------------- papan stasiun era
const papan = document.getElementById("papan");
const stasiun = [...document.querySelectorAll(".stasiun")];
const isi = (kunci, teks) => (papan.querySelector(`[data-papan="${kunci}"]`).textContent = teks);
let aktif = 0;

function pindah(i) {
  if (i === aktif || i < 0) return;
  aktif = i;
  const s = stasiun[i].dataset;
  papan.classList.add("ganti");
  setTimeout(() => {
    papan.dataset.era = s.era;
    isi("garis", s.nama);
    isi("urut", `${i + 1} / ${stasiun.length}`);
    isi("jp", `${s.era.slice(0, 4)}年代`);
    isi("nama", s.era);
    isi("jumlah", `${s.jumlah} anime`);
    isi("sebelum", i ? `← ${stasiun[i - 1].dataset.era}` : "Awal jalur");
    isi("sesudah", i < stasiun.length - 1 ? `${stasiun[i + 1].dataset.era} →` : "Akhir jalur");
    papan.classList.remove("ganti");
  }, hemat ? 0 : 160);
}

// Stasiun aktif = bagian yang sedang melewati garis 40% dari atas layar
const pengamat = new IntersectionObserver(
  (entri) => entri.forEach((e) => e.isIntersecting && pindah(stasiun.indexOf(e.target))),
  { rootMargin: "-40% 0px -59% 0px" },
);
stasiun.forEach((s) => pengamat.observe(s));

// ---------------------------------------------------------------- grafik anime per tahun
// Grafik baru dibuat saat terlihat, supaya animasi batangnya tumbuh di depan mata
const kanvas = document.getElementById("grafik-tahun");
addEventListener("load", () => {
  if (!kanvas || !window.Chart) return;
  if (hemat) return buatGrafik();
  const tunggu = new IntersectionObserver((e) => {
    if (e[0].isIntersecting) {
      tunggu.disconnect();
      buatGrafik();
    }
  }, { threshold: 0.3 });
  tunggu.observe(kanvas);
});

function buatGrafik() {
  const data = JSON.parse(document.getElementById("data-tahun").textContent);
  const gaya = getComputedStyle(document.documentElement);
  const warna = (v) => gaya.getPropertyValue(v).trim();
  const tahun = Object.keys(data).map(Number);
  const warnaEra = (t) => warna(t < 2000 ? "--e1990" : t < 2010 ? "--e2000" : t < 2020 ? "--e2010" : "--e2020");

  Chart.defaults.font.family = warna("--huruf");
  Chart.defaults.color = warna("--tinta-3");
  new Chart(kanvas, {
    type: "bar",
    data: {
      labels: tahun,
      datasets: [{ data: Object.values(data), backgroundColor: tahun.map(warnaEra), borderRadius: 2, maxBarThickness: 18 }],
    },
    options: {
      maintainAspectRatio: false,
      animation: hemat ? false : {
        duration: 700,
        easing: "easeOutCubic",
        delay: (c) => (c.type === "data" && c.mode === "default" ? c.dataIndex * 22 : 0),
      },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { title: (i) => `Tahun ${i[0].label}`, label: (i) => `${i.parsed.y} anime` } },
      },
      scales: {
        x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12, font: { size: 12 } } },
        y: { beginAtZero: true, border: { display: false }, grid: { color: warna("--garis") }, ticks: { font: { size: 12 } } },
      },
    },
  });
}
