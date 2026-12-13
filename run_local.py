import os, sys
os.environ["USE_SQLITE"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))
from app import app
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
