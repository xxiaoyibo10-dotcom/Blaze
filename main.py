"""程序入口"""
import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    """主函数"""
    app = QApplication(sys.argv) # 创建Qt应用
    
    # 创建主窗口
    window = MainWindow() # 创建主窗口实例
    window.show() # 显示主窗口
    
    sys.exit(app.exec_()) # 进入事件循环


if __name__ == "__main__":
    main()


