# Calculadora de costos de impresión 3D

Aplicación de escritorio en Python para calcular cuánto cuesta una impresión 3D y a cuánto venderla: filamento, electricidad, desgaste de la impresora, trabajo manual, reserva para impresiones fallidas y ganancia.

![Pantalla principal en modo oscuro](docs/capturas/cotizar_oscuro.png)

## Qué puedes hacer

- **Cotizar en vivo:** el precio cambia mientras escribes y se redondea hacia arriba al siguiente múltiplo de 5.
- **Entender el precio:** desglose con una barra por cada costo y por la ganancia. Cada concepto tiene un color, el mismo que llevan los campos de los que depende.
- **Probar otro precio:** escribe cuánto quieres cobrar y verás cuánto ganarías o perderías.
- **Elegir el modo:** el básico muestra solo lo esencial; el avanzado añade perfil, filamento, desgaste, reserva y notas. El precio es el mismo en ambos.
- **Elegir la unidad** en el propio campo: horas o minutos, gramos o kilogramos. El valor se convierte solo.
- **Guardar perfiles** como «PLA - Ender 3» y reutilizarlos.
- **Consultar el historial**, con búsqueda, versiones y plantillas.
- **Exportar a PDF, PNG o CSV**, en versión interna (con costos) o para el cliente (sin ellos).
- **Personalizar** tema, moneda, unidad de peso, animaciones y tarifas. Hay cuatro temas: claro, oscuro y dos inspirados en los colores de la SparkX i7 y la Ender-3 V3 SE.

| Claro, modo básico | SparkX i7 |
|---|---|
| ![Tema claro en modo básico](docs/capturas/cotizar_claro.png) | ![Tema SparkX i7](docs/capturas/cotizar_sparkx.png) |

| Ender-3 V3 SE | Historial |
|---|---|
| ![Tema Ender-3 V3 SE](docs/capturas/cotizar_ender.png) | ![Historial](docs/capturas/historial.png) |

## Cómo ejecutarla

Requiere Windows y Python 3.10 o posterior. Se ha probado con Python 3.14 en Windows 11.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

## Crear el .exe

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\pyinstaller Calculadora3D.spec
```

El resultado queda en `dist/Calculadora3D.exe`. Es portable: no necesita instalación ni Python en la otra PC con Windows de 64 bits. Al abrirlo crea junto a él las carpetas `datos_usuario` y `cotizaciones`, así que conviene ponerlo en una carpeta propia donde se pueda escribir, no en «Archivos de programa».

Para llevarte tus tarifas, perfiles e historial a otra PC, copia también la carpeta `datos_usuario`. Si la app encuentra a su lado los datos de la versión 1, los copia sin modificar los originales.

## Atajos de teclado

| Teclas | Acción |
|---|---|
| Ctrl + Enter | Validar y calcular |
| Ctrl + S | Guardar cotización |
| Ctrl + Mayús + S | Guardar perfil |
| Ctrl + N | Nueva cotización |
| Ctrl + O | Buscar en el historial |
| Ctrl + E | Exportar |
| Ctrl + M | Modo básico o avanzado |
| Ctrl + B | Compactar el menú |
| Ctrl + T | Siguiente tema |
| Ctrl + 1 a 4 | Cambiar de sección |

## Cómo se calcula

| Concepto | Fórmula |
|---|---|
| Filamento | peso por pieza × piezas ÷ 1000 × costo por kg |
| Electricidad y desgaste | tarifa por hora × horas por pieza × piezas |
| Trabajo manual | tarifa por hora × horas de trabajo por pieza × piezas |
| Reserva para impresiones fallidas | porcentaje sobre la base elegida |
| Costo total | suma de lo anterior + costos extra del pedido |
| Precio de venta | costo × (1 + ganancia), hacia arriba al múltiplo de 5 |

La electricidad por hora se obtiene en Ajustes: consumo en watts ÷ 1000 × precio por kWh.

La reserva se puede calcular sobre **solo filamento**; **filamento, electricidad y desgaste**; o **todo, incluido el trabajo manual**.

## Estructura

```text
main.py       Punto de entrada
config/       Constantes y ajustes del usuario
logic/        Fórmulas y validaciones, sin interfaz
data/         Historial, perfiles, respaldos y exportadores
ui/           Ventana, secciones, componentes, tema y animaciones
tests/        Pruebas automáticas
docs/         Capturas de pantalla y muestras de color
```

Los colores y sus reglas están en [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

Creality, SparkX y Ender son marcas de su propietario; este proyecto no tiene relación con ellas.

Las tarifas, el historial y las cotizaciones se guardan solo en tu equipo y no se incluyen en el repositorio.

## Pruebas

```powershell
.venv\Scripts\python -m pytest
```

## Licencia

[MIT](LICENSE)
