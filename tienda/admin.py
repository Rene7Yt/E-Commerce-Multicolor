from django.contrib import admin
from .models import Producto, Categoria, Pedido, DetallePedido, TicketSoporte

class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ('producto', 'cantidad', 'precio_unitario')  

@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'nombre_receptor', 'estatus', 'fecha')
    list_filter = ('estatus', 'fecha', 'metodo_pago')
    search_fields = ('nombre_receptor', 'usuario__username', 'usuario__email')
    inlines = [DetallePedidoInline]

@admin.register(TicketSoporte)
class TicketSoporteAdmin(admin.ModelAdmin):
    list_display = ('id', 'titulo', 'usuario', 'modulo', 'estatus', 'fecha_creacion')
    list_filter = ('estatus', 'modulo', 'fecha_creacion')
    search_fields = ('titulo', 'descripcion', 'usuario__username')

class CategoriaAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('nombre',)}

admin.site.register(Categoria, CategoriaAdmin)

admin.site.register(Producto)