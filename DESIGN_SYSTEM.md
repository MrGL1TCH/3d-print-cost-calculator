# Sistema de diseño

## Temas

| Tema | Parte de | Inspiración | Fondo | Tarjeta | Menú lateral | Acento |
|---|---|---|---|---|---|---|
| Claro | — | — | `#f4f4f8` | `#ffffff` | `#eaeaf1` | `#5a43d6` |
| Oscuro | — | — | `#121217` | `#1d1d25` | `#17171d` | `#6d59e8` |
| SparkX i7 | Claro | Cuerpo blanco, aluminio, paneles negros y logo verde lima | `#eceeee` | `#ffffff` | `#17191a` | `#1b1e1f` con texto `#c8f24a` |
| Ender-3 V3 SE | Oscuro | Negro grafito, letras claras y detalles celestes | `#161718` | `#212325` | `#101112` | `#45aef0` |

Los tonos son interpretaciones a partir de fotos, no colores oficiales de la marca.

Para añadir un tema:

1. Dale una clave en `BASE_DE_TEMA` (`ui/tema.py`) e indica si parte del claro o del oscuro.
2. Añade su valor a los colores que cambian: `Color(claro, oscuro, clave="#…")`. Los demás se heredan.
3. Ponle nombre en `TEMAS` (`config/ajustes.py`).
4. Agrégalo a la lista de `tests/test_colores.py` y ejecuta las pruebas de contraste.

## Colores de las categorías

Cada parte del precio tiene un color. Es el mismo en los campos, en Ajustes y en el desglose. SparkX i7 usa los del tema claro, y Ender-3 V3 SE los del oscuro.

| Muestra (claro, oscuro) | Categoría | Constante | Claro | Oscuro | Contraste mínimo | Campos que lo usan |
|---|---|---|---|---|---|---|
| ![Filamento](docs/colores/material.svg) | Filamento | `COLOR_MATERIAL` | `#2a6fd6` | `#4a90d9` | 4.0 / 4.2 | Peso, costo por kilo |
| ![Electricidad](docs/colores/electricidad.svg) | Electricidad | `COLOR_ELECTRICIDAD` | `#a67c00` | `#d9a514` | 3.2 / 6.3 | Tiempo de impresión, consumo y precio de la electricidad (Ajustes) |
| ![Desgaste de la impresora](docs/colores/desgaste.svg) | Desgaste de la impresora | `COLOR_DESGASTE` | `#00857a` | `#1fa898` | 3.8 / 4.8 | Tiempo de impresión, desgaste de la impresora |
| ![Trabajo manual](docs/colores/trabajo.svg) | Trabajo manual | `COLOR_TRABAJO` | `#d9541e` | `#ee7038` | 3.3 / 4.7 | Tiempo de trabajo manual, tarifa por hora |
| ![Impresiones fallidas](docs/colores/reserva.svg) | Impresiones fallidas | `COLOR_RESERVA` | `#7048d8` | `#a08cf5` | 4.8 / 5.1 | Reserva para impresiones fallidas y su base de cálculo |
| ![Costos extra](docs/colores/extras.svg) | Costos extra | `COLOR_EXTRAS` | `#8a5a2b` | `#b57d45` | 4.9 / 4.0 | Costos extra por pedido |
| ![Ganancia](docs/colores/ganancia.svg) | Ganancia | `COLOR_GANANCIA` | `#b8359a` | `#d060bf` | 4.3 / 4.1 | Ganancia sobre el costo |
| ![Agrupado](docs/colores/agrupado.svg) | Agrupado | `COLOR_AGRUPADO` | `#77778a` | `#8b8b9e` | 3.6 / 4.2 | Conceptos agrupados: «Impresora y reserva», «Resto del costo», «Costo» |

El contraste es el menor de los medidos sobre tarjetas, campos y rieles de las barras de los temas claro y oscuro. Los otros dos también superan 3:1. WCAG AA pide 3:1 para elementos gráficos.

Los colores se definen en `ui/tema.py`. Los nombres, y qué campo pertenece a cada categoría, en `ui/categorias.py`.

## Dónde se aplican

- **Bloque de unidad:** fondo suave de la categoría y franja de 3 px con el color pleno. El texto usa siempre el color de texto normal.
- **Recuadro del campo:** tono medio en reposo y color pleno, de 2 px, con el foco. Si hay un error, el recuadro es rojo.
- **Tiempo de impresión:** cuenta en electricidad y en desgaste, así que su franja lleva los dos colores. En modo básico usa el gris de «Impresora y reserva», igual que el resumen.
- **Cantidad de piezas:** neutro, porque multiplica casi todos los costos.
- **Desglose:** muestra de color, nombre, importe, porcentaje y barra proporcional al precio de venta. Las barras se llenan en 300 ms, desacelerando al final; con movimiento reducido cambian al instante.
- **Ayuda:** al pasar el cursor por la unidad se indica a qué parte del desglose corresponde; al pasar por una fila del desglose, de qué datos depende.

## Precio final

Usa `FONDO_PRECIO` (`#e2e2ec` en claro, `#2d2d39` en oscuro; los otros temas tienen su propio gris) con el color de texto normal. Es neutro porque suma todas las categorías.

## Daltonismo

- Las categorías vecinas en el desglose se distinguen con protanopía y deuteranopía simuladas.
- Con siete colores, algunas parejas no vecinas se parecen para personas con daltonismo; por ejemplo, Filamento e Impresiones fallidas. Por eso cada color va siempre acompañado de su nombre: nunca es la única pista.
- No hay verde junto a rojo. El rojo se reserva para errores.

`tests/test_colores.py` comprueba el contraste y la separación en los cuatro temas.

## Reglas

1. Usa las constantes; no escribas colores hexadecimales en las vistas.
2. No uses un color de categoría para otra cosa.
3. El acento del tema (`ACENTO`) marca acciones y selección, no costos. Puede parecerse a una categoría: el violeta a Impresiones fallidas y el celeste de Ender a Filamento. Las categorías siempre llevan su nombre al lado.
4. Si cambias un color, ejecuta las pruebas y actualiza esta tabla y su muestra en `docs/colores/`.
