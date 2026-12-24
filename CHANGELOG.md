# Registro de cambios

## [2.0.0] - 2026-12-24

### Añadido
- Interfaz nueva con `customtkinter` y precio siempre visible.
- Cuatro temas: claro, oscuro, SparkX i7 y Ender-3 V3 SE.
- Secciones de Historial, Perfiles y Ajustes.
- Tres opciones para la reserva para fallos: solo filamento; filamento, electricidad y desgaste; o todo, incluido el trabajo manual.
- Cálculo inverso: ganancia o pérdida con un precio elegido por ti.
- Electricidad por hora calculada en Ajustes a partir del consumo en watts y el precio por kWh.
- Modos básico y avanzado; cambiar de modo no altera los datos ni el precio.
- Menú lateral que se puede compactar.
- Exportación a CSV, elección de carpeta y botón para abrir el archivo.
- Copiar el resumen al portapapeles.
- Validación en cada campo. El tiempo acepta 2.5, 2:30 o 2h 30m.
- Unidad visible en cada campo numérico; en tiempo y peso se puede cambiar y el valor se convierte.
- Los campos numéricos solo permiten escribir y pegar números.
- Un color por cada parte del precio, igual en los campos y en el desglose.
- Desglose con una barra proporcional por concepto.
- Animaciones, con opción de reducir movimiento.
- Atajos de teclado, registro de errores y pruebas automáticas.
- Respaldo automático del historial antes de cada cambio (se conservan los 10 últimos).

### Cambiado
- El código pasó de un archivo de 1,901 líneas a módulos separados.
- Cargar un modelo o un perfil ya no modifica las tarifas predeterminadas.
- Textos más claros en toda la aplicación, con un solo nombre para cada concepto.
- El folio se guarda y se mantiene mientras la cotización no cambie.
- Al guardar un nombre repetido, se elige entre añadir una versión o reemplazar las anteriores.
- Si el precio por pieza no es exacto, la cotización del cliente destaca el total.

### Corregido
- La app dejaba de abrir tras escribir `nan`, `inf` o `1e999` en una tarifa.
- El historial se vaciaba si se había vuelto a guardar con otro separador.
- Los textos y números no válidos se tomaban como 0; los negativos se aceptaban.
- Era posible guardar los datos de un modelo en otro al editar.
- Un precio que ya era múltiplo de 5 podía subir $5 por un error de decimales.
- Las notas largas se cortaban en PNG y perdían los saltos de línea.

### Compatibilidad
- Las fórmulas se conservan. Con «Solo filamento», los precios son los mismos que en la versión 1, salvo la corrección de decimales.
- Los datos de la versión 1 se leen directamente.

## [1.0.0] - 2026-11-19
- Primera versión, en un solo archivo.
