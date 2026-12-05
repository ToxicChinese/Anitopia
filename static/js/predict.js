// Rekomendasi: saran judul, batas 4 genre, contoh kata kunci, dan konfirmasi hapus riwayat.
const { esc } = window.Anitopia;

// Saran judul dari katalog untuk kolom anime favorit
const favorit = document.getElementById("favorit");
const saran = document.getElementById("saran-judul");
let jeda;
favorit.addEventListener("input", () => {
  clearTimeout(jeda);
  // Saran untuk judul terakhir; judul sebelum koma ikut di nilai saran supaya tidak terhapus
  const bagian = favorit.value.split(",");
  const q = bagian.pop().trim();
  const awal = bagian.map((b) => b.trim()).filter(Boolean);
  if (q.length < 2 || awal.length >= 3) return;
  jeda = setTimeout(async () => {
    const r = await (await fetch(`/api/anime?per=8&q=${encodeURIComponent(q)}`)).json();
    saran.innerHTML = r.data
      .map((a) => `<option value="${esc([...awal, a.judul].join(", "))}">${esc(a.judul_en && a.judul_en !== a.judul ? a.judul_en : "")}</option>`)
      .join("");
  }, 200);
});

// Maksimal 4 genre: kotak lain dikunci setelah batasnya tercapai
const kotakGenre = document.getElementById("pilih-genre");
const batas = Number(kotakGenre.dataset.maks);
function kunciGenre() {
  const semua = [...kotakGenre.querySelectorAll("input")];
  const penuh = semua.filter((c) => c.checked).length >= batas;
  semua.forEach((c) => (c.disabled = penuh && !c.checked));
}
kotakGenre.addEventListener("change", kunciGenre);
kunciGenre();

// Contoh kata kunci ditambahkan ke kolom suasana
const suasana = document.getElementById("suasana");
document.querySelectorAll("[data-contoh]").forEach((b) =>
  b.addEventListener("click", () => {
    const sekarang = suasana.value.trim();
    suasana.value = sekarang ? `${sekarang}, ${b.dataset.contoh}` : b.dataset.contoh;
    suasana.focus();
  }),
);

// Hapus riwayat lewat dialog konfirmasi. Tanpa JavaScript, form langsung terkirim.
const konfirmasi = document.getElementById("konfirmasi-hapus");
let formHapus = null;
document.querySelectorAll("form[data-hapus]").forEach((f) =>
  f.addEventListener("submit", (e) => {
    e.preventDefault();
    formHapus = f;
    document.getElementById("teks-hapus").textContent =
      `Riwayat #${f.dataset.hapus} milik ${f.dataset.nama} akan dihapus dari database. Tindakan ini tidak bisa dibatalkan.`;
    konfirmasi.showModal();
  }),
);
konfirmasi.addEventListener("close", () => {
  if (konfirmasi.returnValue === "hapus" && formHapus) formHapus.submit();
});

document.getElementById("galat-form")?.scrollIntoView({ block: "center" });
