"""Create the seven-page editable report from the final measured experiment."""
from pathlib import Path
import csv,json,sys
from docx import Document
from docx.shared import Inches,Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
BASE=Path(__file__).resolve().parent; R=BASE/'results'
name='Daniel Jose Zacarias Oroz'; date='Pendiente de confirmar'; repo='Pendiente: URL real de GitHub/GitLab'
rows=list(csv.DictReader((R/'summary.csv').open())); exact=json.loads((R/'exact_N10.json').read_text()); prep=list(csv.DictReader((R/'preprocessing.csv').open())); raw=list(csv.DictReader((R/'replicas.csv').open())); fronts=json.loads((R/'fronts.json').read_text()); route=min(fronts['15']['methods']['SA']['pooled'],key=lambda x:x['objectives'][0]); uphill=sum(int(x['uphill_accepted']) for x in raw if x['algorithm']=='SA'); nvalid=sum(int(x['solutions']) for x in raw)
d=Document(); sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7); sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.7);sec.left_margin=Cm(1.9);sec.right_margin=Cm(1.9)
for name_ in ('Normal','Caption','Title','Heading 1','Heading 2'):
    st=d.styles[name_];st.font.name='Calibri';st.font.size=Pt(12);st.font.color.rgb=RGBColor.from_string('263442');st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.13
for name_,size,col in [('Title',22,'15394D'),('Heading 1',17,'15394D'),('Heading 2',13,'186B70')]:
    st=d.styles[name_];st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor.from_string(col);st.paragraph_format.space_before=Pt(8)
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT;footer.add_run('Actividad 2  ·  Memoria técnica  |  '); fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
def p(x):d.add_paragraph(x)
def h(x):d.add_heading(x,level=1)
def sub(x):d.add_heading(x,level=2)
def page():d.add_page_break()
def pic(f,caption,width=6.15):
    q=d.add_paragraph();q.alignment=WD_ALIGN_PARAGRAPH.CENTER;q.add_run().add_picture(str(R/f),width=Inches(width));q.paragraph_format.space_after=Pt(2);p(caption)
def table(headers,data):
    t=d.add_table(rows=1,cols=len(headers));t.autofit=True
    for c,v in zip(t.rows[0].cells,headers):
        c.text=v; sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'15394D');c._tc.get_or_add_tcPr().append(sh)
        for r in c.paragraphs[0].runs:r.font.bold=True;r.font.color.rgb=RGBColor.from_string('FFFFFF')
    for i,row in enumerate(data):
        for c,v in zip(t.add_row().cells,row):
            c.text=str(v)
            if i%2==0:sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E9F1F3');c._tc.get_or_add_tcPr().append(sh)
    for row in t.rows:
        for c in row.cells:
            for q in c.paragraphs:q.paragraph_format.space_after=Pt(2);q.paragraph_format.space_before=Pt(2)
# PAGE 1
p('ACTIVIDAD 2  /  DISEÑO Y ANÁLISIS DE ALGORITMOS');d.add_heading('Planificación multiobjetivo de rutas de drones en entornos urbanos',0)
p(f'Estudiante: {name}\nFecha de entrega: {date}\nRepositorio: {repo}')
h('1. Introducción');p('En el reparto urbano con drones, minimizar la distancia no es suficiente: una ruta corta puede sobrevolar zonas sensibles o requerir más recargas. El objetivo es comparar tres estrategias de búsqueda capaces de producir circuitos factibles y alternativas no dominadas, considerando conjuntamente distancia, riesgo y paradas de recarga. Se emplean mapas sintéticos para aislar las propiedades del problema y reproducir los experimentos.')
p('Se implementan Branch-and-Bound (BB), una heurística geométrica (GEO) y recocido simulado (SA). Los tres comparten el mismo grafo dirigido, las restricciones geométricas y el evaluador energético. Se evalúan cuatro tamaños y cinco réplicas por método.')
h('2. Modelado formal');p('Sea G=(V,E), V={0,1,…,N}, donde 0 es el hub y S ⊆ V \\ {0} contiene los destinos con estación. Se define una arista dirigida por cada par distinto de destinos, de peso w(i,j)=(d(i,j), r(i,j), e(i,j)), que representa un camino de mínima distancia en un grafo discreto de visibilidad. Los vértices auxiliares no son entregas.')
p('Una solución es un circuito (0,π₁,…,πₙ,0), donde π es una permutación de 1,…,N, y una lista de recargas en S. Se minimiza F=(D,R,C), con D=Σd(i,j), R=Σr(i,j) y C igual al número de recargas. La condición Hamiltoniana se aplica al orden de servicio, no a cada punto intermedio del vuelo. Sobrevolar un punto de entrega no equivale a atenderlo.')
p('A domina a B si A no es peor en ningún objetivo y mejora al menos uno. Se aplica dominancia estricta a D y R redondeados a ocho decimales y al entero C; el archivo elimina vectores repetidos y dominados.')
page()
# PAGE 2
h('2. Modelado formal (continuación)');sub('Geometría, riesgo y batería')
p('La visibilidad se comprueba por orientaciones (producto cruzado de tres puntos), incluyendo colinealidad, solapamiento y contacto de extremos. Se rechazan segmentos que intersectan el borde de un polígono o tienen extremos dentro de él. Para encontrar desvíos se incorporan esquinas desplazadas 0,25 unidades hacia fuera. Dijkstra calcula un camino por cada par de destinos y hub. Esta representación excluye trayectorias alternativas de menor riesgo y limita la garantía exacta al modelo discreto.')
p('Para cada segmento a–b de longitud d, el riesgo es 0,03d más la suma de las longitudes dentro de los discos sensibles, ponderadas por su intensidad. La exposición se calcula mediante la intersección analítica segmento-círculo. El consumo es e=d+0,15(x_b−x_a), positivo y dependiente del sentido. Las magnitudes son unidades abstractas; no representan kilómetros ni Wh.')
p('La batería comienza llena (B=190). Tras un desplazamiento, b′=b−e ≥0; solo en un destino de S puede restablecerse a B. Para un circuito fijo, recargar en la última estación alcanzable antes del agotamiento minimiza el número de recargas. La razón es que, con consumos positivos y recargas completas, esa estación permite cubrir al menos el mismo prefijo que cualquier alternativa anterior. Así se elimina la enumeración de subconjuntos de estaciones sin perder el mínimo de C.')
pic('route_N15.png',f'Figura 1. Ruta SA de menor distancia de su frente agrupado N=15: D={route["objectives"][0]:.2f}, R={route["objectives"][1]:.2f}, C={route["objectives"][2]}. Las etiquetas indican el orden de servicio.',5.8)
page()
# PAGE 3
h('3. Descripción de los algoritmos');sub('3.1. Branch-and-Bound (BB)')
p('Explora permutaciones en profundidad. Para cada componente acumula el coste parcial y suma el mínimo peso saliente del vértice actual y de los pendientes. Toda extensión necesita una salida de cada uno, por lo que ignorar la unicidad de sucesores produce una cota inferior admisible. La energía total acotada implica C ≥ max(0, techo(E_LB/B)−1). Se resta un margen numérico conservador; si un vector del archivo no es peor que la cota, se descarta la rama.')
p('También se poda por batería optimista: recargar en todas las estaciones del prefijo ofrece la máxima carga posible, de modo que un siguiente salto imposible con dicha carga no puede ser factible con otra política. En hojas se calcula el mínimo real de recargas. GEO inicializa el archivo. Con límite de nodos, BB es aproximado; si agota el árbol, certifica los vectores del modelo discreto.')
sub('3.2. Heurística geométrica (GEO)');p('Construye 24 circuitos voraces sobre los caminos visibles. Se alternan ocho ponderaciones de distancia y riesgo, normalizadas por los máximos de arista. En las ocho últimas construcciones se reserva un peso de 0,25 para energía; en las 16 últimas puede elegirse uno de los tres mejores destinos con probabilidad 0,25. Se filtran circuitos infactibles y dominados. Si no obtiene ninguno, prueba hasta 100 permutaciones aleatorias.')
sub('3.3. Recocido simulado (SA)');p('Parte del archivo GEO. Ejecuta 1000 iteraciones en cuatro fases con pesos positivos aleatorios normalizados para los tres objetivos y escalas fijas de la inicialización. Los vecinos intercambian, invierten o reinsertan destinos; el evaluador recalcula recargas. Para un empeoramiento Δ de la suma ponderada se acepta con probabilidad exp(−Δ/T). T desciende geométricamente de 0,15 a 0,002 por fase. Se archivan todos los candidatos factibles no dominados, incluso los no aceptados como estado actual.')
sub('3.4. Complejidad');p('Sean M vértices de visibilidad, Eᵥ aristas, P lados de obstáculos, Z discos sensibles y F tamaño máximo del archivo. Preprocesar cuesta O(M²(P+Z)+(N+1)(M+Eᵥ)log M+N²M), sin contar constantes de las operaciones geométricas. BB visita O(N!) estados, con coste por estado O(N log N+F+N²) y pila O(N²). GEO cuesta O(K(N² log N+F)), con K construcciones. SA añade O(I(N²+F)) para I iteraciones, pues evaluar recargas puede costar O(N²). El almacenamiento compartido es O(M²+N²M); el archivo de rutas añade O(FN).')
page()
# PAGE 4
h('4. Setup experimental');p('Cuatro mapas de 100×100 unidades, semillas 90210+N, tres polígonos y tres discos sensibles. Tres de cada cuatro destinos disponen de recarga. Se mantienen los mismos datos geométricos de la versión inicial, añadiendo metadatos de semilla y dimensiones.')
table(['N','Polígonos','Estaciones','Preproc. (s)','Pico (KiB)'],[[n,3,n-n//4,f'{float(x["seconds"]):.3f}',f'{float(x["peak_KiB"]):.1f}'] for n,x in zip((10,15,20,25),prep)])
p('Entorno: Linux x86-64, Python 3.13.5, AMD EPYC 9V74, Shapely 2.1.2 y Matplotlib 3.10.8. Cinco semillas (0–4) por método e instancia: 60 ejecuciones. BB: 5000 nodos; GEO: 24 construcciones (salvo respaldo); SA: 1000 iteraciones. BB y SA incluyen su inicialización GEO. No son presupuestos equivalentes de CPU.')
p('Se mide el tiempo con perf_counter y el pico de asignaciones Python con tracemalloc. El preprocesado común se mide aparte; la validación y escritura se excluyen del tiempo de búsqueda. El trazado añade sobrecarga y no incluye toda la memoria nativa. Se guardan tiempos individuales, medias, desviaciones estándar muestrales, medianas y extremos.')
sub('Indicadores de calidad');p('Para cada N se normaliza cada objetivo mediante (x−mínimo)/(1,1×max(1,rango)), usando las 15 réplicas de esa instancia. El hipervolumen es la unión de cajas dominadas hasta (1,1,1); se calcula por cortes en el primer eje y áreas bidimensionales. Mayor volumen indica mejor cobertura respecto a la referencia común; los valores absolutos entre N no son directamente comparables.')
p('La diversidad es la media de distancias euclídeas entre pares distintos del frente normalizado; vale cero si solo existe un punto. Una gran diversidad no garantiza convergencia. Las gráficas incluyen una desviación estándar; la variación entre semillas refleja la robustez de los métodos.')
sub('Validación');p(f'Se superaron 13 pruebas: geometría, exposición, Pareto, métricas, batería, datos inválidos, reproducibilidad y BB frente a enumeración de cuatro instancias pequeñas. También se verificó la política de recargas frente a todos los subconjuntos de estaciones de una instancia. La validación posterior recalculó objetivos por segmentos y verificó con Shapely las {nvalid} rutas exportadas de las 60 réplicas.')
page()
# PAGE 5
h('5. Resultados');p('Medias de cinco réplicas. Pico: máximo de los cinco picos de asignaciones Python. F: puntos no dominados al agrupar las cinco réplicas por método.')
table(['N','Método','t (s)','Pico KiB','HV','Divers.','F'],[[x['N'],x['algorithm'],f'{float(x["seconds_mean"]):.4f}',f'{float(x["peak_KiB_max"]):.1f}',f'{float(x["hypervolume_mean"]):.3f}',f'{float(x["diversity_mean"]):.3f}',x['pooled_solutions']] for x in rows])
pic('time.png','Figura 2. Tiempo medio en escala logarítmica; GEO es el más rápido en las cuatro instancias.',5.95)
p(f'BB limitado no completa ninguna de las 20 búsquedas. En un ensayo adicional sin límite (N=10, semilla 0), explora {exact["info"]["nodes"]:,} nodos y obtiene {len(exact["front"])} vectores no dominados; HV={exact["hypervolume_experimental_scale"]:.3f}. No se incluye en las medias experimentales.'.replace(f'{exact["info"]["nodes"]:,}',f'{exact["info"]["nodes"]:,}'.replace(',','.')))
page()
# PAGE 6
h('5. Resultados (continuación)');pic('hypervolume.png','Figura 3. Hipervolumen medio y desviación estándar. SA supera a GEO en los cuatro tamaños; BB obtiene el mayor valor medio en N=15.',6.0)
pic('diversity.png','Figura 4. Diversidad media y desviación estándar. GEO alcanza el mayor valor medio en N=15 y N=20; SA destaca en N=10 y N=25.',6.0)
p(f'En N=10, SA agrupado contiene 16 vectores, 12 de ellos presentes en la referencia exacta de 15. El HV medio de SA ({float(rows[2]["hypervolume_mean"]):.3f}) alcanza aproximadamente {100*float(rows[2]["hypervolume_mean"])/exact["hypervolume_experimental_scale"]:.1f} % del HV exacto de la abstracción. SA registra {uphill} aceptaciones de movimientos desfavorables en el conjunto de ejecuciones.')
page()
# PAGE 7
h('6. Discusión');p(f'GEO es el método más rápido y presenta los menores picos de memoria de búsqueda en los cuatro tamaños. En N=25 tarda {float(rows[10]["seconds_mean"]):.4f} s frente a {float(rows[11]["seconds_mean"]):.4f} s de SA y {float(rows[9]["seconds_mean"]):.4f} s de BB. SA logra el mejor hipervolumen medio en tres de cuatro instancias; BB lo supera en N=15 (0,562 frente a 0,484). BB resulta más estable en hipervolumen en N=15 y N=20, aunque el límite puede impedir explorar alternativas de calidad. La variabilidad de SA en N=15 y N=20 aconseja repetir la búsqueda.')
p('La diversidad elevada de GEO en N=20 no implica mejor hipervolumen; pocos puntos alejados pueden dar una distancia media alta. Las fronteras de distancia y riesgo muestran compromisos entre objetivos, y el número de recargas condiciona la comparación. Los resultados no demuestran superioridad universal: solo hay un mapa por tamaño, presupuestos distintos y estaciones ubicadas en entregas. El límite de nodos impide observar el crecimiento factorial completo de BB. Una trayectoria mínima por arista excluye desvíos alternativos; incorporar estaciones independientes y varias trayectorias Pareto por par ampliaría el modelo.')
h('7. Conclusiones');p('GEO es adecuado cuando prima la rapidez; SA mejora el frente cuando existe margen de cálculo. BB sirve como referencia de corrección en instancias pequeñas y como búsqueda limitada en las grandes. Los experimentos respaldan estas decisiones en los escenarios analizados, sin justificar su extrapolación a operaciones reales. El código, los resultados y las figuras adicionales permiten repetir y ampliar la comparación.')
sub('Referencias');p('Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. Numerische Mathematik, 1, 269–271. doi:10.1007/BF01386390.');p('Land, A. H. y Doig, A. G. (1960). An automatic method of solving discrete programming problems. Econometrica, 28, 497–520. doi:10.2307/1910129.');p('Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. Science, 220, 671–680. doi:10.1126/science.220.4598.671.');p('Zitzler, E. y Thiele, L. (1999). Multiobjective evolutionary algorithms: a comparative case study and the strength Pareto approach. IEEE TEC, 3(4), 257–271. doi:10.1109/4235.797969.')
d.save(sys.argv[1] if len(sys.argv)>1 else str(BASE/'Actividad_2_Drones_Memoria_Final.docx'))
