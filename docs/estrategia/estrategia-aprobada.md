# Estrategia de trading de Alex Ruiz para 2027 (aprobada)

**Estado:** `aprobada`. Recibido el 22 de diciembre de 2026. Jhon Pareja indicó que el texto anterior de reglas fue un error. Este documento sustituye ese borrador. Jhon la dio por aprobada el 22 de diciembre de 2026, con estas aclaraciones suyas: estilo day trading; el máximo y el mínimo del Fibonacci son los más recientes; se toman en la mecha. El 23 de diciembre de 2026 añadió el sentido del trazo: en una venta, del máximo al mínimo; en una compra, del mínimo al máximo. Ese mismo día definió el soporte y la resistencia del diario: la resistencia es el máximo más actual y el soporte es el mínimo más actual. El 25 de diciembre de 2026 definió el riesgo de la cuenta, con independencia del tamaño del capital: para cuidar el capital, 0,50% del capital total; como tope habitual, 1% o menos; y 2% como máximo solo en operaciones con un porcentaje de acierto verdaderamente alto. Ese mismo día definió el tamaño del lote: en Forex, 1 lote estándar son 100.000 unidades de la divisa base; en oro, 1 lote estándar son 100 onzas troy, y el valor nominal es 100 por el precio actual. El margen para abrir depende del apalancamiento. Jhon lo pone en el broker y solo él lo cambia, a mano. El sistema no lo modifica. El número del apalancamiento sigue sin guardarse. Qué cuenta como acierto verdaderamente alto, el capital de la cuenta y la distancia al stop siguen sin definir. Los puntos que el PDF y Jhon no definieron siguen en `null` y no se inventan. El sistema no debe proponer una operación si le falta un dato necesario para esa regla.

**Fuente:** `/cursor/stores/bc-84e19bb6-3e31-4e9c-9f7c-f038ed3a2030/uploads/Estrategia de trading de Alex Ruiz para 2027.pdf` (2 páginas, texto extraído). El PDF se presenta como «Estrategia de trading de Alex Ruiz para 2027», fechado «Dec 22, 2026 · John».

El PDF dice que este resumen sale de la transcripción completa de un vídeo de YouTube (26:54, 12 de diciembre de 2026) y que **los gráficos no se han revisado**.

---

## Texto del PDF (paráfrasis cercana y citas)

### Idea general

Cita del PDF: «La estrategia opera retrocesos a favor de la dirección del mercado, y solo entra cuando tres temporalidades están alineadas.»

### Temporalidades

Cita: «Cada estilo usa tres gráficos: el grande da la dirección, el intermedio confirma la estructura y el pequeño marca la entrada. Alex Ruiz opera a diario en day trading.»

| Estilo | Grande (dirección) | Intermedia (estructura) | Pequeña (entrada) |
|---|---|---|---|
| Swing trading | Semanal | Diario | 1 hora |
| Day trading | Diario | 1 hora | 5 minutos |
| Scalping | 1 hora | 5 minutos | 1 minuto |

### Pasos en day trading

Cita: «Solo se entra cuando el diario, 1 hora y 5 minutos apuntan al mismo lado. El ejemplo es una venta (corto); en una compra (largo) se aplica a la inversa.»

1. **Dirección (diario).** Buscar el precio en un soporte o resistencia, desacelerando o rompiendo sin confirmar. Eso da la dirección de las próximas 2 o 3 velas.
2. **Estructura (1 hora).** Esperar el cambio de estructura a favor del diario. En el ejemplo, el precio rompe los mínimos crecientes y la media móvil de 50.
3. **Retroceso (1 hora).** Trazar Fibonacci sobre el impulso y esperar a que el precio retroceda 1/3, 1/2 o 2/3. Si no llega a 1/3, no se entra.
4. **Entrada (5 minutos).** Entrar tras la ruptura, el cierre y la confirmación por debajo de la media móvil de 50.
5. **Stop loss.** Colocarlo en el 0,618 de Fibonacci.
6. **Take profit.** Cerrar la posición en tres partes:
   - 50% en el mínimo anterior (el máximo anterior en una compra).
   - 25% en la extensión máxima de Fibonacci.
   - 25% cuando el precio rompa la media móvil exponencial (EMA) de 50. Él usa la de 5 minutos, la más agresiva; la de 15 es intermedia y la de 1 hora, conservadora.

### Cuándo no operar

Cita: «Cualquiera de estas cinco situaciones descarta la operación:»

- Hace falta un párrafo para justificar la entrada.
- Se están forzando niveles o temporalidades para que encaje.
- El precio está a mitad de camino entre dos niveles.
- No se ha descansado bien el día anterior.
- Es la primera ruptura de un soporte o una resistencia obvios.

### Riesgo y resultados

Cita: «Alex Ruiz declara cerca de un 30% anual, con cifras de su sistema anterior, que cerraba el 100% en el máximo o mínimo anterior. Antes de cada entrada calcula 1R: lo que pierde si salta el stop.»

| Métrica | Valor declarado |
|---|---|
| Operaciones al año | 77 |
| Porcentaje de acierto | 57% |
| Ganancia media por operación ganadora | 1,19% de la cuenta |
| Pérdida media por operación perdedora | 0,68% de la cuenta |
| Resultado medio por operación | 0,39% de la cuenta |

El PDF presenta estas cifras como declaradas, no como resultados comprobados en este documento.

### Puntos que el propio PDF marca como sin validar

Cita: «El sistema para 2027 todavía está en pruebas, así que conviene probarlo en demo o con backtesting antes de arriesgar dinero.»

- Cierres parciales: el reparto 50/25/25 no tiene resultados reales. Las rentabilidades de 27% y 31% que muestra para 2027 son escenarios hipotéticos.
- Stop loss: quiere moverlo a zonas menos obvias, pero aún no ha decidido dónde.
- Extensión máxima de Fibonacci: no dice qué nivel exacto usa.
- Retroceso de 2/3: supera el 0,618, y no aclara dónde va el stop en ese caso.
- Las 5.653 pruebas del título: no se explican en el vídeo.
- Interés comercial: el vídeo promociona su comunidad de pago, Trading Lab.

---

## Huecos que el PDF no define

Estos puntos no están definidos en el PDF. No se rellenan.

1. Qué cuenta como «desacelerando» o «rompiendo sin confirmar». El soporte y la resistencia del diario ya están definidos: Jhon dijo el 23 de diciembre de 2026 que la resistencia es el máximo más actual y el soporte es el mínimo más actual.
2. Qué son las «próximas 2 o 3 velas» en la práctica de la entrada: si es solo dirección esperada o una ventana de validez.
3. Cómo se reconoce el cambio de estructura en 1 hora, más allá del ejemplo de romper mínimos crecientes y la media móvil de 50. En una compra, el PDF solo dice que se aplica a la inversa, sin detallar el ejemplo invertido.
4. Si la «media móvil de 50» de los pasos 2 y 4 es simple o exponencial. El take profit del 25% sí nombra la EMA de 50.
5. El PDF no dice qué máximo y qué mínimo anclan el Fibonacci. Jhon aclaró el 22 de diciembre de 2026 que tienen que ser los más recientes, tomados en la mecha. El 23 de diciembre de 2026 aclaró el sentido: si es una venta, del máximo al mínimo; si es una compra, del mínimo al máximo.
6. Si 1/3, 1/2 y 2/3 deben coincidir con niveles de Fibonacci concretos, y si el precio tiene que tocar, cerrar o quedarse en esa zona.
7. Dónde va el stop si el retroceso llega a 2/3, que el propio PDF dice que supera el 0,618.
8. Qué ruptura, qué cierre y qué confirmación exige la entrada en 5 minutos, y a qué se refiere «por debajo» (o por encima, en compra) de la media móvil de 50.
9. Qué nivel es la «extensión máxima de Fibonacci».
10. En qué orden o bajo qué condición se ejecutan los tres cierres parciales si el precio no llega a todos los objetivos, y qué pasa con el resto de la posición.
11. Si la EMA de 50 del tercer cierre es siempre la de 5 minutos, o si se puede elegir 15 minutos o 1 hora. El PDF describe las tres y dice que él usa la de 5 minutos.
12. Cuánto se arriesga por operación. El PDF dice que antes de cada entrada se calcula 1R, pero no fija un porcentaje de la cuenta. El 23 de diciembre de 2026 Jhon pidió que, antes del SÍ o el NO, el chat le pregunte el lotaje de esa operación. El 25 de diciembre de 2026 definió el riesgo, con independencia del capital: 0,50% del capital total para cuidar el capital, 1% o menos como tope habitual, y 2% como máximo solo si el acierto es verdaderamente alto. Ese mismo día definió el tamaño del lote: en Forex, 100.000 unidades de la divisa base; en oro, 100 onzas troy, con valor nominal igual a 100 por el precio actual. El margen depende del apalancamiento. Jhon lo pone en el broker y solo él lo cambia, a mano. El sistema no lo modifica. El número del apalancamiento sigue sin guardarse. Siguen sin definir qué cuenta como acierto verdaderamente alto, el capital de la cuenta y la distancia al stop. Eso no fija un lotaje por defecto.
13. Símbolos, sesión u horario, y filtro de noticias.
14. Los pasos concretos de swing trading y de scalping. El PDF detalla pasos solo para day trading.
15. Cómo se aplica en la práctica cada veto de «cuándo no operar» (qué es un párrafo, forzar niveles, mitad de camino, descanso, primera ruptura obvia), salvo el enunciado literal.
16. Si el stop debe quedarse en el 0,618 o moverse a zonas menos obvias. El PDF dice que aún no se ha decidido dónde moverlo.

---

## Borrador estructurado (no aprobado)

Los campos que el PDF no define quedan en `null` a propósito.

```yaml
estado: aprobada
aprobada_por: Jhon Pareja
fecha_aprobacion: "2026-12-22"
fuente:
  documento: "Estrategia de trading de Alex Ruiz para 2027.pdf"
  paginas: 2
  origen_declarado: transcripcion_video_youtube
  duracion_video: "26:54"
  fecha_video: "2026-12-12"
  graficos_revisados: false
idea:
  tipo: retrocesos_a_favor_de_la_direccion
  requiere_tres_temporalidades_alineadas: true
estilos:
  swing_trading:
    grande: semanal
    intermedia: diario
    pequena: 1h
    pasos_detallados: null
  day_trading:
    grande: diario
    intermedia: 1h
    pequena: 5m
    estilo_operado_a_diario_segun_pdf: true
  scalping:
    grande: 1h
    intermedia: 5m
    pequena: 1m
    pasos_detallados: null
day_trading:
  alineacion_requerida:
    - diario
    - 1h
    - 5m
  ejemplo_del_pdf: venta
  compra: inversa
  direccion:
    temporalidad: diario
    ubicacion: soporte_o_resistencia
    lectura: desacelerando_o_rompiendo_sin_confirmar
    definicion_soporte_resistencia:
      resistencia: maximo_mas_actual
      soporte: minimo_mas_actual
      temporalidad: diario
      mecha: true
      aclaracion_de_jhon: "2026-12-23"
    definicion_desacelerando: null
    definicion_rompiendo_sin_confirmar: null
    horizonte_declarado: proximas_2_o_3_velas
    uso_operativo_del_horizonte: null
  estructura:
    temporalidad: 1h
    condicion: cambio_de_estructura_a_favor_del_diario
    ejemplo_venta: ruptura_de_minimos_crecientes_y_media_movil_50
    ejemplo_compra_detallado: null
    definicion_cambio_de_estructura: null
    tipo_media_movil_50: null
  retroceso:
    temporalidad: 1h
    trazar_fibonacci_sobre: el_impulso
    definicion_impulso_y_anclas: maximo_y_minimo_mas_recientes
    aclaracion_de_jhon: "el maximo y el minimo tienen que ser los mas recientes"
    estilo_indicado_por_jhon: day_trading
    temporalidad_del_trazo_en_day_trading: 1h
    mecha_o_cuerpo: mecha
    sentido_del_trazo:
      si_es_venta: del_maximo_al_minimo
      si_es_compra: del_minimo_al_maximo
      aclaracion_de_jhon: "2026-12-23"
    ventana_velas: null
    niveles_espera:
      - "1/3"
      - "1/2"
      - "2/3"
    equivalencia_con_ratios_fibonacci: null
    minimo_para_entrar: "1/3"
    si_no_llega_a_1_3: no_entrar
    definicion_toque_cierre_o_zona: null
  entrada:
    temporalidad: 5m
    venta: ruptura_cierre_y_confirmacion_por_debajo_de_media_movil_50
    compra: inversa
    definicion_ruptura_cierre_confirmacion: null
    tipo_media_movil_50: null
  stop_loss:
    ubicacion_declarada: fibonacci_0.618
    stop_si_retroceso_llega_a_2_3: null
    mover_a_zonas_menos_obvias: no_decidido_en_el_pdf
  take_profit:
    cierres_parciales:
      - porcentaje: 50
        venta: minimo_anterior
        compra: maximo_anterior
      - porcentaje: 25
        objetivo: extension_maxima_fibonacci
        nivel_exacto: null
      - porcentaje: 25
        objetivo: ruptura_ema_50
        temporalidad_usada_por_alex: 5m
        temporalidad_intermedia_mencionada: 15m
        temporalidad_conservadora_mencionada: 1h
        temporalidad_obligatoria: null
    gestion_si_no_se_alcanzan_todos_los_objetivos: null
no_operar_si:
  - hace_falta_un_parrafo_para_justificar_la_entrada
  - se_fuerzan_niveles_o_temporalidades
  - precio_a_mitad_de_camino_entre_dos_niveles
  - no_se_ha_descansado_bien_el_dia_anterior
  - primera_ruptura_de_soporte_o_resistencia_obvios
  definiciones_operativas: null
riesgo:
  calculo_previo: 1R_perdida_si_salta_el_stop
  riesgo_porcentaje_cuenta:
    para_cuidar_capital: 0.50
    tope_habitual: 1
    maximo_solo_si_acierto_verdaderamente_alto: 2
    definido_por: Jhon Pareja
    fecha: "2026-12-25"
    independiente_del_tamano_del_capital: true
    que_cuenta_como_acierto_verdaderamente_alto: null
    capital_de_la_cuenta: null
  tamano_lote:
    forex_unidades_divisa_base: 100000
    oro_onzas_troy: 100
    oro_valor_nominal: cien_por_precio_actual
    oro_precio_fijo: false
    margen_depende_del_apalancamiento: true
    apalancamiento: null
    apalancamiento_lo_pone_jhon_en_el_broker: true
    solo_jhon_lo_cambia_a_mano: true
    el_sistema_no_modifica_el_apalancamiento: true
    definido_por: Jhon Pareja
    fecha: "2026-12-25"
  simbolos: null
  sesion_u_horario: null
  noticias: null
resultados_declarados:
  rentabilidad_anual_declarada: cerca_de_30_por_ciento
  origen_de_esa_cifra: sistema_anterior_cierre_100_en_maximo_o_minimo_anterior
  operaciones_al_ano: 77
  porcentaje_acierto: 57
  ganancia_media_ganadora_pct_cuenta: 1.19
  perdida_media_perdedora_pct_cuenta: 0.68
  resultado_medio_pct_cuenta: 0.39
  cifras_comprobadas_en_este_pdf: false
puntos_sin_validar_segun_pdf:
  cierres_50_25_25: sin_resultados_reales
  rentabilidades_2027_27_y_31: escenarios_hipoteticos
  stop_en_zonas_menos_obvias: no_decidido
  extension_maxima_fibonacci: nivel_no_indicado
  retroceso_2_3_supera_0_618: stop_no_aclarado
  pruebas_5653: no_explicadas_en_el_video
  interes_comercial: comunidad_de_pago_Trading_Lab
  recomendacion_del_pdf: probar_en_demo_o_backtesting
```
