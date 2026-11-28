/* crud.js - halaman master data Admin (dosen, mahasiswa, fakultas, prodi, mata kuliah, kelas, ruang).
   Formulir dibangun otomatis dari konfigurasi (cfg) yang dikirim backend di <script id="cfg" type="application/json">. */
(function () {
  const { $, $$, esc, api, toast, flash, buka, tutup, konfirmasi, cek, cekSemua, galatServer, kumpulkan, loading } = UI;
  const cfg = JSON.parse($('#cfg').textContent);
  const modal = $('#m-form'), form = $('#f-crud'), judul = $('#m-judul');
  let editId = null;

  /* --- membangun formulir --- */
  function opsi(sel, daftar, kosong, nilai) {
    sel.innerHTML = `<option value="">${esc(kosong || '— Pilih —')}</option>` + daftar.map((o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join('');
    if (nilai !== undefined && daftar.some((o) => String(o.value) === String(nilai))) sel.value = nilai;
  }
  function bangun() {
    form.innerHTML = '<div id="f-galat"></div>';
    cfg.field.forEach((f) => {
      const w = document.createElement('div'); w.className = 'field';
      let c;
      if (f.type === 'select') c = `<select class="in" name="${f.name}" ${f.required ? 'required' : ''}></select>`;
      else c = `<input class="in" name="${f.name}" type="${f.type === 'password' ? 'password' : f.type}" autocomplete="off" ${f.required && f.type !== 'password' ? 'required' : ''}
        ${f.maks && f.type === 'text' ? `maxlength="${f.maks}"` : ''} ${f.type === 'number' ? `min="${f.min ?? 0}" max="${f.maks ?? 999}"` : ''}
        ${f.pola ? `pattern="${f.pola.replace(/"/g, '&quot;')}" data-pesan="${esc(f.bantuan || '')}"` : ''} ${f.type === 'password' ? 'data-sandi' : ''}>`;
      w.innerHTML = `<label>${esc(f.label)}${f.required ? ' <span class="wajib">*</span>' : ''}</label>${f.type === 'password' ? `<div class="pw">${c}</div>` : c}${f.bantuan ? `<span class="bantuan">${esc(f.bantuan)}</span>` : ''}`;
      form.append(w);
    });
    $$('select', form).forEach((s) => { const f = cfg.field.find((x) => x.name === s.name); opsi(s, indukSaring(f), f.kosong); });
    cfg.field.filter((f) => f.parent).forEach((f) => {
      const p = form.elements[f.parent], s = form.elements[f.name];
      p.addEventListener('change', () => opsi(s, indukSaring(f), f.kosong, s.value));
      // tampilkan petunjuk: pilih induk dulu
    });
    // tombol mata pada kolom sandi (pw dibuat dinamis, jadi dipasang di sini)
    $$('.pw', form).forEach((w) => { const i = $('input', w), b = document.createElement('button'); b.type = 'button'; b.innerHTML = UI.svg('mata'); b.setAttribute('aria-label', 'Tampilkan sandi'); b.onclick = () => (i.type = i.type === 'password' ? 'text' : 'password'); w.append(b); });
  }
  function indukSaring(f) {
    const semua = cfg.opsi[f.sumber] || [];
    if (!f.parent) return semua;
    const p = form.elements[f.parent]; const v = p ? p.value : '';
    return v ? semua.filter((o) => String(o.parent) === String(v)) : [];
  }

  /* --- buka formulir tambah / ubah --- */
  function bukaForm(id) {
    editId = id; bangun(); const row = id ? cfg.rows[id] : null;
    judul.textContent = (id ? 'Ubah ' : 'Tambah ') + cfg.judul;
    if (row) {
      cfg.field.forEach((f) => {
        const el = form.elements[f.name]; if (!el || f.type === 'password') return;
        if (f.parent) { el.innerHTML = ''; return; }          // diisi setelah induk
        el.value = row[f.kunci || f.name] ?? '';
      });
      cfg.field.filter((f) => f.parent).forEach((f) => { opsi(form.elements[f.name], indukSaring(f), f.kosong, row[f.name]); });
      const pw = form.elements.password; if (pw) pw.required = false;
    } else {
      const pw = form.elements.password; if (pw) pw.required = true;
      const ak = form.elements.aktif; if (ak) ak.value = 1;
      // di halaman yang difilter, isi awal formulir mengikuti pilihan filter
      Object.entries(filterNilai()).forEach(([k, v]) => { const el = form.elements[k]; if (el && v) { el.value = v; el.dispatchEvent(new Event('change')); } });
    }
    buka(modal);
  }
  $('#btn-tambah').onclick = () => bukaForm(null);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!cekSemua(form)) return;
    const btn = $('#btn-simpan'); loading(btn, true);
    const d = await api(`/api/admin/${cfg.ent}` + (editId ? '/' + editId : ''), { method: editId ? 'PUT' : 'POST', body: kumpulkan(form) });
    loading(btn, false);
    if (!d.ok) { galatServer(form, d.galat); toast(d.pesan, 'bad'); return; }
    flash(d.pesan, 'ok'); location.reload();
  });
  $('#btn-simpan').onclick = () => form.requestSubmit();

  /* --- aksi di baris tabel (ubah / hapus / aksi khusus) --- */
  $('table.tbl tbody').addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-aksi]'); if (!b) return;
    const id = b.closest('tr').dataset.id, a = b.dataset.aksi;
    if (a === 'ubah') return bukaForm(id);
    if (a === 'hapus') {
      if (!(await konfirmasi(cfg.pesan_hapus, { ya: 'Hapus', bahaya: true, judul: 'Hapus data' }))) return;
      const d = await api(`/api/admin/${cfg.ent}/${id}`, { method: 'DELETE' });
      if (d.ok) { flash(d.pesan); location.reload(); } else toast(d.pesan, 'bad', 'Tidak bisa dihapus');
    } else {
      const ak = cfg.aksi[+a.replace('x', '')];
      if (!(await konfirmasi(ak.konfirmasi, { ya: ak.label }))) return;
      const d = await api(ak.url.replace('{id}', id), { method: 'POST', body: {} });
      toast(d.pesan, d.ok ? 'ok' : 'bad');
    }
  });

  /* --- filter (mis. mahasiswa berdasarkan fakultas / program studi) --- */
  const tabel = $('table.tbl')._tabel, fl = $('#filter');
  function filterNilai() { const o = {}; (cfg.filter || []).forEach((f) => { const s = $('#fl-' + f.name); if (s) o[f.name] = s.value; }); return o; }
  if (cfg.filter.length) {
    cfg.filter.forEach((f) => {
      const w = document.createElement('div'); w.className = 'field'; w.innerHTML = `<label>${esc(f.label)}</label><select class="in" id="fl-${f.name}"></select>`; fl.append(w);
      const s = w.querySelector('select'), sem = () => (f.parent ? (cfg.opsi[f.sumber] || []).filter((o) => !$('#fl-' + f.parent).value || String(o.parent) === $('#fl-' + f.parent).value) : cfg.opsi[f.sumber] || []);
      opsi(s, sem(), 'Semua');
      s.addEventListener('change', () => { tabel.p = 1; tabel.refresh(); });
      if (!f.parent) { const anak = cfg.filter.find((x) => x.parent === f.name); if (anak) s.addEventListener('change', () => opsi($('#fl-' + anak.name), (cfg.opsi[anak.sumber] || []).filter((o) => !s.value || String(o.parent) === s.value), 'Semua')); }
    });
    const PESAN = 'Pilih Fakultas dan Program Studi dulu, atau ketik kata kunci di kotak cari untuk mencari di semua mata kuliah.';
    if (cfg.pilih_dulu) tabel.kosong = PESAN;
    tabel.filter = (tr) => { const r = cfg.rows[tr.dataset.id];
      if (cfg.pilih_dulu) { const dipilih = filterNilai(); const ada = Object.values(dipilih).some(Boolean); tabel.kosong = ada || tabel.q ? 'Tidak ada data yang cocok.' : PESAN; if (!ada && !tabel.q) return false; }
      return cfg.filter.every((f) => { const v = ($('#fl-' + f.name) || {}).value; return !v || String(r[f.name]) === v; }); };
    tabel.refresh();
  }
})();
