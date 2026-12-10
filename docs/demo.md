# Guion de demo — JLK Motion (MVP)

Recorrido de 10 pasos para mostrar el MVP completo: catálogo, carrito, checkout
simulado, historial del cliente y panel de administración con estados de pedido.
Duración estimada: 8 a 10 minutos.

## Antes de arrancar

La portada es la landing en `/`; el catálogo vive en `/catalogo/`.

```bash
.venv/Scripts/python.exe manage.py seed --reset
.venv/Scripts/python.exe manage.py runserver
```

En la URL de Render no se corre nada: el build ya sembró la demo. Cada deploy
reinicia los datos, así que las credenciales de abajo son siempre válidas.

`seed --reset` borra el catálogo, las tallas y los usuarios de demo, y vuelve a
sembrar 12 productos, 48 variantes y 3 categorías. También borra los **pedidos de
los usuarios demo y admin**: `Order.user` es `PROTECT`, así que sin ese borrado
previo el reset falla. Los pedidos de otras cuentas se conservan (ver
«Limitaciones»).

Usuarios de demo:

| Usuario | Contraseña | Rol |
| --- | --- | --- |
| `demo` | `Demo12345!` | cliente |
| `admin` | `Admin12345!` | staff (panel y `/admin/`) |

Datos útiles: «Chaqueta Wind Run» está agotada, «Runner Lite» tiene la talla M en
0, «Court Classic» muestra precio de promoción y el catálogo pagina de a 10.

## Paso 1 — Registro

En `/cuentas/registro/` crear una cuenta nueva (por ejemplo `comprador` /
`Clave12345!`). Al enviar, el sitio redirige a la portada (`/`) y muestra el aviso
«Cuenta creada. Ya podés comprar en JLK Motion.».

## Paso 2 — Búsqueda y filtro de precio

En `/catalogo/`, escribir `run` en «Buscar» y `130` en «Máx. USD», y presionar
«Filtrar». Deben quedar 4 resultados («Camiseta Dry Run», «Chaqueta Wind Run»,
«Runner Lite» y «Runner Pro»), con los chips «Búsqueda: run» y «Hasta $130» para
quitar cada filtro.

## Paso 3 — Producto agotado

Abrir «Chaqueta Wind Run». Se ve el badge «Agotado», las cuatro tallas
deshabilitadas y el texto «Este producto está agotado. Volvé pronto.»; no hay
botón de compra.

## Paso 4 — Elegir talla y agregar

Volver al catálogo y abrir «Runner Pro». Elegir la talla **M**: el botón
«Agregar al carrito» se habilita recién ahí. Agregar una unidad.

## Paso 5 — Carrito

En `/carrito/` subir la cantidad a **2** con el stepper y presionar
«Actualizar». El total pasa a `$259.80` y el contador de la navbar muestra 2.

## Paso 6 — Checkout con pago simulado

«Ir al checkout» y completar envío (nombre, teléfono, dirección) y tarjeta
inventada: `4242 4242 4242 4242`, `12/30`, `123`. No se cobra nada y los datos de
la tarjeta no se guardan.

## Paso 7 — Confirmación

Tras «Confirmar pedido» aparece `/pedido/<id>/confirmado/` con la banda y el
eyebrow en azul spectrum (la única pantalla con ese acento), el número
`JLK-XXXXXXXX`, el detalle de líneas y el total. Anotar el número de pedido.

## Paso 8 — Historial del cliente

«Ver mis pedidos» lleva a `/mis-pedidos/`, donde el pedido aparece con fecha en
hora de Ecuador (`d/m/Y H:i`), estado «Pendiente» y total. «Salir» cierra sesión.

## Paso 9 — Panel: alta de producto

Ingresar como `admin` y entrar a «Panel» (`/panel/`). «Nuevo producto»: cargar
nombre, slug, descripción, precio, categoría y tres filas de talla/stock
(por ejemplo S·3, M·4, L·2), y guardar. El producto aparece en el listado con su
stock por talla y en `/catalogo/<slug>/` con las tres tallas.

## Paso 10 — Estados, renombre y cancelación idempotente

1. «Ver pedidos» (`/panel/pedidos/`): probar los chips de filtro por estado y
   abrir el pedido del paso 7.
2. «Marcar como enviado»: el badge pasa a «Enviado» y quedan disponibles
   «Marcar como entregado» y «Marcar como cancelado».
3. Verificar en «Mis pedidos» (como cliente) que el estado ya es «Enviado».
4. Renombrar lo que está en el pedido: en el panel, editar el producto y cambiar
   su nombre; en `/admin/catalog/size/`, renombrar la talla M a «MM». El detalle
   del pedido conserva el snapshot («Runner Pro» / «M»).
5. Volver al pedido y «Marcar como cancelado»: el stock vuelve a la variante
   exacta (la talla renombrada, no una búsqueda por nombre) y el pedido queda sin
   botones de transición.
6. Reintentar la cancelación (por ejemplo reenviando el formulario anterior): el
   sistema responde «Un pedido cancelado ya no cambia de estado.» y el stock no
   se duplica.

Para dejarlo listo para la próxima demo: `manage.py seed --reset` (y, si se
renombró una talla, el reset la restaura a la etiqueta original).

## Verificación visual (sistema «Kinetic Editorial»)

- Radio 0 en botones, tablas, modales y tarjetas; bordes hairline de 1px.
- Títulos en Space Grotesk, cuerpo en Hanken Grotesk, precios, fechas y tallas en
  JetBrains Mono; precios siempre con punto decimal (`$129.90`).
- Terracotta sólo en hover del CTA primario y en señales de escasez (stock 0).
- Azul spectrum sólo en la confirmación de pedido (el badge «Enviado» lo usa por
  especificación del parcial `_status_badge.html`).
- Modal de borrado del panel: scrim onyx al 80%, foco inicial en «Cancelar»,
  cierre con Escape o clic en el scrim y retorno del foco al botón «Eliminar».

## Limitaciones conocidas

- El selector de talla del detalle es JavaScript: sin JS el botón «Agregar al
  carrito» queda deshabilitado. El stepper del carrito sí degrada (input +
  «Actualizar»).
- Las tablas del panel (productos y pedidos) no colapsan en móvil; se ven bien en
  escritorio.
- `seed --reset` borra todos los pedidos (incluidos los de cuentas nuevas), no
  las cuentas. Los productos se recrean con PK nuevos, así que un pedido
  anterior que sobreviva a un reset no podría reponer stock; por eso se borran
  todos.
- SQLite ignora `select_for_update`: la creación del pedido se sostiene en
  `transaction.atomic` y la validación de stock previa.
