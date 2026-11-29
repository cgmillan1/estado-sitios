# Estado de los sitios

Revisa cada 15 minutos las webs y apps de Cristian (lista en `sitios.json`).

- Si un sitio falla **2 revisiones seguidas**, abre un aviso en la pestaña **Issues** con la etiqueta `caido`. GitHub te manda un correo.
- Cuando vuelve, comenta la hora y cierra el aviso solo.
- `estado.json` guarda el último estado de cada sitio (lo lee Genesis en la oficina virtual).
- Gratis: corre en GitHub Actions de un repositorio público, sin servidores ni llaves.

Para agregar un sitio, añade una línea en `sitios.json`. Para correrlo a mano: pestaña **Actions**, "Revisar sitios", **Run workflow**.
