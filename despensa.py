import flet as ft
import gspread
from google.oauth2.service_account import Credentials

# --- CONFIGURACIÓN DE CONEXIÓN ---
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = Credentials.from_service_account_file('credenciales.json', scopes=scope)
client = gspread.authorize(creds)
sheet = client.open("bd_despensa").sheet1

# --- FUNCIONES DE DATOS ---
def obtener_inventario():
    try:
        return sheet.get_all_records()
    except Exception as e:
        print(f"Error al leer: {e}")
        return []

def agregar_a_sheets(producto, cantidad, categoria, U_M, precio):
    try:
        sheet.append_row([producto, cantidad, categoria, U_M, "", precio])
        return True
    except Exception as e:
        print(f"Error al guardar: {e}")
        return False

# NUEVA FUNCIÓN: Actualizar una fila en Google Sheets
def actualizar_en_sheets(fila_idx, producto, cantidad, categoria, U_M, precio):
    try:
        fila_real = fila_idx + 2 
        sheet.update(f"A{fila_real}:F{fila_real}", [[producto, cantidad, categoria, U_M, precio]])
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

    # Variables del formulario de agregar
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
        ],)
    txt_precio = ft.TextField(label="Precio", col={"xs": 6, "sm": 3, "md": 2})

    # Variables para los filtros
    filtro_producto = ft.TextField(
        label="Buscar producto...", prefix_icon=ft.Icons.SEARCH, width=250,
        on_change=lambda e: actualizar_tabla()
    )
    filtro_categoria = ft.Dropdown(
        label="Filtrar por Categoría", width=200, options=[],
        on_change=lambda e: actualizar_tabla()
    )

    # Tabla (DataTable) con boton editar de lápiz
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

    # Función para abrir la ventana de edición
    def abrir_editor(fila_idx, fila_datos):
        # Campos para el diálogo
        edit_prod = ft.TextField(label="Producto", value=str(fila_datos.get("Producto", "")))
        edit_cant = ft.TextField(label="Cantidad", value=str(fila_datos.get("Cantidad", "")))
        edit_cat = ft.TextField(label="Categoría", value=str(fila_datos.get("Categoría", "")))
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
        ],)
        edit_p_act = ft.TextField(label="Precio", value=str(fila_datos.get("Precio", "")))

        def guardar_edicion(e):
            nonlocal datos_completos
            # Actualizamos en Google Sheets
            exito = actualizar_en_sheets(
            fila_idx, edit_prod.value, edit_cant.value, edit_cat.value,
            edit_U_M.value or "", edit_p_act.value
            )
            if exito:
                dialog.open = False
                datos_completos = [] # Forzar recarga de datos
                actualizar_tabla()
                page.open(ft.SnackBar(ft.Text("Producto actualizado"), bgcolor=ft.Colors.GREEN))
            else:
                page.open(ft.SnackBar(ft.Text("Error al actualizar"), bgcolor=ft.Colors.RED))

        # Crear el diálogo (Modal)
        dialog = ft.AlertDialog(
            title=ft.Text("Editar Producto", color=ft.Colors.BLUE),
            content=ft.Column([
                edit_prod, edit_cant, edit_cat, edit_U_M, edit_p_act
            ], height=300, width=350, scroll=ft.ScrollMode.ADAPTIVE),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: setattr(dialog, "open", False) or page.update(),
                style=ft.ButtonStyle(color=ft.Colors.RED,)),
                ft.ElevatedButton("Guardar Cambios", color=ft.Colors.GREEN, on_click=guardar_edicion)
            ]
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    # Función para actualizar la tabla
    def actualizar_tabla(e=None):
        nonlocal datos_completos
        if not datos_completos:
            datos_completos = obtener_inventario()
            categorias = list(set([str(fila.get("Categoría", "")) for fila in datos_completos if fila.get("Categoría")]))
            filtro_categoria.options = [ft.dropdown.Option(cat) for cat in sorted(categorias)]

        texto_busqueda = filtro_producto.value.lower() if filtro_producto.value else ""
        categoria_seleccionada = filtro_categoria.value

        tabla.rows.clear()
        
        for idx, fila in enumerate(datos_completos):
            prod_nombre = str(fila.get("Producto", "")).lower()
            prod_categoria = str(fila.get("Categoría", ""))
            prod_U_M = str(fila.get("U_M", ""))
            precio = str(fila.get("Precio", ""))
            cantidad = str(fila.get("Cantidad", ""))

            cumple_producto = texto_busqueda in prod_nombre
            cumple_categoria = (not categoria_seleccionada) or (prod_categoria == categoria_seleccionada)

            if cumple_producto and cumple_categoria:
                # LÓGICA DE ALARMA: Si la cantidad es un número y es <= 1, se pone rojo
                try:
                    es_bajo = float(cantidad) <= 1.0
                except ValueError:
                    es_bajo = False

                texto_cantidad = ft.Text(
                    cantidad, 
                    color=ft.Colors.RED if es_bajo else ft.Colors.BLACK,
                    weight=ft.FontWeight.BOLD if es_bajo else ft.FontWeight.NORMAL
                )

                # Botón de editar (Lápiz)
                btn_editar = ft.IconButton(
                    icon=ft.Icons.EDIT, 
                    tooltip="Editar producto",
                    on_click=lambda e, i=idx, f=fila: abrir_editor(i, f)
                )

                tabla.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(fila.get("Producto", "")))),
                            ft.DataCell(texto_cantidad), # Aplicamos el color de alarma
                            ft.DataCell(ft.Text(prod_categoria)),
                            ft.DataCell(ft.Text(prod_U_M)),
                            ft.DataCell(ft.Text(precio)),
                            ft.DataCell(btn_editar), # Botón de editar
                        ]
                    )
                )
        page.update()

    # Función al presionar el botón "Guardar" (Formulario principal)
    def guardar_producto(e):
        nonlocal datos_completos
        if not txt_producto.value or not txt_cantidad.value:
            page.open(ft.SnackBar(ft.Text("¡El producto y la cantidad son obligatorios!"), bgcolor=ft.Colors.RED))
            return
        
        exito = agregar_a_sheets(txt_producto.value, txt_cantidad.value, txt_categoria.value, txt_U_M.value, txt_precio.value)
        
        if exito:
            nombre_guardado = txt_producto.value
            txt_producto.value = ""
            txt_cantidad.value = ""
            txt_categoria.value = ""
            txt_U_M.value = None
            txt_precio.value = ""
            
            datos_completos = [] 
            filtro_producto.value = ""
            filtro_categoria.value = None
            
            actualizar_tabla()
            page.open(ft.SnackBar(ft.Text(f"¡{nombre_guardado} guardado!"), bgcolor=ft.Colors.GREEN))
        else:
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