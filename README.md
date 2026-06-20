# Ricardo Tracker 💻

Rastreador de **ricardo.ch** para encontrar **portátiles y PCs de sobremesa**
que cumplan tus criterios de hardware. Sin dependencias externas: solo Python 3.11+.

## Criterios por defecto (los que pediste)

| Criterio | Valor |
|---|---|
| Precio máximo | **600 CHF** |
| RAM mínima | **16 GB** |
| RAM en portátiles | **mínimo DDR4** (rechaza DDR3) |
| RAM en PC | **ideal DDR5** (DDR4 se acepta pero puntúa menos) |
| Procesador | **Intel Core i7/i9** o **AMD Ryzen 7/9** (o Core Ultra 7/9) |
| Almacenamiento | **a partir de 500 GB** |

Todo es configurable en `config.toml` (ver `config.example.toml`).

## Cómo funciona

1. Busca anuncios en ricardo.ch (o analiza páginas que guardes tú).
2. **Extrae las specs** del título/descripción (RAM, tipo DDR, almacenamiento, CPU)
   con heurísticas tolerantes al texto libre de los vendedores.
3. **Filtra** según tus criterios y **puntúa** las coincidencias.
4. Te avisa de los **anuncios nuevos** (notificación de escritorio con
   `notify-send` — ideal en Omarchy/Hyprland — y en la terminal).
5. Recuerda lo ya visto en `state.json` para no repetir avisos.

## Uso

### Opción A — En vivo (en tu máquina, con acceso normal a ricardo.ch)

```bash
python3 -m ricardo_tracker                 # usa los criterios por defecto
python3 -m ricardo_tracker -c config.toml  # con tu configuración
```

> ⚠️ ricardo.ch tiene protección anti-bot. Si ves errores 403 o "0 anuncios
> extraídos", usa la Opción B (es infalible).

### Opción B — Desde páginas guardadas (recomendado, evita el bloqueo)

1. Abre la búsqueda en tu navegador, p. ej.
   `https://www.ricardo.ch/de/s/laptop?sort=newest`
2. Guarda la página: **Ctrl + S** → "Página web, solo HTML".
3. Analízala:

```bash
python3 -m ricardo_tracker --from-file laptop.html --device-type laptop
python3 -m ricardo_tracker --from-file pc.html     --device-type desktop
```

### Modo vigilancia (repite cada X segundos)

```bash
python3 -m ricardo_tracker --interval 1800   # cada 30 min
```

### Opciones útiles

| Flag | Qué hace |
|---|---|
| `--strict` | descarta anuncios con specs desconocidas |
| `--show-all-matches` | muestra todas las coincidencias, no solo las nuevas |
| `--show-rejected` | muestra los descartados y **por qué** |
| `--no-notify` | no usar notificaciones de escritorio |
| `--dump dumps/` | guarda el HTML descargado (para depurar el parser) |

## Automatizar en Omarchy (systemd timer)

`~/.config/systemd/user/ricardo.service`:
```ini
[Service]
Type=oneshot
WorkingDirectory=%h/ricardo-tracker
ExecStart=/usr/bin/python3 -m ricardo_tracker -c config.toml
```
`~/.config/systemd/user/ricardo.timer`:
```ini
[Timer]
OnBootSec=5min
OnUnitActiveSec=30min
[Install]
WantedBy=timers.target
```
```bash
systemctl --user enable --now ricardo.timer
```

## Tests

```bash
python3 run_tests.py
```

## Nota técnica sobre el parser de ricardo.ch

ricardo.ch es una app dinámica protegida y su estructura cambia con el tiempo.
El extractor **no usa selectores CSS frágiles**: busca el JSON de estado embebido
en la página (`__NEXT_DATA__` u otros bloques `application/json`) y lo recorre
buscando objetos que parezcan un anuncio (título + precio + id).

Si en el futuro deja de encontrar anuncios en vivo, ejecuta con `--dump dumps/`
y revisa (o comparte) el HTML: ajustar el extractor son un par de líneas en
`ricardo_tracker/client.py`. Mientras tanto, `--from-file` siempre funciona.
