# Monitor de ofertas del súper (Plaza Vea · Tottus · Metro)

Todos los días a las **6:23 a. m. (hora de Lima)**, GitHub revisa gratis los precios web de los tres
supermercados y actualiza un panel con:

- **¿Qué día de la semana conviene comprar?** Un cuadro por supermercado y día, con el mejor día marcado.
- **Evolución diaria** del % de productos en oferta, el descuento promedio, las ofertas nuevas, etc.
- **Ofertas de hoy**: buscador por producto, supermercado, categoría y tipo de rebaja (web, tarjeta, 2x/3x).
- **Historial de precio** de cualquier producto (tocas su nombre).

## Qué revisa

| Súper | Cómo lee el precio | Ubicación |
|---|---|---|
| Plaza Vea | Precio regular, online y **Tarjeta oh!** | La web tiene un solo precio para todo el país |
| Metro | Precio regular, online y promos con tarjeta | Región Cajamarca (hoy igual que Lima) |
| Tottus | Precio normal, internet, **CMR** y promos 2x/3x | **Cajamarca, grupo de precios 24** |

Solo cuenta lo que vende el propio supermercado (no los vendedores de marketplace). Un producto está
"en oferta" si cuesta al menos 2% menos que su precio regular. Son **precios de la tienda online**:
en tienda física pueden variar.

---

## Puesta en marcha (una sola vez, unos 15 minutos)

### 1. Crear el repositorio
1. Entra a github.com con tu cuenta.
2. Arriba a la derecha: **+ → New repository**.
3. Nombre: `monitor-super`. Marca **Public** (la página gratis de GitHub necesita que sea público;
   solo contiene precios que ya son públicos). No marques "Add a README". Clic en **Create repository**.

### 2. Subir los archivos
1. Descomprime el zip en tu computadora.
2. En la página del repositorio vacío, clic en **uploading an existing file**.
3. Abre la carpeta descomprimida, selecciona **todo su contenido** y arrástralo a la página.
   - La carpeta `.github` está oculta en Mac. En Finder presiona **Cmd + Shift + .** (punto) para verla
     y arrástrala también. En Windows: Vista → Mostrar → Elementos ocultos.
4. Abajo, clic en **Commit changes**.
5. Verifica que en el repositorio se vea la carpeta `.github/workflows/capturar.yml`. Si no aparece:
   **Add file → Create new file**, escribe como nombre `.github/workflows/capturar.yml`,
   pega el contenido de ese archivo (ábrelo con TextEdit o Bloc de notas) y **Commit changes**.

### 3. Dar permiso para guardar datos
**Settings → Actions → General →** al final, en *Workflow permissions*, elige
**Read and write permissions** → **Save**.

### 4. Activar la página del panel
**Settings → Pages →** en *Build and deployment*: Source **Deploy from a branch**,
Branch **main** y carpeta **/docs** → **Save**.

### 5. Primera revisión (a mano)
1. Pestaña **Actions** → a la izquierda **Capturar precios** → botón **Run workflow** → **Run workflow**.
2. Tarda unos 20–30 minutos (son más de 40 000 productos). Al terminar verás un check verde.
3. Abre tu panel: `https://TU-USUARIO.github.io/monitor-super/`

Desde ahí corre solo cada mañana. El cuadro "qué día conviene" se vuelve confiable a las **3–4 semanas**
(cuando cada día de la semana tiene al menos 3 mediciones).

---

## Si algo falla

- **Un supermercado sale en rojo en el panel**: esa web no respondió esa mañana. Los otros dos se guardan
  igual. Si un mismo súper falla varios días seguidos, puede que esté bloqueando los servidores de GitHub
  o que haya cambiado su web: abre Actions → la ejecución → "Revisar los supermercados" y copia el error.
- **Probar un solo súper**: Run workflow y escribe `Tottus` (o `Plaza Vea`, `Metro`) en el campo.
- **Quitar o agregar categorías**: edita `monitor/config.py` (listas `categorias`).
- GitHub apaga las tareas programadas de repositorios sin actividad por 60 días; como el monitor guarda
  datos a diario, eso no debería pasar.

## Archivos

- `monitor/` — el programa (Python). `capturar.py` es el que corre cada día.
- `docs/index.html` — el panel. `docs/data/` — los datos que lee el panel (se crean solos).
- `data/ultimo_precio.csv.gz` — último precio conocido de cada producto (para detectar cambios).
- `tests/` — pruebas con respuestas reales de Plaza Vea y Tottus: `python tests/prueba_lectura.py`.
