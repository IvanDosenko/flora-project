import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from database import get_connection


class FloraApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Флора: Менеджер заказов")
        self.root.geometry("1100x700")

        self.conn = get_connection()
        if not self.conn:
            messagebox.showerror("Ошибка", "Не удалось подключиться к БД")
            self.root.destroy()
            return

        self.user_id = None
        self.full_name = None
        self.role_id = None
        self.cart = []
        self.current_product_id = None

        self.show_login()

    def show_login(self):
        for w in self.root.winfo_children():
            w.destroy()

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(expand=True)

        ttk.Label(frame, text="Логин:").grid(row=0, column=0, sticky="e", pady=5)
        self.login_entry = ttk.Entry(frame, width=30)
        self.login_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Пароль:").grid(row=1, column=0, sticky="e", pady=5)
        self.pass_entry = ttk.Entry(frame, width=30, show="*")
        self.pass_entry.grid(row=1, column=1, pady=5)

        ttk.Button(frame, text="Войти", command=self.do_login).grid(
            row=2, column=0, columnspan=2, pady=15
        )

    def do_login(self):
        login = self.login_entry.get().strip()
        password = self.pass_entry.get().strip()

        try:
            cur = self.conn.cursor()
            cur.execute(
                """
                SELECT user_id, full_name, role_id
                FROM users
                WHERE login = %s AND password_hash = crypt(%s, password_hash)
                """,
                (login, password),
            )
            row = cur.fetchone()
            cur.close()

            if not row:
                messagebox.showwarning("Вход", "Неверный логин или пароль")
                return

            self.user_id, self.full_name, self.role_id = row
            self.build_main_ui()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка авторизации: {e}")

    def build_main_ui(self):
        for w in self.root.winfo_children():
            w.destroy()

        top = ttk.Frame(self.root, padding=5)
        top.pack(fill="x")
        ttk.Label(top, text=f"Пользователь: {self.full_name}").pack(side="right")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        self.catalog_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.catalog_tab, text="Каталог")
        self.build_catalog_tab()

        if self.role_id in (1, 2):
            self.orders_tab = ttk.Frame(self.notebook)
            self.notebook.add(self.orders_tab, text="Заказы")
            self.build_orders_tab()

        self.refresh_catalog()

    def build_catalog_tab(self):
        controls = ttk.Frame(self.catalog_tab, padding=5)
        controls.pack(fill="x")

        ttk.Label(controls, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_catalog())
        ttk.Entry(controls, textvariable=self.search_var, width=25).pack(
            side="left", padx=5
        )

        ttk.Label(controls, text="Категория:").pack(side="left", padx=(10, 0))
        self.category_var = tk.StringVar(value="Все категории")
        self.category_combo = ttk.Combobox(
            controls, textvariable=self.category_var, state="readonly", width=20
        )
        self.category_combo.pack(side="left", padx=5)
        self.category_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_catalog())

        ttk.Label(controls, text="Сортировка:").pack(side="left", padx=(10, 0))
        self.sort_var = tk.StringVar(value="По возрастанию")
        sort_combo = ttk.Combobox(
            controls,
            textvariable=self.sort_var,
            values=["По возрастанию", "По убыванию"],
            state="readonly",
            width=18,
        )
        sort_combo.pack(side="left", padx=5)
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_catalog())

        cols = ("id", "category", "name", "supplier", "composition", "price", "stock")
        self.catalog_tree = ttk.Treeview(
            self.catalog_tab, columns=cols, show="headings", height=18
        )
        headers = {
            "id": "ID",
            "category": "Категория",
            "name": "Наименование",
            "supplier": "Поставщик",
            "composition": "Состав",
            "price": "Цена со скидкой",
            "stock": "Остаток",
        }
        widths = {
            "id": 40,
            "category": 120,
            "name": 180,
            "supplier": 150,
            "composition": 220,
            "price": 110,
            "stock": 70,
        }
        for c in cols:
            self.catalog_tree.heading(c, text=headers[c])
            self.catalog_tree.column(c, width=widths[c])

        self.catalog_tree.tag_configure("low_stock", background="#FFC8C8")
        self.catalog_tree.pack(fill="both", expand=True, padx=5, pady=5)
        self.catalog_tree.bind("<Double-1>", self.open_product_card)

        bottom = ttk.Frame(self.catalog_tab, padding=5)
        bottom.pack(fill="x")

        ttk.Button(bottom, text="Открыть карточку товара", command=self.open_selected_card).pack(
            side="left"
        )
        ttk.Button(bottom, text="Корзина", command=self.open_cart).pack(
            side="left", padx=5
        )

        self.load_categories()

    def load_categories(self):
        try:
            cur = self.conn.cursor()
            cur.execute("SELECT DISTINCT category FROM products ORDER BY category")
            cats = ["Все категории"] + [r[0] for r in cur.fetchall()]
            cur.close()
            self.category_combo["values"] = cats
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def refresh_catalog(self):
        if not hasattr(self, "catalog_tree"):
            return

        for i in self.catalog_tree.get_children():
            self.catalog_tree.delete(i)

        search = self.search_var.get().strip().lower()
        category = self.category_var.get()
        order = "ASC" if self.sort_var.get() == "По возрастанию" else "DESC"

        query = """
            SELECT
                p.product_id,
                p.category,
                p.name,
                p.supplier,
                p.composition,
                vd.effective_price,
                COALESCE(SUM(si.quantity), 0) AS total_stock
            FROM products p
            JOIN v_product_discount vd ON vd.product_id = p.product_id
            LEFT JOIN variants v ON v.product_id = p.product_id
            LEFT JOIN stock_items si ON si.variant_id = v.variant_id
            WHERE 1=1
        """
        params = []

        if category and category != "Все категории":
            query += " AND p.category = %s"
            params.append(category)

        if search:
            query += " AND (LOWER(p.name) LIKE %s OR LOWER(COALESCE(p.composition, '')) LIKE %s)"
            pattern = f"%{search}%"
            params.extend([pattern, pattern])

        query += f" GROUP BY p.product_id, p.category, p.name, p.supplier, p.composition, vd.effective_price"
        query += f" ORDER BY vd.effective_price {order}"

        try:
            cur = self.conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()
            cur.close()

            for row in rows:
                tags = ("low_stock",) if row[6] <= 3 else ()
                self.catalog_tree.insert(
                    "", "end", values=row, tags=tags
                )
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки каталога: {e}")

    def open_selected_card(self):
        sel = self.catalog_tree.selection()
        if not sel:
            messagebox.showinfo("Товар", "Выберите товар в таблице")
            return
        values = self.catalog_tree.item(sel[0], "values")
        self.current_product_id = values[0]
        self.show_product_card(int(values[0]))

    def open_product_card(self, event):
        sel = self.catalog_tree.selection()
        if not sel:
            return
        values = self.catalog_tree.item(sel[0], "values")
        self.current_product_id = values[0]
        self.show_product_card(int(values[0]))

    def show_product_card(self, product_id):
        try:
            cur = self.conn.cursor()
            cur.execute(
                """
                SELECT p.name, p.category, p.supplier, p.composition,
                       vd.base_price, vd.effective_price
                FROM products p
                JOIN v_product_discount vd ON vd.product_id = p.product_id
                WHERE p.product_id = %s
                """,
                (product_id,),
            )
            prod = cur.fetchone()
            if not prod:
                messagebox.showerror("Ошибка", "Товар не найден")
                return

            cur.execute(
                """
                SELECT v.variant_id, v.size_code, v.price_modifier, si.quantity
                FROM variants v
                JOIN stock_items si ON si.variant_id = v.variant_id
                WHERE v.product_id = %s
                ORDER BY v.variant_id
                """,
                (product_id,),
            )
            variants = cur.fetchall()
            cur.close()

            win = tk.Toplevel(self.root)
            win.title(f"Карточка товара: {prod[0]}")
            win.geometry("600x450")

            ttk.Label(win, text=f"Наименование: {prod[0]}", font=("Arial", 11, "bold")).pack(
                anchor="w", padx=10, pady=5
            )
            ttk.Label(win, text=f"Категория: {prod[1]}").pack(anchor="w", padx=10)
            ttk.Label(win, text=f"Поставщик: {prod[2]}").pack(anchor="w", padx=10)
            ttk.Label(win, text=f"Состав: {prod[3]}").pack(anchor="w", padx=10)
            ttk.Label(win, text=f"Базовая цена: {prod[4]}").pack(anchor="w", padx=10)
            ttk.Label(win, text=f"Цена со скидкой: {prod[5]}").pack(anchor="w", padx=10)

            ttk.Label(win, text="Выберите размер:").pack(anchor="w", padx=10, pady=(10, 0))
            self.card_variant_combo = ttk.Combobox(win, state="readonly", width=40)
            self.card_variant_combo.pack(padx=10, pady=5)

            variant_labels = []
            self.card_variants_data = variants
            discount_factor = (
                0.75 if float(prod[5]) < float(prod[4]) else 1.0
            )

            for v in variants:
                final_price = round((float(prod[4]) + float(v[2])) * discount_factor, 2)
                label = f"Размер {v[1]} | Цена: {final_price} | Остаток: {v[3]}"
                variant_labels.append(label)

            self.card_variant_combo["values"] = variant_labels

            ttk.Label(win, text="Количество:").pack(anchor="w", padx=10)
            qty_entry = ttk.Entry(win, width=10)
            qty_entry.pack(anchor="w", padx=10, pady=5)
            qty_entry.insert(0, "1")

            def add_to_cart():
                idx = self.card_variant_combo.current()
                if idx < 0:
                    messagebox.showwarning("Корзина", "Выберите размер")
                    return
                try:
                    qty = int(qty_entry.get())
                except ValueError:
                    messagebox.showerror("Ошибка", "Количество должно быть числом")
                    return
                if qty <= 0:
                    messagebox.showerror("Ошибка", "Количество должно быть > 0")
                    return

                v = self.card_variants_data[idx]
                variant_id = v[0]
                size_code = v[1]
                stock = int(v[3])
                unit_price = round((float(prod[4]) + float(v[2])) * discount_factor, 2)

                if qty > stock:
                    messagebox.showerror("Ошибка", f"На складе только {stock} шт.")
                    return

                self.cart.append(
                    {
                        "product_name": prod[0],
                        "variant_id": variant_id,
                        "size": size_code,
                        "qty": qty,
                        "price": unit_price,
                    }
                )
                messagebox.showinfo("Корзина", "Товар добавлен в корзину")
                win.destroy()

            ttk.Button(win, text="Добавить в корзину", command=add_to_cart).pack(pady=10)

        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def open_cart(self):
        win = tk.Toplevel(self.root)
        win.title("Корзина")
        win.geometry("700x400")

        cols = ("product", "size", "qty", "price", "total")
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for c, h, w in [
            ("product", "Товар", 180),
            ("size", "Размер", 70),
            ("qty", "Кол-во", 70),
            ("price", "Цена", 100),
            ("total", "Сумма", 100),
        ]:
            tree.heading(c, text=h)
            tree.column(c, width=w)
        tree.pack(fill="both", expand=True, padx=5, pady=5)

        total_sum = 0
        for item in self.cart:
            line = item["qty"] * item["price"]
            total_sum += line
            tree.insert(
                "",
                "end",
                values=(
                    item["product_name"],
                    item["size"],
                    item["qty"],
                    item["price"],
                    line,
                ),
            )

        ttk.Label(win, text=f"Итого: {total_sum:.2f}").pack(pady=5)

        def confirm():
            if not self.cart:
                messagebox.showwarning("Корзина", "Корзина пуста")
                return
            try:
                self.place_order()
                self.cart.clear()
                win.destroy()
                self.refresh_catalog()
            except Exception as e:
                messagebox.showerror("Ошибка оформления", str(e))

        ttk.Button(win, text="Подтвердить заказ", command=confirm).pack(pady=5)

    def place_order(self):
        cur = self.conn.cursor()
        old_autocommit = self.conn.autocommit
        try:
            self.conn.autocommit = False
            cur.execute(
                "INSERT INTO orders (user_id) VALUES (%s) RETURNING order_id",
                (self.user_id,),
            )
            order_id = cur.fetchone()[0]

            for item in self.cart:
                variant_id = item["variant_id"]
                qty = item["qty"]

                cur.execute(
                    "SELECT quantity FROM stock_items WHERE variant_id = %s FOR UPDATE",
                    (variant_id,),
                )
                row = cur.fetchone()
                if not row or row[0] < qty:
                    raise ValueError(
                        f"Недостаточно товара на складе для {item['product_name']} ({item['size']})"
                    )

                cur.execute(
                    "UPDATE stock_items SET quantity = quantity - %s WHERE variant_id = %s",
                    (qty, variant_id),
                )

                cur.execute(
                    """
                    INSERT INTO order_items (order_id, variant_id, quantity, unit_price)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (order_id, variant_id, qty, item["price"]),
                )

            self.conn.commit()
            messagebox.showinfo("Заказ", f"Заказ №{order_id} успешно оформлен")
        except Exception:
            self.conn.rollback()
            raise
        finally:
            self.conn.autocommit = old_autocommit
            cur.close()

    def build_orders_tab(self):
        cols = ("id", "date", "client")
        self.orders_tree = ttk.Treeview(
            self.orders_tab, columns=cols, show="headings", height=12
        )
        for c, h, w in [
            ("id", "№ заказа", 80),
            ("date", "Дата", 180),
            ("client", "Клиент", 250),
        ]:
            self.orders_tree.heading(c, text=h)
            self.orders_tree.column(c, width=w)
        self.orders_tree.pack(fill="x", padx=5, pady=5)
        self.orders_tree.bind("<<TreeviewSelect>>", self.load_order_items)

        btns = ttk.Frame(self.orders_tab)
        btns.pack(fill="x", padx=5, pady=5)

        ttk.Button(btns, text="Обновить", command=self.refresh_orders).pack(side="left")
        ttk.Button(btns, text="Удалить заказ", command=self.delete_order).pack(
            side="left", padx=5
        )

        if self.role_id == 1:
            ttk.Button(btns, text="Изменить дату заказа", command=self.edit_order_date).pack(
                side="left", padx=5
            )
            ttk.Button(btns, text="Удалить позицию", command=self.delete_order_item).pack(
                side="left", padx=5
            )

        ttk.Label(self.orders_tab, text="Состав выбранного заказа:").pack(
            anchor="w", padx=5
        )
        item_cols = ("item_id", "product", "size", "qty", "unit_price", "line_total")
        self.items_tree = ttk.Treeview(
            self.orders_tab, columns=item_cols, show="headings", height=10
        )
        for c, h, w in [
            ("item_id", "ID", 50),
            ("product", "Товар", 180),
            ("size", "Размер", 70),
            ("qty", "Кол-во", 70),
            ("unit_price", "Цена ед.", 100),
            ("line_total", "Итог", 100),
        ]:
            self.items_tree.heading(c, text=h)
            self.items_tree.column(c, width=w)
        self.items_tree.pack(fill="both", expand=True, padx=5, pady=5)

        self.refresh_orders()

    def refresh_orders(self):
        for i in self.orders_tree.get_children():
            self.orders_tree.delete(i)

        try:
            cur = self.conn.cursor()
            cur.execute(
                """
                SELECT o.order_id, o.order_date, u.full_name
                FROM orders o
                JOIN users u ON u.user_id = o.user_id
                ORDER BY o.order_id DESC
                """
            )
            for row in cur.fetchall():
                self.orders_tree.insert("", "end", values=row)
            cur.close()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def load_order_items(self, event=None):
        for i in self.items_tree.get_children():
            self.items_tree.delete(i)

        sel = self.orders_tree.selection()
        if not sel:
            return

        order_id = self.orders_tree.item(sel[0], "values")[0]
        try:
            cur = self.conn.cursor()
            cur.execute(
                """
                SELECT oi.item_id, p.name, v.size_code, oi.quantity, oi.unit_price, oi.line_total
                FROM order_items oi
                JOIN variants v ON v.variant_id = oi.variant_id
                JOIN products p ON p.product_id = v.product_id
                WHERE oi.order_id = %s
                ORDER BY oi.item_id
                """,
                (order_id,),
            )
            for row in cur.fetchall():
                self.items_tree.insert("", "end", values=row)
            cur.close()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def delete_order(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showinfo("Заказы", "Выберите заказ")
            return
        order_id = self.orders_tree.item(sel[0], "values")[0]

        if not messagebox.askyesno("Удаление", f"Удалить заказ №{order_id}?"):
            return

        try:
            cur = self.conn.cursor()
            cur.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
            self.conn.commit()
            cur.close()
            self.refresh_orders()
            for i in self.items_tree.get_children():
                self.items_tree.delete(i)
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ошибка", str(e))

    def edit_order_date(self):
        if self.role_id != 1:
            return
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showinfo("Заказы", "Выберите заказ")
            return
        order_id = self.orders_tree.item(sel[0], "values")[0]
        old_date = self.orders_tree.item(sel[0], "values")[1]

        win = tk.Toplevel(self.root)
        win.title("Изменить дату заказа")
        ttk.Label(win, text="Новая дата (ГГГГ-ММ-ДД ЧЧ:ММ:СС):").pack(padx=10, pady=5)
        entry = ttk.Entry(win, width=25)
        entry.insert(0, str(old_date))
        entry.pack(padx=10, pady=5)

        def save():
            new_date = entry.get().strip()
            try:
                datetime.strptime(new_date, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты")
                return
            try:
                cur = self.conn.cursor()
                cur.execute(
                    "UPDATE orders SET order_date = %s WHERE order_id = %s",
                    (new_date, order_id),
                )
                self.conn.commit()
                cur.close()
                win.destroy()
                self.refresh_orders()
            except Exception as e:
                self.conn.rollback()
                messagebox.showerror("Ошибка", str(e))

        ttk.Button(win, text="Сохранить", command=save).pack(pady=10)

    def delete_order_item(self):
        if self.role_id != 1:
            return
        sel = self.items_tree.selection()
        if not sel:
            messagebox.showinfo("Заказ", "Выберите позицию в составе заказа")
            return
        item_id = self.items_tree.item(sel[0], "values")[0]

        if not messagebox.askyesno("Удаление", "Удалить позицию из заказа?"):
            return

        try:
            cur = self.conn.cursor()
            cur.execute("DELETE FROM order_items WHERE item_id = %s", (item_id,))
            self.conn.commit()
            cur.close()
            self.load_order_items()
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Ошибка", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = FloraApp(root)
    root.mainloop()