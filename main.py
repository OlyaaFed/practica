import sys
from PyQt5.QtWidgets import QApplication
from ui import FaceRecognitionApp

if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = FaceRecognitionApp()
    main_window.show()
    sys.exit(app.exec_())