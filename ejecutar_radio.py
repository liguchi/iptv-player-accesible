"""
Lanzador de Radio Broadcaster Accesible desde la raíz del proyecto.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from radio_broadcaster.app import main

if __name__ == "__main__":
    main()
