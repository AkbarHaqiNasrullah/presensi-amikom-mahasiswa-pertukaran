/* tabel.js - membuat <table class="tbl" data-tabel> bisa DICARI, DIURUTKAN (klik judul kolom), dan berhalaman.
   Opsi lewat atribut: data-cari="placeholder"  data-baris="10"
   Judul kolom yang bisa diurutkan: <th data-urut> (angka: data-urut="angka").  Nilai khusus sel: <td data-v="..."> */
(function () {
  class Tabel {
    constructor(t) {
      this.t = t; this.tb = t.tBodies[0]; this.q = ''; this.p = 1; this.ukuran = +(t.dataset.baris || 10);
      this.urut = null; this.filter = null; this.kosong = t.dataset.kosong || 'Tidak ada data yang cocok.';
      const wrap = document.createElement('div'); wrap.className = 'tbl-wrap'; t.before(wrap); wrap.append(t);
      this.bar = document.createElement('div'); this.bar.className = 'tbl-bar'; wrap.before(this.bar);
      if (t.dataset.cari !== undefined) {
        const c = document.createElement('div'); c.className = 'cari';
        c.innerHTML = '<svg class="ikon" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.3-4.3"/></svg><input class="in" type="search" aria-label="Cari di tabel" placeholder="' + (t.dataset.cari || 'Cari...') + '">';
        this.bar.append(c); let w; c.querySelector('input').addEventListener('input', (e) => { clearTimeout(w); w = setTimeout(() => { this.q = e.target.value.trim().toLowerCase(); this.p = 1; this.refresh(); }, 120); });
      }
      this.extra = document.createElement('div'); this.bar.append(this.extra);
      this.foot = document.createElement('div'); this.foot.className = 'tbl-foot'; wrap.after(this.foot);
      t.tHead.addEventListener('click', (e) => {
        const th = e.target.closest('th[data-urut]'); if (!th) return;
        const i = [...th.parentNode.children].indexOf(th), asc = !(this.urut && this.urut.i === i && this.urut.asc);
        this.urut = { i, asc, angka: th.dataset.urut === 'angka' };
        [...th.parentNode.children].forEach((x) => x.classList.remove('asc', 'desc')); th.classList.add(asc ? 'asc' : 'desc');
        this.refresh();
      });
      t.tHead.querySelectorAll('th[data-urut]').forEach((th) => { th.tabIndex = 0; th.addEventListener('keydown', (e) => { if (e.key === 'Enter') th.click(); }); });
      this.muat();
    }
    muat() { this.rows = [...this.tb.rows].filter((r) => !r.dataset.kosong); this.rows.forEach((r) => (r._t = r.textContent.toLowerCase())); this.p = 1; this.refresh(); }
    nilai(r, i) { const c = r.cells[i]; return c ? (c.dataset.v ?? c.textContent.trim()) : ''; }
    refresh() {
      let r = this.rows.filter((x) => (!this.q || x._t.includes(this.q)) && (!this.filter || this.filter(x)));
      if (this.urut) {
        const { i, asc, angka } = this.urut;
        r.sort((a, b) => { const x = this.nilai(a, i), y = this.nilai(b, i); const c = angka ? parseFloat(x) - parseFloat(y) : x.localeCompare(y, 'id', { numeric: true, sensitivity: 'base' }); return asc ? c : -c; });
      }
      const n = r.length, hal = Math.max(1, Math.ceil(n / this.ukuran)); if (this.p > hal) this.p = hal;
      const a = (this.p - 1) * this.ukuran, tampil = r.slice(a, a + this.ukuran);
      this.tb.replaceChildren(...tampil);
      if (!n) { const tr = document.createElement('tr'); tr.dataset.kosong = 1; tr.innerHTML = `<td class="kosong" colspan="${this.t.tHead.rows[0].cells.length}">${this.kosong}</td>`; this.tb.append(tr); }
      this.foot.replaceChildren();
      const info = document.createElement('span'); info.textContent = n ? `Menampilkan ${a + 1}-${a + tampil.length} dari ${n} data` : '0 data'; this.foot.append(info);
      if (hal > 1) {
        const pg = document.createElement('div'); pg.className = 'pager';
        const tb = (txt, to, aktif, off) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = txt; b.disabled = !!off; if (aktif) b.className = 'aktif'; b.onclick = () => { this.p = to; this.refresh(); }; pg.append(b); };
        tb('‹', this.p - 1, false, this.p === 1);
        for (let i = 1; i <= hal; i++) if (i === 1 || i === hal || Math.abs(i - this.p) <= 1) tb(i, i, i === this.p); else if (Math.abs(i - this.p) === 2) { const s = document.createElement('span'); s.textContent = '…'; pg.append(s); }
        tb('›', this.p + 1, false, this.p === hal); this.foot.append(pg);
      }
      this.t.dispatchEvent(new CustomEvent('tabel:render', { detail: { jumlah: n } }));
    }
  }
  document.querySelectorAll('table.tbl[data-tabel]').forEach((t) => (t._tabel = new Tabel(t)));
  window.Tabel = Tabel;
})();
