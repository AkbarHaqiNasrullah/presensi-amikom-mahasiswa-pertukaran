/* app.js - fondasi bersama: notifikasi (toast), pemanggil API (+CSRF), modal, validasi form, jam.
   Tidak memakai library luar, jadi bisa jalan tanpa internet. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const IK = {
    ok: '<path d="M20 6L9 17l-5-5"/>', bad: '<circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6M9 9l6 6"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>', x: '<path d="M18 6L6 18M6 6l12 12"/>',
    mata: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8S1 12 1 12z"/><circle cx="12" cy="12" r="3"/>',
  };
  const svg = (n) => `<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true">${IK[n] || ''}</svg>`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ---------- Toast ---------- */
  function toast(pesan, jenis = 'ok', judul) {
    let box = $('#toasts');
    if (!box) { box = document.createElement('div'); box.id = 'toasts'; box.setAttribute('aria-live', 'polite'); document.body.append(box); }
    const t = document.createElement('div');
    t.className = 'toast ' + jenis; t.setAttribute('role', jenis === 'bad' ? 'alert' : 'status');
    t.innerHTML = svg(jenis === 'bad' ? 'bad' : jenis === 'ok' ? 'ok' : 'info') +
      `<div><b>${esc(judul || (jenis === 'bad' ? 'Gagal' : jenis === 'ok' ? 'Berhasil' : 'Info'))}</b>${esc(pesan)}</div>`;
    box.append(t);
    const tutup = () => { t.classList.add('keluar'); setTimeout(() => t.remove(), 260); };
    t.onclick = tutup; setTimeout(tutup, jenis === 'bad' ? 6500 : 4000);
  }
  // pesan yang tetap tampil setelah halaman dimuat ulang
  function flash(pesan, jenis = 'ok') { try { sessionStorage.setItem('flash', JSON.stringify([pesan, jenis])); } catch (e) {} }
  try { const f = sessionStorage.getItem('flash'); if (f) { sessionStorage.removeItem('flash'); const [p, j] = JSON.parse(f); setTimeout(() => toast(p, j), 150); } } catch (e) {}

  /* ---------- API ---------- */
  async function api(url, { method = 'GET', body } = {}) {
    const opt = { method, headers: { Accept: 'application/json', 'X-CSRF-Token': ($('meta[name=csrf]') || {}).content || '' } };
    if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    let r, d;
    try { r = await fetch(url, opt); } catch (e) { return { ok: false, pesan: 'Tidak dapat terhubung ke server. Pastikan aplikasi masih berjalan.' }; }
    try { d = await r.json(); } catch (e) { d = { ok: false, pesan: 'Respons server tidak valid.' }; }
    d.status = r.status;
    if (r.status === 401 && !location.pathname.startsWith('/login')) location.href = '/login';
    return d;
  }

  /* ---------- Modal ---------- */
  function buka(m) { m.classList.add('buka'); document.body.style.overflow = 'hidden'; const i = $('input:not([readonly]):not([type=hidden]),select', m); if (i) setTimeout(() => i.focus(), 60); }
  function tutup(m) { m.classList.remove('buka'); document.body.style.overflow = ''; }
  document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-bg')) tutup(e.target);
    const x = e.target.closest('[data-tutup]'); if (x) tutup(x.closest('.modal-bg'));
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') $$('.modal-bg.buka').forEach(tutup); });

  function konfirmasi(pesan, { ya = 'Ya, lanjut', bahaya = false, judul = 'Konfirmasi' } = {}) {
    return new Promise((res) => {
      const m = document.createElement('div'); m.className = 'modal-bg';
      m.innerHTML = `<div class="modal" role="dialog" aria-modal="true" style="width:min(420px,100%)"><div class="modal-h"><h3>${esc(judul)}</h3></div>
        <div class="modal-b">${esc(pesan)}</div><div class="modal-f"><button class="btn garis" data-n>Batal</button>
        <button class="btn ${bahaya ? 'bahaya pen' : 'pri'}" data-y>${esc(ya)}</button></div></div>`;
      document.body.append(m); requestAnimationFrame(() => { m.classList.add('buka'); $('[data-y]', m).focus(); });
      const selesai = (v) => { m.remove(); document.body.style.overflow = ''; res(v); };
      m.onclick = (e) => { if (e.target === m) selesai(false); };
      $('[data-n]', m).onclick = () => selesai(false); $('[data-y]', m).onclick = () => selesai(true);
    });
  }

  /* ---------- Validasi form ---------- */
  function labelDari(f) { const l = f && $('label', f); return l ? l.childNodes[0].textContent.replace('*', '').trim() : 'Isian'; }
  function setGalat(inp, msg) {
    const f = inp.closest('.field'); if (!f) return;
    let e = $('.err', f); if (!e) { e = document.createElement('small'); e.className = 'err'; (inp.closest('.pw') || inp).after(e); }
    e.textContent = msg || ''; f.classList.toggle('salah', !!msg); f.classList.toggle('benar', !msg && !!inp.value && !inp.readOnly);
    inp.setAttribute('aria-invalid', msg ? 'true' : 'false');
  }
  function cek(inp) {
    if (inp.disabled || inp.type === 'hidden') return true;
    const f = inp.closest('.field'), v = inp.value; let m = '';
    if (inp.required && !v.trim()) m = labelDari(f) + ' wajib diisi.';
    else if (v && inp.getAttribute('pattern') && !new RegExp('^(?:' + inp.getAttribute('pattern') + ')$').test(v)) m = inp.dataset.pesan || 'Format tidak valid.';
    else if (v && inp.minLength > 0 && v.length < inp.minLength) m = 'Minimal ' + inp.minLength + ' karakter.';
    else if (v && 'sandi' in inp.dataset && !(v.length >= 8 && /[A-Za-z]/.test(v) && /\d/.test(v))) m = 'Minimal 8 karakter, kombinasi huruf dan angka.';
    else if (inp.dataset.sama && v !== ($(inp.dataset.sama) || {}).value) m = 'Konfirmasi tidak sama.';
    else if (inp.type === 'number' && v && (+v < +(inp.min || -Infinity) || +v > +(inp.max || Infinity))) m = `Isi angka ${inp.min}-${inp.max}.`;
    setGalat(inp, m); return !m;
  }
  function cekSemua(form) {
    let pertama = null;
    $$('input,select,textarea', form).forEach((i) => { if (!cek(i) && !pertama) pertama = i; });
    if (pertama) pertama.focus();
    return !pertama;
  }
  function galatServer(form, galat = {}) {
    Object.entries(galat).forEach(([k, v]) => { const i = form.elements[k]; if (i) setGalat(i, v); });
  }
  function kumpulkan(form) {
    const d = {};
    $$('input,select,textarea', form).forEach((i) => { if (i.name && i.name !== 'csrf_token') d[i.name] = i.value; });
    return d;
  }
  function loading(btn, on) {
    if (!btn) return;
    if (on) { btn._h = btn.innerHTML; btn.disabled = true; btn.innerHTML = '<span class="spin"></span> Memproses...'; }
    else { btn.disabled = false; if (btn._h) btn.innerHTML = btn._h; }
  }
  document.addEventListener('blur', (e) => { if (e.target.closest && e.target.closest('form[novalidate]') && e.target.matches('input,select')) cek(e.target); }, true);
  document.addEventListener('input', (e) => {
    const i = e.target; if (!i.closest || !i.closest('.field')) return;
    if (i.closest('.field').classList.contains('salah')) cek(i);
    if (i.dataset.sama === undefined) { const c = $$('[data-sama="#' + i.id + '"]')[0]; if (c && c.value) cek(c); }
  });

  /* Formulir generik: <form data-api="/api/..." data-sukses="redirect|reset|selesai|reload"> */
  document.addEventListener('submit', async (e) => {
    const form = e.target; if (!form.dataset.api) return;
    e.preventDefault();
    if (!cekSemua(form)) { toast('Periksa kembali isian yang ditandai merah.', 'bad', 'Isian belum lengkap'); return; }
    const btn = $('button[type=submit]', form); loading(btn, true);
    const d = await api(form.dataset.api + (form.dataset.next || ''), { method: form.dataset.method || 'POST', body: kumpulkan(form) });
    loading(btn, false);
    if (!d.ok) { galatServer(form, d.galat); toast(d.pesan || 'Terjadi kesalahan.', 'bad'); return; }
    toast(d.pesan, 'ok');
    if (d.redirect) { btn.disabled = true; setTimeout(() => (location.href = d.redirect), 650); }
    else if (form.dataset.sukses === 'selesai') { form.hidden = true; const s = $(form.dataset.tampil); if (s) s.hidden = false; }
    else if (form.dataset.sukses === 'reset') { form.reset(); $$('.field', form).forEach((f) => f.classList.remove('benar', 'salah')); }
  });

  /* ---------- Hiasan input: tombol lihat sandi & kekuatan sandi ---------- */
  $$('.pw').forEach((w) => {
    const i = $('input', w), b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', 'Tampilkan/sembunyikan kata sandi'); b.innerHTML = svg('mata');
    b.onclick = () => { i.type = i.type === 'password' ? 'text' : 'password'; }; w.append(b);
  });
  $$('input[data-kekuatan]').forEach((i) => {
    const m = document.createElement('div'); m.className = 'meter'; m.innerHTML = '<i></i>'; (i.closest('.pw') || i).after(m);
    i.addEventListener('input', () => {
      const v = i.value; let s = 0;
      if (v.length >= 8) s++; if (/[A-Z]/.test(v) && /[a-z]/.test(v)) s++; if (/\d/.test(v)) s++; if (/[^A-Za-z0-9]/.test(v) || v.length >= 12) s++;
      const bar = $('i', m); bar.style.width = (v ? s * 25 : 0) + '%'; bar.style.background = ['#d3304a', '#d3304a', '#e2a100', '#7ab800', '#17935c'][v ? s : 0];
    });
  });
  $$('[data-isi]').forEach((b) => b.addEventListener('click', () => {
    const [u, p] = b.dataset.isi.split('|'); $('#username').value = u; $('#password').value = p; $('#username').focus();
  }));

  /* ---------- Jam & tanggal hidup ---------- */
  function tik() {
    const n = new Date();
    $$('[data-jam]').forEach((e) => (e.textContent = n.toLocaleTimeString('id-ID', { hour12: false }).replace(/\./g, ':')));
    $$('[data-tanggal]').forEach((e) => (e.textContent = n.toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })));
  }
  tik(); setInterval(tik, 1000);

  /* ---------- Sidebar mobile ---------- */
  const bg = $('#burger'), sd = $('.side'), sc = $('.scrim');
  if (bg && sd) { const t = () => { sd.classList.toggle('buka'); sc.classList.toggle('buka'); }; bg.onclick = t; sc.onclick = t; }

  window.UI = { $, $$, esc, svg, toast, flash, api, buka, tutup, konfirmasi, cek, cekSemua, setGalat, galatServer, kumpulkan, loading };
})();
