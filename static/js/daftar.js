/* daftar.js - dropdown berjenjang pada Sign Up: Fakultas -> Program Studi (hanya milik fakultas itu). */
(function () {
  const { $, esc } = UI, P = JSON.parse($('#prodi-data').textContent), f = $('#fakultas'), p = $('#prodi_id');
  f.addEventListener('change', () => {
    const v = +f.value; p.disabled = !v;
    p.innerHTML = v ? '<option value="">— Pilih program studi —</option>' + P.filter((x) => x.fakultas_id === v).map((x) => `<option value="${x.id}">${esc(x.nama)}</option>`).join('') : '<option value="">Pilih fakultas dulu</option>';
    UI.cek(f);
  });
})();
