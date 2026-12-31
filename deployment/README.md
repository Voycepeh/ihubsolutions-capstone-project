# iHub Solver Playground

A browser-based demonstration of the final packing solver. The application serves a static HTML/CSS/JavaScript interface and a FastAPI endpoint from the same origin. It calls the maintained `bin_packing_3d.solve_order()` without changing the engine, duplicating rules, or relying on historical answers.

## Features

1. Edit synthetic order items, box catalogue and packing configuration.
2. Call Fast, Best, or both with the same inputs.
3. Inspect carton counts, utilization, solver runtime, API time, validation, proof status and per-carton XYZ placements.
4. Rotate the 3D packing view, switch cartons and inspect actual request/response JSON.
5. Use interactive OpenAPI documentation at `/docs`.

## Run for development

From the repository root, install the separate deployment dependencies and start the server:

```sh
python -m pip install -r deployment/requirements.txt httpx pytest
python -m uvicorn deployment.app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and use the preloaded synthetic example. Tests: `python -m pytest deployment/check_app.py -q`.

## Host online

The simplest deployment is **one Docker web service**, rather than GitHub Pages plus a second API origin. No database, reverse proxy, or CORS configuration is necessary. GitHub Pages cannot execute the Python/OR-Tools engine.

Example: [Render Docker web service](https://render.com/docs/docker).

1. Create a Web Service linked to this repository and choose the deployment branch (main after approval).
2. Select Docker, keep the root directory and build context at the repository root, and set Dockerfile Path to `deployment/Dockerfile`.
3. Choose the free instance for demonstration only, if available, and set the health check path to `/health`.
4. Deploy, then open the assigned HTTPS URL. The playground is at `/` and Swagger at `/docs`.

The container listens on the host-provided `PORT` (8000 by default). Free hosting may sleep or incur cold starts, so it is not a production service. A hosting account must be connected to publish it.

For another Docker-compatible provider, build from the repository root:

```sh
docker build -f deployment/Dockerfile -t ihub-playground .
docker run --rm -p 8000:8000 ihub-playground
```

## API and limits

`POST /pack` takes `items`, `boxes`, and `config` using the maintained solver's field names. It returns `mode`, `api_elapsed_ms` (including isolated worker overhead) and the unmodified serialized `PackingResult` as `result`. Units are millimetres and kilograms. See the interactive schema for details.

The app limits requests to 32 KiB and 24 physical items, eight carton types, 5 seconds of Best search and one in-flight solve per server process. Each worker is separately bounded to 25 seconds of elapsed time; a hard timeout returns HTTP 504 rather than inventing a packing result. Busy requests return 429. Invalid or infeasible requests return 422. These are demo constraints, not changes to the engine's capabilities.

Only synthetic/example inputs should be submitted to a public demo. No database or persistent input storage is used. The demo is not hardened for production traffic; a production deployment would need authentication, ingress request limits, rate limiting, monitoring and capacity testing.
