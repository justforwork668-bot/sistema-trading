# Sistema de trading — Fase 5

Este programa guarda velas, las pone al día, dibuja hechos del gráfico y carga la estrategia que Jhon Pareja ya aprobó el 22 de diciembre de 2026.

No hay conexión con un broker. No se envían órdenes. No hay botones de comprar o vender. No hay señales. No propone operaciones. En 1 hora dibuja el Fibonacci con el máximo y el mínimo más recientes, en la mecha. Si el mínimo es posterior, el trazo va del máximo al mínimo. Si el máximo es posterior, va del mínimo al máximo.

## Qué hace esta fase

- Descarga velas históricas reales de Dukascopy.
- Las guarda en disco, en `data/candles/`, y anota el índice en `data/market.sqlite`.
- Abre un gráfico en el navegador, en esta dirección: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Deja elegir un símbolo de la lista de **oro** o de la lista de **divisas**, y una temporalidad.
- Carga la estrategia aprobada. En el gráfico, el enlace **Ver la estrategia aprobada** abre esa ficha.
- Abre un chat que vigila la lista, da el contexto del gráfico y solo después pregunta SÍ o NO. El enlace **Abrir el chat** está en el gráfico.

Si cierras el programa y lo vuelves a abrir, las velas siguen ahí porque ya estaban guardadas. Al abrir, el programa pide a Dukascopy las velas nuevas y sigue comprobando mientras está abierto. Así no se queda con el histórico antiguo.

## Cómo arrancar en el Mac

Hace falta Python 3. Abre la Terminal, entra en la carpeta del proyecto y copia estos comandos, uno detrás de otro:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/descargar_historico.py
PYTHONPATH=src python -m app.main
```

La descarga puede tardar, porque pide muchos archivos a la fuente. Cuando termine, abre el navegador en:

```text
http://127.0.0.1:8000
```

Para parar el programa, vuelve a la Terminal y pulsa `Control + C`.

La próxima vez basta con:

```bash
source .venv/bin/activate
PYTHONPATH=src python -m app.main
```

También puedes usar `bash scripts/arrancar.sh`.

## De dónde salen las velas

| Dato | Valor |
|---|---|
| Proveedor | Dukascopy Bank SA, archivo público `datafeed.dukascopy.com` |
| Catálogo de símbolos | `https://freeserv.dukascopy.com/2.0/index.php?path=common%2Finstruments` |
| Nombre del símbolo | El `historical_filename` de Dukascopy, por ejemplo `XAUUSD` o `EURUSD` |
| Zona horaria de origen | UTC |
| Zona horaria guardada | UTC |
| Precio del gráfico | Bid |
| Ask | Se guarda aparte, en las mismas filas, cuando Dukascopy publica el archivo ASK |
| Volumen | Volumen de Dukascopy, en millones de unidades. **No** es volumen de ticks de MetaTrader |
| Precio medio | No se usa. No se calcula un mid inventado |

TradingView no es la fuente. No se scrapea TradingView y no se usa una API no oficial de TradingView.

Estos precios sirven para ver el gráfico y probar el almacén. **No** son el precio del broker con el que Jhon operará más adelante. Cada broker puede cotizar un bid y un ask distintos.

## Símbolos

El oro y las divisas van en listas separadas.

- **Oro:** todos los cruces cuyo instrumento en el catálogo de Dukascopy tiene base `XAU`, y que además se pudieron descargar.
- **Divisas:** pares del mismo catálogo en los que las dos partes son divisas. No entran metales ni criptoactivos que Dukascopy nombra con seis letras, como Aave contra dólar. Solo se muestran los pares que se pudieron descargar.

No se añade un símbolo que la fuente no nombre. Si un símbolo del catálogo no se pudo descargar, queda fuera del gráfico y se anota en `data/informe_descarga.json`.

Jhon todavía no ha elegido un broker. Esta lista es la de Dukascopy, no la de un broker concreto.

Cruces de oro cargados, los 26 que nombra el catálogo:

`XAUAED`, `XAUAUD`, `XAUCAD`, `XAUCHF`, `XAUCNH`, `XAUCZK`, `XAUDKK`, `XAUEUR`, `XAUGBP`, `XAUHKD`, `XAUHUF`, `XAUILS`, `XAUJPY`, `XAUMXN`, `XAUNOK`, `XAUNZD`, `XAUPLN`, `XAURON`, `XAUSAR`, `XAUSEK`, `XAUSGD`, `XAUTHB`, `XAUTRY`, `XAUUSD`, `XAUXAG`, `XAUZAR`.

`XAUXAG` es oro contra plata. El catálogo lo lista como cruce de oro, así que entra en la lista de oro y no en la de divisas.

Pares de divisas cargados, los 298 que quedan en el catálogo después de quitar metales y cripto:

`AEDCNH`, `AEDCZK`, `AEDHKD`, `AEDHUF`, `AEDJPY`, `AEDMXN`, `AEDRON`, `AEDSAR`, `AEDTHB`, `AEDTRY`, `AEDZAR`, `AUDAED`, `AUDCAD`, `AUDCHF`, `AUDCNH`, `AUDCZK`, `AUDDKK`, `AUDHKD`, `AUDHUF`, `AUDILS`, `AUDJPY`, `AUDMXN`, `AUDNOK`, `AUDNZD`, `AUDPLN`, `AUDRON`, `AUDSAR`, `AUDSEK`, `AUDSGD`, `AUDTHB`, `AUDTRY`, `AUDUSD`, `AUDZAR`, `CADAED`, `CADCHF`, `CADCNH`, `CADCZK`, `CADDKK`, `CADHKD`, `CADHUF`, `CADILS`, `CADJPY`, `CADMXN`, `CADNOK`, `CADPLN`, `CADRON`, `CADSAR`, `CADSEK`, `CADSGD`, `CADTHB`, `CADTRY`, `CADZAR`, `CHFAED`, `CHFCNH`, `CHFCZK`, `CHFDKK`, `CHFHKD`, `CHFHUF`, `CHFILS`, `CHFJPY`, `CHFMXN`, `CHFNOK`, `CHFPLN`, `CHFRON`, `CHFSAR`, `CHFSEK`, `CHFSGD`, `CHFTHB`, `CHFTRY`, `CHFZAR`, `CNHCZK`, `CNHHKD`, `CNHHUF`, `CNHJPY`, `CNHMXN`, `CNHTHB`, `CNHTRY`, `CNHZAR`, `CZKHUF`, `CZKJPY`, `CZKTHB`, `CZKTRY`, `DKKAED`, `DKKCNH`, `DKKCZK`, `DKKHKD`, `DKKHUF`, `DKKILS`, `DKKJPY`, `DKKMXN`, `DKKRON`, `DKKSAR`, `DKKTHB`, `DKKTRY`, `DKKZAR`, `EURAED`, `EURAUD`, `EURCAD`, `EURCHF`, `EURCNH`, `EURCZK`, `EURDKK`, `EURGBP`, `EURHKD`, `EURHUF`, `EURILS`, `EURJPY`, `EURMXN`, `EURNOK`, `EURNZD`, `EURPLN`, `EURRON`, `EURSAR`, `EURSEK`, `EURSGD`, `EURTHB`, `EURTRY`, `EURUSD`, `EURZAR`, `GBPAED`, `GBPAUD`, `GBPCAD`, `GBPCHF`, `GBPCNH`, `GBPCZK`, `GBPDKK`, `GBPHKD`, `GBPHUF`, `GBPILS`, `GBPJPY`, `GBPMXN`, `GBPNOK`, `GBPNZD`, `GBPPLN`, `GBPRON`, `GBPSAR`, `GBPSEK`, `GBPSGD`, `GBPTHB`, `GBPTRY`, `GBPUSD`, `GBPZAR`, `HKDCZK`, `HKDHUF`, `HKDJPY`, `HKDMXN`, `HKDTHB`, `HKDTRY`, `HKDZAR`, `ILSAED`, `ILSCNH`, `ILSCZK`, `ILSHKD`, `ILSHUF`, `ILSJPY`, `ILSMXN`, `ILSRON`, `ILSSAR`, `ILSTHB`, `ILSTRY`, `ILSZAR`, `JPYHUF`, `MXNCZK`, `MXNHUF`, `MXNJPY`, `MXNTHB`, `MXNTRY`, `NOKAED`, `NOKCNH`, `NOKCZK`, `NOKDKK`, `NOKHKD`, `NOKHUF`, `NOKILS`, `NOKJPY`, `NOKMXN`, `NOKRON`, `NOKSAR`, `NOKSEK`, `NOKTHB`, `NOKTRY`, `NOKZAR`, `NZDAED`, `NZDCAD`, `NZDCHF`, `NZDCNH`, `NZDCZK`, `NZDDKK`, `NZDHKD`, `NZDHUF`, `NZDILS`, `NZDJPY`, `NZDMXN`, `NZDNOK`, `NZDPLN`, `NZDRON`, `NZDSAR`, `NZDSEK`, `NZDSGD`, `NZDTHB`, `NZDTRY`, `NZDUSD`, `NZDZAR`, `PLNAED`, `PLNCNH`, `PLNCZK`, `PLNDKK`, `PLNHKD`, `PLNHUF`, `PLNILS`, `PLNJPY`, `PLNMXN`, `PLNNOK`, `PLNRON`, `PLNSAR`, `PLNSEK`, `PLNTHB`, `PLNTRY`, `PLNZAR`, `RONCNH`, `RONCZK`, `RONHKD`, `RONHUF`, `RONJPY`, `RONMXN`, `RONTHB`, `RONTRY`, `RONZAR`, `SARCNH`, `SARCZK`, `SARHKD`, `SARHUF`, `SARJPY`, `SARMXN`, `SARRON`, `SARTHB`, `SARTRY`, `SARZAR`, `SEKAED`, `SEKCNH`, `SEKCZK`, `SEKDKK`, `SEKHKD`, `SEKHUF`, `SEKILS`, `SEKJPY`, `SEKMXN`, `SEKRON`, `SEKSAR`, `SEKTHB`, `SEKTRY`, `SEKZAR`, `SGDAED`, `SGDCNH`, `SGDCZK`, `SGDDKK`, `SGDHKD`, `SGDHUF`, `SGDILS`, `SGDJPY`, `SGDMXN`, `SGDNOK`, `SGDPLN`, `SGDRON`, `SGDSAR`, `SGDSEK`, `SGDTHB`, `SGDTRY`, `SGDZAR`, `THBHUF`, `THBJPY`, `TRYHUF`, `TRYJPY`, `TRYTHB`, `USDCAD`, `USDCHF`, `USDCNH`, `USDCZK`, `USDDKK`, `USDHKD`, `USDHUF`, `USDILS`, `USDJPY`, `USDMXN`, `USDNOK`, `USDPLN`, `USDRON`, `USDSEK`, `USDSGD`, `USDTHB`, `USDTRY`, `USDZAR`, `ZARCZK`, `ZARHUF`, `ZARJPY`, `ZARMXN`, `ZARTHB`, `ZARTRY`.

Si un archivo falló por un corte de red, conviene volver a ejecutar `python scripts/descargar_historico.py`: se reintentan los huecos temporales.

No faltó ningún cruce de oro de los que Jhon citó como ejemplo (`XAUUSD`, `XAUEUR`, `XAUGBP`). La fuente sí los tiene.

## Temporalidades

Objetivo: 1D, 1H, 30m, 15m, 5m y 1m.

Dukascopy publica archivos nativos de **1 minuto**, **1 hora** y **1 día**. En esta fase **no** publicó archivos nativos de 5 minutos, 15 minutos ni 30 minutos: la petición de `BID_candles_min_5.bi5` devolvió 404, igual que la de 15 y 30 minutos. Esas temporalidades se arman solo juntando velas reales de 1 minuto. Si en un tramo no hubo velas de 1 minuto, no se crea una vela de 5, 15 o 30 minutos. No se inventan precios para tapar el hueco del archivo nativo.

El archivo mensual de velas horarias de **diciembre de 2026** puede no estar publicado todavía, porque el mes no ha terminado. Si falta, las horas de los días de diciembre que sí tienen minutos se arman solo con esas velas de 1 minuto.

El archivo anual de velas diarias de **2026** no estaba publicado cuando se preparó esta fase. Las velas diarias de 2026 se arman solo con las velas horarias reales de 2026. Las de 2024 y 2025 salen del archivo diario de Dukascopy, si ese archivo existe para el símbolo.

Las filas de relleno de Dukascopy (volumen 0 y el mismo precio en open, high, low y close, típicas del mercado cerrado) no se dibujan. El hueco se deja como hueco. No se inventan velas para taparlo.

### Ventana descargada

Dukascopy limita cuántas peticiones acepta. Por eso la ventana no es igual en las dos listas. El gráfico usa el bid en ambas.

- Oro, 1m y las velas de 5m, 15m y 30m armadas con esos minutos: 17, 18 y 21 de diciembre de 2026, si el archivo existía.
- Oro, 1H: octubre, noviembre y diciembre de 2026, si el archivo existía.
- Oro, 1D: 2024 y 2025 desde el archivo diario; 2026 desde las horas, si faltaba el archivo anual.
- Ask: se guarda aparte solo si ese archivo ASK ya se había bajado. En esta carga no se siguieron pidiendo archivos ASK nuevos, porque la fuente limita las peticiones. El gráfico muestra el bid.
- Divisas: se pidió el bid de 1 minuto del 18 de diciembre de 2026. Las velas de 5m, 15m, 30m, 1H y 1D de ese día se armaron solo con esos minutos reales. Algunos pares que se bajaron antes conservan también la hora de noviembre de 2026 y el día de 2025, si esos archivos ya se habían guardado.
- Divisas: el gráfico muestra bid.

## Qué se ve en el gráfico

1. Elige **Oro** o **Divisas**.
2. Elige el símbolo.
3. Pulsa 1D, 1H, 30m, 15m, 5m o 1m.
4. Si esa temporalidad no está guardada para ese símbolo, aparece un aviso. No se dibujan velas inventadas.
5. Encima de las velas se marcan swings, rupturas, el rango aún no roto, máximos o mínimos iguales, el ATR y picos del volumen de Dukascopy.

## Cómo se leen los niveles

Esta lectura sirve para contrastar el gráfico con TradingView. No es una regla de entrada. Los umbrales no salen del PDF.

- Un swing máximo es una vela cuyo máximo, en la mecha, es mayor que el de las 2 velas anteriores y las 2 posteriores. El swing mínimo usa el mínimo de la mecha.
- Una ruptura es la primera vela posterior cuyo cierre queda por encima de ese swing máximo, o por debajo de ese swing mínimo.
- El rango actual es el último swing máximo y el último swing mínimo que todavía no tienen esa ruptura, si el máximo queda por encima del mínimo.
- Dos swings del mismo tipo cuentan como iguales si su diferencia no pasa del 10% del ATR de 14.
- El ATR de 14 describe cuánto se mueve el precio. No es una señal.
- Un pico de volumen es una vela cuyo volumen de Dukascopy es al menos el doble de la mediana de las 20 velas anteriores. No es volumen de ticks de MetaTrader. Un pico no mueve ningún stop.

En el diario se marcan la resistencia y el soporte. La resistencia es el máximo más actual y el soporte es el mínimo más actual, en la mecha. El máximo y el mínimo son los swings más recientes, con 2 velas a cada lado.

El Fibonacci se dibuja solo en 1 hora. Usa el swing máximo y el swing mínimo más recientes, en la mecha. Si el mínimo es posterior al máximo, el trazo va del máximo al mínimo. Si el máximo es posterior, va del mínimo al máximo. Los niveles 1/3, 1/2, 0,618 y 2/3 se miden desde el final de ese tramo. Esto no dice cuándo entrar.

Si un nivel no coincide con lo que ves en TradingView, hay que anotarlo. Los precios de Dukascopy pueden no ser los mismos.

Las horas del gráfico están en UTC. Jhon aún no ha dicho en qué zona horaria quiere verlas.

## Cómo se actualizan las velas

Al arrancar, el programa muestra las velas que ya tenía y, a la vez, pide a Dukascopy lo nuevo. Mientras la página está abierta, el gráfico vuelve a leer las velas cada pocos segundos. El símbolo que estás mirando se actualiza primero.

Dukascopy no entrega un precio continuo de cada instante. Publica el archivo de minutos de un día cuando ese día ya está, y publica los ticks de una hora cuando esa hora ya terminó. Si la hora en curso todavía no está publicada, el gráfico se queda con la última vela real y lo vuelve a intentar. No se inventa el precio que falta.

Los minutos armados con ticks usan el bid de esos ticks. El volumen de esas velas es la suma del volumen bid de los ticks. Sigue sin ser el volumen de ticks de MetaTrader.

## Estrategia aprobada

La versión activa es la 1. Está en `docs/reglas-aprobadas/version-1.yaml`. El documento de partida está en `docs/estrategia/`.

Jhon la aprobó el 22 de diciembre de 2026. El programa no pide otra aprobación.

Quedó así, y no se ha añadido nada más:

- El estilo es day trading: diario, 1 hora y 5 minutos.
- El Fibonacci se traza en 1 hora.
- El máximo y el mínimo son los más recientes, medidos en la mecha.
- Si es una venta, el trazo va del máximo al mínimo. Si es una compra, del mínimo al máximo. Jhon lo aclaró el 23 de diciembre de 2026.
- En el diario, la resistencia es el máximo más actual y el soporte es el mínimo más actual. Jhon lo dijo el 23 de diciembre de 2026.
- El riesgo no depende del tamaño del capital. Para cuidar el capital, 0,50% del capital total. El tope habitual es 1% o menos. El 2% queda solo si el acierto es verdaderamente alto. Jhon lo dijo el 25 de diciembre de 2026. Qué cuenta como ese acierto sigue en `null`.
- En Forex, 1 lote estándar son 100.000 unidades de la divisa base. En oro, 1 lote estándar son 100 onzas troy, y el valor nominal es 100 por el precio actual. El margen depende del apalancamiento. Jhon lo pone en el broker y solo él lo cambia, a mano. El sistema no lo modifica.
- Cualquier otro punto que el PDF y Jhon no definieron sigue en `null`.

En la ficha se puede guardar un PDF o un texto. Eso no cambia la versión aprobada y no crea reglas nuevas.

En el YAML, la lista de «cuándo no operar» quedó dentro de `situaciones`, para que el archivo se pueda leer. Las cinco situaciones y el `null` de sus definiciones son los mismos del documento aprobado.

## Chat

En el gráfico, pulsa **Abrir el chat**. El chat está pendiente de todos los símbolos de la lista. Puedes darle prioridad desde el chat, por ejemplo: «prioridad EURUSD». Esa orden solo cambia qué se mira primero. No es una orden al broker.

Para el contexto, pide el análisis, por ejemplo: «Analiza XAUUSD» o «Analiza XAUUSD y EURUSD».

La respuesta va en este orden:

1. Qué se ve en el diario, en 1 hora y en 5 minutos del símbolo pedido.
2. Qué se puede decidir con las reglas aprobadas. Si faltan definiciones, la acción es no operar.
3. Después de ese contexto, recomienda arriesgar el 0,50% del capital total para cuidarlo. Si todavía no está el capital, lo pregunta.
4. Luego pregunta el lotaje. Puedes enviar el número que quieras, mayor que cero.
5. Cuando ya está el lotaje, pregunta SÍ o NO.

No hay un lotaje por defecto. El chat dice qué es 1 lote y su valor nominal con el último cierre. El número de lotes no se calcula mientras falte la distancia al stop. Un SÍ o un NO queda anotado, junto con el capital y el lotaje. No envía ninguna orden. Tienes 12 horas para responder. Si no respondes en ese plazo, la pregunta caduca y un SÍ o un NO tardío ya no cuenta. No propone una operación.

El mismo chat puede contestar en Telegram. En el archivo `.env` del proyecto, que no se sube al repositorio, pon:

```bash
TELEGRAM_BOT_TOKEN=el_token_del_bot
TELEGRAM_CHAT_ID=el_numero_de_tu_chat
```

Esos valores no se pegan en el chat ni se escriben en el código. Si faltan, el chat del programa sigue funcionando y Telegram queda apagado. Solo responde al chat cuyo número esté en `TELEGRAM_CHAT_ID`.

## Comprobar que quedó bien

```bash
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Las pruebas guardan velas, abren otra vez el almacén y comprueban que siguen ahí. También comprueban que no hay rutas ni botones para enviar órdenes.

## Carpetas

- `scripts/descargar_historico.py`: baja el histórico inicial y lo guarda.
- Al abrir el programa, `src/market_data/actualizar.py` pide las velas nuevas.
- `src/market_data/`: lectura de Dukascopy y almacén local.
- `src/chart/`: página del gráfico.
- `src/app/`: arranque del programa local.
- `data/`: velas guardadas. Esta carpeta no se sube al repositorio; se vuelve a llenar con la descarga.
- `docs/estrategia/`: el PDF y el documento de la estrategia aprobada.
- `docs/reglas-aprobadas/`: la versión 1, ya aprobada.
- `src/strategy_kb/`: carga esas reglas y guarda los documentos que se suban.
- `src/assistant/`: el chat del programa, la vigilancia de la lista y Telegram. Da el contexto y después pregunta SÍ o NO.

## Lo que esta fase no hace

- No se conecta a MetaTrader ni a un broker.
- No envía órdenes.
- No manda avisos de trades.
- No calcula entradas.
- No propone operaciones con las reglas aprobadas. Faltan datos que siguen en `null`, y el chat no decide entradas.
- Un SÍ no abre una operación. Solo queda anotado.
- La pregunta SÍ o NO caduca a las 12 horas, como pidió Jhon.
- El Fibonacci del gráfico no dice cuándo entrar.
- El day trading usa diario, 1 hora y 5 minutos. El gráfico muestra esas velas, junto con 30m, 15m y 1m, y marca hechos del precio. No dice cuándo entrar.
