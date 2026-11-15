# Deploy ClimaLens UAE

This project is a Flask web app. The Render Blueprint is defined in `render.yaml`.

## Publish

1. Create a GitHub repository and add this project, including `data/`, `static/`, `templates/`, `server.py`, and `stats_engine.py`.
2. In Render, choose **New → Blueprint**, then connect the GitHub repository.
3. Render reads `render.yaml` and creates the web service. When the deploy finishes, use its `onrender.com` URL to share the app.

The service uses `gunicorn server:app` and binds to Render's assigned `$PORT`. The local `.venv` is excluded from Git; dependencies are installed from `requirements.txt`.

The free web service may sleep when idle, so its first request after a quiet period can take longer to load.
