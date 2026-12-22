import sys
from PyQt6.QtWidgets import QApplication
from core import cache
from ui.main_window import MainWindow


def main():
    cache.init()
    app = QApplication(sys.argv)
    app.setApplicationName("Repackr")
    app.setApplicationDisplayName("Repackr")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
