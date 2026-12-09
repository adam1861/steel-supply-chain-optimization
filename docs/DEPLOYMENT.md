# Hosting

Live demo: https://steelplan-adam1861.onrender.com

The production service deploys the `main` branch of this repository.

The app uses Streamlit's persistent Python server and WebSocket sessions. Render is the selected host. Vercel Functions do not provide the server lifecycle this interface expects; moving there would require a different frontend and a suitable optimization backend.

Render configuration:

- Runtime: Python 3.11 (`PYTHON_VERSION=3.11.11`)
- Build: `pip install -r requirements.txt`
- Start: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`
- Plan: free; no database or persistent disk required
- Health endpoint: `/_stcore/health`

Render free services sleep after inactivity. The archived dashboard needs no solver on initial load; live scenarios have a 60-second maximum solver budget, and only one solve runs at a time per process. Results persist in the visitor's Streamlit session and are lost when that session or instance ends. Scenario edits are not written to disk. This is a public portfolio demo without authentication or durable job storage.

To create another instance, connect the GitHub repository in Render, choose the commands above and set the Python version. See [Render deployment documentation](https://render.com/docs/deploys) and [health checks](https://render.com/docs/health-checks).
