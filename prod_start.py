import uvicorn
import sys
import os

# Add root to path
sys.path.append(os.getcwd())

if __name__ == "__main__":
    from backend.main import app
    print("Starting Production-Style Server on Port 8002...")
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="info")
