import sys
import os

# Asegurar que el directorio 'src' sea localizable por el importador de Python
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from src.app import Application

if __name__ == "__main__":
    app = Application()
    app.run()
