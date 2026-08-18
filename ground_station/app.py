"""
Aerostat GCS - Application Main Bootstrap
Initializes High-DPI scaling, Qt Event Loop, Theme Manager, and Main Window.
"""
import sys
import logging
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from .config import config
from .theme_manager import theme_manager
from .main_window import MainWindow

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("GCSApplication")

def main():
    # Enable High DPI Scaling for crisp fonts and icons on 4K/Retina displays
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Aerostat Ground Control Station")
    app.setOrganizationName("Aerostat Surveillance Systems")

    # Set initial theme from persistent config
    initial_theme = config.get("theme", "dark")
    theme_manager.set_theme(initial_theme)

    window = MainWindow()
    window.show()

    logger.info("Aerostat Ground Control Station Initialized.")
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
