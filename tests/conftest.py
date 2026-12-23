"""Las pruebas no salen a Dukascopy. La actualización real corre al arrancar el programa."""

import os

os.environ["ACTUALIZAR"] = "0"
os.environ["TELEGRAM"] = "0"
os.environ["VIGILAR"] = "0"
