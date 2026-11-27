# Web (W7)

Landing + demo estática, alojada fuera de la DGX (raspi o hosting gratuito). El navegador llama directamente a la URL del backend elegido en [`backends.json`](backends.json), con la cabecera `ngrok-skip-browser-warning: 1`, y consulta `/health` de cada backend cada 30 s.

Para desarrollar sin DGX, levanta el backend del esqueleto en local (responde con stubs):

```bash
uv run uvicorn asesor.api.app:app --port 8000
```

y apunta la web a `http://localhost:8000`.

Pendiente de decidir: tecnología del frontend, hosting y si se trata de tú o de usted. Maqueta de referencia: [`docs/mockup/project/Main.dc.html`](../docs/mockup/project/Main.dc.html).
