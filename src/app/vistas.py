from dash import dcc, html

from src.scoring import scoring
from src.app.datos import NOMBRES_CRITERIOS,TIPO_INTERES,options_sectores,options_tesis,options_top
from src.app.componentes import crear_pregunta, seccion, estilo_ayuda,estilo_boton,estilo_boton_grande,slider_simulador, tarjeta
from src.app.funciones import bloque_modelo,figura_real_prediccion,tabla_fallos

vista_test=html.Div(
    id="vista_test",
    style={"display": "none"},
    children=[
        html.H1("Cuéntanos tu tesis de inversión"),
        html.P("Responde al test y ordenamos las empresas según lo bien que encajan con tu tesis. Podrás rehacerlo cuando quieras desde el menú de arriba.", style=estilo_ayuda),
        html.Div(children=[
            html.Span("Punto de partida: "),
            html.Button("Value",id = "boton_value", n_clicks= 0,style=estilo_boton),
            html.Button("Growth",id= "boton_growth",n_clicks=0,style=estilo_boton),
            html.Button("Neutra",id= "boton_neutra" ,n_clicks= 0,style=estilo_boton),
        ]),
        html.Div(
            style={"display": "flex" ,"gap": "20px","marginTop": "10px"},
            children=[
                html.Div(style={"flex": "2"},children= [crear_pregunta(clave) for clave in scoring.PREGUNTAS]),
                html.Div(style={"flex": "1"} , children = [
                    tarjeta("Pesos resultantes", [html.Div(id="resumen_pesos")],"Así se reparte la importancia entre los criterios."),
                    tarjeta("Ajuste fino de los pesos",[slider_simulador(NOMBRES_CRITERIOS[criterio],"peso_"+criterio , 0, 10,1,3) for criterio in NOMBRES_CRITERIOS],"Si quieres, cambia la importancia de cada criterio de 0 a 10. Al responder otra vez el test se restablecen."),
                ]),
            ],
        ),
        dcc.Link("Ver mi ranking →",href="/ranking",style=estilo_boton_grande),
    ],
)

vista_ranking=html.Div(
    id = "vista_ranking",
    style={"display": "none"},
    children=[
        html.H1("Tu ranking de empresas"),
        html.P(id="texto_ranking",style=estilo_ayuda),
        tarjeta("Filtros",[
            html.Div(style={"display": "flex","gap": "20px","alignItems": "center"} , children =[
                html.Div(style={"width": "350px"},children=dcc.Dropdown(options=options_sectores, multi=True, placeholder= "Todos los sectores", id="filtro_sector")),
                dcc.Checklist(options =[{"label": " Excluir las que superan mi deuda máxima","value": "excluir"}],value=[],id= "filtro_deuda"),
                html.Div(style={"width": "150px"} , children=dcc.Dropdown(options=options_top,value = 20, clearable=False,id="filtro_top")),
            ]) ,
        ]),
        html.Div(id="kpis_ranking"),
        tarjeta("Empresas ordenadas de mayor a menor score",[html.Div(id = "tabla_ranking")],"Haz clic en una empresa para abrir su ficha."),
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style={"flex": "1","minWidth": "0"} , children= [tarjeta("Por qué puntúan las mejores",[dcc.Graph(id = "figura_aportes")],"Cuánto suma cada criterio al score de las 10 primeras con tu tesis.")]),
                html.Div(style={"flex": "1","minWidth": "0"},children = [tarjeta("Perfil de las 5 primeras",[dcc.Graph(id= "figura_radar_ranking")],"Percentil de cada criterio: 100 es la mejor del universo.")]),
            ],
        ),
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style={"flex": "1" , "minWidth": "0"}, children=[tarjeta("Mapa de empresas",[dcc.Graph(id="figura_mapa")],"Crecimiento frente a margen EBITDA. Cuanto más grande y más oscuro el punto, mayor score.")]),
                html.Div(style={"flex": "1","minWidth": "0"},children=[tarjeta("Score medio por sector" , [dcc.Graph(id="figura_sectores")],"Entre paréntesis, el número de empresas del sector.")]),
            ],
        ),
    ],
)

vista_empresa=html.Div(
    id="vista_empresa",
    style={"display": "none"},
    children=[
        html.Div(id="ficha_cabecera"),
        seccion("resumen","Resumen"),
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style={"flex": "1"},children=[tarjeta("Perfil frente al universo",[dcc.Graph(id="figura_radar")], "Percentil de cada criterio: 100 es la mejor del universo.")]),
                html.Div(style ={"flex": "1"},children=[tarjeta("Comprobaciones",[html.Div(id="lista_checks")],"Resumen de fortalezas y riesgos con tu tesis.")]),
            ],
        ),
        tarjeta("Alertas",[html.Div(id="lista_alertas")],"Avisos automáticos con los datos del último año completo. No dependen de tu tesis."),
        seccion("finanzas","Finanzas"),
        tarjeta("Rendimiento pasado",[html.Div(id="kpis_pasado"), dcc.Graph(id= "figura_historico")],"Ingresos y margen EBITDA de los últimos años."),
        tarjeta("Datos financieros",[html.Div(id="tabla_financiera")],"Cifras de los últimos años. Los importes están en USD."),
        tarjeta("Salud financiera", [html.Div(id="kpis_salud"),dcc.Graph(id="figura_salud")],"Deuda, caja generada e inversión.") ,
        seccion("prevision","Previsión"),
        tarjeta("Crecimiento futuro",[html.Div(id= "kpis_futuro")],"Previsión del año siguiente con los modelos de la sección Modelos.") ,
        seccion("posicion","Posición frente a las demás"),
        tarjeta("Frente a su sector",[dcc.Graph(id="figura_sector")],"La empresa, la mediana de su sector y la mediana de todo el universo.") ,
        tarjeta("Posición en cada criterio",[html.Div(id="tabla_criterios")],"Valor de la empresa y puesto que ocupa entre todas las empresas del universo."),
        tarjeta("Evolución de su puesto",[html.P(id = "texto_puesto"), dcc.Graph(id="figura_puesto")],"Puesto que habría tenido cada año con tu tesis. El 1 es el mejor."),
        tarjeta("Encaje con tu tesis",[dcc.Graph(id = "figura_encaje"),html.Div(id="tabla_tesis")], "Dónde puntúa mejor y cómo cambia su puesto según la tesis."),
        tarjeta("Otras empresas del sector",[html.Div(id="tabla_pares")],"Ordenadas por score con tu tesis. Haz clic en una para abrir su ficha."),
        seccion("simulador" , "Simulador") ,
        tarjeta(
            "Simulador de operación" ,
            [
                html.Div(
                    style={"display": "flex" , "gap": "30px"},
                    children=[
                        html.Div(style={"flex": "1"},children=[
                            slider_simulador("Crecimiento anual de ingresos (%)","sim_crecimiento",-10,40, 1,10),
                            slider_simulador("Margen EBITDA (%)","sim_margen", 0 , 80, 1 ,20),
                            slider_simulador("Conversión de caja (%)","sim_conversion", 0,100,5,60),
                            slider_simulador("Múltiplo de entrada (EV / EBITDA)", "sim_entrada",4,25, 0.5,12),
                            slider_simulador("Deuda de entrada (x EBITDA)", "sim_apalancamiento",0,7,0.5,4),
                            slider_simulador("Múltiplo de salida (EV / EBITDA)", "sim_salida",4,25,0.5, 12),
                            slider_simulador("Años de inversión","sim_years", 3,10,1, 5) ,
                        ]),
                        html.Div(style = {"flex": "2"},children= [html.Div(id="kpis_simulador"),dcc.Graph(id= "figura_simulador"),html.P(id="texto_simulador",style=estilo_ayuda)]) ,
                    ],
                ),
            ],
            "Qué pasaría si un fondo comprara la empresa con tus hipótesis. Es una simulación sencilla: los intereses son el "+str(round(TIPO_INTERES * 100))+" % de la deuda y no hay comisiones.",
        ),
    ],
)

vista_modelos =html.Div(
    id="vista_modelos",
    style={"display": "none"},
    children=[
        html.H1("¿Cuánto podemos fiarnos de los modelos?"),
        html.P("Cuatro pasos para comprobarlo: cómo se prueba, si aciertan las predicciones, si habría funcionado tu tesis y si el resultado es sólido.",style=estilo_ayuda),
        tarjeta("Paso 1 · Cómo se prueba",[
            html.P("Los modelos se entrenan con los años anteriores y se prueban en los últimos tres, que no han visto. Después se compara lo que predijeron con lo que pasó de verdad."),
            html.P("El rival a batir es el modelo sencillo: suponer que el año que viene será igual que este."),
        ]),
        tarjeta("Paso 2 · ¿Aciertan las predicciones?",[
            bloque_modelo("margen_ebitda"),
            bloque_modelo("crecimiento_ingresos") ,
            html.H4("Predicción frente a realidad",style={"margin": "20px 0 5px 0"}),
            html.P("Cada punto es una empresa y un año. Cuanto más cerca de la línea, más acierta.",style=estilo_ayuda),
            dcc.Graph(figure =figura_real_prediccion()),
            html.Details([html.Summary("Ver los 5 mayores fallos de cada predicción"),html.P("Para entrenar, los datos extremos se recortan: el margen entre -100 % y 100 % y el crecimiento entre -50 % y 100 %. Por eso un dato real puede aparecer como 100 %.",style=estilo_ayuda),html.H4("Margen EBITDA") , tabla_fallos("margen_ebitda"),html.H4("Crecimiento de ingresos"),tabla_fallos("crecimiento_ingresos")]),
            html.Details([html.Summary("Ver métricas técnicas (MAE, RMSE y R²)"),html.Div(id="tabla_metricas")]),
        ]),
        tarjeta("Paso 3 · ¿Habría funcionado tu tesis?",[html.Div(id="texto_backtest"),html.Div(id="kpis_backtest"),dcc.Graph(id="figura_backtest")],"Cada año se eligen las 10 mejores empresas con tu tesis y se mira qué pasó al año siguiente, frente a la mediana de todas."),
        tarjeta("Paso 4 · ¿Es un resultado sólido?",[
            html.H4("Tu tesis frente a otras",style={"margin": "15px 0 5px 0"}),
            html.P(id="texto_tesis_vs"),
            dcc.Graph(id = "figura_tesis_vs"),
            html.Div(id="tabla_tesis_vs"),
            html.H4("¿Cambia si eliges más o menos empresas?",style={"margin": "25px 0 5px 0"}),
            html.P(id="texto_top_vs"),
            html.Div(id="tabla_top_vs"),
            html.H4("Qué habrías elegido cada año",style={"margin": "25px 0 5px 0"}),
            html.Div(id= "tabla_elegidas"),
        ] ,"Se repite el backtest cambiando la tesis o el número de empresas elegidas. Es un historial corto, así que sirve para comparar, no para asegurar resultados futuros."),
    ],
)

vista_comparar= html.Div(
    id="vista_comparar",
    style={"display": "none"},
    children=[
        html.H1("Comparar tesis"),
        html.P("Mira cómo cambia el orden de las empresas con otra tesis.",style=estilo_ayuda),
        html.Div(style={"display": "flex", "gap": "20px"},children=[
            html.Div(style= {"width": "250px"},children=dcc.Dropdown(options=options_tesis,value="Value",clearable=False,id="dropdown_tesis_1")),
            html.Div(style={"width": "250px"},children=dcc.Dropdown(options=options_tesis,value="Growth",clearable= False,id="dropdown_tesis_2")),
        ]),
        html.Div(id= "texto_comparar", style={"marginTop": "15px"}),
        dcc.Graph(id="figura_comparar"),
    ],
)

vista_grupos=html.Div(
    id="vista_grupos",
    style={"display": "none"},
    children=[
        html.H1("Grupos de empresas"),
        html.P("El algoritmo K-means agrupa las empresas que se parecen en crecimiento, margen, caja, deuda, capex y tamaño. No usa tu tesis: sirve para ver qué tipos de empresa hay en el universo.",style=estilo_ayuda),
        tarjeta("Número de grupos", [dcc.Slider(min= 2,max= 6,step =1,value = 4,marks={2: "2",3: "3", 4: "4" ,5: "5",6: "6"} , id="slider_grupos")]),
        html.Div(id= "texto_grupos") ,
        html.Div(
            style={"display": "flex","gap": "15px"},
            children=[
                html.Div(style= {"flex": "1","minWidth": "0"}, children= [tarjeta("Mapa de los grupos", [dcc.Graph(id= "figura_grupos")],"Crecimiento frente a margen EBITDA. Cada color es un grupo.")]),
                html.Div(style= {"flex": "1","minWidth": "0"} , children=[tarjeta("Perfil de cada grupo",[dcc.Graph(id="figura_perfil_grupos")], "Azul: por encima de la media del universo. Rojo: por debajo.")]),
            ],
        ),
        tarjeta("Resumen de los grupos" , [html.Div(id="tabla_grupos")], "Los valores son la mediana de las empresas de cada grupo.") ,
        tarjeta("Empresas atípicas",[html.Div(id= "tabla_atipicas")],"Las 8 empresas más raras del universo según Isolation Forest. Mira también cuál de sus rasgos se aleja más de lo normal."),
    ],
)

vista_csv=html.Div(
    id= "vista_csv",
    style={"display": "none"},
    children=[
        html.H1("Tus empresas"),
        html.P("Sube un CSV con tus empresas privadas (columnas: ticker, nombre, year, ingresos, ebit, amortizacion, capex, flujo_operativo, caja, deuda) y se puntúan junto a las cotizadas con tu tesis.",style=estilo_ayuda),
        dcc.Upload(
            id= "subir_csv",
            children=html.Div(["Arrastra aquí tu CSV o ",html.A("elígelo")]),
            style={"width": "100%", "height": "60px", "lineHeight": "60px", "borderWidth": "1px","borderStyle": "dashed","borderRadius": "5px", "textAlign": "center" ,"backgroundColor": "white"},
        ),
        html.P(["¿No tienes uno? ", html.A("Descarga la plantilla",href= "/assets/plantilla_privadas.csv" ,download="plantilla_privadas.csv")]),
        html.Div(id= "resultado_csv"),
    ],
)
