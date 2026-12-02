# Calculadora científica (FastAPI + Uvicorn)

Web app sencilla con UI de calculadora científica y una API REST en Python.

## Estructura

```
calculadora/
├── app/
│   ├── main.py          # FastAPI: rutas de la API y servidor de la UI
│   ├── calculator.py    # Motor de cálculo seguro (AST, sin eval)
│   └── static/          # UI: index.html, styles.css, app.js
├── tests/test_api.py
├── requirements.txt
└── Dockerfile
```

## Ejecutar en local

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abre http://localhost:8000 (UI) o http://localhost:8000/docs (Swagger).

## Ejecutar con Docker

```bash
docker build -t calculadora .
docker run -p 8000:8000 calculadora
```

## API

| Método | Ruta              | Descripción                         |
|--------|-------------------|-------------------------------------|
| POST   | `/api/evaluate`   | Evalúa una expresión                |
| GET    | `/api/functions`  | Lista funciones, constantes y operadores |
| GET    | `/api/health`     | Estado del servicio                 |

```bash
curl -X POST http://localhost:8000/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{"expression": "sin(30) + 2^3 * sqrt(16)", "angle_mode": "deg"}'
# {"expression":"sin(30) + 2^3 * sqrt(16)","result":32.5,"angle_mode":"deg"}
```

Soporta `+ - * / % ^ !`, paréntesis, `pi`, `e`, `ans`, trigonométricas (DEG/RAD),
hiperbólicas, `ln`, `log`, `log2`, `exp`, `sqrt`, `cbrt`, `root`, `abs`, `fact`,
`floor`, `ceil`, `round`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
