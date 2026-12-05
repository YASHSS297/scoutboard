import os
os.environ["DISABLE_SQLALCHEMY_CEXT"] = "1"

from flask import Flask
from config import Config
from routes.main import main_bp

app = Flask(__name__)
app.config.from_object(Config)

# Register routes blueprint
app.register_blueprint(main_bp)

if __name__ == "__main__":
    app.run(debug=True)