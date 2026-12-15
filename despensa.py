import flet as ft
import gspread
from google.oauth2.service_account import Credentials

# --- CONFIGURACIÓN DE CONEXIÓN ---
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = Credentials.from_service_account_file('credenciales.json', scopes=scope)
client = gspread.authorize(creds)
sheet = client.open("bd_despensa").sheet1

# --- FUNCIONES DE DATOS (Alineadas a 5 columnas: A-E) ---
def obtener_inventario():
    try:
        all_values = sheet.get_all_values()
        if len(all_values) < 2:
            return []
        
        # Encabezados reales de tu hoja (A-E)
        headers = ["Producto", "Cantidad", "Categoria", "U_M", "Precio"]
        records = []
        
        for row in all_values[1:]:
            # Asegurar 5 columnas
            row_padded = (row[:5] + [""] * 5)[:5]
            # Ignorar filas completamente vacías
            if not any(str(c).strip() for c in row_padded):
                continue
            records.append(dict(zip(headers, row_padded)))

        # Eliminar filas exactamente duplicadas
        vistos = set()
        records_unicos = []
        for r in records:
            clave = tuple(r.items())
            if clave not in vistos:
                vistos.add(clave)
                records_unicos.append(r)
        return records_unicos

    except Exception as e:
        print(f"Error al leer: {e}")
        return []

def agregar_a_sheets(producto, cantidad, categoria, U_M, precio):
    try:
        # 5 columnas exactas: Producto, Cantidad, Categoria, U_M, Precio
        sheet.append_row([producto, cantidad, categoria, U_M, precio])
        return True
    except Exception as e:
        print(f"Error al guardar: {e}")
        return False

def actualizar_en_sheets(fila_idx, producto, cantidad, categoria, U_M, precio):
    try:
        # +2: fila 1 son encabezados, y gspread empieza en 1
        fila_real = fila_idx + 2
        # Actualizamos A:E (5 columnas)
        sheet.update(f"A{fila_real}:E{fila_real}", [[producto, cantidad, categoria, U_M, precio]])
        return True
    except Exception as e:
        print(f"Error al actualizar: {e}")
        return False

# --- INTERFAZ GRÁFICA ---
def main(page: ft.Page):
    page.title = "Despensa Inteligente"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO
    page.window.width = 1100
    page.window.height = 800

    datos_completos = []

    # Campos del formulario
    txt_producto = ft.TextField(label="Producto", col={"xs": 12, "sm": 6, "md": 4})
    txt_cantidad = ft.TextField(label="Cantidad", col={"xs": 6, "sm": 3, "md": 2})
    txt_categoria = ft.TextField(label="Categoría", col={"xs": 6, "sm": 3, "md": 2})
    txt_U_M = ft.Dropdown(
        label="U_M",
        col={"xs": 6, "sm": 3, "md": 2},
        options=[
            ft.dropdown.Option("Unidad"),
            ft.dropdown.Option("Ltr"),
            ft.dropdown.Option("Kg"),
            ft.dropdown.Option("Lb"),
            ft.dropdown.Option("Caja"),
            ft.dropdown.Option("Paq"),
        ],
    )
    txt_precio = ft.TextField(label="Precio", col={"xs": 6, "sm": 3, "md": 2})

    # Filtros
    filtro_producto = ft.TextField(
        label="Buscar producto...", prefix_icon=ft.Icons.SEARCH, width=250,
        on_change=lambda e: actualizar_tabla()
    )
    filtro_categoria = ft.Dropdown(
        label="Filtrar por Categoría", width=200, options=[],
        on_change=lambda e: actualizar_tabla()
    )

    # Tabla
    tabla = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Producto", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Cant.", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Categoría", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("U_M", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Precio", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Acciones", weight=ft.FontWeight.BOLD)),
        ],
        rows=[],
        width=1000,
    )

    # Editor
    def abrir_editor(fila_idx, fila_datos):
        edit_prod = ft.TextField(label="Producto", value=str(fila_datos.get("Producto", "")))
        edit_cant = ft.TextField(label="Cantidad", value=str(fila_datos.get("Cantidad", "")))
        edit_cat = ft.TextField(label="Categoría", value=str(fila_datos.get("Categoria", "")))
        edit_U_M = ft.Dropdown(
            label="U_M",
            value=str(fila_datos.get("U_M", "")),
            options=[
                ft.dropdown.Option("Unidad"),
                ft.dropdown.Option("Ltr"),
                ft.dropdown.Option("Kg"),
                ft.dropdown.Option("Lb"),
                ft.dropdown.Option("Caja"),
                ft.dropdown.Option("Paq"),
            ],
        )
        edit_p_act = ft.TextField(label="Precio", value=str(fila_datos.get("Precio", "")))

        def guardar_edicion(e):
            nonlocal datos_completos
            exito = actualizar_en_sheets(
                fila_idx,
                edit_prod.value,
                edit_cant.value,
                edit_cat.value,
                edit_U_M.value or "",
                edit_p_act.value
            )
            if exito:
                dialog.open = False
                datos_completos = []
                actualizar_tabla()
                page.open(ft.SnackBar(ft.Text("Producto actualizado"), bgcolor=ft.Colors.GREEN))
            else:
                page.open(ft.SnackBar(ft.Text("Error al actualizar"), bgcolor=ft.Colors.RED))

        dialog = ft.AlertDialog(
            title=ft.Text("Editar Producto", color=ft.Colors.BLUE),
            content=ft.Column([
                edit_prod, edit_cant, edit_cat, edit_U_M, edit_p_act
            ], height=300, width=350, scroll=ft.ScrollMode.ADAPTIVE),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: setattr(dialog, "open", False) or page.update(),
                    style=ft.ButtonStyle(color=ft.Colors.RED),
                ),
                ft.ElevatedButton("Guardar Cambios", color=ft.Colors.GREEN, on_click=guardar_edicion)
            ]
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    # Actualizar tabla
    def actualizar_tabla(e=None):
        nonlocal datos_completos
        tabla.rows.clear()
        datos_completos = obtener_inventario()

        print("DEBUG filas recibidas:", len(datos_completos))
        for i, fila in enumerate(datos_completos):
            print(i, fila)

        categorias = list(set(
            str(fila.get("Categoria", "")).strip()
            for fila in datos_completos
            if str(fila.get("Categoria", "")).strip()
        ))
        filtro_categoria.options = [ft.dropdown.Option(cat) for cat in sorted(categorias)]

        texto_busqueda = filtro_producto.value.lower() if filtro_producto.value else ""
        categoria_seleccionada = filtro_categoria.value

        for idx, fila in enumerate(datos_completos):
            prod_nombre = str(fila.get("Producto", "")).lower()
            prod_categoria = str(fila.get("Categoria", ""))
            prod_U_M = str(fila.get("U_M", ""))
            precio = str(fila.get("Precio", ""))
            cantidad = str(fila.get("Cantidad", ""))

            cumple_producto = texto_busqueda in prod_nombre
            cumple_categoria = (not categoria_seleccionada) or (prod_categoria == categoria_seleccionada)

            if cumple_producto and cumple_categoria:
                try:
                    es_bajo = float(cantidad) <= 1.0
                except ValueError:
                    es_bajo = False

                texto_cantidad = ft.Text(
                    cantidad,
                    color=ft.Colors.RED if es_bajo else ft.Colors.BLACK,
                    weight=ft.FontWeight.BOLD if es_bajo else ft.FontWeight.NORMAL
                )

                btn_editar = ft.IconButton(
                    icon=ft.Icons.EDIT,
                    tooltip="Editar producto",
                    on_click=lambda e, i=idx, f=fila: abrir_editor(i, f)
                )

                tabla.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(fila.get("Producto", "")))),
                            ft.DataCell(texto_cantidad),
                            ft.DataCell(ft.Text(prod_categoria)),
                            ft.DataCell(ft.Text(prod_U_M)),
                            ft.DataCell(ft.Text(precio)),
                            ft.DataCell(btn_editar),
                        ]
                    )
                )

        page.update()


    # Guardar producto nuevo
    def guardar_producto(e):
            nonlocal datos_completos
            if not txt_producto.value or not txt_cantidad.value:
                page.open(ft.SnackBar(ft.Text("¡El producto y la cantidad son obligatorios!"), bgcolor=ft.Colors.RED))
                return

            # --- VALIDACIÓN ANTIDUPLICADOS ---
            nombre_nuevo = txt_producto.value.strip().lower()
            # Recargamos los datos actuales de Google para estar 100% seguros
            datos_actuales = obtener_inventario()
            for fila in datos_actuales:
                if str(fila.get("Producto", "")).strip().lower() == nombre_nuevo:
                    page.open(ft.SnackBar(
                        ft.Text(f"⚠️ El producto '{txt_producto.value}' ya existe. Usa el lápiz para editarlo."),
                        bgcolor=ft.Colors.ORANGE
                    ))
                    return
            # ---------------------------------

            # Deshabilitamos el botón mientras guarda para evitar doble clic
            btn_guardar.disabled = True
            page.update()

            exito = agregar_a_sheets(
                txt_producto.value, txt_cantidad.value, txt_categoria.value,
                txt_U_M.value or "", txt_precio.value
            )

            btn_guardar.disabled = False

            if exito:
                nombre_guardado = txt_producto.value
                txt_producto.value = ""
                txt_cantidad.value = ""
                txt_categoria.value = ""
                txt_U_M.value = None
                txt_precio.value = ""

                filtro_producto.value = ""
                filtro_categoria.value = None

                actualizar_tabla()
                page.open(ft.SnackBar(ft.Text(f"¡{nombre_guardado} guardado!"), bgcolor=ft.Colors.GREEN))
            else:
                actualizar_tabla()
                page.open(ft.SnackBar(ft.Text("Hubo un error al guardar"), bgcolor=ft.Colors.RED))

    def limpiar_filtros(e):
        filtro_producto.value = ""
        filtro_categoria.value = None
        actualizar_tabla()

    btn_guardar = ft.ElevatedButton(
        text="Guardar Producto", icon=ft.Icons.SAVE, on_click=guardar_producto,
        style=ft.ButtonStyle(color=ft.Colors.WHITE, bgcolor=ft.Colors.BLUE)
    )

    btn_limpiar = ft.TextButton(
        text="Limpiar Filtros", icon=ft.Icons.CLEAR, on_click=limpiar_filtros,
        style=ft.ButtonStyle(color=ft.Colors.RED)
    )

    formulario = ft.Container(
        content=ft.Column([
            ft.Text("Agregar Nuevo Producto", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE),
            ft.ResponsiveRow([
                txt_producto,
                txt_cantidad,
                txt_categoria,
                txt_U_M,
                txt_precio,
            ], spacing=10, run_spacing=10),
            btn_guardar
        ]),
        padding=20, bgcolor=ft.Colors.BLUE_50, border_radius=10,
        margin=ft.Margin(bottom=20, left=0, right=0, top=0)
    )

    contenedor_tabla = ft.Container(
        content=ft.Column([
            ft.ResponsiveRow([filtro_producto, filtro_categoria, btn_limpiar], spacing=10, run_spacing=10),
            ft.Column(
                [tabla],
                scroll=ft.ScrollMode.AUTO,
                expand=True
            )
        ], expand=True),
        padding=15, bgcolor=ft.Colors.WHITE, border_radius=10,
        border=ft.border.all(1, ft.Colors.GREY_300),
        expand=True
    )

    page.add(
        ft.Text("📦 Despensa Inteligente", size=30, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY),
        ft.Divider(),
        formulario,
        ft.Text("Inventario Actual", size=20, weight=ft.FontWeight.BOLD),
        contenedor_tabla
    )

    actualizar_tabla()

ft.app(target=main)