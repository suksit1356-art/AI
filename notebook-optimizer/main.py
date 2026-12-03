import sys
from PySide6.QtWidgets import QApplication
from optimizer.ui import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("AI Notebook Resource Optimizer")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
