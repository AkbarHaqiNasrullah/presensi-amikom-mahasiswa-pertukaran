/* absen.js - halaman presensi mahasiswa: NIM -> Nama otomatis, Waktu otomatis, kirim presensi. */
(function () {
  const { $, esc, api, toast, cek } = UI;
  const nim = $('#nim'), nama = $('#nama'), waktu = $('#waktu'), jad = $('#jadwal'), form = $('#f-absen'), tabel = $('#t-hadir');
  let mhs = null, w;

  // Waktu presensi terisi otomatis & berjalan (tampilan saja; yang dicatat adalah jam server)
  const tik = () => { waktu.value = new Date().toLocaleTimeString('id-ID', { hour12: false }).replace(/\./g, ':'); };
  tik(); setInterval(tik, 1000);

  async function cariNim() {
    const v = nim.value.trim(); mhs = null; nama.value = ''; $('#prodi-info').textContent = '';
    if (!v) { jad.innerHTML = '<option value="">— Masukkan NIM dulu —</option>'; return; }
    const d = await api('/api/mahasiswa/' + encodeURIComponent(v));
    if (!d.ok) { UI.setGalat(nim, d.pesan); return; }
    mhs = d.mahasiswa; nama.value = mhs.nama; $('#prodi-info').textContent = mhs.prodi; UI.setGalat(nim, '');
    isiJadwal(mhs.jadwal);
  }
  // Daftar jadwal disusun dari kelas yang diikuti mahasiswa: "Hari ini" dulu, lalu hari lain.
  function isiJadwal(list) {
    const opt = (j) => `<option value="${j.id}">${j.hari_ini ? '★ ' : ''}${esc(j.mk)} (${j.jenis}) · ${esc(j.kelas)} · ${esc(j.hari)} ${esc(j.jam)} · ${esc(j.ruang)}</option>`;
    const hariIni = list.filter((j) => j.hari_ini), lain = list.filter((j) => !j.hari_ini);
    jad.innerHTML = list.length
      ? '<option value="">— Pilih mata kuliah —</option>' + (hariIni.length ? `<optgroup label="Hari ini">${hariIni.map(opt).join('')}</optgroup>` : '')
        + (lain.length ? `<optgroup label="Hari lain">${lain.map(opt).join('')}</optgroup>` : '')
      : '<option value="">Belum terdaftar di kelas mana pun</option>';
    jad.value = hariIni.length ? String(hariIni[0].id) : '';
    muatHadir();
  }
  nim.addEventListener('input', () => { clearTimeout(w); $('#hasil').classList.remove('tampil'); w = setTimeout(cariNim, 350); });

  async function muatHadir() {
    if (!jad.value) { tabel.tBodies[0].innerHTML = ''; tabel._tabel.muat(); return; }
    const d = await api('/api/presensi?jadwal_id=' + jad.value);
    tabel.tBodies[0].innerHTML = (d.presensi || []).map((p) => `<tr><td>${esc(p.waktu)}</td><td>${esc(p.nim)}</td><td>${esc(p.nama)}</td><td><span class="badge ${p.status === 'Hadir' ? 'ok' : 'warn'}">${esc(p.status)}</span></td></tr>`).join('');
    tabel._tabel.muat();
  }
  jad.addEventListener('change', muatHadir);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!nim.value.trim()) { UI.setGalat(nim, 'NIM wajib diisi.'); nim.focus(); return; }
    if (!mhs) { await cariNim(); if (!mhs) { toast('NIM tidak ditemukan.', 'bad'); return; } }
    if (!jad.value) { UI.setGalat(jad, 'Pilih mata kuliah/jadwal.'); jad.focus(); return; }
    UI.setGalat(jad, ''); const btn = $('#btn-absen'); UI.loading(btn, true);
    const d = await api('/api/presensi', { method: 'POST', body: { nim: nim.value.trim(), jadwal_id: +jad.value } });
    UI.loading(btn, false);
    if (!d.ok) { toast(d.pesan, 'bad', 'Presensi gagal'); return; }
    toast(d.pesan, 'ok', 'Presensi berhasil');
    $('#h-nama').textContent = d.nama; $('#h-waktu').textContent = d.waktu + ' · ' + d.status;
    form.hidden = true; $('#hasil').classList.add('tampil'); muatHadir();
  });
  $('#btn-lagi').onclick = () => { $('#hasil').classList.remove('tampil'); form.hidden = false; nim.value = nama.value = ''; mhs = null; jad.innerHTML = '<option value="">— Masukkan NIM dulu —</option>'; tabel.tBodies[0].innerHTML = ''; $('#prodi-info').textContent = ''; nim.focus(); };
  jad.addEventListener('change', () => UI.setGalat(jad, ''));
  muatHadir();
})();
