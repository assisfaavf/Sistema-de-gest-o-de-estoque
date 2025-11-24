import flet as ft
import pandas as pd
from datetime import datetime
from ..models.database import get_connection

class PurchasesSalesView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.products = []
        self.selected_products = {}  # {product_id: quantity}
        
        # UI Components
        # UI Components
        # Transaction type removed, defaulting to 'sale'
        self.date_picker = ft.TextField(label="Data (DD/MM/YYYY)", value=datetime.now().strftime("%d/%m/%Y"))
        self.payment_method = ft.Dropdown(
            label="Método de Pagamento",
            options=[
                ft.dropdown.Option("Dinheiro"),
                ft.dropdown.Option("Cartão de Crédito"),
                ft.dropdown.Option("Cartão de Débito"),
                ft.dropdown.Option("Pix"),
                ft.dropdown.Option("Boleto"),
            ],
            value="Dinheiro"
        )
        self.entity_field = ft.TextField(label="Cliente")
        
        self.product_list_view = ft.ListView(expand=True, spacing=10)
        self.transaction_log_view = ft.ListView(expand=True, spacing=10)

    def build(self):
        self.page.controls.clear()
        self.page.appbar = ft.AppBar(
            title=ft.Text('Vendas', size=24, weight="bold"),
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: self._go_back())
        )

        self._load_products()
        self._load_transactions()

        self.page.add(
            ft.Tabs(
                selected_index=0,
                animation_duration=300,
                tabs=[
                    ft.Tab(
                        text="Nova Transação",
                        content=ft.Column([
                            ft.Row([
                                self.date_picker,
                                self.payment_method,
                            ]),
                            self.entity_field,
                            ft.Divider(),
                            ft.Text("Selecione os Produtos:", size=18, weight="bold"),
                            self.product_list_view,
                            ft.ElevatedButton("Registrar Transação", on_click=self._register_transaction),
                        ], expand=True)
                    ),
                    ft.Tab(
                        text="Histórico",
                        content=ft.Column([
                            ft.Row([
                                ft.Text("Histórico de Transações", size=20, weight="bold"),
                                ft.ElevatedButton("Exportar para Excel", on_click=self._export_excel)
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            self.transaction_log_view
                        ], expand=True)
                    ),
                ],
                expand=True
            )
        )
        self.page.update()



    def _load_products(self):
        self.product_list_view.controls.clear()
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, unit, price, quantidade FROM produtos")
            self.products = cursor.fetchall()

        for prod in self.products:
            pid, name, unit, price, qty = prod
            
            # Create a row for each product with a checkbox and quantity input
            qty_input = ft.TextField(label="Qtd", width=100, value="1", disabled=True)
            checkbox = ft.Checkbox(
                label=f"{name} ({unit}) - R${price:.2f} (Estoque: {qty})",
                value=False,
                on_change=lambda e, p=pid, q=qty_input: self._toggle_product(e, p, q)
            )
            
            self.product_list_view.controls.append(
                ft.Row([checkbox, qty_input])
            )

    def _toggle_product(self, e, product_id, qty_input):
        qty_input.disabled = not e.control.value
        if e.control.value:
            self.selected_products[product_id] = qty_input
        else:
            if product_id in self.selected_products:
                del self.selected_products[product_id]
        if e.control.value:
            self.selected_products[product_id] = qty_input
        else:
            if product_id in self.selected_products:
                del self.selected_products[product_id]
        self.page.update()

    def _register_transaction(self, e):
        if not self.selected_products:
            self.page.snack_bar = ft.SnackBar(ft.Text("Selecione pelo menos um produto!"))
            self.page.snack_bar.open = True
            self.page.update()
            return

        t_type = "sale"
        date = self.date_picker.value
        payment = self.payment_method.value
        entity = self.entity_field.value
        
        if not entity:
             self.page.snack_bar = ft.SnackBar(ft.Text("Preencha o Cliente!"))
             self.page.snack_bar.open = True
             self.page.update()
             return

        total_amount = 0
        items_to_insert = []

        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                
                # Calculate total and validate stock
                for pid, qty_field in self.selected_products.items():
                    try:
                        qty = int(qty_field.value)
                        if qty <= 0: raise ValueError
                    except:
                        self.page.snack_bar = ft.SnackBar(ft.Text(f"Quantidade inválida para o produto ID {pid}"))
                        self.page.snack_bar.open = True
                        self.page.update()
                        return

                    # Get current price and stock
                    cursor.execute("SELECT price, quantidade FROM produtos WHERE id=?", (pid,))
                    # Wait, the column name in database.py is 'quantidade' but in my query above I used 'quantity' which might be wrong if I didn't check database.py carefully.
                    # Checking database.py: `quantidade INTEGER NOT NULL`
                    # So I should use `quantidade`
                    
                    # Let me correct the query in the code below
                    pass

        except Exception as ex:
             print(ex)

        # Re-writing the logic with correct column names
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                
                for pid, qty_field in self.selected_products.items():
                    qty = int(qty_field.value)
                    
                    cursor.execute("SELECT price, quantidade FROM produtos WHERE id=?", (pid,))
                    row = cursor.fetchone()
                    if not row: continue
                    
                    price, current_stock = row
                    
                    if t_type == "sale" and current_stock < qty:
                        self.page.snack_bar = ft.SnackBar(ft.Text(f"Estoque insuficiente para o produto ID {pid}"))
                        self.page.snack_bar.open = True
                        self.page.update()
                        return
                    
                    total_amount += price * qty
                    items_to_insert.append((pid, qty, price))

                # Insert Transaction
                cursor.execute(
                    "INSERT INTO transactions (type, date, payment_method, entity, total_amount) VALUES (?, ?, ?, ?, ?)",
                    (t_type, date, payment, entity, total_amount)
                )
                transaction_id = cursor.lastrowid
                
                # Insert Items and Update Stock
                for pid, qty, price in items_to_insert:
                    cursor.execute(
                        "INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                        (transaction_id, pid, qty, price)
                    )
                    
                    cursor.execute("UPDATE produtos SET quantidade = quantidade - ? WHERE id = ?", (qty, pid))
                
                conn.commit()
                
                self.page.snack_bar = ft.SnackBar(ft.Text("Transação registrada com sucesso!"))
                self.page.snack_bar.open = True
                self._load_products() # Refresh list
                self._load_transactions() # Refresh log
                self.selected_products.clear()
                self.entity_field.value = ""
                self.page.update()

        except Exception as ex:
            print(f"Erro: {ex}")
            self.page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao registrar: {ex}"))
            self.page.snack_bar.open = True
            self.page.update()

    def _load_transactions(self):
        self.transaction_log_view.controls.clear()
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, type, date, entity, total_amount, payment_method FROM transactions ORDER BY id DESC")
            transactions = cursor.fetchall()
            
            for trans in transactions:
                t_id, t_type, t_date, t_entity, t_total, t_payment = trans
                
                # Fetch items for this transaction
                cursor.execute("""
                    SELECT p.name, ti.quantity, ti.unit_price 
                    FROM transaction_items ti 
                    JOIN produtos p ON ti.product_id = p.id 
                    WHERE ti.transaction_id = ?
                """, (t_id,))
                items = cursor.fetchall()
                
                # Create items table
                items_rows = []
                for item in items:
                    i_name, i_qty, i_price = item
                    items_rows.append(
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text(i_name)),
                            ft.DataCell(ft.Text(str(i_qty))),
                            ft.DataCell(ft.Text(f"R${i_price:.2f}")),
                            ft.DataCell(ft.Text(f"R${i_qty * i_price:.2f}")),
                        ])
                    )
                
                items_table = ft.DataTable(
                    columns=[
                        ft.DataColumn(ft.Text("Produto")),
                        ft.DataColumn(ft.Text("Qtd")),
                        ft.DataColumn(ft.Text("Unit.")),
                        ft.DataColumn(ft.Text("Subtotal")),
                    ],
                    rows=items_rows
                )
                
                # Create ExpansionTile
                tile = ft.ExpansionTile(
                    title=ft.Text(f"{t_date} - {t_type.upper()} - {t_entity}"),
                    subtitle=ft.Text(f"Total: R${t_total:.2f} | Pagamento: {t_payment}"),
                    controls=[
                        ft.Container(
                            content=items_table,
                            padding=10,
                            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)
                        )
                    ]
                )
                
                self.transaction_log_view.controls.append(tile)
        
    def _export_excel(self, e):
        try:
            with get_connection() as conn:
                query = """
                SELECT t.id, t.type, t.date, t.entity, t.payment_method, t.total_amount, 
                       p.name as product, ti.quantity, ti.unit_price
                FROM transactions t
                JOIN transaction_items ti ON t.id = ti.transaction_id
                JOIN produtos p ON ti.product_id = p.id
                """
                df = pd.read_sql_query(query, conn)
                
                filename = f"transacoes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                df.to_excel(filename, index=False)
                
                self.page.snack_bar = ft.SnackBar(ft.Text(f"Exportado para {filename}"))
                self.page.snack_bar.open = True
                self.page.update()
        except Exception as ex:
            print(f"Erro export: {ex}")
            self.page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao exportar: {ex}"))
            self.page.snack_bar.open = True
            self.page.update()

    def _go_back(self):
        self.page.controls.clear()
        self.page.update()
        from app.views.home_view import homeView
        home = homeView(self.page)
        home.build()
