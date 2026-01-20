#!/bin/bash
# Start API in background
uvicorn api.main:app --host 0.0.0.0 --port 8000 &

# Start Dashboard in foreground (so container stays alive)
streamlit run dashboard/admin.py --server.port 8501 --server.address 0.0.0.0
