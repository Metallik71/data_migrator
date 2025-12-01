import os
import sys

def get_file_info(file_path):
    """Возвращает информацию о файле"""
    if not os.path.exists(file_path):
        return None
    
    stats = os.stat(file_path)
    return {
        'size': stats.st_size,
        'modified': stats.st_mtime,
        'extension': os.path.splitext(file_path)[1].lower()
    }

def format_size(size_bytes):
    """Форматирует размер файла"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"