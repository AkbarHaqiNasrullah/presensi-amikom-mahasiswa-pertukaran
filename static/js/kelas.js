/* kelas.js - Dosen memasukkan / mengeluarkan mahasiswa dari kelas yang diampu. */
(function () {
  const { $, esc, api, toast, konfirmasi } = UI;
  const pilih = $('#pilih-kelas'), t = $('#t-anggota'), tb = t.tBodies[0], hasil = $('#hasil-kandidat'), cari = $('#cari-kandidat');
  let kid = null, w;

  async function muatAnggota() {
    const d = await api(`/api/kelas/${kid}/anggota`);
    if (!d.ok) { toast(d.pesan, 'bad'); return; }
    tb.innerHTML = d.anggota.map((m) => `<tr data-id="${m.id}"><td>${esc(m.nim)}</td><td>${esc(m.nama)}</td><td>${esc(m.prodi)}</td><td data-v="${m.semester}">${m.semester}</td>
      <td class="aksi"><button class="btn bahaya sm" data-keluar="${m.id}" data-nama="${esc(m.nama)}">Keluarkan</button></td></tr>`).join('');
    t._tabel.muat(); $('#jml').textContent = d.anggota.length; muatKandidat();
  }
  async function muatKandidat() {
    const d = await api(`/api/kelas/${kid}/kandidat?q=${encodeURIComponent(cari.value)}`);
    if (!d.ok) return;
    hasil.innerHTML = d.kandidat.length ? d.kandidat.map((m) => `<li><span><b>${esc(m.nama)}</b><br><small class="mut">${esc(m.nim)} · ${esc(m.prodi)} · Smt ${m.semester}</small></span>
      <button class="btn pri sm" data-masuk="${m.id}">Masukkan</button></li>`).join('') : '<li class="mut">Tidak ada mahasiswa yang cocok / semua sudah di kelas ini.</li>';
  }
  pilih.addEventListener('change', () => { kid = pilih.value; $('#panel').hidden = !kid; if (kid) { cari.value = ''; $('#nama-kelas').textContent = pilih.selectedOptions[0].text; muatAnggota(); } });
  cari.addEventListener('input', () => { clearTimeout(w); w = setTimeout(muatKandidat, 250); });
  hasil.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-masuk]'); if (!b) return; b.disabled = true;
    const d = await api(`/api/kelas/${kid}/anggota`, { method: 'POST', body: { mahasiswa_id: +b.dataset.masuk } });
    toast(d.pesan, d.ok ? 'ok' : 'bad'); muatAnggota();
  });
  tb.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-keluar]'); if (!b) return;
    if (!(await konfirmasi(`Keluarkan ${b.dataset.nama} dari kelas ini?`, { ya: 'Keluarkan', bahaya: true }))) return;
    const d = await api(`/api/kelas/${kid}/anggota/${b.dataset.keluar}`, { method: 'DELETE' });
    toast(d.pesan, d.ok ? 'ok' : 'bad'); muatAnggota();
  });
  if (pilih.options.length === 2) { pilih.selectedIndex = 1; pilih.dispatchEvent(new Event('change')); }   // hanya satu kelas -> langsung buka
})();
