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

## Descargar

Necesitas Windows de 64 bits. No hace falta instalar nada, ni siquiera Python.

1. Entra en [Releases](https://github.com/MrGL1TCH/3d-print-cost-calculator/releases/latest) y descarga `Calculadora3D.exe`.
2. Guárdalo en una carpeta propia, por ejemplo `Documentos\Calculadora3D`, o en una memoria USB. Evita «Archivos de programa»: la app guarda tus datos junto al `.exe` y ahí no podría escribir.
3. Ábrelo con doble clic.

Como el programa no está firmado, Windows puede mostrar «Windows protegió su PC». Si lo descargaste de este repositorio, pulsa **Más información → Ejecutar de todas formas**.

## Cómo usarla

### Antes de tu primera cotización

En **Ajustes**, llena lo que se repite en todas tus impresiones:

1. **Electricidad:** consumo de la impresora en watts y precio por kWh, que viene en tu recibo de luz. La app calcula el costo por hora.
2. **Tarifas predeterminadas:** tu trabajo por hora, desgaste de la impresora, reserva para impresiones fallidas y ganancia.
3. **Moneda y unidades:** cambiar la moneda solo cambia el símbolo, no convierte importes.

Los cambios se guardan solos y se aplican a las cotizaciones nuevas.

### Hacer una cotización

1. En **Cotizar**, escribe el nombre del modelo, la cantidad de piezas y el tiempo de impresión **por pieza**. Puedes escribir `2.5`, `2:30` o `2h 30m`.
2. Escribe el peso por pieza, con soportes, y el costo del filamento por kilo. El tiempo y el peso los da tu laminador (Creality Print, Cura, OrcaSlicer…).
3. Revisa el trabajo manual, los costos extra y la ganancia. El precio se actualiza mientras escribes.
4. Pulsa **Guardar** para conservarla en el historial.
5. Pulsa **Exportar** para crear un PDF, PNG o CSV. La versión para el cliente no muestra tus costos ni tu ganancia.

¿Necesitas indicar el tipo de filamento, el desgaste, la reserva o notas? Cambia a **Avanzado**, arriba a la derecha.

### Reutilizar tu trabajo

- **Perfiles:** en modo avanzado, elige **Guardar como perfil** para conservar una combinación de filamento y tarifas.
- **Historial:** busca una cotización y elige **Abrir para editar** o **Usar como plantilla**.

### Pasar tus datos a otra PC

Cierra la app y copia el `.exe` junto con la carpeta `datos_usuario`, donde están tus tarifas, perfiles e historial. Copia también `cotizaciones` si quieres llevarte los archivos exportados que guardaste ahí.

Para actualizar la app, ciérrala y reemplaza solo el `.exe`; tus datos se quedan en su carpeta. Si vienes de la versión 1, pon el `.exe` nuevo junto a tus archivos de datos: los copia sin modificar los originales.

## Ejecutarla desde el código

Requiere Windows y Python 3.10 o posterior. Se ha probado con Python 3.14 en Windows 11.

Descarga el código con **Code → Download ZIP**, o clónalo con Git:

```powershell
git clone https://github.com/MrGL1TCH/3d-print-cost-calculator.git
cd 3d-print-cost-calculator
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

### Crear el .exe

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\pyinstaller Calculadora3D.spec
```

El resultado queda en `dist/Calculadora3D.exe`.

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
