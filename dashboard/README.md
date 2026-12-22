# Dashboard

React + Vite + Recharts. It reads everything from the FastAPI service.

    npm install
    npm run dev          # http://localhost:5173

The API must be running first (from the project root: `uvicorn api.main:app --reload`).
To point at another API address, create `dashboard/.env` containing `VITE_API_URL=https://your-api.example.com`.
