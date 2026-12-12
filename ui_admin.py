"""Panel Admin: Manajemen Barang & Stok, Akun Kasir/Admin, dan Riwayat + Export CSV."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any, Callable

from storage import StoreStorage, format_rupiah
from ui_dialogs import ReceiptDialog, center_window


class AdminWindow(tk.Toplevel):
    """Jendela Panel Admin bertab untuk manajemen toko."""

    def __init__(
        self,
        parent: tk.Misc,
        storage: StoreStorage,
        current_admin: dict[str, str],
        on_products_changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.current_admin = current_admin
        self.on_products_changed = on_products_changed

        self.selected_product_code: str | None = None
        self.selected_username: str | None = None
        self.current_transactions: list[dict[str, Any]] = []

        self.title("Panel Admin — Toko Sederhana")
        self.geometry("980x620")
        self.minsize(860, 540)
        self.transient(parent)

        self._build_ui()
        self.refresh_all()
        center_window(self, parent)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        header = tk.Frame(self, bg="#0f172a", padx=16, pady=10)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)

        tk.Label(
            header,
            text="PANEL ADMIN",
            font=("Segoe UI", 13, "bold"),
            bg="#0f172a",
            fg="#ffffff",
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            header,
            text=f"Login sebagai: {self.current_admin['nama']} ({self.current_admin['username']})",
            font=("Segoe UI", 10),
            bg="#0f172a",
            fg="#cbd5e1",
        ).grid(row=0, column=1, sticky="e", padx=(10, 12))

        ttk.Button(header, text="Tutup Panel", command=self.destroy).grid(row=0, column=2, sticky="e")

        # Notebook (3 Tab)
        notebook = ttk.Notebook(self)
        notebook.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)

        self.tab_produk = ttk.Frame(notebook, padding=10)
        self.tab_akun = ttk.Frame(notebook, padding=10)
        self.tab_riwayat = ttk.Frame(notebook, padding=10)

        notebook.add(self.tab_produk, text="  Barang & Stok  ")
        notebook.add(self.tab_akun, text="  Akun Kasir & Admin  ")
        notebook.add(self.tab_riwayat, text="  Riwayat & Export CSV  ")

        self._build_tab_produk()
        self._build_tab_akun()
        self._build_tab_riwayat()

    def refresh_all(self) -> None:
        self._refresh_products_table()
        self._refresh_users_table()
        self._refresh_history()

    # ==================== TAB 1: BARANG & STOK ====================

    def _build_tab_produk(self) -> None:
        self.tab_produk.columnconfigure(0, weight=3)
        self.tab_produk.columnconfigure(1, weight=2)
        self.tab_produk.rowconfigure(0, weight=1)

        # Kiri: Tabel produk
        left = ttk.Frame(self.tab_produk)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        search_row = ttk.Frame(left)
        search_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        search_row.columnconfigure(1, weight=1)

        ttk.Label(search_row, text="Cari:").grid(row=0, column=0, padx=(0, 6))
        self.var_prod_search = tk.StringVar()
        self.var_prod_search.trace_add("write", lambda *_: self._refresh_products_table())
        ttk.Entry(search_row, textvariable=self.var_prod_search).grid(row=0, column=1, sticky="ew")
        ttk.Button(search_row, text="Reset", command=lambda: self.var_prod_search.set("")).grid(
            row=0, column=2, padx=(6, 0)
        )

        tbl_frame = ttk.Frame(left)
        tbl_frame.grid(row=1, column=0, sticky="nsew")
        tbl_frame.columnconfigure(0, weight=1)
        tbl_frame.rowconfigure(0, weight=1)

        self.tree_admin_prod = ttk.Treeview(
            tbl_frame,
            columns=("kode", "nama", "harga", "stok"),
            show="headings",
            selectmode="browse",
        )
        self.tree_admin_prod.heading("kode", text="Kode")
        self.tree_admin_prod.heading("nama", text="Nama Barang")
        self.tree_admin_prod.heading("harga", text="Harga")
        self.tree_admin_prod.heading("stok", text="Stok")

        self.tree_admin_prod.column("kode", width=90, anchor="center")
        self.tree_admin_prod.column("nama", width=210, anchor="w")
        self.tree_admin_prod.column("harga", width=105, anchor="e")
        self.tree_admin_prod.column("stok", width=65, anchor="center")

        self.tree_admin_prod.grid(row=0, column=0, sticky="nsew")
        scr = ttk.Scrollbar(tbl_frame, orient="vertical", command=self.tree_admin_prod.yview)
        scr.grid(row=0, column=1, sticky="ns")
        self.tree_admin_prod.configure(yscrollcommand=scr.set)
        self.tree_admin_prod.bind("<<TreeviewSelect>>", self._on_product_select)

        # Kanan: Form CRUD produk
        form = ttk.LabelFrame(self.tab_produk, text="Form Barang & Stok", padding=12)
        form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)

        self.var_p_kode = tk.StringVar()
        self.var_p_nama = tk.StringVar()
        self.var_p_harga = tk.StringVar()
        self.var_p_stok = tk.StringVar()

        ttk.Label(form, text="Kode Barang").grid(row=0, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_kode).grid(row=0, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Nama Barang").grid(row=1, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_nama).grid(row=1, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Harga (Rp)").grid(row=2, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_harga).grid(row=2, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Stok").grid(row=3, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_p_stok).grid(row=3, column=1, sticky="ew", pady=5)

        btn_grid = ttk.Frame(form)
        btn_grid.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        btn_grid.columnconfigure(0, weight=1)
        btn_grid.columnconfigure(1, weight=1)

        ttk.Button(btn_grid, text="Tambah Barang", command=self._add_product).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(btn_grid, text="Simpan Perubahan", command=self._update_product).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=3
        )
        ttk.Button(btn_grid, text="Tambah / Kurangi Stok", command=self._adjust_stock).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(btn_grid, text="Hapus Barang", command=self._delete_product).grid(
            row=1, column=1, sticky="ew", padx=(4, 0), pady=3
        )
        ttk.Button(btn_grid, text="Bersihkan Form", command=self._clear_product_form).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0)
        )

        ttk.Label(
            form,
            text="Pilih baris di tabel kiri untuk mengedit, mengubah stok, atau menghapus barang.",
            foreground="#666666",
            wraplength=260,
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(14, 0))

    def _refresh_products_table(self) -> None:
        for iid in self.tree_admin_prod.get_children():
            self.tree_admin_prod.delete(iid)

        for p in self.storage.get_products(self.var_prod_search.get()):
            self.tree_admin_prod.insert(
                "",
                "end",
                iid=p["kode"],
                values=(p["kode"], p["nama"], format_rupiah(p["harga"]), p["stok"]),
            )

    def _on_product_select(self, _event: Any = None) -> None:
        sel = self.tree_admin_prod.selection()
        if not sel:
            return
        kode = sel[0]
        prod = self.storage.get_product_by_code(kode)
        if prod is None:
            return
        self.selected_product_code = prod["kode"]
        self.var_p_kode.set(prod["kode"])
        self.var_p_nama.set(prod["nama"])
        self.var_p_harga.set(str(prod["harga"]))
        self.var_p_stok.set(str(prod["stok"]))

    def _clear_product_form(self) -> None:
        self.selected_product_code = None
        self.var_p_kode.set("")
        self.var_p_nama.set("")
        self.var_p_harga.set("")
        self.var_p_stok.set("")
        self.tree_admin_prod.selection_remove(self.tree_admin_prod.selection())

    def _parse_product_inputs(self) -> tuple[str, str, int, int]:
        kode = self.var_p_kode.get().strip().upper()
        nama = self.var_p_nama.get().strip()
        try:
            harga = int(self.var_p_harga.get().strip().replace(".", "").replace(",", ""))
        except ValueError:
            raise ValueError("Harga harus berupa angka bulat.")
        try:
            stok = int(self.var_p_stok.get().strip())
        except ValueError:
            raise ValueError("Stok harus berupa angka bulat.")
        return kode, nama, harga, stok

    def _notify_products_changed(self) -> None:
        self._refresh_products_table()
        if self.on_products_changed is not None:
            self.on_products_changed()

    def _add_product(self) -> None:
        try:
            kode, nama, harga, stok = self._parse_product_inputs()
            self.storage.add_product(kode, nama, harga, stok)
        except ValueError as exc:
            messagebox.showerror("Gagal Tambah Barang", str(exc), parent=self)
            return
        self._clear_product_form()
        self._notify_products_changed()
        messagebox.showinfo("Berhasil", f"Barang '{nama}' berhasil ditambahkan.", parent=self)

    def _update_product(self) -> None:
        if not self.selected_product_code:
            messagebox.showwarning(
                "Pilih Barang", "Pilih barang dari tabel terlebih dahulu untuk diubah.", parent=self
            )
            return
        try:
            kode, nama, harga, stok = self._parse_product_inputs()
            self.storage.update_product(self.selected_product_code, kode, nama, harga, stok)
        except ValueError as exc:
            messagebox.showerror("Gagal Update Barang", str(exc), parent=self)
            return
        self.selected_product_code = kode
        self._notify_products_changed()
        messagebox.showinfo("Berhasil", f"Barang '{nama}' berhasil diperbarui.", parent=self)

    def _adjust_stock(self) -> None:
        if not self.selected_product_code:
            messagebox.showwarning(
                "Pilih Barang", "Pilih barang dari tabel terlebih dahulu.", parent=self
            )
            return
        prod = self.storage.get_product_by_code(self.selected_product_code)
        if prod is None:
            return
        delta = simpledialog.askinteger(
            "Ubah Stok Cepat",
            f"Barang: {prod['nama']} (Stok saat ini: {prod['stok']})\n"
            "Masukkan perubahan stok (contoh: 10 untuk tambah, -5 untuk kurangi):",
            parent=self,
        )
        if delta is None or delta == 0:
            return
        try:
            new_stok = self.storage.adjust_stock(prod["kode"], delta)
        except ValueError as exc:
            messagebox.showerror("Gagal Ubah Stok", str(exc), parent=self)
            return
        self.var_p_stok.set(str(new_stok))
        self._notify_products_changed()
        messagebox.showinfo(
            "Stok Diperbarui",
            f"Stok '{prod['nama']}' sekarang menjadi {new_stok}.",
            parent=self,
        )

    def _delete_product(self) -> None:
        if not self.selected_product_code:
            messagebox.showwarning(
                "Pilih Barang", "Pilih barang dari tabel yang ingin dihapus.", parent=self
            )
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Yakin ingin menghapus barang berkode '{self.selected_product_code}'?",
            parent=self,
        ):
            return
        try:
            self.storage.delete_product(self.selected_product_code)
        except ValueError as exc:
            messagebox.showerror("Gagal Hapus", str(exc), parent=self)
            return
        self._clear_product_form()
        self._notify_products_changed()

    # ==================== TAB 2: AKUN KASIR & ADMIN ====================

    def _build_tab_akun(self) -> None:
        self.tab_akun.columnconfigure(0, weight=3)
        self.tab_akun.columnconfigure(1, weight=2)
        self.tab_akun.rowconfigure(0, weight=1)

        tbl_frame = ttk.Frame(self.tab_akun)
        tbl_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tbl_frame.columnconfigure(0, weight=1)
        tbl_frame.rowconfigure(0, weight=1)

        self.tree_users = ttk.Treeview(
            tbl_frame,
            columns=("username", "nama", "role"),
            show="headings",
            selectmode="browse",
        )
        self.tree_users.heading("username", text="Username")
        self.tree_users.heading("nama", text="Nama Lengkap")
        self.tree_users.heading("role", text="Peran (Role)")

        self.tree_users.column("username", width=130, anchor="w")
        self.tree_users.column("nama", width=200, anchor="w")
        self.tree_users.column("role", width=90, anchor="center")

        self.tree_users.grid(row=0, column=0, sticky="nsew")
        scr = ttk.Scrollbar(tbl_frame, orient="vertical", command=self.tree_users.yview)
        scr.grid(row=0, column=1, sticky="ns")
        self.tree_users.configure(yscrollcommand=scr.set)
        self.tree_users.bind("<<TreeviewSelect>>", self._on_user_select)

        form = ttk.LabelFrame(self.tab_akun, text="Form Akun Kasir / Admin", padding=12)
        form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)

        self.var_u_username = tk.StringVar()
        self.var_u_nama = tk.StringVar()
        self.var_u_role = tk.StringVar(value="kasir")
        self.var_u_pass = tk.StringVar()

        ttk.Label(form, text="Username").grid(row=0, column=0, sticky="w", pady=5, padx=(0, 8))
        self.ent_u_username = ttk.Entry(form, textvariable=self.var_u_username)
        self.ent_u_username.grid(row=0, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Nama Lengkap").grid(row=1, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_u_nama).grid(row=1, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Peran (Role)").grid(row=2, column=0, sticky="w", pady=5, padx=(0, 8))
        self.cmb_u_role = ttk.Combobox(
            form, textvariable=self.var_u_role, values=("kasir", "admin"), state="readonly"
        )
        self.cmb_u_role.grid(row=2, column=1, sticky="ew", pady=5)

        ttk.Label(form, text="Password").grid(row=3, column=0, sticky="w", pady=5, padx=(0, 8))
        ttk.Entry(form, textvariable=self.var_u_pass, show="*").grid(
            row=3, column=1, sticky="ew", pady=5
        )

        ttk.Label(
            form,
            text="*Minimal 4 karakter. Saat mengedit akun, kosongkan password jika tidak ingin mengganti.",
            foreground="#666666",
            wraplength=260,
        ).grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 10))

        btn_grid = ttk.Frame(form)
        btn_grid.grid(row=5, column=0, columnspan=2, sticky="ew")
        btn_grid.columnconfigure(0, weight=1)
        btn_grid.columnconfigure(1, weight=1)

        ttk.Button(btn_grid, text="Tambah Akun", command=self._add_user).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(btn_grid, text="Simpan Perubahan", command=self._update_user).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=3
        )
        ttk.Button(btn_grid, text="Hapus Akun", command=self._delete_user).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(btn_grid, text="Bersihkan Form", command=self._clear_user_form).grid(
            row=1, column=1, sticky="ew", padx=(4, 0), pady=3
        )

    def _refresh_users_table(self) -> None:
        for iid in self.tree_users.get_children():
            self.tree_users.delete(iid)
        for u in self.storage.get_users():
            self.tree_users.insert(
                "",
                "end",
                iid=u["username"],
                values=(u["username"], u["nama"], u["role"].upper()),
            )

    def _on_user_select(self, _event: Any = None) -> None:
        sel = self.tree_users.selection()
        if not sel:
            return
        uname = sel[0]
        user = next((u for u in self.storage.get_users() if u["username"] == uname), None)
        if user is None:
            return
        self.selected_username = user["username"]
        self.var_u_username.set(user["username"])
        self.ent_u_username.configure(state="disabled")
        self.var_u_nama.set(user["nama"])
        self.var_u_role.set(user["role"])
        self.var_u_pass.set("")

    def _clear_user_form(self) -> None:
        self.selected_username = None
        self.ent_u_username.configure(state="normal")
        self.var_u_username.set("")
        self.var_u_nama.set("")
        self.var_u_role.set("kasir")
        self.var_u_pass.set("")
        self.tree_users.selection_remove(self.tree_users.selection())

    def _add_user(self) -> None:
        if self.selected_username is not None:
            messagebox.showinfo(
                "Mode Edit",
                "Klik 'Bersihkan Form' terlebih dahulu untuk menambah akun baru.",
                parent=self,
            )
            return
        try:
            self.storage.add_user(
                username=self.var_u_username.get(),
                password=self.var_u_pass.get(),
                nama=self.var_u_nama.get(),
                role=self.var_u_role.get(),
            )
        except ValueError as exc:
            messagebox.showerror("Gagal Tambah Akun", str(exc), parent=self)
            return
        self._clear_user_form()
        self._refresh_users_table()
        messagebox.showinfo("Berhasil", "Akun baru berhasil ditambahkan.", parent=self)

    def _update_user(self) -> None:
        if not self.selected_username:
            messagebox.showwarning(
                "Pilih Akun", "Pilih akun di tabel sebelah kiri terlebih dahulu.", parent=self
            )
            return
        try:
            self.storage.update_user(
                username=self.selected_username,
                nama=self.var_u_nama.get(),
                new_password=self.var_u_pass.get() or None,
                role=self.var_u_role.get(),
            )
        except ValueError as exc:
            messagebox.showerror("Gagal Update Akun", str(exc), parent=self)
            return
        self.var_u_pass.set("")
        self._refresh_users_table()
        messagebox.showinfo("Berhasil", "Data akun berhasil diperbarui.", parent=self)

    def _delete_user(self) -> None:
        if not self.selected_username:
            messagebox.showwarning("Pilih Akun", "Pilih akun yang ingin dihapus.", parent=self)
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Yakin ingin menghapus akun '{self.selected_username}'?",
            parent=self,
        ):
            return
        try:
            self.storage.delete_user(
                self.selected_username,
                current_admin_username=self.current_admin["username"],
            )
        except ValueError as exc:
            messagebox.showerror("Gagal Hapus Akun", str(exc), parent=self)
            return
        self._clear_user_form()
        self._refresh_users_table()

    # ==================== TAB 3: RIWAYAT & EXPORT CSV ====================

    def _build_tab_riwayat(self) -> None:
        self.tab_riwayat.columnconfigure(0, weight=1)
        self.tab_riwayat.rowconfigure(2, weight=3)
        self.tab_riwayat.rowconfigure(4, weight=2)

        # Filter bar
        flt = ttk.Frame(self.tab_riwayat)
        flt.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(flt, text="Dari (YYYY-MM-DD):").pack(side="left")
        self.var_date_from = tk.StringVar()
        ttk.Entry(flt, textvariable=self.var_date_from, width=12).pack(side="left", padx=(4, 10))

        ttk.Label(flt, text="Sampai:").pack(side="left")
        self.var_date_to = tk.StringVar()
        ttk.Entry(flt, textvariable=self.var_date_to, width=12).pack(side="left", padx=(4, 10))

        ttk.Label(flt, text="Cari ID/Kasir:").pack(side="left")
        self.var_hist_search = tk.StringVar()
        ttk.Entry(flt, textvariable=self.var_hist_search, width=18).pack(side="left", padx=(4, 8))

        ttk.Button(flt, text="Filter", command=self._refresh_history).pack(side="left", padx=(0, 4))
        ttk.Button(flt, text="Reset", command=self._reset_history_filter).pack(side="left")

        # Ringkasan & tombol export
        action_bar = ttk.Frame(self.tab_riwayat)
        action_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        self.lbl_hist_summary = ttk.Label(
            action_bar,
            text="Transaksi: 0  |  Total Omzet: Rp 0",
            font=("Segoe UI", 10, "bold"),
            foreground="#1e3a5f",
        )
        self.lbl_hist_summary.pack(side="left")

        ttk.Button(
            action_bar, text="Export Detail Item (CSV)", command=self._export_detail_csv
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            action_bar, text="Export Ringkasan (CSV)", command=self._export_summary_csv
        ).pack(side="right", padx=(6, 0))
        ttk.Button(action_bar, text="Preview Struk", command=self._preview_selected_receipt).pack(
            side="right"
        )

        # Tabel transaksi utama
        trx_frame = ttk.Frame(self.tab_riwayat)
        trx_frame.grid(row=2, column=0, sticky="nsew")
        trx_frame.columnconfigure(0, weight=1)
        trx_frame.rowconfigure(0, weight=1)

        self.tree_trx = ttk.Treeview(
            trx_frame,
            columns=("id", "waktu", "kasir", "total", "bayar", "kembalian"),
            show="headings",
            selectmode="browse",
        )
        self.tree_trx.heading("id", text="ID Transaksi")
        self.tree_trx.heading("waktu", text="Waktu")
        self.tree_trx.heading("kasir", text="Kasir")
        self.tree_trx.heading("total", text="Total")
        self.tree_trx.heading("bayar", text="Bayar")
        self.tree_trx.heading("kembalian", text="Kembalian")

        self.tree_trx.column("id", width=150, anchor="center")
        self.tree_trx.column("waktu", width=145, anchor="center")
        self.tree_trx.column("kasir", width=130, anchor="w")
        self.tree_trx.column("total", width=110, anchor="e")
        self.tree_trx.column("bayar", width=110, anchor="e")
        self.tree_trx.column("kembalian", width=110, anchor="e")

        self.tree_trx.grid(row=0, column=0, sticky="nsew")
        scr1 = ttk.Scrollbar(trx_frame, orient="vertical", command=self.tree_trx.yview)
        scr1.grid(row=0, column=1, sticky="ns")
        self.tree_trx.configure(yscrollcommand=scr1.set)
        self.tree_trx.bind("<<TreeviewSelect>>", self._on_trx_select)
        self.tree_trx.bind("<Double-1>", lambda _e: self._preview_selected_receipt())

        ttk.Label(
            self.tab_riwayat,
            text="Detail Item Transaksi Terpilih:",
            font=("Segoe UI", 9, "bold"),
        ).grid(row=3, column=0, sticky="w", pady=(10, 4))

        # Tabel detail item
        det_frame = ttk.Frame(self.tab_riwayat)
        det_frame.grid(row=4, column=0, sticky="nsew")
        det_frame.columnconfigure(0, weight=1)
        det_frame.rowconfigure(0, weight=1)

        self.tree_detail = ttk.Treeview(
            det_frame,
            columns=("kode", "nama", "harga", "qty", "subtotal"),
            show="headings",
            selectmode="browse",
        )
        self.tree_detail.heading("kode", text="Kode")
        self.tree_detail.heading("nama", text="Nama Barang")
        self.tree_detail.heading("harga", text="Harga Satuan")
        self.tree_detail.heading("qty", text="Qty")
        self.tree_detail.heading("subtotal", text="Subtotal")

        self.tree_detail.column("kode", width=95, anchor="center")
        self.tree_detail.column("nama", width=260, anchor="w")
        self.tree_detail.column("harga", width=120, anchor="e")
        self.tree_detail.column("qty", width=70, anchor="center")
        self.tree_detail.column("subtotal", width=120, anchor="e")

        self.tree_detail.grid(row=0, column=0, sticky="nsew")
        scr2 = ttk.Scrollbar(det_frame, orient="vertical", command=self.tree_detail.yview)
        scr2.grid(row=0, column=1, sticky="ns")
        self.tree_detail.configure(yscrollcommand=scr2.set)

    def _reset_history_filter(self) -> None:
        self.var_date_from.set("")
        self.var_date_to.set("")
        self.var_hist_search.set("")
        self._refresh_history()

    def _refresh_history(self) -> None:
        self.current_transactions = self.storage.get_transactions(
            date_from=self.var_date_from.get(),
            date_to=self.var_date_to.get(),
            search=self.var_hist_search.get(),
        )
        for iid in self.tree_trx.get_children():
            self.tree_trx.delete(iid)
        for iid in self.tree_detail.get_children():
            self.tree_detail.delete(iid)

        omzet = 0
        for t in self.current_transactions:
            omzet += int(t["total"])
            self.tree_trx.insert(
                "",
                "end",
                iid=t["id_transaksi"],
                values=(
                    t["id_transaksi"],
                    t["waktu"],
                    t["kasir"],
                    format_rupiah(t["total"]),
                    format_rupiah(t["bayar"]),
                    format_rupiah(t["kembalian"]),
                ),
            )

        self.lbl_hist_summary.configure(
            text=f"Transaksi: {len(self.current_transactions)}  |  Total Omzet: {format_rupiah(omzet)}"
        )

    def _on_trx_select(self, _event: Any = None) -> None:
        for iid in self.tree_detail.get_children():
            self.tree_detail.delete(iid)
        sel = self.tree_trx.selection()
        if not sel:
            return
        tid = sel[0]
        for item in self.storage.get_transaction_details(tid):
            self.tree_detail.insert(
                "",
                "end",
                values=(
                    item["kode_produk"],
                    item["nama_produk"],
                    format_rupiah(item["harga"]),
                    item["qty"],
                    format_rupiah(item["subtotal"]),
                ),
            )

    def _preview_selected_receipt(self) -> None:
        sel = self.tree_trx.selection()
        if not sel:
            messagebox.showwarning(
                "Pilih Transaksi", "Pilih salah satu transaksi terlebih dahulu.", parent=self
            )
            return
        tid = sel[0]
        trx = next((t for t in self.current_transactions if t["id_transaksi"] == tid), None)
        if trx is None:
            return
        details = self.storage.get_transaction_details(tid)
        ReceiptDialog(self, trx, details)

    def _export_summary_csv(self) -> None:
        if not self.current_transactions:
            messagebox.showinfo("Data Kosong", "Tidak ada data transaksi untuk diekspor.", parent=self)
            return
        default_name = f"riwayat_ringkasan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = filedialog.asksaveasfilename(
            parent=self,
            title="Export Ringkasan Transaksi ke CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("File CSV (*.csv)", "*.csv"), ("Semua File", "*.*")],
        )
        if not filepath:
            return
        try:
            count = self.storage.export_transactions_summary_csv(filepath, self.current_transactions)
            messagebox.showinfo(
                "Export Berhasil",
                f"{count} transaksi berhasil diekspor ke:\n{filepath}",
                parent=self,
            )
        except OSError as exc:
            messagebox.showerror("Export Gagal", f"Gagal menulis file CSV:\n{exc}", parent=self)

    def _export_detail_csv(self) -> None:
        if not self.current_transactions:
            messagebox.showinfo("Data Kosong", "Tidak ada data transaksi untuk diekspor.", parent=self)
            return
        default_name = f"riwayat_detail_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = filedialog.asksaveasfilename(
            parent=self,
            title="Export Detail Item Transaksi ke CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("File CSV (*.csv)", "*.csv"), ("Semua File", "*.*")],
        )
        if not filepath:
            return
        try:
            count = self.storage.export_transactions_detail_csv(filepath, self.current_transactions)
            messagebox.showinfo(
                "Export Berhasil",
                f"{count} baris detail item berhasil diekspor ke:\n{filepath}",
                parent=self,
            )
        except OSError as exc:
            messagebox.showerror("Export Gagal", f"Gagal menulis file CSV:\n{exc}", parent=self)
