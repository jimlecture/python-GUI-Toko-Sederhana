"""Halaman utama Kasir (Point of Sale) menggunakan Tkinter + ttk."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Any

from storage import StoreStorage, format_rupiah
from ui_admin import AdminWindow
from ui_dialogs import LoginDialog, ReceiptDialog


def parse_rupiah_input(raw: str) -> int:
    """Parse input angka bayar yang boleh mengandung titik, koma, atau spasi."""
    cleaned = raw.strip().replace("Rp", "").replace("rp", "").replace(".", "").replace(",", "").replace(" ", "")
    if not cleaned:
        return 0
    return int(cleaned)


class KasirApp(ttk.Frame):
    """Tampilan utama Kasir yang langsung terbuka saat aplikasi dijalankan."""

    def __init__(self, master: tk.Tk, storage: StoreStorage) -> None:
        super().__init__(master)
        self.master = master
        self.storage = storage

        # Akun kasir aktif (None = mode kasir default langsung pakai)
        self.active_cashier: dict[str, str] | None = None
        self.cart: dict[str, dict[str, Any]] = {}  # key: kode uppercase
        self.admin_window: AdminWindow | None = None

        self.pack(fill="both", expand=True)
        self._build_ui()
        self.refresh_products()
        self._refresh_cart()

    def _get_cashier_display_name(self) -> str:
        if self.active_cashier is None:
            return "Kasir"
        return self.active_cashier["nama"]

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # ==================== HEADER BAR ====================
        header = tk.Frame(self, bg="#1e3a5f", padx=16, pady=10)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)

        tk.Label(
            header,
            text="TOKO SEDERHANA — KASIR",
            font=("Segoe UI", 14, "bold"),
            bg="#1e3a5f",
            fg="#ffffff",
        ).grid(row=0, column=0, sticky="w")

        self.lbl_cashier = tk.Label(
            header,
            text="Kasir Aktif: Kasir (Default)",
            font=("Segoe UI", 10),
            bg="#1e3a5f",
            fg="#dbeafe",
        )
        self.lbl_cashier.grid(row=0, column=1, sticky="e", padx=(12, 16))

        btn_header = tk.Frame(header, bg="#1e3a5f")
        btn_header.grid(row=0, column=2, sticky="e")

        ttk.Button(btn_header, text="Login / Ganti Kasir", command=self._login_cashier).pack(
            side="left", padx=(0, 6)
        )
        self.btn_logout_cashier = ttk.Button(
            btn_header, text="Reset Kasir", command=self._logout_cashier, state="disabled"
        )
        self.btn_logout_cashier.pack(side="left", padx=(0, 10))
        ttk.Button(btn_header, text="Panel Admin", command=self._open_admin_panel).pack(side="left")

        # ==================== MAIN CONTENT ====================
        body = ttk.Frame(self, padding=12)
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=11)
        body.columnconfigure(1, weight=10)
        body.rowconfigure(0, weight=1)

        # ---------- PANEL KIRI: DAFTAR BARANG ----------
        left = ttk.LabelFrame(body, text="Daftar Barang", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)

        search_bar = ttk.Frame(left)
        search_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        search_bar.columnconfigure(1, weight=1)

        ttk.Label(search_bar, text="Cari:").grid(row=0, column=0, padx=(0, 6))
        self.var_search = tk.StringVar()
        self.var_search.trace_add("write", lambda *_: self.refresh_products())
        self.ent_search = ttk.Entry(search_bar, textvariable=self.var_search)
        self.ent_search.grid(row=0, column=1, sticky="ew")
        ttk.Button(search_bar, text="Bersihkan", command=lambda: self.var_search.set("")).grid(
            row=0, column=2, padx=(6, 0)
        )
        ttk.Button(search_bar, text="Refresh", command=self.refresh_products).grid(
            row=0, column=3, padx=(6, 0)
        )

        prod_table_frame = ttk.Frame(left)
        prod_table_frame.grid(row=1, column=0, sticky="nsew")
        prod_table_frame.columnconfigure(0, weight=1)
        prod_table_frame.rowconfigure(0, weight=1)

        self.tree_products = ttk.Treeview(
            prod_table_frame,
            columns=("kode", "nama", "harga", "stok"),
            show="headings",
            selectmode="browse",
        )
        self.tree_products.heading("kode", text="Kode")
        self.tree_products.heading("nama", text="Nama Barang")
        self.tree_products.heading("harga", text="Harga")
        self.tree_products.heading("stok", text="Stok")

        self.tree_products.column("kode", width=90, anchor="center")
        self.tree_products.column("nama", width=220, anchor="w")
        self.tree_products.column("harga", width=110, anchor="e")
        self.tree_products.column("stok", width=65, anchor="center")
        self.tree_products.tag_configure("habis", foreground="#b91c1c")

        self.tree_products.grid(row=0, column=0, sticky="nsew")
        prod_scroll = ttk.Scrollbar(prod_table_frame, orient="vertical", command=self.tree_products.yview)
        prod_scroll.grid(row=0, column=1, sticky="ns")
        self.tree_products.configure(yscrollcommand=prod_scroll.set)
        self.tree_products.bind("<Double-1>", lambda _e: self._add_selected_product(quick_one=True))

        add_bar = ttk.Frame(left)
        add_bar.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        ttk.Label(add_bar, text="Jumlah:").pack(side="left")
        self.var_qty = tk.StringVar(value="1")
        self.spin_qty = ttk.Spinbox(add_bar, from_=1, to=999, textvariable=self.var_qty, width=6)
        self.spin_qty.pack(side="left", padx=(6, 10))
        ttk.Button(add_bar, text="+ Tambah ke Keranjang", command=self._add_selected_product).pack(
            side="left"
        )
        ttk.Label(add_bar, text="Tip: klik ganda barang untuk +1", foreground="#666666").pack(
            side="right"
        )

        # ---------- PANEL KANAN: KERANJANG & PEMBAYARAN ----------
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)

        cart_frame = ttk.LabelFrame(right, text="Keranjang Belanja", padding=10)
        cart_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        cart_frame.columnconfigure(0, weight=1)
        cart_frame.rowconfigure(0, weight=1)

        cart_table_frame = ttk.Frame(cart_frame)
        cart_table_frame.grid(row=0, column=0, sticky="nsew")
        cart_table_frame.columnconfigure(0, weight=1)
        cart_table_frame.rowconfigure(0, weight=1)

        self.tree_cart = ttk.Treeview(
            cart_table_frame,
            columns=("kode", "nama", "harga", "qty", "subtotal"),
            show="headings",
            selectmode="browse",
        )
        self.tree_cart.heading("kode", text="Kode")
        self.tree_cart.heading("nama", text="Nama")
        self.tree_cart.heading("harga", text="Harga")
        self.tree_cart.heading("qty", text="Qty")
        self.tree_cart.heading("subtotal", text="Subtotal")

        self.tree_cart.column("kode", width=75, anchor="center")
        self.tree_cart.column("nama", width=170, anchor="w")
        self.tree_cart.column("harga", width=95, anchor="e")
        self.tree_cart.column("qty", width=50, anchor="center")
        self.tree_cart.column("subtotal", width=105, anchor="e")

        self.tree_cart.grid(row=0, column=0, sticky="nsew")
        cart_scroll = ttk.Scrollbar(cart_table_frame, orient="vertical", command=self.tree_cart.yview)
        cart_scroll.grid(row=0, column=1, sticky="ns")
        self.tree_cart.configure(yscrollcommand=cart_scroll.set)
        self.tree_cart.bind("<Double-1>", lambda _e: self._edit_cart_qty())

        cart_btns = ttk.Frame(cart_frame)
        cart_btns.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(cart_btns, text="+1", width=4, command=lambda: self._change_cart_qty(1)).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(cart_btns, text="-1", width=4, command=lambda: self._change_cart_qty(-1)).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(cart_btns, text="Ubah Qty", command=self._edit_cart_qty).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(cart_btns, text="Hapus Item", command=self._remove_cart_item).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(cart_btns, text="Kosongkan", command=self._clear_cart).pack(side="right")

        # ---------- KOTAK PEMBAYARAN ----------
        pay_frame = ttk.LabelFrame(right, text="Pembayaran", padding=12)
        pay_frame.grid(row=1, column=0, sticky="ew")
        pay_frame.columnconfigure(1, weight=1)

        ttk.Label(pay_frame, text="Total Belanja:", font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=4
        )
        self.lbl_total = ttk.Label(
            pay_frame, text="Rp 0", font=("Segoe UI", 16, "bold"), foreground="#1e3a5f"
        )
        self.lbl_total.grid(row=0, column=1, sticky="e", pady=4)

        ttk.Label(pay_frame, text="Uang Bayar (Rp):", font=("Segoe UI", 10)).grid(
            row=1, column=0, sticky="w", pady=6
        )
        self.var_bayar = tk.StringVar()
        self.var_bayar.trace_add("write", lambda *_: self._update_change_preview())
        self.ent_bayar = ttk.Entry(
            pay_frame, textvariable=self.var_bayar, font=("Segoe UI", 11), justify="right"
        )
        self.ent_bayar.grid(row=1, column=1, sticky="ew", pady=6)
        self.ent_bayar.bind("<Return>", lambda _e: self._process_checkout())

        quick_frame = ttk.Frame(pay_frame)
        quick_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(2, 8))
        ttk.Button(quick_frame, text="Uang Pas", command=self._set_exact_payment).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(quick_frame, text="+10.000", command=lambda: self._add_payment(10000)).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(quick_frame, text="+50.000", command=lambda: self._add_payment(50000)).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(quick_frame, text="+100.000", command=lambda: self._add_payment(100000)).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(quick_frame, text="Reset", command=lambda: self.var_bayar.set("")).pack(
            side="right"
        )

        ttk.Label(pay_frame, text="Kembalian:", font=("Segoe UI", 11, "bold")).grid(
            row=3, column=0, sticky="w", pady=4
        )
        self.lbl_kembalian = ttk.Label(
            pay_frame, text="Rp 0", font=("Segoe UI", 13, "bold"), foreground="#15803d"
        )
        self.lbl_kembalian.grid(row=3, column=1, sticky="e", pady=4)

        self.btn_checkout = tk.Button(
            pay_frame,
            text="Bayar & Preview Struk",
            font=("Segoe UI", 11, "bold"),
            bg="#15803d",
            fg="#ffffff",
            activebackground="#166534",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=9,
            cursor="hand2",
            command=self._process_checkout,
        )
        self.btn_checkout.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))

    # ==================== PRODUK & KERANJANG ====================

    def refresh_products(self) -> None:
        query = self.var_search.get()
        selected = self.tree_products.selection()
        selected_kode = self.tree_products.item(selected[0], "values")[0] if selected else None

        for item in self.tree_products.get_children():
            self.tree_products.delete(item)

        products = self.storage.get_products(query)
        reselect_iid = None
        for p in products:
            tags = ("habis",) if p["stok"] <= 0 else ()
            iid = self.tree_products.insert(
                "",
                "end",
                values=(p["kode"], p["nama"], format_rupiah(p["harga"]), p["stok"]),
                tags=tags,
            )
            if selected_kode and p["kode"] == selected_kode:
                reselect_iid = iid

        if reselect_iid:
            self.tree_products.selection_set(reselect_iid)

    def _add_selected_product(self, quick_one: bool = False) -> None:
        selected = self.tree_products.selection()
        if not selected:
            messagebox.showwarning("Pilih Barang", "Silakan pilih barang dari daftar terlebih dahulu.")
            return

        kode = str(self.tree_products.item(selected[0], "values")[0])
        product = self.storage.get_product_by_code(kode)
        if product is None:
            messagebox.showerror("Tidak Ditemukan", "Barang tidak ditemukan. Daftar akan diperbarui.")
            self.refresh_products()
            return

        if quick_one:
            qty_add = 1
        else:
            try:
                qty_add = int(self.var_qty.get().strip())
                if qty_add <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Jumlah Tidak Valid", "Masukkan jumlah angka bulat positif (>= 1).")
                self.spin_qty.focus_set()
                return

        kode_u = product["kode"].upper()
        current_qty = self.cart[kode_u]["qty"] if kode_u in self.cart else 0
        if current_qty + qty_add > product["stok"]:
            messagebox.showwarning(
                "Stok Tidak Cukup",
                f"Stok '{product['nama']}' hanya tersisa {product['stok']} "
                f"(di keranjang sudah ada {current_qty}).",
            )
            return

        if kode_u in self.cart:
            self.cart[kode_u]["qty"] += qty_add
            self.cart[kode_u]["harga"] = product["harga"]
            self.cart[kode_u]["nama"] = product["nama"]
        else:
            self.cart[kode_u] = {
                "kode": product["kode"],
                "nama": product["nama"],
                "harga": product["harga"],
                "qty": qty_add,
            }

        self.var_qty.set("1")
        self._refresh_cart()

    def _get_cart_total(self) -> int:
        return sum(int(item["harga"]) * int(item["qty"]) for item in self.cart.values())

    def _refresh_cart(self) -> None:
        for iid in self.tree_cart.get_children():
            self.tree_cart.delete(iid)

        for item in self.cart.values():
            subtotal = int(item["harga"]) * int(item["qty"])
            self.tree_cart.insert(
                "",
                "end",
                iid=item["kode"].upper(),
                values=(
                    item["kode"],
                    item["nama"],
                    format_rupiah(item["harga"]),
                    item["qty"],
                    format_rupiah(subtotal),
                ),
            )

        total = self._get_cart_total()
        self.lbl_total.configure(text=format_rupiah(total))
        self._update_change_preview()

    def _change_cart_qty(self, delta: int) -> None:
        selected = self.tree_cart.selection()
        if not selected:
            return
        kode_u = selected[0]
        if kode_u not in self.cart:
            return

        new_qty = self.cart[kode_u]["qty"] + delta
        if new_qty <= 0:
            del self.cart[kode_u]
            self._refresh_cart()
            return

        product = self.storage.get_product_by_code(kode_u)
        if product and new_qty > product["stok"]:
            messagebox.showwarning(
                "Stok Tidak Cukup",
                f"Stok '{product['nama']}' maksimal {product['stok']}.",
            )
            return

        self.cart[kode_u]["qty"] = new_qty
        self._refresh_cart()
        if kode_u in self.tree_cart.get_children():
            self.tree_cart.selection_set(kode_u)

    def _edit_cart_qty(self) -> None:
        selected = self.tree_cart.selection()
        if not selected:
            return
        kode_u = selected[0]
        if kode_u not in self.cart:
            return

        item = self.cart[kode_u]
        product = self.storage.get_product_by_code(kode_u)
        max_stok = product["stok"] if product else item["qty"]

        new_qty = simpledialog.askinteger(
            "Ubah Jumlah",
            f"Masukkan jumlah baru untuk '{item['nama']}' (Stok tersedia: {max_stok}):",
            initialvalue=item["qty"],
            minvalue=0,
            maxvalue=max(max_stok, 1),
            parent=self,
        )
        if new_qty is None:
            return
        if new_qty == 0:
            del self.cart[kode_u]
        else:
            self.cart[kode_u]["qty"] = new_qty
        self._refresh_cart()

    def _remove_cart_item(self) -> None:
        selected = self.tree_cart.selection()
        if not selected:
            return
        kode_u = selected[0]
        self.cart.pop(kode_u, None)
        self._refresh_cart()

    def _clear_cart(self) -> None:
        if not self.cart:
            return
        if messagebox.askyesno("Kosongkan Keranjang", "Hapus semua barang di keranjang?"):
            self.cart.clear()
            self.var_bayar.set("")
            self._refresh_cart()

    # ==================== PEMBAYARAN & STRUK ====================

    def _set_exact_payment(self) -> None:
        total = self._get_cart_total()
        self.var_bayar.set(str(total) if total > 0 else "")

    def _add_payment(self, amount: int) -> None:
        try:
            current = parse_rupiah_input(self.var_bayar.get())
        except ValueError:
            current = 0
        self.var_bayar.set(str(current + amount))

    def _update_change_preview(self) -> None:
        total = self._get_cart_total()
        raw = self.var_bayar.get().strip()
        if not raw:
            self.lbl_kembalian.configure(text="Rp 0", foreground="#15803d")
            return
        try:
            bayar = parse_rupiah_input(raw)
        except ValueError:
            self.lbl_kembalian.configure(text="Input tidak valid", foreground="#b91c1c")
            return

        diff = bayar - total
        if diff < 0:
            self.lbl_kembalian.configure(
                text=f"Kurang {format_rupiah(abs(diff))}", foreground="#b91c1c"
            )
        else:
            self.lbl_kembalian.configure(text=format_rupiah(diff), foreground="#15803d")

    def _process_checkout(self) -> None:
        if not self.cart:
            messagebox.showwarning("Keranjang Kosong", "Tambahkan minimal 1 barang ke keranjang.")
            return

        raw_bayar = self.var_bayar.get().strip()
        if not raw_bayar:
            messagebox.showwarning("Uang Bayar Kosong", "Masukkan nominal uang bayar terlebih dahulu.")
            self.ent_bayar.focus_set()
            return

        try:
            bayar = parse_rupiah_input(raw_bayar)
            if bayar < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Nominal Tidak Valid", "Uang bayar harus berupa angka bulat positif.")
            self.ent_bayar.focus_set()
            return

        try:
            trx, details = self.storage.create_transaction(
                kasir_name=self._get_cashier_display_name(),
                cart_items=list(self.cart.values()),
                bayar=bayar,
            )
        except ValueError as exc:
            messagebox.showerror("Transaksi Gagal", str(exc))
            self.refresh_products()
            return

        self.cart.clear()
        self.var_bayar.set("")
        self.refresh_products()
        self._refresh_cart()

        # Jika jendela Admin sedang terbuka, segarkan data Admin juga
        if self.admin_window is not None and self.admin_window.winfo_exists():
            self.admin_window.refresh_all()

        ReceiptDialog(self.master, trx, details)

    # ==================== AKUN KASIR & PANEL ADMIN ====================

    def _login_cashier(self) -> None:
        dlg = LoginDialog(
            self.master,
            self.storage,
            title="Login / Ganti Kasir",
            subtitle="Masuk menggunakan akun Kasir (atau Admin) untuk mencatat nama di struk.",
            required_role=None,
        )
        self.wait_window(dlg)
        if dlg.result is not None:
            self.active_cashier = dlg.result
            self.lbl_cashier.configure(
                text=f"Kasir Aktif: {dlg.result['nama']} ({dlg.result['username']})"
            )
            self.btn_logout_cashier.configure(state="normal")

    def _logout_cashier(self) -> None:
        self.active_cashier = None
        self.lbl_cashier.configure(text="Kasir Aktif: Kasir (Default)")
        self.btn_logout_cashier.configure(state="disabled")

    def _open_admin_panel(self) -> None:
        if self.admin_window is not None and self.admin_window.winfo_exists():
            self.admin_window.lift()
            self.admin_window.focus_force()
            return

        dlg = LoginDialog(
            self.master,
            self.storage,
            title="Login Admin",
            subtitle="Masukkan akun Admin untuk mengelola barang, stok, akun kasir, dan riwayat.",
            required_role="admin",
        )
        self.wait_window(dlg)
        if dlg.result is None:
            return

        self.admin_window = AdminWindow(
            self.master,
            self.storage,
            current_admin=dlg.result,
            on_products_changed=self.refresh_products,
        )
