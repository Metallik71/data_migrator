import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QLineEdit, QTextEdit, 
                             QComboBox, QProgressBar, QFileDialog, QMessageBox,
                             QGroupBox, QTabWidget, QTableWidget, QTableWidgetItem,
                             QCheckBox)
from PyQt5.QtCore import QThread, pyqtSignal
import core

class MigrationThread(QThread):
    """Поток для выполнения миграции"""
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, file_path, db_config, table_name):
        super().__init__()
        self.file_path = file_path
        self.db_config = db_config
        self.table_name = table_name
    
    def run(self):
        try:
            self.progress.emit(10)
            
            # Чтение файла
            df = core.DataMigrator.read_file(self.file_path)
            self.progress.emit(30)
            
            # Анализ данных
            analysis = core.DataMigrator.analyze_data(df)
            self.progress.emit(50)
            
            # Генерация SQL с учетом типа БД
            sql_commands = core.DataMigrator.generate_sql(
                self.table_name, 
                analysis['columns'], 
                df, 
                self.db_config['type']  # Передаем тип БД
            )
            self.progress.emit(70)
            
            # Выполнение миграции
            success = core.DataMigrator.execute_migration(self.db_config, sql_commands)
            self.progress.emit(100)
            
            self.finished.emit(success, "Миграция завершена успешно!" if success else "Ошибка миграции")
            
        except Exception as e:
            self.finished.emit(False, f"Ошибка: {str(e)}")

class MainWindow(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self):
        super().__init__()
        self.current_file = None
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle('Мигратор данных - CSV/Excel в SQL')
        self.setGeometry(100, 100, 800, 600)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # 1. Выбор файла
        file_group = QGroupBox("1. Выбор файла данных")
        file_layout = QVBoxLayout(file_group)
        
        file_btn_layout = QHBoxLayout()
        self.file_label = QLabel("Файл не выбран")
        self.browse_btn = QPushButton("Выбрать файл...")
        self.browse_btn.clicked.connect(self.browse_file)
        
        file_btn_layout.addWidget(self.file_label)
        file_btn_layout.addWidget(self.browse_btn)
        file_layout.addLayout(file_btn_layout)
        
        layout.addWidget(file_group)
        
        # 2. Настройки БД
        db_group = QGroupBox("2. Настройки базы данных")
        db_layout = QVBoxLayout(db_group)
        
        # Тип БД и имя таблицы
        db_top_layout = QHBoxLayout()
        db_top_layout.addWidget(QLabel("Тип БД:"))
        self.db_type = QComboBox()
        self.db_type.addItems(['SQLite', 'PostgreSQL', 'MySQL', 'Жора гей'])
        self.db_type.currentTextChanged.connect(self.on_db_type_changed)
        db_top_layout.addWidget(self.db_type)
        
        db_top_layout.addWidget(QLabel("Имя таблицы:"))
        self.table_name = QLineEdit()
        self.table_name.setPlaceholderText("my_table")
        db_top_layout.addWidget(self.table_name)
        db_layout.addLayout(db_top_layout)
        
        # Параметры подключения
        self.connection_widget = QWidget()
        connection_layout = QVBoxLayout(self.connection_widget)
        
        #Настройки для SQLite
        self.sqlite_layout = QHBoxLayout()
        self.sqlite_layout.addWidget(QLabel("Файл БД:"))
        self.sqlite_path = QLineEdit()
        self.sqlite_path.setPlaceholderText("C:/path/to/database.db")
        self.sqlite_layout.addWidget(self.sqlite_path)
        self.sqlite_browse_btn = QPushButton("Обзор...")
        self.sqlite_browse_btn.clicked.connect(self.browse_sqlite_file)
        self.sqlite_layout.addWidget(self.sqlite_browse_btn)
        connection_layout.addLayout(self.sqlite_layout)
        
        #Настройки для Серверных БД
        self.server_layout = QWidget()
        server_form = QVBoxLayout(self.server_layout)
        
        server_row1 = QHBoxLayout()
        server_row1.addWidget(QLabel("Хост:"))
        self.db_host = QLineEdit()
        self.db_host.setText("localhost")
        server_row1.addWidget(self.db_host)
        
        server_row1.addWidget(QLabel("Порт:"))
        self.db_port = QLineEdit()
        self.db_port.setText("3306")  # Порт по умолчанию для MySQL
        server_row1.addWidget(self.db_port)
        server_form.addLayout(server_row1)
        
        server_row2 = QHBoxLayout()
        server_row2.addWidget(QLabel("База данных:"))
        self.db_name = QLineEdit()
        self.db_name.setPlaceholderText("database_name")
        server_row2.addWidget(self.db_name)
        server_form.addLayout(server_row2)
        
        server_row3 = QHBoxLayout()
        server_row3.addWidget(QLabel("Пользователь:"))
        self.db_user = QLineEdit()
        server_row3.addWidget(self.db_user)
        
        server_row3.addWidget(QLabel("Пароль:"))
        self.db_password = QLineEdit()
        self.db_password.setEchoMode(QLineEdit.Password)
        server_row3.addWidget(self.db_password)
        server_form.addLayout(server_row3)
        
        connection_layout.addWidget(self.server_layout)
        db_layout.addWidget(self.connection_widget)
        
        # Тест подключения
        test_layout = QHBoxLayout()
        self.test_btn = QPushButton("Тест подключения")
        self.test_btn.clicked.connect(self.test_connection)
        test_layout.addWidget(self.test_btn)
        test_layout.addStretch()
        db_layout.addLayout(test_layout)
        
        layout.addWidget(db_group)
        
        # 3. Действия
        action_group = QGroupBox("3. Действия")
        action_layout = QHBoxLayout(action_group)
        
        self.preview_btn = QPushButton("Предпросмотр данных")
        self.preview_btn.clicked.connect(self.preview_data)
        action_layout.addWidget(self.preview_btn)
        
        self.generate_btn = QPushButton("Сгенерировать SQL")
        self.generate_btn.clicked.connect(self.generate_sql)
        action_layout.addWidget(self.generate_btn)
        
        self.migrate_btn = QPushButton("Выполнить миграцию")
        self.migrate_btn.clicked.connect(self.start_migration)
        action_layout.addWidget(self.migrate_btn)
        
        layout.addWidget(action_group)
        
        # Прогресс-бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Вкладки для результатов
        self.tabs = QTabWidget()
        
        # Вкладка лога
        self.log_text = QTextEdit()
        self.log_text.setPlaceholderText("Здесь будет отображаться процесс выполнения...")
        self.tabs.addTab(self.log_text, "Лог")
        
        # Вкладка предпросмотра
        self.preview_table = QTableWidget()
        self.tabs.addTab(self.preview_table, "Предпросмотр")
        
        # Вкладка SQL
        self.sql_text = QTextEdit()
        self.tabs.addTab(self.sql_text, "SQL")
        
        layout.addWidget(self.tabs)
        
        # Инициализация UI
        self.on_db_type_changed('SQLite')
        self.log("Приложение запущено. Выберите файл для начала работы.")
    
    def on_db_type_changed(self, db_type):
        """Обновляет UI в зависимости от выбранного типа БД"""
        is_sqlite = db_type == 'SQLite'
        
        # Установка порта по умолчанию в зависимости от типа БД
        if db_type == 'PostgreSQL':
            self.db_port.setText("5432")
        elif db_type == 'MySQL':
            self.db_port.setText("3306")
        
        # Показываем/скрываем соответствующие элементы
        for i in range(self.sqlite_layout.count()):
            widget = self.sqlite_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(is_sqlite)
        
        self.server_layout.setVisible(not is_sqlite)
    
    def browse_file(self):
        """Выбор файла данных"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл данных", "", 
            "Data Files (*.csv *.xlsx *.xls);;CSV Files (*.csv);;Excel Files (*.xlsx *.xls)"
        )
        
        if file_path:
            self.current_file = file_path
            self.file_label.setText(os.path.basename(file_path))
            self.log(f"Выбран файл: {file_path}")
            
            # Предлагаем имя таблицы на основе имени файла
            name = os.path.splitext(os.path.basename(file_path))[0]
            safe_name = ''.join(c if c.isalnum() else '_' for c in name)
            self.table_name.setText(safe_name.lower())
    
    def browse_sqlite_file(self):
        """Выбор файла SQLite"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Выберите файл SQLite", "", "SQLite Database (*.db *.sqlite)"
        )
        
        if file_path:
            self.sqlite_path.setText(file_path)
    
    def test_connection(self):
        """Тестирование подключения к БД"""
        db_config = self.get_db_config()
        if not db_config:
            return
        
        success = core.DataMigrator.test_connection(db_config)
        if success:
            self.log("✓ Подключение к БД успешно")
            QMessageBox.information(self, "Успех", "Подключение к базе данных успешно!")
        else:
            self.log("✗ Ошибка подключения к БД")
            QMessageBox.warning(self, "Ошибка", "Не удалось подключиться к базе данных")
    
    def preview_data(self):
        """Предпросмотр данных"""
        if not self.current_file:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите файл")
            return
        
        try:
            df = core.DataMigrator.read_file(self.current_file)
            analysis = core.DataMigrator.analyze_data(df)
            
            # Отображение в таблице
            self.preview_table.setRowCount(min(10, len(df)))
            self.preview_table.setColumnCount(len(df.columns))
            self.preview_table.setHorizontalHeaderLabels(df.columns)
            
            for i in range(min(10, len(df))):
                for j, col in enumerate(df.columns):
                    self.preview_table.setItem(i, j, QTableWidgetItem(str(df.iloc[i, j])))
            
            self.tabs.setCurrentIndex(1)  # Переключение на вкладку предпросмотра
            self.log(f"Загружено {len(df)} строк, {len(df.columns)} столбцов")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")
    
    def generate_sql(self):
        """Генерация SQL-скриптов"""
        if not self.current_file:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите файл")
            return
        
        table_name = self.table_name.text() or "imported_data"
        if not table_name:
            QMessageBox.warning(self, "Ошибка", "Введите имя таблицы")
            return
        
        try:
            df = core.DataMigrator.read_file(self.current_file)
            analysis = core.DataMigrator.analyze_data(df)
            
            # Получение типа БД для правильного форматирования SQL
            db_config = self.get_db_config()
            db_type = db_config['type']
            
            sql_commands = core.DataMigrator.generate_sql(table_name, analysis['columns'], df, db_type)
            
            # Показываем SQL
            sql_content = sql_commands['create'][0] + "\n\n"
            sql_content += "\n".join(sql_commands['insert'][:10])  # Первые 10 запросов
            
            if len(sql_commands['insert']) > 10:
                sql_content += f"\n\n-- ... и еще {len(sql_commands['insert']) - 10} запросов"
            
            self.sql_text.setPlainText(sql_content)
            self.tabs.setCurrentIndex(2)  # Переключаем на вкладку SQL
            self.log(f"Сгенерирован SQL для таблицы '{table_name}'")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка генерации SQL: {str(e)}")
    
    def start_migration(self):
        """Запуск миграции"""
        if not self.validate_input():
            return
        
        db_config = self.get_db_config()
        table_name = self.table_name.text() or "imported_data"
        
        # Запуск в отдельном потоке
        self.thread = MigrationThread(self.current_file, db_config, table_name)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.finished.connect(self.migration_finished)
        
        self.progress_bar.setVisible(True)
        self.migrate_btn.setEnabled(False)
        self.thread.start()
        
        self.log("Запуск миграции...")
    
    def migration_finished(self, success, message):
        """Завершение миграции"""
        self.progress_bar.setVisible(False)
        self.migrate_btn.setEnabled(True)
        
        self.log(message)
        if success:
            QMessageBox.information(self, "Успех", "Миграция завершена успешно!")
        else:
            QMessageBox.critical(self, "Ошибка", message)
    
    def get_db_config(self):
        """Получает конфигурацию БД из UI"""
        db_type = self.db_type.currentText()
        config = {'type': db_type}
        
        if db_type == 'SQLite':
            config['database'] = self.sqlite_path.text()
        else:
            config.update({
                'host': self.db_host.text(),
                'port': self.db_port.text(),
                'database': self.db_name.text(),
                'user': self.db_user.text(),
                'password': self.db_password.text()
            })
        
        return config
    
    def validate_input(self):
        """Проверка введенных данных"""
        if not self.current_file:
            QMessageBox.warning(self, "Ошибка", "Выберите файл для миграции")
            return False
        
        db_config = self.get_db_config()
        
        if db_config['type'] == 'SQLite':
            if not db_config['database']:
                QMessageBox.warning(self, "Ошибка", "Укажите путь для файла SQLite")
                return False
        else:
            if not all([db_config['host'], db_config['database']]):
                QMessageBox.warning(self, "Ошибка", "Заполните все поля подключения к БД")
                return False
        
        if not self.table_name.text():
            QMessageBox.warning(self, "Ошибка", "Введите имя таблицы")
            return False
        
        return True
    
    def log(self, message):
        """Добавляет сообщение в лог"""
        self.log_text.append(f"{message}")