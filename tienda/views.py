import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Sum
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth import get_user_model
from django.utils.text import slugify

from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from .models import Producto, Categoria, Pedido, DetallePedido, TicketSoporte

def home(request, categoria_slug=None):
    categorias = Categoria.objects.all()
    categoria_seleccionada = None
    productos = Producto.objects.filter(disponible=True)

    query = request.GET.get('q', '').strip()
    
    if categoria_slug:
        categoria_seleccionada = get_object_or_404(Categoria, slug=categoria_slug)
        productos = productos.filter(categoria=categoria_seleccionada)

    if query:
        productos = productos.filter(
            Q(nombre__icontains=query) | Q(descripcion__icontains=query)
        )

    context = {
        'productos': productos,
        'categorias': categorias,
        'categoria_seleccionada': categoria_seleccionada,
        'query': query
    }
    return render(request, 'home.html', context)

def carrito(request):
    carrito_session = request.session.get('carrito', {})
    carrito_items = []
    total_general = 0
    cantidad_total = 0

    for producto_id, cantidad in carrito_session.items():
        try:
            producto = Producto.objects.get(id=producto_id)
            subtotal = producto.precio * cantidad
            total_general += subtotal
            cantidad_total += cantidad

            carrito_items.append({
                'producto': producto,
                'cantidad': cantidad,
                'subtotal': subtotal
            })
        except Producto.DoesNotExist:
            continue

    context = {
        'carrito_items': carrito_items,
        'total_general': total_general,
        'cantidad_total': cantidad_total
    }
    return render(request, 'carrito.html', context)

def agregar_producto(request, producto_id):
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    carrito_session = request.session.get('carrito', {})
    str_id = str(producto_id)

    try:
        producto = get_object_or_404(Producto, id=producto_id)

        carrito_session[str_id] = carrito_session.get(str_id, 0) + 1
        request.session['carrito'] = carrito_session
        request.session.modified = True

        cantidad_total = sum(carrito_session.values())

        if is_ajax:
            return JsonResponse({
                'success': True,
                'message': f'{producto.nombre} se agregó al carrito.',
                'total_items': cantidad_total
            })

        messages.success(request, f'{producto.nombre} se agregó al carrito.')
        return redirect('home')
    
    except Exception as e:
        if is_ajax:
            return JsonResponse({
                'success': False,
                'message': 'Error al agregar el producto al carrito.'   
            }, status=400)

        messages.error(request, 'Error al agregar el producto al carrito.')
    return redirect('home')

def eliminar_producto(request, producto_id):
    carrito_session = request.session.get('carrito', {})
    str_id = str(producto_id)

    if str_id in carrito_session:
        del carrito_session[str_id]
        request.session['carrito'] = carrito_session
        request.session.modified = True
        messages.success(request, 'Producto eliminado del carrito.')

    return redirect('carrito')

def vaciar_carrito(request):
    if 'carrito' in request.session:
        del request.session['carrito']
        request.session.modified = True
        messages.success(request, 'Carrito vaciado correctamente.')

    return redirect('carrito')

@login_required(login_url='login')
def checkout(request):
    carrito_session = request.session.get('carrito', {})

    if not carrito_session:
        messages.error(request, 'Tu Carrito esta Vacio. Agrega Proceder al Checkout.')
        return redirect('home')

    carrito_items = []
    total_general = 0

    for producto_id, cantidad in carrito_session.items():
        try:
            producto = Producto.objects.get(id=producto_id)
            subtotal = producto.precio * cantidad
            total_general += subtotal
            carrito_items.append({
                'producto': producto,
                'cantidad': cantidad,
                'subtotal': subtotal
            })
        except Producto.DoesNotExist:
            continue

    if request.method == 'POST':

        for item in carrito_items:
            prod = item['producto']
            cant = item['cantidad']
            if prod.stock < cant:
                messages.error(request, f'No hay suficiente stock para {prod.nombre}. Stock disponible: {prod.stock}.')
                return redirect('carrito')
            
        nombre_receptor = request.POST.get('nombre_receptor')
        direccion_envio = request.POST.get('direccion_envio')
        telefono = request.POST.get('telefono')
        metodo_pago = request.POST.get('metodo_pago')

        banco_emisor = request.POST.get('banco_emisor', '')
        referencia_pago = request.POST.get('referencia_pago', '')

        comprobante_pago = request.FILES.get('comprobante_pago')

        pedido = Pedido.objects.create(
            usuario=request.user,
            total=total_general,
            nombre_receptor=nombre_receptor,
            direccion_envio=direccion_envio,
            telefono=telefono,
            metodo_pago=metodo_pago,
            comprobante_pago=comprobante_pago,
            estatus='Pendiente'
        )

        for item in carrito_items:
            prod = item['producto']
            cant = item['cantidad']

            DetallePedido.objects.create(
                pedido=pedido,
                producto=prod,
                cantidad=cant,
                precio_unitario=prod.precio
            )

            if prod.stock >= cant:
                prod.stock -= cant
                prod.save()

        if 'carrito' in request.session:
            del request.session['carrito']
            request.session.modified = True

        messages.success(request, 'Pedido realizado con éxito. Gracias por tu compra.')
        return redirect('pedido_confirmado', pedido_id=pedido.id)

    context = {
        'carrito_items': carrito_items,
        'total_general': total_general
    }
    return render(request, 'checkout.html', context)



@login_required(login_url='login')
def pedido_confirmado(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user)
    return render(request, 'pedido_confirmado.html', {'pedido': pedido})

def login_view(request):
    if request.method == 'POST':
        user_input = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        try:
            if '@' in user_input:
                UserModel = get_user_model()
                user = UserModel.objects.get(email=user_input)
                username = user.username
            else:
                username = user_input
        except User.DoesNotExist:
            username = user_input

        user = authenticate(request, username=username, password=password)

        if user is not None:
            auth_login(request, user)

            if user.is_staff or user.is_superuser:
                return redirect('dashboard_admin')

            carrito_session = request.session.get('carrito', {})
            if carrito_session:
                return redirect('carrito')

            return redirect('home')
        else:
            messages.error(request, 'Nombre de usuario o contraseña incorrectos.')
            return redirect('login')

    return render(request, 'login.html')

def registro_view(request):
    User = get_user_model()
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').lower().strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')

        if password != password_confirm:
            messages.error(request, 'Las contraseñas no coinciden.')
            return render(request, 'login.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya está en uso.')
            return render(request, 'login.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'El correo electrónico ya está en uso.')
            return render(request, 'login.html')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )

        auth_login(request, user)
        messages.success(request, '¡Cuenta creada exitosamente! Bienvenido a Multicolor.')
        return redirect('home')

    return render(request, 'login.html')

def logout_view(request):
    auth_logout(request)
    messages.success(request, 'Has cerrado sesión exitosamente.')
    return redirect('home')


# --- 6. DASHBOARD DE ADMINISTRACIÓN Y SOPORTE (Única versión limpia) ---

def es_admin(user):
    return user.is_staff or user.is_superuser

@user_passes_test(es_admin, login_url='login')
def dashboard_admin(request):
    pedidos = Pedido.objects.all().order_by('-fecha')
    productos = Producto.objects.all()
    categorias = Categoria.objects.all()
    tickets = TicketSoporte.objects.all().order_by('-fecha_creacion')
    total_ventas = Pedido.objects.filter(estatus='Entregado').aggregate(Sum('total'))['total__sum'] or 0
    pedidos_pendientes = Pedido.objects.filter(estatus='Pendiente').count()
    total_productos = Producto.objects.count()

    context = {
        'pedidos': pedidos,
        'productos': productos,
        'categorias': categorias,
        'tickets': tickets,
        'total_ventas': total_ventas,
        'pedidos_pendientes': pedidos_pendientes,
        'total_productos': total_productos
    }
    return render(request, 'admin/dashboard.html', context)

@user_passes_test(es_admin, login_url='login')
def cambiar_estatus_pedido(request, pedido_id):
    if request.method == 'POST':
        pedido = get_object_or_404(Pedido, id=pedido_id)
        nuevo_estatus = request.POST.get('estatus')
        
        if nuevo_estatus in dict(Pedido.ESTATUS_CHOICES):
            # 1. Si el pedido pasa a Cancelado y antes NO estaba cancelado, devolvemos el stock
            if nuevo_estatus == 'Cancelado' and pedido.estatus != 'Cancelado':
                for detalle in pedido.detalles.all():
                    producto = detalle.producto
                    producto.stock += detalle.cantidad
                    producto.save()
            
            # 2. (Opcional) Si por error estaba cancelado y lo reactivan, volvemos a descontar el stock
            elif pedido.estatus == 'Cancelado' and nuevo_estatus != 'Cancelado':
                for detalle in pedido.detalles.all():
                    producto = detalle.producto
                    if producto.stock >= detalle.cantidad:
                        producto.stock -= detalle.cantidad
                        producto.save()

            # 3. Guardamos el nuevo estatus
            pedido.estatus = nuevo_estatus
            pedido.save()
            messages.success(request, f'Estatus del pedido #{pedido.id} actualizado a "{nuevo_estatus}".')
            
    return redirect('dashboard_admin')

@user_passes_test(es_admin, login_url='login')
def guardar_producto_admin(request):
    if request.method == 'POST':
        prod_id = request.POST.get('editProdId')
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        categoria_id = request.POST.get('categoria')
        precio = request.POST.get('precio')
        stock = request.POST.get('stock')
        imagen = request.FILES.get('imagen')

        categoria = get_object_or_404(Categoria, id=categoria_id)

        if prod_id:
            prod = get_object_or_404(Producto, id=prod_id)
            prod.nombre = nombre
            prod.descripcion = descripcion
            prod.categoria = categoria
            prod.precio = precio
            prod.stock = stock
            if imagen:
                prod.imagen = imagen
            prod.save()
            messages.success(request, f'Producto "{nombre}" actualizado correctamente.')
        else:
            Producto.objects.create(
                nombre=nombre,
                descripcion=descripcion,
                categoria=categoria,
                precio=precio,
                stock=stock,
                imagen=imagen,
                disponible=True
            )
            messages.success(request, f'Producto "{nombre}" guardado en la base de datos.')

    return redirect('dashboard_admin')

@user_passes_test(es_admin, login_url='login')
def eliminar_producto_admin(request, producto_id):
    if request.method == 'POST':
        prod = get_object_or_404(Producto, id=producto_id)
        nombre = prod.nombre
        prod.delete()
        messages.success(request, f'Producto "{nombre}" eliminado del catálogo.')
    return redirect('dashboard_admin')

@user_passes_test(es_admin, login_url='login')
def guardar_categoria_admin(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()

        if nombre:
            slug_base = slugify(nombre)
            slug = slug_base
            contador = 1

        while Categoria.objects.filter(slug=slug).exists():
            slug = f"{slug_base}-{contador}"
            contador += 1
        
        Categoria.objects.create(nombre=nombre, slug=slug)
        messages.success(request, f'Categoría "{nombre}" guardada en la base de datos.')
    else:
        messages.error(request, 'No se pudo guardar la categoría. Asegúrate de que el nombre no esté vacío.')
    
    return redirect('dashboard_admin')

@login_required(login_url='login')
def crear_ticket_soporte(request):
    if request.method == 'POST':
        titulo = request.POST.get('titulo')
        modulo = request.POST.get('modulo')
        descripcion = request.POST.get('descripcion')

        TicketSoporte.objects.create(
            usuario=request.user,
            titulo=titulo,
            modulo=modulo,
            descripcion=descripcion,
            estatus='Abierto'
        )
        messages.success(request, '¡Ticket de soporte creado exitosamente!')

    return redirect('dashboard_admin')

@login_required(login_url='login')
def perfil_view(request):
    pedidos = Pedido.objects.filter(usuario=request.user).order_by('-fecha')
    context = {
        'pedidos': pedidos
    }
    return render(request, 'perfil.html', context)

@user_passes_test(es_admin, login_url='login')
def reporte_mensual_api(request):
    ventas_por_mes = (
        Pedido.objects.filter(estatus='Entregado')
        .annotate(mes=TruncMonth('fecha'))
        .values('mes')
        .annotate(total=Sum('total'), cantidad=Count('id'))
        .order_by('mes')
    )

    labels = [item['mes'].strftime('%B %Y') for item in ventas_por_mes]
    totales = [float(item['total']) for item in ventas_por_mes]
    pedidos_cant = [item['cantidad'] for item in ventas_por_mes]

    return JsonResponse({
        'labels': labels,
        'totales': totales,
        'pedidos_cant': pedidos_cant
    })

@user_passes_test(es_admin, login_url='login')
def exportar_pedidos_csv(request):
    mes_filtro = request.GET.get('mes')
    pedidos = Pedido.objects.all().order_by('-fecha')

    if mes_filtro:
        try:
            year, month = map(int, mes_filtro.split('-'))
            pedidos = pedidos.filter(fecha__year=year, fecha__month=month)
        except ValueError:
            pass

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="Reporte_Pedidos_{mes_filtro or "Historico"}.csv"'

    response.write('\ufeff'.encode('utf8'))
    writer = csv.writer(response)

    writer.writerow(['ID Pedido', 'Cliente', 'Email', 'Telefono', 'Fecha', 'Método de Pago', 'Total', 'Estatus',])

    for p in pedidos:
        writer.writerow([
            p.id,
            p.nombre_receptor or p.usuario.get_full_name() or p.usuario.username,
            p.usuario.email,
            p.telefono,
            p.fecha.strftime('%Y-%m-%d %H:%M'),
            p.metodo_pago,
            f"{p.total:.2f}",
            p.estatus
        ])

    return response

@user_passes_test(es_admin, login_url='login')
def exportar_pedidos_excel(request):
    mes_filtro = request.GET.get('mes')
    pedidos = Pedido.objects.all().order_by('-fecha')

    if mes_filtro:
        try:
            year, month = map(int, mes_filtro.split('-'))
            pedidos = pedidos.filter(fecha__year=year, fecha__month=month)
        except ValueError:
            pass

    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte de Pedidos"

    header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
    thin_border = Border(left=Side(style='thin', color='E2E8F0'), right=Side(style='thin', color='E2E8F0'), top=Side(style='thin', color='E2E8F0'), bottom=Side(style='thin', color='E2E8F0'))

    headers = ['ID Pedido', 'Cliente', 'Email', 'Telefono', 'Fecha', 'Método de Pago', 'Estatus', 'Total']
    ws.append(headers)

    for col_num, column_title in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')

    for p in pedidos:
        row = [
            p.id,
            p.nombre_receptor or p.usuario.get_full_name() or p.usuario.username,
            p.usuario.email,
            p.telefono,
            p.fecha.strftime('%Y-%m-%d %H:%M'),
            p.metodo_pago,
            p.estatus,
            float(p.total)
            
        ]
        ws.append(row)

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=len(headers)):
        for cell in row:
            cell.border = thin_border
            if isinstance(cell.value, float):
                cell.number_format = '#,##0.00'
                cell.alignment = Alignment(horizontal='right')

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="Reporte_Ventas_{mes_filtro or "Historico"}.xlsx"'
    wb.save(response)
    return response