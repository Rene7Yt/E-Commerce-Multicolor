# tienda/context_processors.py

def contador_carrito(request):
    cantidad_total = 0
    # Obtenemos el diccionario del carrito de la sesión actual
    carrito = request.session.get('carrito', {})

    # Sumamos las cantidades de cada ítem
    for item in carrito.values():
        if isinstance(item, dict):
            cantidad_total += item.get('cantidad', 1)
        elif isinstance(item, (int, str)):
            cantidad_total += int(item)

    # Devolvemos 'cantidad_total' para coincidir con tus plantillas HTML
    return {'cantidad_total': cantidad_total}