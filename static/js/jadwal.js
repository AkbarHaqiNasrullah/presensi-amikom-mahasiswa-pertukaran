/* jadwal.js - tambah/ubah jadwal dengan DROPDOWN BERJENJANG:
   Fakultas -> Program Studi -> Dosen (hanya dari fakultas itu) ; Program Studi -> Kelas & Mata Kuliah. */
(function () {
  const { $, $$, esc, api, toast, flash, buka, tutup, konfirmasi, cekSemua, kumpulkan, loading } = UI;
  const cfg = JSON.parse($('#cfg').textContent), O = cfg.opsi, me = cfg.me;
  const F = { fak: $('#f-fakultas'), prodi: $('#f-prodi'), dosen: $('#f-dosen'), peng: $('#f-pengganti'), kelas: $('#f-kelas'),
    mk: $('#f-mk'), jenis: $('#f-jenis'), hari: $('#f-hari'), jam: $('#f-jam'), ruang: $('#f-ruang') };
  const modal = $('#m-form'), form = $('#f-jadwal'), galatBox = $('#f-galat');
  let editId = null;

  const isi = (sel, arr, kosong, nilai) => {
    sel.innerHTML = `<option value="">${esc(kosong)}</option>` + arr.map((o) => `<option value="${o.value ?? o.id}">${esc(o.label ?? o.nama)}</option>`).join('');
    if (nilai !== undefined && nilai !== null && [...sel.options].some((o) => o.value === String(nilai))) sel.value = nilai;
  };
  const dosenLabel = (d) => ({ id: d.id, nama: `${d.nama} (${d.nidn})` });

  function cascadeFak(prodiVal) {
    const f = +F.fak.value;
    isi(F.prodi, f ? O.prodi.filter((p) => p.fakultas_id === f) : [], f ? '— Pilih program studi —' : 'Pilih fakultas dulu', prodiVal);
    cascadeProdi();
  }
  function cascadeProdi(v = {}) {
    const f = +F.fak.value, p = +F.prodi.value;
    // Dosen: HANYA dari fakultas yang dipilih (dosen fakultas lain tidak pernah ditampilkan)
    const ds = f ? O.dosen.filter((d) => d.fakultas_id === f).map(dosenLabel) : [];
    isi(F.dosen, ds, f ? '— Pilih dosen —' : 'Pilih fakultas dulu', v.dosen ?? F.dosen.value);
    isi(F.peng, ds, '— Tidak ada —', v.peng ?? F.peng.value);
    isi(F.kelas, p ? O.kelas.filter((k) => k.prodi_id === p) : [], p ? '— Pilih kelas —' : 'Pilih program studi dulu', v.kelas ?? F.kelas.value);
    // Mata kuliah: milik prodi itu + mata kuliah umum
    isi(F.mk, p ? O.matakuliah.filter((m) => m.prodi_id === null || m.prodi_id === p) : [], p ? '— Pilih mata kuliah —' : 'Pilih program studi dulu', v.mk ?? F.mk.value);
  }
  F.fak.addEventListener('change', () => cascadeFak());
  F.prodi.addEventListener('change', () => cascadeProdi());

  function bukaForm(id) {
    editId = id; form.reset(); galatBox.innerHTML = ''; $$('.field', form).forEach((f) => f.classList.remove('salah', 'benar')); $$('.err', form).forEach((e) => (e.textContent = ''));
    $('#m-judul').textContent = id ? 'Ubah Jadwal Kuliah' : 'Tambah Jadwal Kuliah';
    isi(F.fak, O.fakultas.map((f) => ({ id: f.id, nama: f.nama })), '— Pilih fakultas —');
    isi(F.hari, O.hari.map((h) => ({ id: h, nama: h })), '— Pilih hari —');
    isi(F.jam, O.jam.map((j) => ({ id: j.mulai + '|' + j.selesai, nama: `${j.mulai} - ${j.selesai}` })), '— Pilih jam —');
    isi(F.ruang, O.ruang, '— Pilih ruang —');
    const dosen = me.role === 'dosen';
    [F.fak, F.prodi, F.mk, F.jenis].forEach((s) => (s.disabled = false)); F.jenis.value = 'T';
    if (id) {
      const r = cfg.rows[id];
      F.fak.value = r.fakultas_id; cascadeFak(r.prodi_id);
      cascadeProdi({ dosen: r.dosen_id, peng: r.pengganti_id, kelas: r.kelas_id, mk: r.matakuliah_id });
      F.jenis.value = r.jenis; F.hari.value = r.hari; F.jam.value = r.jam_mulai + '|' + r.jam_selesai; F.ruang.value = r.ruang_id;
      // Dosen hanya boleh mengubah Dosen, Kelas, Hari, Jam, Ruang -> fakultas, prodi & mata kuliah dikunci
      if (dosen) [F.fak, F.prodi, F.mk, F.jenis].forEach((s) => (s.disabled = true));
      $('#info-edit').hidden = !dosen;
    } else {
      $('#info-edit').hidden = true;
      if (dosen) { F.fak.value = me.fakultas_id; F.fak.disabled = true; }   // dosen: fakultas dikunci ke fakultasnya
      cascadeFak();
    }
    buka(modal);
  }
  $('#btn-tambah').onclick = () => bukaForm(null);

  async function simpan() {
    if (!cekSemua(form)) return;
    const [mulai, selesai] = F.jam.value.split('|');
    const body = { matakuliah_id: F.mk.value, kelas_id: F.kelas.value, dosen_id: F.dosen.value, pengganti_id: F.peng.value || null,
      jenis: F.jenis.value, hari: F.hari.value, jam_mulai: mulai, jam_selesai: selesai, ruang_id: F.ruang.value };
    const btn = $('#btn-simpan'); loading(btn, true);
    const d = await api('/api/jadwal' + (editId ? '/' + editId : ''), { method: editId ? 'PUT' : 'POST', body });
    loading(btn, false);
    if (!d.ok) { galatBox.innerHTML = `<div class="alert" role="alert">${UI.svg('bad')}<span>${esc(d.pesan)}</span></div>`; toast(d.pesan, 'bad', d.status === 409 ? 'Jadwal bentrok' : 'Gagal'); return; }
    flash(d.pesan); location.reload();
  }
  form.addEventListener('submit', (e) => { e.preventDefault(); simpan(); });
  $('#btn-simpan').onclick = () => form.requestSubmit();

  /* --- aksi baris --- */
  $('table.tbl tbody').addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-aksi]'); if (!b) return;
    const id = b.closest('tr').dataset.id;
    if (b.dataset.aksi === 'ubah') return bukaForm(id);
    if (!(await konfirmasi('Hapus jadwal ini? Riwayat presensinya juga akan terhapus.', { ya: 'Hapus', bahaya: true, judul: 'Hapus jadwal' }))) return;
    const d = await api('/api/jadwal/' + id, { method: 'DELETE' });
    if (d.ok) { flash(d.pesan); location.reload(); } else toast(d.pesan, 'bad');
  });

  /* --- filter tabel: hari & "jadwal saya" --- */
  const t = $('table.tbl')._tabel, fh = $('#fl-hari'), fs = $('#fl-saya'), fp = $('#fl-prodi'), fj = $('#fl-jenis');
  isi(fh, O.hari.map((h) => ({ id: h, nama: h })), 'Semua hari');
  isi(fp, O.prodi, 'Semua program studi');
  t.filter = (tr) => (!fh.value || tr.dataset.hari === fh.value) && (!fp.value || tr.dataset.prodi === fp.value)
    && (!fj.value || tr.dataset.jenis === fj.value) && (!fs || !fs.checked || tr.dataset.saya === '1');
  [fh, fs, fp, fj].forEach((x) => x && x.addEventListener('change', () => { t.p = 1; t.refresh(); }));
})();
