/* rekap.js - ringkasan & rincian presensi dengan filter jadwal dan tanggal. */
(function () {
  const { $, $$, esc, api, toast } = UI;
  const fj = $('#r-jadwal'), fd = $('#r-dari'), fs = $('#r-sampai'), csv = $('#r-csv');
  const T = { ringkasan: $('#t-ringkasan'), mahasiswa: $('#t-mahasiswa'), detail: $('#t-detail') };
  const badge = (s) => `<span class="badge ${s === 'Hadir' ? 'ok' : 'warn'}">${esc(s)}</span>`;
  const bar = (p) => `<div style="display:flex;align-items:center;gap:.5rem"><div class="meter" style="flex:1;min-width:60px;margin:0"><i style="width:${p}%;background:${p >= 75 ? '#17935c' : p >= 50 ? '#e2a100' : '#d3304a'}"></i></div><b>${p}%</b></div>`;
  const isi = (t, html) => { t.tBodies[0].innerHTML = html; t._tabel.muat(); };

  async function muat() {
    const q = new URLSearchParams(); if (fj.value) q.set('jadwal_id', fj.value); if (fd.value) q.set('dari', fd.value); if (fs.value) q.set('sampai', fs.value);
    csv.href = '/rekap/export.csv?' + q;
    const d = await api('/api/rekap?' + q);
    if (!d.ok) { toast(d.pesan, 'bad'); return; }
    const R = d.ringkasan;
    $('#s-jadwal').textContent = R.length; $('#s-hadir').textContent = R.reduce((a, x) => a + x.hadir, 0);
    $('#s-telat').textContent = R.reduce((a, x) => a + x.terlambat, 0); $('#s-total').textContent = d.detail.length;
    isi(T.ringkasan, R.map((r) => `<tr><td><b>${esc(r.mk)}</b></td><td>${esc(r.kelas)}</td><td>${esc(r.hari)}</td><td>${esc(r.dosen)}</td><td data-v="${r.anggota}">${r.anggota}</td><td data-v="${r.pertemuan}">${r.pertemuan}</td>
      <td data-v="${r.hadir}">${r.hadir}</td><td data-v="${r.terlambat}">${r.terlambat}</td><td data-v="${r.persen}">${bar(r.persen)}</td></tr>`).join(''));
    isi(T.mahasiswa, d.mahasiswa.map((m) => `<tr><td>${esc(m.nim)}</td><td>${esc(m.nama)}</td><td data-v="${m.hadir}">${m.hadir}</td><td data-v="${m.terlambat}">${m.terlambat}</td><td data-v="${m.alpa}">${m.alpa}</td><td data-v="${m.persen}">${bar(m.persen)}</td></tr>`).join(''));
    isi(T.detail, d.detail.map((x) => `<tr><td>${esc(x.tanggal)}</td><td>${esc(x.waktu)}</td><td>${esc(x.nim)}</td><td>${esc(x.nama)}</td><td>${esc(x.mk)}</td><td>${esc(x.kelas)}</td><td>${badge(x.status)}</td></tr>`).join(''));
    $('#tab-mhs').hidden = !fj.value; if (!fj.value && $('#tab-mhs').classList.contains('aktif')) pilihTab('ringkasan');
  }
  function pilihTab(n) { $$('.tabs button').forEach((b) => b.classList.toggle('aktif', b.dataset.tab === n)); $$('[data-panel]').forEach((p) => (p.hidden = p.dataset.panel !== n)); }
  $$('.tabs button').forEach((b) => (b.onclick = () => pilihTab(b.dataset.tab)));
  [fj, fd, fs].forEach((x) => x.addEventListener('change', muat));
  $('#r-reset').onclick = () => { fj.value = fd.value = fs.value = ''; muat(); };
  muat();
})();
