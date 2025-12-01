import pandas as pd
import sqlite3
import psycopg2
import pymysql
import chardet
from typing import Dict, List, Optional

class DataMigrator:
    """Основной класс для миграции данных"""
    
    # Маппинг типов данных
    TYPE_MAPPING = {
        'int64': 'INTEGER', 'int32': 'INTEGER',
        'float64': 'REAL', 'float32': 'REAL',
        'datetime64[ns]': 'TIMESTAMP', 'bool': 'BOOLEAN', 'object': 'TEXT'
    }
    
    @staticmethod
    def read_file(file_path: str, delimiter: str = ',', encoding: str = 'utf-8') -> pd.DataFrame:
        """Читает CSV или Excel файл"""
        try:
            if file_path.endswith('.csv'):
                # Автоопределение кодировки для CSV
                if encoding == 'auto':
                    with open(file_path, 'rb') as f:
                        encoding = chardet.detect(f.read())['encoding'] or 'utf-8'
                
                df = pd.read_csv(file_path, delimiter=delimiter, encoding=encoding)
            else:
                df = pd.read_excel(file_path)
            
            return df
        except Exception as e:
            raise Exception(f"Ошибка чтения файла: {str(e)}")
    
    @staticmethod
    def analyze_data(df: pd.DataFrame) -> Dict:
        """Анализирует данные и определяет типы столбцов"""
        analysis = {
            'columns': {},
            'row_count': len(df),
            'sample_data': df.head(5).to_dict('records')
        }
        
        for column in df.columns:
            dtype = str(df[column].dtype)
            sql_type = DataMigrator.TYPE_MAPPING.get(dtype, 'TEXT')
            
            analysis['columns'][column] = {
                'sql_type': sql_type,
                'null_count': df[column].isnull().sum(),
                'unique_count': df[column].nunique()
            }
        
        return analysis
    
    @staticmethod
    def generate_sql(table_name: str, columns: Dict, df: pd.DataFrame, db_type: str = 'SQLite') -> Dict[str, List[str]]:
        """Генерирует SQL-запросы"""
        # Определяем кавычки в зависимости от типа БД
        if db_type == 'MySQL':
            quote_char = '`'  
        else:
            quote_char = '"'  
        
        # CREATE TABLE
        columns_sql = []
        for col_name, col_info in columns.items():
            safe_name = f'{quote_char}{col_name}{quote_char}'
            columns_sql.append(f"    {safe_name} {col_info['sql_type']}")
        
        create_sql = f"CREATE TABLE IF NOT EXISTS {quote_char}{table_name}{quote_char} (\n"
        create_sql += ",\n".join(columns_sql)
        create_sql += "\n);"
        
        # INSERT statements
        insert_statements = []
        for _, row in df.iterrows():
            columns_list = []
            values_list = []
            
            for col in df.columns:
                columns_list.append(f'{quote_char}{col}{quote_char}')
                value = row[col]
                
                # Форматирование значений для SQL
                if pd.isna(value):
                    values_list.append('NULL')
                elif isinstance(value, str):
                    escaped = value.replace("'", "''")
                    values_list.append(f"'{escaped}'")
                elif isinstance(value, (int, float)):
                    values_list.append(str(value))
                else:
                    values_list.append(f"'{str(value)}'")
            
            sql = f"INSERT INTO {quote_char}{table_name}{quote_char} ({', '.join(columns_list)}) VALUES ({', '.join(values_list)});"
            insert_statements.append(sql)
        
        return {
            'create': [create_sql],
            'insert': insert_statements
        }
    
    @staticmethod
    def execute_migration(db_config: Dict, sql_commands: Dict) -> bool:
        """Выполняет миграцию в базу данных"""
        conn = None
        try:
            # Подключение к БД и выполнение SQL
            conn = DataMigrator._create_connection(db_config)
            if not conn:
                return False
            
            cursor = conn.cursor()
            
            # Создание таблицы
            for create_sql in sql_commands['create']:
                cursor.execute(create_sql)
            
            # Вставка данных
            for i, insert_sql in enumerate(sql_commands['insert']):
                cursor.execute(insert_sql)
                if db_config['type'] == 'MySQL' and i % 100 == 0:
                    conn.commit()
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            # Откат изменений при ошибке
            if conn:
                conn.rollback()
                conn.close()
            print(f"Ошибка миграции: {e}")
            return False
    
    @staticmethod
    def _create_connection(db_config: Dict):
        """Создает подключение к БД"""
        try:
            db_type = db_config['type']
            
            if db_type == 'SQLite':
                return sqlite3.connect(db_config['database'])
            elif db_type == 'PostgreSQL':
                return psycopg2.connect(
                    host=db_config.get('host', 'localhost'),
                    port=db_config.get('port', 5432),
                    database=db_config['database'],
                    user=db_config.get('user', ''),
                    password=db_config.get('password', '')
                )
            elif db_type == 'MySQL':
                return pymysql.connect(
                    host=db_config.get('host', 'localhost'),
                    port=int(db_config.get('port', 3306)),
                    database=db_config['database'],
                    user=db_config.get('user', ''),
                    password=db_config.get('password', ''),
                    charset='utf8mb4',
                    autocommit=False
                )
        except Exception as e:
            print(f"Ошибка подключения к {db_config.get('type', 'БД')}: {e}")
            return None
    
    @staticmethod
    def test_connection(db_config: Dict) -> bool:
        """Тестирует подключение к БД"""
        try:
            conn = DataMigrator._create_connection(db_config)
            if conn:
                conn.close()
                return True
            return False
        except Exception as e:
            print(f"Ошибка тестирования подключения: {e}")
            return False