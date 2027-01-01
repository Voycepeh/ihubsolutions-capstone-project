# iHub Solver Playground

**[Launch the live playground](https://ihub-solver-playground.vercel.app/)** · [API reference](https://ihub-solver-playground.vercel.app/docs)

A browser-based demonstration of the final packing solver. The same-origin HTML/CSS/JavaScript interface and FastAPI endpoint are hosted together as a Vercel Python function. Each request calls the maintained `bin_packing_3d.solve_order()` directly in memory, without duplicating packing rules, modifying the engine, running a separate service, or storing input data.

## Features

1. Edit synthetic order items, box catalogue and packing configuration.
2. Call Fast, Best, or both with the same inputs. The synthetic default contains five SKUs and nine physical items, with actual v2 Box2 and Box4 carton dimensions. It shows Fast requiring three cartons and Best proving that two suffice under the unchanged default packing rules.
3. Inspect carton counts, utilization, solver runtime, API time, validation, proof status and per-carton XYZ placements.
4. Rotate the 3D packing view, view all cartons together or switch to an individual carton and inspect actual request/response JSON.
5. Use interactive OpenAPI documentation at `/docs`.

## Deploy to Vercel

The current public demo is deployed to its own Vercel project, `ihub-solver-playground`. It was deployed by uploading runtime source files directly; automatic GitHub deployments are not configured. The following instructions are for setting up Git-connected deployments if desired.

The repository includes `pyproject.toml` specifying the Vercel entrypoint, Python 3.12 (compatible with the pinned OR-Tools release), and only the runtime dependencies required by the playground. Existing notebook dependencies in the root `requirements.txt` are unchanged.

1. Sign in at [Vercel](https://vercel.com/new), import the GitHub repository.
2. Select the repository root as the Root Directory and FastAPI as the framework preset if prompted. Vercel detects `deployment.app:app` from `pyproject.toml`.
3. Keep default build settings; do not set a custom install, build or output directory. No environment variables or secrets are needed.
4. Deploy the PR branch as a preview to validate both solver modes before merging. Use `main` for production deployment after review.
5. Open the assigned HTTPS URL at `/`; Swagger is at `/docs` and health check at `/health`.

`vercel.json` sets a 30-second maximum function duration and excludes benchmark data, notebooks, reports and tests from the function bundle. Vercel invokes Python on demand and may reuse warm instances. The browser and API share the same URL. Static assets can be promoted to the CDN.

Vercel's Python function has a standard 500 MB uncompressed bundle limit. Verify the actual build and run both modes on the preview before publishing. See [FastAPI on Vercel](https://vercel.com/docs/frameworks/backend/fastapi) and [Python runtime](https://vercel.com/docs/functions/runtimes/python).

## Run for development

From the repository root, install the deployment dependencies and start the development server:

```sh
python -m pip install -r deployment/requirements.txt httpx pytest
python -m uvicorn deployment.app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and use the preloaded synthetic example. Tests: `python -m pytest deployment/check_app.py -q`.

## API and limits

`POST /pack` takes `items`, `boxes`, and `config` using the maintained solver's field names. It returns `mode`, `api_elapsed_ms` (including Python call overhead) and the unmodified serialized `PackingResult` as `result`. Units are millimetres and kilograms. See the interactive schema for details.

The app limits requests to 32 KiB, 24 physical items, eight carton types, 5 seconds of Best search and one in-flight solve per function instance. The Best search budget is not a hard elapsed deadline; the Vercel function itself has a 30-second maximum duration. The local development server does not enforce the platform timeout. Busy requests return 429. Invalid or infeasible requests return 422. These are demo constraints, not changes to the engine's capabilities.

Only synthetic/example inputs should be submitted to a public demo. No database or persistent input storage is used. This is not a production service; production use would need authentication, distributed rate limiting, monitoring and capacity testing.
