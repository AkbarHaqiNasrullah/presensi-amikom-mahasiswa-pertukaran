(function () {
  const { $, api, toast, flash, konfirmasi } = UI;
  $('table.tbl tbody').addEventListener('click', async (e) => {
    const b = e.target.closest('[data-p]'); if (!b) return;
    const id = b.closest('tr').dataset.id, aksi = b.dataset.p;
    if (!(await konfirmasi(aksi === 'setujui' ? 'Setujui pengajuan ini? Kata sandi dosen akan langsung diganti.' : 'Tolak pengajuan ini?', { ya: aksi === 'setujui' ? 'Setujui' : 'Tolak', bahaya: aksi === 'tolak' }))) return;
    const d = await api(`/api/admin/permintaan-sandi/${id}/${aksi}`, { method: 'POST', body: {} });
    if (d.ok) { flash(d.pesan); location.reload(); } else toast(d.pesan, 'bad');
  });
})();
