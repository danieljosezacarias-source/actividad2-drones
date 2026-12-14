# Actividad 2 · Planificación multiobjetivo de rutas de drones

Proyecto experimental en Python. Minimiza distancia, riesgo y número de recargas; usa un archivo de Pareto (no implementa NSGA-II). Los escenarios son sintéticos, no mapas operativos ni datos reales.

## Instalación y ejecución

Requiere Python 3.10+ y las dependencias de `requirements.txt`.

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
```

En Linux/macOS, `make run` es equivalente. En Windows, `python main.py` ejecuta las 60 réplicas. Para una instancia concreta:

```powershell
python main.py --instance datasets/N10.json --out results_N10
python main.py --instance datasets/N10.json --nodes 0 --replicas 1 --out results_exact
python reference.py
```

El modo ilimitado puede ser prohibitivo en N grandes. Los resultados entregados fueron generados con 5 réplicas (semillas 0–4), 5000 nodos BB, 24 construcciones GEO y 1000 iteraciones SA. `python generate.py` regenera exactamente los cuatro JSON. `reference.py` realiza una búsqueda exacta adicional de N=10 sin instrumentación de memoria (tiempo no directamente comparable). Las métricas se recalculan si se cambian instancias o presupuestos.

## Estructura

- `model.py`: intersección cerrada de segmentos, exposición circular, grafo de visibilidad, Dijkstra, evaluación y validación de circuitos.
- `exact_bb/solver.py`: Branch-and-Bound Pareto; poda por cota de aristas salientes, energía total y factibilidad optimista de batería. Exacto si `complete=True`, aproximado si se alcanza el límite.
- `geo_heuristic/solver.py`: construcción voraz multipeso sobre caminos visibles, con perturbación aleatoria.
- `metaheuristic/solver.py`: recocido simulado con intercambios, inversiones y reinserciones, cuatro fases y archivo Pareto.
- `datasets/`: cuatro instancias JSON, N=10,15,20,25; N excluye el hub.
- `tests/`: 13 pruebas, incluida comparación con enumeración exhaustiva y verificación de recargas contra todos los subconjuntos.
- `results/`: CSV de las réplicas, resumen (media y desviación estándar muestral), coste de preprocesado, frentes completos por réplica y agrupados, gráficas y referencia exacta adicional.

## Esquema de las instancias

`hub.xy` es un par [x,y]. `destinations` contiene puntos con `id` (informativo), `xy` y `recharge` booleano; la posición en la lista determina el identificador de ruta (1...N), con 0 para el hub. `no_fly` contiene listas de vértices de polígonos simples (no es necesario cerrar el primer vértice). `sensitive` contiene discos con `center`, `radius`, `weight` no negativo. `battery_capacity` es la capacidad positiva; `wind_x` pertenece a (-1,1). Las estaciones se ubican en destinos y las recargas restauran la capacidad completa; no se permiten estaciones independientes en esta versión. Los puntos auxiliares de visibilidad no son entregas. Cada destino se atiende una vez.

Se usa un mapa plano de 100×100 unidades abstractas. Se añaden esquinas exteriores desplazadas 0,25 unidades; se rechazan cruces, contactos con bordes y segmentos interiores. Cada par de entregas se conecta por un camino de distancia mínima en el grafo discreto de visibilidad. El riesgo es 0,03×distancia más la suma de las longitudes dentro de discos ponderadas. El consumo es distancia + wind_x × desplazamiento horizontal; puede variar según la dirección. No hay costes ni velocidades reales. Para un circuito fijo, recargar en la estación alcanzable más lejana minimiza el número de recargas (consumo positivo y carga completa).

## Métricas y límites

- Se mide tiempo de resolución con `perf_counter` y pico de asignaciones Python con `tracemalloc`; el preprocesado se mide por separado. No es el RSS total ni incluye necesariamente memoria nativa de Shapely. El tiempo incluye la sobrecarga del trazado y la inicialización GEO usada por BB/SA.
- Hipervolumen 3D: unión exacta de cajas dominadas hasta (1,1,1), tras normalizar cada objetivo con el mínimo y 1,1×max(1,rango) del conjunto de todas las réplicas de una misma instancia. Mayor es mejor; comparar métodos dentro del mismo N, no valores absolutos entre N.
- Diversidad: distancia euclídea media entre pares distintos del frente normalizado; cero para un único punto. Una diversidad alta no implica mejor convergencia.
- La referencia adicional N10 certifica el frente de las permutaciones de la abstracción común; no certifica el espacio continuo ni caminos alternativos de menor riesgo. Su normalización usa los límites de los experimentos, por lo que un objetivo mejor que el mínimo observado puede dar un valor negativo normalizado.
- BB/SA arrancan desde GEO: no son independientes en construcción, pero se incluye ese coste en su tiempo. Presupuestos diferentes, no comparación a igualdad de CPU. Solo un mapa por N y cinco semillas; no generalizar a todas las ciudades. El riesgo, viento, batería y recarga son simplificaciones académicas.
- Si el JSON no admite circuitos factibles encontrados, el benchmark falla explícitamente; una heurística vacía no demuestra que la instancia sea infactible.

## Repositorio y entrega

Subir la carpeta completa a un repositorio propio. Añadir su URL real a la memoria antes de entregar en el aula virtual. No se ha publicado automáticamente ningún repositorio.

Para regenerar las figuras adicionales, validar las rutas exportadas y generar la memoria editable:

```powershell
python reference.py
python plot_route.py
python validate_results.py
python -m pip install python-docx
python make_report.py
```

El generador produce un DOCX; exportar a PDF con Word o LibreOffice y comprobar las siete páginas. Editar fecha y URL antes de exportar. Los objetivos distancia y riesgo se redondean a ocho decimales antes de aplicar dominancia estricta; las cotas BB se reducen por un margen numérico conservador. La poda de batería usa la carga máxima posible de un prefijo (recargando en todas las estaciones), pero las soluciones finales usan el mínimo de recargas. GEO incorpora peso energético en ocho construcciones; SA registra movimientos desfavorables aceptados. La validación posterior comprueba geometría con Shapely y recalcula objetivos por segmentos. Los resultados se obtuvieron en Linux; Windows no se ha ejecutado físicamente.

Autor: Daniel Jose Zacarias Oroz.

## Comprobaciones finales

`python validate_results.py` verifica los JSON y los 60 resultados principales (no está diseñado para las ejecuciones de prueba con un subconjunto de instancias). Las evidencias son `results/tests.txt`, `results/validation.txt`, `results/run.log` y `results/reference.log`. El campo `feasible` cuenta evaluaciones factibles, incluidas repetidas y, para BB y SA, la inicialización GEO; `solutions` cuenta vectores no dominados distintos. `complete=True` solo certifica agotamiento de la búsqueda BB. Para regenerar los documentos complementarios, instalar `reportlab` y ejecutar `python make_support.py`. La memoria se basa en los parámetros por defecto y las cuatro instancias; revisar sus textos de interpretación si se cambian parámetros, datos o resultados.
