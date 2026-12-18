"""
URL configuration for multicolor_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

# Importamos las vistas directamente
import marketing.views as marketing_views
import tienda.views as tienda_views

urlpatterns = [
    # 1. El panel de administración
    path('gestion-interna-secreta-88/', admin.site.urls),
    
    # 2. La raíz ('') carga el index hermoso de Karol
    path('', marketing_views.inicio, name='inicio'),

    # 3. Autenticacion de usuarios (login, logout, registro)
    path('login/', tienda_views.login_view, name='login'),
    path('registro/', tienda_views.registro_view, name='registro'),
    path('logout/', tienda_views.logout_view, name='logout'),
    path('perfil/', tienda_views.perfil_view, name='perfil'),
    
    # 4. Tu catálogo de la tienda
    path('catalogo/', tienda_views.home, name='home'),
    path('categoria/<slug:categoria_slug>/', tienda_views.home, name='filtrar_por_categoria'),

    # 5. El resto de tus rutas de la tienda
    path('carrito/', tienda_views.carrito, name='carrito'),
    path('agregar/<int:producto_id>/', tienda_views.agregar_producto, name='agregar_al_carrito'),
    path('eliminar/<int:producto_id>/', tienda_views.eliminar_producto, name='eliminar_producto'),
    path('vaciar/', tienda_views.vaciar_carrito, name='vaciar_carrito'),

    # 6. Modulo de Checkout y Pedidos
    path('checkout/', tienda_views.checkout, name='checkout'),
    path('pedido-confirmado/<int:pedido_id>/', tienda_views.pedido_confirmado, name='pedido_confirmado'),

    # 7. Dashboard de Admin Perzonalizado
    path('panel-admin/', tienda_views.dashboard_admin, name='dashboard_admin'),
    path('panel-admin/pedidos/<int:pedido_id>/', tienda_views.cambiar_estatus_pedido, name='cambiar_estatus_pedido'),
    path('panel-admin/categoria/guardar/', tienda_views.guardar_categoria_admin, name='guardar_categoria_admin'),
    path('panel-admin/producto/guardar/', tienda_views.guardar_producto_admin, name='guardar_producto_admin'),
    path('panel-admin/producto/eliminar/<int:producto_id>/', tienda_views.eliminar_producto_admin, name='eliminar_producto_admin'),
    path('panel-admin/api/reporte-mensual/', tienda_views.reporte_mensual_api, name='reporte_mensual_api'),
    path('panel-admin/exportar/csv/', tienda_views.exportar_pedidos_csv, name='exportar_pedidos_csv'),
    path('panel-admin/exportar/excel/', tienda_views.exportar_pedidos_excel, name='exportar_pedidos_excel'),

    # Módulo de Soporte Técnico
    path('panel-admin/soporte/crear/', tienda_views.crear_ticket_soporte, name='crear_ticket_soporte'),

   # perfil de usuario
    path('perfil/', tienda_views.perfil_view, name='perfil'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)