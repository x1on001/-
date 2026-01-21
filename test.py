import pygame
import sys
import math
from datetime import datetime
import os
import tempfile
import webbrowser
import time
import random
import re
import sqlite3
import json
from pathlib import Path
import threading
import requests
import base64
import uuid
import http.server
import socketserver
import webbrowser
from urllib.parse import urlencode

# Скрыть сообщение поддержки pygame
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = 'hide'

try:
    pygame.init()
    pygame.font.init()
except pygame.error as e:
    print(f"Ошибка инициализации Pygame: {e}")
    sys.exit(1)


# База данных SQLite
class Database:
    def __init__(self, db_path='calculator_data.db'):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Инициализация базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Таблица истории вычислений
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS calculation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expression TEXT NOT NULL,
                result TEXT NOT NULL,
                mode TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица настроек
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT NOT NULL
            )
        ''')

        # Таблица публичных расчетов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shared_calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                share_id TEXT UNIQUE NOT NULL,
                expression TEXT NOT NULL,
                result TEXT NOT NULL,
                steps TEXT,
                variables TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

    def save_calculation(self, expression, result, mode):
        """Сохранение расчета в базу данных"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO calculation_history (expression, result, mode) VALUES (?, ?, ?)',
                (expression, result, mode)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка сохранения расчета: {e}")
            return False

    def get_history(self, limit=100):
        """Получение истории расчетов"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'SELECT expression, result, mode, timestamp FROM calculation_history ORDER BY timestamp DESC LIMIT ?',
                (limit,)
            )
            history = cursor.fetchall()
            conn.close()

            return [{
                'text': f"{expr} = {res}",
                'mode': mode,
                'timestamp': ts,
                'mode_code': mode.lower()
            } for expr, res, mode, ts in history]
        except Exception as e:
            print(f"Ошибка получения истории: {e}")
            return []

    def clear_history(self):
        """Очистка истории"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM calculation_history')
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка очистки истории: {e}")
            return False

    def save_setting(self, key, value):
        """Сохранение настройки"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)',
                (key, json.dumps(value))
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка сохранения настроек: {e}")
            return False

    def load_setting(self, key, default=None):
        """Загрузка настройки"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            result = cursor.fetchone()
            conn.close()

            if result:
                return json.loads(result[0])
            return default
        except Exception as e:
            print(f"Ошибка загрузки настроек: {e}")
            return default

    def save_shared_calculation(self, expression, result, steps=None, variables=None):
        """Сохранение публичного расчета"""
        try:
            share_id = str(uuid.uuid4())[:8]
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO shared_calculations (share_id, expression, result, steps, variables) VALUES (?, ?, ?, ?, ?)',
                (share_id, expression, result, json.dumps(steps) if steps else None,
                 json.dumps(variables) if variables else None)
            )
            conn.commit()
            conn.close()
            return share_id
        except Exception as e:
            print(f"Ошибка сохранения публичного расчета: {e}")
            return None

    def get_shared_calculation(self, share_id):
        """Получение публичного расчета"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'SELECT expression, result, steps, variables, timestamp FROM shared_calculations WHERE share_id = ?',
                (share_id,)
            )
            result = cursor.fetchone()
            conn.close()

            if result:
                return {
                    'expression': result[0],
                    'result': result[1],
                    'steps': json.loads(result[2]) if result[2] else [],
                    'variables': json.loads(result[3]) if result[3] else {},
                    'timestamp': result[4]
                }
            return None
        except Exception as e:
            print(f"Ошибка получения публичного расчета: {e}")
            return None


# ОБНОВЛЕННАЯ ЦВЕТОВАЯ ПАЛИТРА
WHITE = (255, 255, 255)
BLACK = (18, 18, 30)
LIGHT_GRAY = (248, 249, 252)
GRAY = (235, 238, 245)
DARK_GRAY = (100, 110, 130)

# Акцентные цвета с лучшим контрастом
PRIMARY = (66, 133, 244)
PRIMARY_DARK = (51, 103, 214)
SECONDARY = (52, 168, 83)
SECONDARY_DARK = (30, 142, 62)
ACCENT = (249, 171, 0)
ACCENT_DARK = (240, 147, 0)

# Нейтральные цвета для интерфейса
NEUTRAL_1 = (66, 66, 66)
NEUTRAL_2 = (117, 117, 117)
NEUTRAL_3 = (189, 189, 189)

# Ночной режим
NIGHT_WHITE = (220, 220, 225)
NIGHT_BLACK = (10, 10, 20)
NIGHT_LIGHT_GRAY = (40, 40, 50)
NIGHT_GRAY = (60, 60, 70)
NIGHT_DARK_GRAY = (80, 80, 90)
NIGHT_PRIMARY = (70, 130, 230)
NIGHT_PRIMARY_DARK = (50, 100, 200)
NIGHT_SECONDARY = (60, 180, 130)
NIGHT_SECONDARY_DARK = (40, 140, 100)
NIGHT_ACCENT = (255, 160, 40)
NIGHT_ACCENT_DARK = (210, 120, 30)

# Градиенты для современного вида
GRADIENT_TOP = (255, 255, 255)
GRADIENT_BOTTOM = (240, 244, 255)
NIGHT_GRADIENT_TOP = (15, 20, 35)
NIGHT_GRADIENT_BOTTOM = (10, 15, 25)

# Определение размеров экрана
try:
    info = pygame.display.Info()
    SCREEN_WIDTH = info.current_w
    SCREEN_HEIGHT = info.current_h
except:
    SCREEN_WIDTH = 1920
    SCREEN_HEIGHT = 1080

# Увеличим базовые размеры для лучшего масштабирования
BASE_WIDTH = 2000
BASE_HEIGHT = 1200

scale_factor = min(SCREEN_WIDTH / BASE_WIDTH, SCREEN_HEIGHT / BASE_HEIGHT)
scale_factor = max(0.7, min(scale_factor, 1.5))

WIDTH = int(BASE_WIDTH * scale_factor)
HEIGHT = int(BASE_HEIGHT * scale_factor)

MIN_WIDTH = 800
MIN_HEIGHT = 600
WIDTH = max(MIN_WIDTH, min(WIDTH, SCREEN_WIDTH))
HEIGHT = max(MIN_HEIGHT, min(HEIGHT, SCREEN_HEIGHT))

# Создание окна с иконкой
try:
    icon_path = Path("icon.ico")
    if not icon_path.exists():
        icon_surface = pygame.Surface((32, 32))
        icon_surface.fill(PRIMARY)
        pygame.draw.circle(icon_surface, WHITE, (16, 16), 10)
        pygame.draw.rect(icon_surface, WHITE, (12, 8, 8, 16))
        pygame.image.save(icon_surface, "icon.png")
        icon_path = Path("icon.png")

    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE | pygame.DOUBLEBUF)
    pygame.display.set_caption("Умный калькулятор")

    try:
        if icon_path.exists():
            pygame.display.set_icon(pygame.image.load(str(icon_path)))
    except:
        pass

except pygame.error as e:
    print(f"Ошибка создания окна: {e}")
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Умный калькулятор")
    except:
        print("Не удалось создать окно. Проверьте настройки дисплея.")
        sys.exit(1)

# Улучшенные отступы
TOP_BAR_HEIGHT = int(60 * scale_factor)
CHEAT_SHEET_WIDTH = int(350 * scale_factor)
STEP_BY_STEP_WIDTH = int(450 * scale_factor)

gradient_cache = {}


def get_gradient_surface(width, height, dark_mode):
    cache_key = f"{width}_{height}_{dark_mode}"
    if cache_key in gradient_cache:
        return gradient_cache[cache_key]

    surface = pygame.Surface((width, height))
    if dark_mode:
        gradient_top = NIGHT_GRADIENT_TOP
        gradient_bottom = NIGHT_GRADIENT_BOTTOM
    else:
        gradient_top = GRADIENT_TOP
        gradient_bottom = GRADIENT_BOTTOM

    for y in range(height):
        color = (
            int(gradient_top[0] + (gradient_bottom[0] - gradient_top[0]) * y / height),
            int(gradient_top[1] + (gradient_bottom[1] - gradient_top[1]) * y / height),
            int(gradient_top[2] + (gradient_bottom[2] - gradient_top[2]) * y / height)
        )
        pygame.draw.line(surface, color, (0, y), (width, y))

    gradient_cache[cache_key] = surface
    return surface


def create_scaled_fonts(scale):
    """Создание системы типографики с современными шрифтами"""

    def get_available_fonts():
        fonts = pygame.font.get_fonts()
        preferred_fonts = [
            'segoeui', 'calibri', 'arial', 'verdana',
            'tahoma', 'roboto', 'opensans'
        ]

        for font in preferred_fonts:
            if font in fonts:
                return font
        return 'arial'

    font_family = get_available_fonts()

    return {
        'h1': pygame.font.SysFont(font_family, int(32 * scale), bold=True),
        'h2': pygame.font.SysFont(font_family, int(28 * scale), bold=True),
        'h3': pygame.font.SysFont(font_family, int(24 * scale)),
        'body': pygame.font.SysFont(font_family, int(20 * scale)),
        'caption': pygame.font.SysFont(font_family, int(16 * scale)),
        'button': pygame.font.SysFont(font_family, int(22 * scale), bold=True),
        'history_title': pygame.font.SysFont(font_family, int(28 * scale), bold=True),
        'history_item': pygame.font.SysFont(font_family, int(20 * scale)),
        'history_mode': pygame.font.SysFont(font_family, int(18 * scale), bold=True),
        'step_title': pygame.font.SysFont(font_family, int(22 * scale), bold=True),
        'step_text': pygame.font.SysFont(font_family, int(18 * scale)),
        'title': pygame.font.SysFont(font_family, int(32 * scale), bold=True),
        'header': pygame.font.SysFont(font_family, int(28 * scale), bold=True),
        'medium': pygame.font.SysFont(font_family, int(24 * scale)),
        'small': pygame.font.SysFont(font_family, int(20 * scale)),
        'tiny': pygame.font.SysFont(font_family, int(18 * scale)),
    }


fonts = create_scaled_fonts(scale_factor)


class CurrencyUpdater:
    def __init__(self):
        self.rates = {
            'USD': 0.011,
            'EUR': 0.010,
            'GBP': 0.0085,
            'CNY': 0.079,
            'USD->RUB': 91.0,
            'EUR->RUB': 100.0,
            'GBP->RUB': 117.0,
            'CNY->RUB': 12.7
        }
        self.last_update = None
        self.updating = False
        self.update_thread = None
        self.rates_lock = threading.Lock()

    def fetch_exchange_rates(self):
        try:
            response = requests.get('https://www.cbr-xml-daily.ru/daily_json.js', timeout=5)
            if response.status_code == 200:
                data = response.json()
                usd_rate = data['Valute']['USD']['Value'] / data['Valute']['USD']['Nominal']
                eur_rate = data['Valute']['EUR']['Value'] / data['Valute']['EUR']['Nominal']
                gbp_rate = data['Valute']['GBP']['Value'] / data['Valute']['GBP']['Nominal']
                cny_rate = data['Valute']['CNY']['Value'] / data['Valute']['CNY']['Nominal']

                with self.rates_lock:
                    self.rates = {
                        'USD': 1 / usd_rate,
                        'EUR': 1 / eur_rate,
                        'GBP': 1 / gbp_rate,
                        'CNY': 1 / cny_rate,
                        'USD->RUB': usd_rate,
                        'EUR->RUB': eur_rate,
                        'GBP->RUB': gbp_rate,
                        'CNY->RUB': cny_rate
                    }
                    self.last_update = datetime.now()
                return True
        except Exception as e:
            print(f"Ошибка при получении курсов валют: {e}")
        return False

    def start_auto_update(self):
        if not self.updating:
            self.updating = True
            self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self.update_thread.start()

    def _update_loop(self):
        while self.updating:
            self.fetch_exchange_rates()
            time.sleep(3600)

    def stop_auto_update(self):
        self.updating = False
        if self.update_thread:
            self.update_thread.join(timeout=1)

    def get_rate_info(self):
        with self.rates_lock:
            if self.last_update:
                update_time = self.last_update.strftime("%H:%M:%S")
                return f"Курсы обновлены: {update_time}\n1 USD = {self.rates.get('USD->RUB', 91.0):.2f} RUB\n1 EUR = {self.rates.get('EUR->RUB', 100.0):.2f} RUB"
            return "Курсы загружаются..."


class FallingSymbol:
    def __init__(self, symbol, x, y, color, dark_mode, scale):
        self.symbol = symbol
        self.x = x
        self.y = y
        self.velocity = random.uniform(3, 8) * scale
        self.gravity = 0.5 * scale
        self.color = color
        self.dark_mode = dark_mode
        self.alpha = 255
        self.scale = scale
        self.rotation = random.uniform(-5, 5)
        self.rotation_speed = random.uniform(-2, 2)
        try:
            self.font = pygame.font.SysFont('Arial', int(24 * scale))
            self.font_surface = self.font.render(self.symbol, True, self.color)
            self.original_surface = self.font_surface.copy()
        except:
            self.font_surface = None
            self.original_surface = None

    def update(self):
        self.velocity += self.gravity
        self.y += self.velocity
        self.alpha -= 5
        self.rotation += self.rotation_speed

        # Обновляем поверхность с вращением
        if self.original_surface and self.alpha > 0:
            rotated = pygame.transform.rotate(self.original_surface, self.rotation)
            self.font_surface = rotated
            self.font_surface.set_alpha(self.alpha)

        return self.alpha > 0

    def draw(self, surface):
        if self.font_surface and self.alpha > 0:
            surface.blit(self.font_surface, (self.x, self.y))


class EquationSolver:
    def __init__(self, scale):
        self.scale = scale
        self.variables = {}
        self.solution_steps = []

    def solve_for_variables(self, expression):
        """Решение уравнений с переменными x и y"""
        self.solution_steps = []
        try:
            # Удаляем пробелы
            expr = expression.replace(' ', '')

            # Проверяем, есть ли знак равенства
            if '=' not in expr:
                return None

            left, right = expr.split('=', 1)

            self.solution_steps.append(f"Исходное уравнение: {left} = {right}")

            # Простые случаи уравнений
            # Случай 1: x = выражение
            if left.strip() == 'x' or left.strip() == 'y':
                variable = left.strip()
                try:
                    # Вычисляем правую часть
                    result = self._evaluate_expression(right)
                    self.variables[variable] = result
                    self.solution_steps.append(f"{variable} = {right}")
                    self.solution_steps.append(f"{variable} = {result}")
                    return {variable: result}
                except:
                    pass

            # Случай 2: выражение = x
            if right.strip() == 'x' or right.strip() == 'y':
                variable = right.strip()
                try:
                    result = self._evaluate_expression(left)
                    self.variables[variable] = result
                    self.solution_steps.append(f"{left} = {variable}")
                    self.solution_steps.append(f"{variable} = {result}")
                    return {variable: result}
                except:
                    pass

            # Пытаемся найти x и y в уравнении
            # Пример: 2x + 3 = 11
            if 'x' in expr:
                # Изолируем x
                # Переносим все с x налево, все числа направо
                equation_parts = expr.split('=')
                left_side = equation_parts[0]
                right_side = equation_parts[1]

                # Находим коэффициент при x
                # Простая замена: 2x на 2*x
                left_side = left_side.replace('x', '*x').replace('**x', '*x')

                # Пытаемся решить
                try:
                    # Пробуем разные значения x
                    for test_value in range(-100, 101):
                        test_expr = left_side.replace('*x', f'*{test_value}')
                        left_result = self._evaluate_expression(test_expr)
                        right_result = self._evaluate_expression(right_side)

                        if abs(left_result - right_result) < 0.0001:
                            self.variables['x'] = test_value
                            self.solution_steps.append(f"Подставляем x = {test_value}")
                            self.solution_steps.append(f"Левая часть: {left_result}")
                            self.solution_steps.append(f"Правая часть: {right_result}")
                            self.solution_steps.append(f"Решение: x = {test_value}")
                            return {'x': test_value}
                except:
                    pass

            self.solution_steps.append("Не удалось найти решение")
            return None

        except Exception as e:
            self.solution_steps.append(f"Ошибка: {str(e)}")
            return None

    def _evaluate_expression(self, expr):
        """Безопасное вычисление выражения"""
        try:
            # Заменяем функции
            expr = expr.replace('sin(', 'math.sin(math.radians(')
            expr = expr.replace('cos(', 'math.cos(math.radians(')
            expr = expr.replace('tan(', 'math.tan(math.radians(')
            expr = expr.replace('log10(', 'math.log10(')
            expr = expr.replace('sqrt(', 'math.sqrt(')
            expr = expr.replace('π', 'math.pi')
            expr = expr.replace('^', '**')

            safe_dict = {
                'math': math,
                '__builtins__': None,
                'sin': lambda x: math.sin(math.radians(x)),
                'cos': lambda x: math.cos(math.radians(x)),
                'tan': lambda x: math.tan(math.radians(x)),
                'log10': math.log10,
                'sqrt': math.sqrt,
                'abs': abs,
                'pi': math.pi,
                'e': math.e
            }

            result = eval(expr, {"__builtins__": None}, safe_dict)
            return float(result)
        except:
            raise ValueError("Не удалось вычислить выражение")


class StepByStepSolver:
    def __init__(self, scale):
        self.steps = []
        self.current_step = 0
        self.animation_timer = 0
        self.animation_speed = 30
        self.showing = False
        self.scale = scale
        self.width = STEP_BY_STEP_WIDTH
        self.height = HEIGHT - TOP_BAR_HEIGHT - int(20 * scale)
        self.x = WIDTH - self.width - int(10 * scale)
        self.y = TOP_BAR_HEIGHT + int(10 * scale)
        self.last_expression = ""

    def solve_expression(self, expression):
        """Улучшенный пошаговый решатель"""
        self.steps = []
        self.current_step = 0
        self.animation_timer = 0
        self.last_expression = expression

        try:
            if not expression or expression == "0":
                self.steps.append("Шаг 1: Выражение пустое или равно 0")
                self.showing = True
                return

            step_num = 1
            self.steps.append(f"Шаг {step_num}: Исходное выражение: {expression}")
            step_num += 1

            expr = expression.replace(' ', '')
            self.steps.append(f"Шаг {step_num}: Удаляем пробелы: {expr}")
            step_num += 1

            # Автоматическое добавление * между числом и скобкой
            expr = re.sub(r'(\d)(\()', r'\1*\2', expr)
            expr = re.sub(r'(\))(\d)', r'\1*\2', expr)
            expr = re.sub(r'(\))(\()', r'\1*\2', expr)

            if expr != expression.replace(' ', ''):
                self.steps.append(f"Шаг {step_num}: Добавляем умножение: {expr}")
                step_num += 1

            replacements = [
                ('×', '*', "умножения"),
                ('÷', '/', "деления"),
                ('^', '**', "возведения в степень"),
                ('sin(', 'math.sin(math.radians(', "синуса"),
                ('cos(', 'math.cos(math.radians(', "косинуса"),
                ('tan(', 'math.tan(math.radians(', "тангенса"),
                ('log10(', 'math.log10(', "логарифма по основанию 10"),
                ('sqrt(', 'math.sqrt(', "квадратного корня"),
                ('abs(', 'abs(', "модуля"),
                ('π', 'math.pi', "числа π"),
                ('e', 'math.e', "числа e")
            ]

            for old, new, desc in replacements:
                if old in expr:
                    expr = expr.replace(old, new)
                    self.steps.append(f"Шаг {step_num}: Заменяем {desc}: {old} → {new}")
                    step_num += 1

            if expr.count('(') != expr.count(')'):
                self.steps.append(f"Шаг {step_num}: Ошибка: несбалансированные скобки")
                self.showing = True
                return

            self._evaluate_with_steps(expr, step_num)

        except Exception as e:
            self.steps.append(f"Ошибка: {str(e)}")

        self.showing = True

    def _evaluate_with_steps(self, expr, step_num):
        """Улучшенное пошаговое вычисление"""
        try:
            safe_dict = {
                'math': math,
                '__builtins__': None,
                'sin': lambda x: math.sin(math.radians(x)),
                'cos': lambda x: math.cos(math.radians(x)),
                'tan': lambda x: math.tan(math.radians(x)),
                'log10': math.log10,
                'sqrt': math.sqrt,
                'abs': abs,
                'pi': math.pi,
                'e': math.e
            }

            # Сначала вычисляем все функции
            func_patterns = [
                (r'math\.sin\(math\.radians\(([^)]+)\)\)', 'sin'),
                (r'math\.cos\(math\.radians\(([^)]+)\)\)', 'cos'),
                (r'math\.tan\(math\.radians\(([^)]+)\)\)', 'tan'),
                (r'math\.log10\(([^)]+)\)', 'log10'),
                (r'math\.sqrt\(([^)]+)\)', 'sqrt'),
                (r'abs\(([^)]+)\)', 'abs')
            ]

            for pattern, func_name in func_patterns:
                matches = list(re.finditer(pattern, expr))
                for match in reversed(matches):
                    arg = match.group(1)
                    try:
                        arg_value = eval(arg, {"__builtins__": None}, safe_dict)
                        if func_name == 'sin':
                            func_result = math.sin(math.radians(arg_value))
                        elif func_name == 'cos':
                            func_result = math.cos(math.radians(arg_value))
                        elif func_name == 'tan':
                            func_result = math.tan(math.radians(arg_value))
                        elif func_name == 'log10':
                            func_result = math.log10(arg_value)
                        elif func_name == 'sqrt':
                            func_result = math.sqrt(arg_value)
                        elif func_name == 'abs':
                            func_result = abs(arg_value)

                        old_expr = expr
                        expr = expr[:match.start()] + str(func_result) + expr[match.end():]
                        self.steps.append(f"Шаг {step_num}: Вычисляем {func_name}({arg}) = {func_result:.6f}")
                        step_num += 1
                    except:
                        continue

            # Теперь обрабатываем скобки
            while '(' in expr:
                start = expr.rfind('(')
                end = expr.find(')', start)
                if end == -1:
                    break

                inner = expr[start + 1:end]
                try:
                    inner_result = eval(inner, {"__builtins__": None}, safe_dict)
                    expr = expr[:start] + str(inner_result) + expr[end + 1:]
                    self.steps.append(f"Шаг {step_num}: Вычисляем в скобках: ({inner}) = {inner_result}")
                    step_num += 1
                except Exception as e:
                    break

            # Теперь вычисляем возведение в степень
            while '**' in expr:
                parts = expr.split('**')
                if len(parts) >= 2:
                    left_part = parts[0]
                    right_part = parts[1]

                    left_num = ''
                    for char in reversed(left_part):
                        if char.isdigit() or char == '.':
                            left_num = char + left_num
                        else:
                            break

                    right_num = ''
                    for char in right_part:
                        if char.isdigit() or char == '.':
                            right_num += char
                        else:
                            break

                    if left_num and right_num:
                        left_val = float(left_num)
                        right_val = float(right_num)
                        result = left_val ** right_val

                        start_idx = expr.find(left_num + '**' + right_num)
                        end_idx = start_idx + len(left_num + '**' + right_num)
                        expr = expr[:start_idx] + str(result) + expr[end_idx:]

                        self.steps.append(f"Шаг {step_num}: {left_num}^{right_num} = {result}")
                        step_num += 1
                    else:
                        break
                else:
                    break

            # Вычисляем умножение и деление
            while '*' in expr or '/' in expr:
                mul_idx = expr.find('*')
                div_idx = expr.find('/')

                if mul_idx == -1 and div_idx == -1:
                    break

                if mul_idx != -1 and (div_idx == -1 or mul_idx < div_idx):
                    op_idx = mul_idx
                    op = '*'
                else:
                    op_idx = div_idx
                    op = '/'

                left_part = expr[:op_idx]
                right_part = expr[op_idx + 1:]

                left_num = ''
                for char in reversed(left_part):
                    if char.isdigit() or char == '.' or char == '-':
                        left_num = char + left_num
                    else:
                        break

                right_num = ''
                for char in right_part:
                    if char.isdigit() or char == '.' or char == '-':
                        right_num += char
                    else:
                        break

                if left_num and right_num:
                    left_val = float(left_num)
                    right_val = float(right_num)

                    if op == '*':
                        result = left_val * right_val
                    else:
                        if right_val == 0:
                            raise ZeroDivisionError("Деление на ноль")
                        result = left_val / right_val

                    start_idx = expr.find(left_num + op + right_num)
                    end_idx = start_idx + len(left_num + op + right_num)
                    expr = expr[:start_idx] + str(result) + expr[end_idx:]

                    self.steps.append(f"Шаг {step_num}: {left_num}{op}{right_num} = {result}")
                    step_num += 1
                else:
                    break

            # Вычисляем сложение и вычитание
            while '+' in expr or '-' in expr[1:]:
                plus_idx = expr.find('+')
                minus_idx = expr[1:].find('-')
                if minus_idx != -1:
                    minus_idx += 1

                if plus_idx == -1 and minus_idx == -1:
                    break

                if plus_idx != -1 and (minus_idx == -1 or plus_idx < minus_idx):
                    op_idx = plus_idx
                    op = '+'
                else:
                    op_idx = minus_idx
                    op = '-'

                left_part = expr[:op_idx]
                right_part = expr[op_idx + 1:]

                left_num = ''
                for char in reversed(left_part):
                    if char.isdigit() or char == '.' or char == '-':
                        left_num = char + left_num
                    else:
                        break

                right_num = ''
                for char in right_part:
                    if char.isdigit() or char == '.' or char == '-':
                        right_num += char
                    else:
                        break

                if left_num and right_num:
                    left_val = float(left_num)
                    right_val = float(right_num)

                    if op == '+':
                        result = left_val + right_val
                    else:
                        result = left_val - right_val

                    start_idx = expr.find(left_num + op + right_num)
                    end_idx = start_idx + len(left_num + op + right_num)
                    expr = expr[:start_idx] + str(result) + expr[end_idx:]

                    self.steps.append(f"Шаг {step_num}: {left_num}{op}{right_num} = {result}")
                    step_num += 1
                else:
                    break

            try:
                final_result = eval(expr, {"__builtins__": None}, safe_dict)
                self.steps.append(f"Шаг {step_num}: Финальный результат: {final_result}")
            except:
                self.steps.append(f"Шаг {step_num}: Финальное выражение: {expr}")

        except ZeroDivisionError as e:
            self.steps.append(f"Ошибка: Деление на ноль")
        except Exception as e:
            self.steps.append(f"Ошибка вычисления: {str(e)}")

    def update(self):
        if self.showing and self.current_step < len(self.steps):
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.current_step += 1
                self.animation_timer = 0

    def draw(self, surface, dark_mode):
        if not self.showing:
            return

        try:
            self.width = min(STEP_BY_STEP_WIDTH, WIDTH - 100)
            self.height = HEIGHT - TOP_BAR_HEIGHT - int(20 * self.scale)
            self.x = max(0, WIDTH - self.width - int(10 * self.scale))
            self.y = TOP_BAR_HEIGHT + int(10 * self.scale)

            if self.width <= 0 or self.height <= 0:
                return

            bg_color = (40, 44, 52, 230) if dark_mode else (255, 255, 255, 240)
            bg_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            bg_surface.fill(bg_color)
            surface.blit(bg_surface, (self.x, self.y))

            border_color = NIGHT_SECONDARY if dark_mode else SECONDARY
            pygame.draw.rect(surface, border_color, (self.x, self.y, self.width, self.height), 3)

            title_color = NIGHT_SECONDARY if dark_mode else SECONDARY_DARK
            title_font = pygame.font.SysFont('Arial', int(22 * self.scale), bold=True)
            title = title_font.render("Пошаговое решение:", True, title_color)
            surface.blit(title, (self.x + 20, self.y + 15))

            progress = self.current_step / max(len(self.steps), 1)
            progress_width = self.width - 40
            progress_rect = pygame.Rect(self.x + 20, self.y + 45, int(progress_width * progress), 5)
            pygame.draw.rect(surface, title_color, progress_rect, border_radius=2)

            text_color = NIGHT_WHITE if dark_mode else BLACK
            text_font = pygame.font.SysFont('Arial', int(18 * self.scale))
            step_y = self.y + 70

            if not self.steps:
                step_surf = text_font.render("Нет шагов для отображения", True, text_color)
                surface.blit(step_surf, (self.x + 30, step_y))
                return

            max_steps = min(15, len(self.steps))
            start_step = max(0, self.current_step - max_steps)

            for i in range(start_step, min(self.current_step + 1, len(self.steps))):
                if step_y > self.y + self.height - 30:
                    break

                alpha = min(255, (self.animation_timer / self.animation_speed) * 255) if i == self.current_step else 255

                step_text = self.steps[i]
                words = step_text.split()
                lines = []
                current_line = ""

                for word in words:
                    test_line = current_line + " " + word if current_line else word
                    if text_font.size(test_line)[0] <= self.width - 60:
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line)
                        current_line = word
                if current_line:
                    lines.append(current_line)

                for line in lines:
                    if step_y > self.y + self.height - 30:
                        break

                    step_surf = text_font.render(line, True, text_color)
                    step_surf.set_alpha(int(alpha))

                    surface.blit(step_surf, (self.x + 30, step_y))
                    step_y += int(25 * self.scale)
        except Exception as e:
            print(f"Ошибка в StepByStepSolver.draw: {e}")

    def reset(self):
        self.showing = False
        self.steps = []
        self.current_step = 0
        self.animation_timer = 0


class ModernButton:
    def __init__(self, x, y, w, h, text, color=GRAY, text_color=BLACK,
                 hover_color=None, tooltip="", border_radius=15, shadow=True,
                 dark_mode=False, scale=1.0):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.dark_mode = dark_mode
        self.color = self._adjust_color_for_mode(color)
        self.text_color = self._adjust_text_color_for_mode(text_color)
        self.original_color = color
        self.original_text_color = text_color
        self.hover_color = hover_color or tuple(min(c + 30, 255) for c in self.color)
        self.hover = False
        self.tooltip = tooltip
        self.border_radius = int(border_radius * scale)
        self.shadow = shadow
        self.click_effect = 0
        self.long_press_timer = 0
        self.long_press_threshold = 60
        self.scale = scale
        self.font_surface = None

        self.update_font_surface()

    def _adjust_color_for_mode(self, color):
        if not self.dark_mode:
            return color

        color_map = {
            GRAY: NIGHT_GRAY,
            DARK_GRAY: NIGHT_DARK_GRAY,
            PRIMARY: NIGHT_PRIMARY,
            PRIMARY_DARK: NIGHT_PRIMARY_DARK,
            SECONDARY: NIGHT_SECONDARY,
            SECONDARY_DARK: NIGHT_SECONDARY_DARK,
            ACCENT: NIGHT_ACCENT,
            ACCENT_DARK: NIGHT_ACCENT_DARK,
            LIGHT_GRAY: NIGHT_LIGHT_GRAY,
            BLACK: NIGHT_BLACK,
            WHITE: NIGHT_WHITE
        }

        return color_map.get(color, tuple(max(c - 80, 0) for c in color))

    def _adjust_text_color_for_mode(self, color):
        if not self.dark_mode:
            return color
        if color == BLACK:
            return NIGHT_WHITE
        elif color == WHITE:
            return NIGHT_BLACK
        else:
            return color

    def update_font_surface(self):
        try:
            if len(self.text) <= 3:
                font_size = int(22 * self.scale)
            elif len(self.text) <= 5:
                font_size = int(20 * self.scale)
            else:
                font_size = int(18 * self.scale)

            font = pygame.font.SysFont('Arial', font_size, bold=True if len(self.text) <= 3 else False)
            self.font_surface = font.render(self.text, True, self.text_color)
        except:
            self.font_surface = pygame.Surface((10, 10))

    def set_dark_mode(self, dark_mode):
        self.dark_mode = dark_mode
        self.color = self._adjust_color_for_mode(self.original_color)
        self.text_color = self._adjust_text_color_for_mode(self.original_text_color)
        self.hover_color = tuple(min(c + 30, 255) for c in self.color)
        self.update_font_surface()

    def draw(self, surface):
        try:
            if self.rect.width <= 0 or self.rect.height <= 0:
                return

            scaled_rect = self.rect

            # Индикатор долгого нажатия для кнопки "="
            if self.text == "=" and self.long_press_timer > 0:
                progress = min(1.0, self.long_press_timer / self.long_press_threshold)
                indicator_width = int(scaled_rect.width * progress)
                indicator_rect = pygame.Rect(scaled_rect.x, scaled_rect.y - 10, indicator_width, 5)
                indicator_color = SECONDARY if not self.dark_mode else NIGHT_SECONDARY
                pygame.draw.rect(surface, indicator_color, indicator_rect, border_radius=2)

            # Рисуем тень с размытием
            if self.shadow:
                shadow_surface = pygame.Surface((scaled_rect.width, scaled_rect.height), pygame.SRCALPHA)
                shadow_color = (0, 0, 0, 40) if not self.dark_mode else (0, 0, 0, 60)
                pygame.draw.rect(shadow_surface, shadow_color,
                                 (0, 0, scaled_rect.width, scaled_rect.height),
                                 border_radius=self.border_radius)
                surface.blit(shadow_surface, (scaled_rect.x + 3, scaled_rect.y + 3))

            # Эффект нажатия
            if self.click_effect > 0:
                click_color = tuple(max(c - 30, 0) for c in self.color)
                pygame.draw.rect(surface, click_color, scaled_rect,
                                 border_radius=self.border_radius)
                self.click_effect -= 1
            else:
                current_color = self.hover_color if self.hover else self.color
                pygame.draw.rect(surface, current_color, scaled_rect,
                                 border_radius=self.border_radius)

            # Граница кнопки
            border_color = tuple(max(c - 40, 0) for c in self.color)
            if self.hover:
                border_color = tuple(max(c - 20, 0) for c in self.color)

            pygame.draw.rect(surface, border_color, scaled_rect, 2,
                             border_radius=self.border_radius)

            # Текст кнопки
            if self.font_surface:
                text_rect = self.font_surface.get_rect(center=scaled_rect.center)
                surface.blit(self.font_surface, text_rect)

            # Всплывающая подсказка
            if self.hover and self.tooltip:
                try:
                    tooltip_font = pygame.font.SysFont('Arial', int(14 * self.scale))
                    tooltip_surf = tooltip_font.render(self.tooltip, True, WHITE if self.dark_mode else BLACK)
                    tooltip_rect = tooltip_surf.get_rect()
                    tooltip_rect.x = scaled_rect.x
                    tooltip_rect.y = scaled_rect.y - 30

                    bg_rect = tooltip_rect.inflate(10, 5)
                    bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                    pygame.draw.rect(bg_surface, (50, 50, 50, 200) if self.dark_mode else (240, 240, 240, 200),
                                     (0, 0, bg_rect.width, bg_rect.height), border_radius=5)
                    surface.blit(bg_surface, bg_rect)

                    surface.blit(tooltip_surf, tooltip_rect)
                except:
                    pass
        except Exception as e:
            print(f"Ошибка в ModernButton.draw: {e}")

    def check_hover(self, pos):
        self.hover = self.rect.collidepoint(pos)
        return self.hover

    def click(self):
        self.click_effect = 5

    def start_long_press(self):
        if self.text == "=":
            self.long_press_timer += 1

    def reset_long_press(self):
        self.long_press_timer = 0

    def is_long_pressed(self):
        return self.long_press_timer >= self.long_press_threshold


class TipsPanel:
    def __init__(self, scale):
        self.scale = scale
        self.tips = []
        self.current_mode = "basic"
        self.update_tips()

    def set_mode(self, mode):
        self.current_mode = mode
        self.update_tips()

    def update_tips(self):
        if self.current_mode == "basic":
            self.tips = [
                "Базовые операции:",
                "+ - * / - сложение,",
                "вычитание, умножение,",
                "деление",
                "",
                "Функции:",
                "sin(), cos(), tan() -",
                "тригонометрия",
                "log10() - десятичный",
                "логарифм",
                "sqrt() - квадратный",
                "корень"
                "",
                "Константы:",
                "π - число Пи",
                "(3.14159...)",
                "",
                "Спец. клавиши:",
                "% - процент от числа",
                "^ - возведение в",
                "степень",
                "± - смена знака",
                "C - очистить",
                "DEL - удалить символ",
            ]

        elif self.current_mode == "currency":
            self.tips = [
                "",
                "Конвертер валют:",
                "",
                "Доступные валюты:",
                "RUB - российский рубль",
                "USD - доллар США",
                "EUR - евро",
                "GBP - британский фунт",
                "CNY - китайский юань",
                "",
                "Инструкция:",
                "1. Введите сумму",
                "2. Выберите 'Из'",
                "валюту",
                "3. Выберите 'В'",
                "валюту",
                "4. Нажмите 'Перевести'"
            ]

        elif self.current_mode == "length":
            self.tips = [
                "Конвертер длины:",
                "",
                "Единицы измерения:",
                "mm - миллиметры",
                "cm - сантиметры",
                "m - метры",
                "km - километры",
                "in - дюймы",
                "ft - футы",
                "",
                "Инструкция:",
                "1. Введите длину",
                "2. Выберите 'Из'",
                "единицу",
                "3. Выберите 'В'",
                "единицу",
                "4. Нажмите 'Перевести'"
            ]

        elif self.current_mode == "mass":
            self.tips = [
                "Конвертер массы:",
                "",
                "Единицы измерения:",
                "mg - миллиграммы",
                "g - граммы",
                "kg - килограммы",
                "ton - тонны",
                "oz - унции",
                "lb - фунты",
                "",
                "Инструкция:",
                "1. Введите массу",
                "2. Выберите 'Из'",
                "единицу",
                "3. Выберите 'В'",
                "единицу",
                "4. Нажмите 'Перевести'"
            ]

        elif self.current_mode == "area":
            self.tips = [
                "Вычисление площади:",
                "",
                "Доступные фигуры:",
                "Квадрат - сторона²",
                "Прямоуг - длина ×",
                "ширина",
                "Треугол - ½ основания ×",
                "высота",
                "Круг - π × радиус²",
                "Ромб - ½ × диаг1 ×",
                "диаг2",
                "",
                "Инструкция:",
                "1. Выберите фигуру",
                "2. Нажмите Q для",
                "ввода параметра 1",
                "3. Нажмите W для",
                "ввода параметра 2",
                "4. Введите значения",
                "5. Нажмите 'Рассчитать'"
            ]

        elif self.current_mode == "time":
            self.tips = [
                "Конвертер времени:",
                "",
                "Единицы измерения:",
                "sec - секунды",
                "min - минуты",
                "hour - часы",
                "day - дни",
                "week - недели",
                "",
                "Инструкция:",
                "1. Введите время",
                "2. Выберите 'Из'",
                "единицу",
                "3. Выберите 'В'",
                "единицу",
                "4. Нажмите 'Перевести'"
            ]

        elif self.current_mode == "data":
            self.tips = [
                "Конвертер данных:",
                "",
                "Единицы измерения:",
                "byte - байты",
                "KB - килобайты",
                "MB - мегабайты",
                "GB - гигабайты",
                "TB - терабайты",
                "",
                "Инструкция:",
                "1. Введите объем",
                "данных",
                "2. Выберите 'Из'",
                "единицу",
                "3. Выберите 'В'",
                "единицу",
                "4. Нажмите 'Перевести'"
            ]

        elif self.current_mode == "discount":
            self.tips = [
                "Расчет скидки:",
                "",
                "Инструкция:",
                "1. Введите цену",
                "товара",
                "2. Выберите процент",
                "скидки",
                "3. Нажмите 'Рассчитать'",
                "",
                "Результат покажет:",
                "- Исходную цену",
                "- Размер скидки",
                "- Итоговую цену",
                "",
                "Доступные скидки:",
                "5%, 10%, 15%, 20%,",
                "25%, 30%, 35%, 40%,",
                "45%, 50%, 55%, 60%,",
                "65%, 70%, 75%, 80%,",
                "85%, 90%"
            ]

        elif self.current_mode == "volume":
            self.tips = [
                "Вычисление объема:",
                "",
                "Доступные фигуры:",
                "Куб - ребро³",
                "Цилиндр - π × радиус²",
                "× высота",
                "Шар - 4/3 × π ×",
                "радиус³",
                "",
                "Инструкция:",
                "1. Выберите фигуру",
                "2. Нажмите Q для",
                "ввода параметра 1",
                "3. Нажмите W для",
                "ввода параметра 2",
                "4. Введите значения",
                "5. Нажмите 'Рассчитать'"
            ]

        elif self.current_mode == "number":
            self.tips = [
                "Системы счисления:",
                "",
                "Доступные системы:",
                "2 - двоичная",
                "8 - восьмеричная",
                "10 - десятичная",
                "16 - шестнадцатеричная",
                "",
                "Инструкция:",
                "1. Введите число",
                "2. Выберите 'Из'",
                "систему",
                "3. Выберите 'В'",
                "систему",
                "4. Нажмите 'Перевести'",
                "",
                "Для 16-ричной",
                "используйте буквы:",
                "A=10, B=11, C=12",
                "D=13, E=14, F=15"
            ]

        elif self.current_mode == "speed":
            self.tips = [
                "Расчет скорости:",
                "",
                "Инструкция:",
                "1. Введите расстояние",
                "2. Выберите единицу",
                "расстояния",
                "(км/м/мили)",
                "3. Выберите время",
                "4. Нажмите 'Рассчитать'",
                "",
                "Результат покажет",
                "скорость в км/ч",
                "или миль/ч",
                "",
                "Для метров результат",
                "покажет также скорость",
                "в м/с"
            ]

        elif self.current_mode == "temp":
            self.tips = [
                "Конвертер температура:",
                "",
                "Единицы измерения:",
                "C - Цельсий",
                "F - Фаренгейт",
                "K - Кельвин",
                "",
                "Инструкция:",
                "1. Введите",
                "температуру",
                "2. Выберите 'Из'",
                "единицу",
                "3. Выберите 'В'",
                "единицу",
                "4. Нажмите 'Перевести'",
                "",
                "Формулы:",
                "C → F: ×9/5 + 32",
                "F → C: (F-32)×5/9",
                "C → K: +273.15",
                "K → C: -273.15"
            ]

        else:
            self.tips = ["Выберите режим для", "отображения подсказок"]

    def draw(self, surface, dark_mode):
        try:
            # Фон с размытием
            bg = pygame.Surface((CHEAT_SHEET_WIDTH, HEIGHT - TOP_BAR_HEIGHT), pygame.SRCALPHA)
            bg.fill((*WHITE, 230) if not dark_mode else (*BLACK, 240))
            surface.blit(bg, (0, TOP_BAR_HEIGHT))

            # Градиентная верхняя часть
            header_height = int(80 * self.scale)
            header_surface = pygame.Surface((CHEAT_SHEET_WIDTH, header_height))
            for y in range(header_height):
                if dark_mode:
                    color = (
                        int(NIGHT_PRIMARY[0] * (1 - y / header_height) + NIGHT_BLACK[0] * (y / header_height)),
                        int(NIGHT_PRIMARY[1] * (1 - y / header_height) + NIGHT_BLACK[1] * (y / header_height)),
                        int(NIGHT_PRIMARY[2] * (1 - y / header_height) + NIGHT_BLACK[2] * (y / header_height))
                    )
                else:
                    color = (
                        int(PRIMARY[0] * (1 - y / header_height) + WHITE[0] * (y / header_height)),
                        int(PRIMARY[1] * (1 - y / header_height) + WHITE[1] * (y / header_height)),
                        int(PRIMARY[2] * (1 - y / header_height) + WHITE[2] * (y / header_height))
                    )
                pygame.draw.line(header_surface, color, (0, y), (CHEAT_SHEET_WIDTH, y))

            surface.blit(header_surface, (0, TOP_BAR_HEIGHT))

            # Заголовок
            title_font = pygame.font.SysFont('Arial', int(26 * self.scale), bold=True)
            title = title_font.render("Подсказки", True,
                                      PRIMARY if not dark_mode else NIGHT_WHITE)
            surface.blit(title, (20, TOP_BAR_HEIGHT + 20))

            # Выводим подсказки
            text_color = BLACK if not dark_mode else NIGHT_WHITE
            text_font = pygame.font.SysFont('Arial', int(18 * self.scale))
            y_offset = TOP_BAR_HEIGHT + 100

            for tip in self.tips:
                tip_surface = text_font.render(tip, True, text_color)
                surface.blit(tip_surface, (20, y_offset))
                y_offset += int(25 * self.scale)

        except Exception as e:
            print(f"Ошибка в TipsPanel.draw: {e}")


class ModernHistoryWindow:
    def __init__(self, dark_mode=False, screen_width=WIDTH, screen_height=HEIGHT, scale=1.0):
        self.dark_mode = dark_mode
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.scale = scale
        self.width = min(int(700 * scale), screen_width - 100)
        self.height = min(int(600 * scale), screen_height - 100)
        self.x = max(0, (self.screen_width - self.width) // 2)
        self.y = max(0, (self.screen_height - self.height) // 2)
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.scroll_offset = 0
        self.scroll_speed = 30
        self.close_button = None
        self.clear_button = None
        self.print_button = None
        self.export_button = None
        self.create_buttons()

    def create_buttons(self):
        try:
            close_w, close_h = int(40 * self.scale), int(40 * self.scale)
            close_x = self.x + self.width - close_w - int(20 * self.scale)
            close_y = self.y + int(20 * self.scale)
            close_color = SECONDARY if self.dark_mode else SECONDARY
            close_hover = SECONDARY_DARK if self.dark_mode else SECONDARY_DARK
            self.close_button = ModernButton(close_x, close_y, close_w, close_h, "X",
                                             close_color, WHITE, close_hover,
                                             border_radius=20, dark_mode=self.dark_mode, scale=self.scale)

            clear_w, clear_h = int(120 * self.scale), int(40 * self.scale)
            clear_x = self.x + int(20 * self.scale)
            clear_y = self.y + self.height - clear_h - int(20 * self.scale)
            clear_color = SECONDARY if self.dark_mode else SECONDARY
            clear_hover = SECONDARY_DARK if self.dark_mode else SECONDARY_DARK
            self.clear_button = ModernButton(clear_x, clear_y, clear_w, clear_h, "Очистить",
                                             clear_color, WHITE, clear_hover,
                                             border_radius=10, dark_mode=self.dark_mode, scale=self.scale)

            print_w, print_h = int(120 * self.scale), int(40 * self.scale)
            print_x = self.x + self.width - print_w - int(20 * self.scale)
            print_y = self.y + self.height - print_h - int(20 * self.scale)
            print_color = PRIMARY if self.dark_mode else PRIMARY
            print_hover = PRIMARY_DARK if self.dark_mode else PRIMARY_DARK
            self.print_button = ModernButton(print_x, print_y, print_w, print_h, "Печать",
                                             print_color, WHITE, print_hover,
                                             border_radius=10, dark_mode=self.dark_mode, scale=self.scale)

            export_w, export_h = int(120 * self.scale), int(40 * self.scale)
            export_x = self.x + self.width - export_w - print_w - int(30 * self.scale)
            export_y = self.y + self.height - export_h - int(20 * self.scale)
            export_color = SECONDARY if self.dark_mode else SECONDARY
            export_hover = SECONDARY_DARK if self.dark_mode else SECONDARY_DARK
            self.export_button = ModernButton(export_x, export_y, export_w, export_h, "Экспорт",
                                              export_color, WHITE, export_hover,
                                              border_radius=10, dark_mode=self.dark_mode, scale=self.scale)
        except Exception as e:
            print(f"Ошибка создания кнопок ModernHistoryWindow: {e}")

    def set_dark_mode(self, dark_mode):
        self.dark_mode = dark_mode
        if self.close_button:
            self.close_button.set_dark_mode(dark_mode)
        if self.clear_button:
            self.clear_button.set_dark_mode(dark_mode)
        if self.print_button:
            self.print_button.set_dark_mode(dark_mode)
        if self.export_button:
            self.export_button.set_dark_mode(dark_mode)

    def draw(self, surface, history, screen_width, screen_height):
        try:
            self.screen_width = screen_width
            self.screen_height = screen_height
            self.width = min(int(700 * self.scale), self.screen_width - 100)
            self.height = min(int(600 * self.scale), self.screen_height - 100)
            self.x = max(0, (self.screen_width - self.width) // 2)
            self.y = max(0, (self.screen_height - self.height) // 2)
            self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

            # Обновляем позиции кнопок
            if self.close_button:
                close_w, close_h = int(40 * self.scale), int(40 * self.scale)
                close_x = self.x + self.width - close_w - int(20 * self.scale)
                close_y = self.y + int(20 * self.scale)
                self.close_button.rect = pygame.Rect(close_x, close_y, close_w, close_h)

            if self.clear_button:
                clear_w, clear_h = int(120 * self.scale), int(40 * self.scale)
                clear_x = self.x + int(20 * self.scale)
                clear_y = self.y + self.height - clear_h - int(20 * self.scale)
                self.clear_button.rect = pygame.Rect(clear_x, clear_y, clear_w, clear_h)

            if self.print_button:
                print_w, print_h = int(120 * self.scale), int(40 * self.scale)
                print_x = self.x + self.width - print_w - int(20 * self.scale)
                print_y = self.y + self.height - print_h - int(20 * self.scale)
                self.print_button.rect = pygame.Rect(print_x, print_y, print_w, print_h)

            if self.export_button:
                export_w, export_h = int(120 * self.scale), int(40 * self.scale)
                export_x = self.x + self.width - export_w - print_w - int(30 * self.scale)
                export_y = self.y + self.height - export_h - int(20 * self.scale)
                self.export_button.rect = pygame.Rect(export_x, export_y, export_w, export_h)

            # Фон с размытием
            overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180) if not self.dark_mode else (0, 0, 0, 220))
            surface.blit(overlay, (0, 0))

            # Тень модального окна
            shadow = pygame.Surface((self.width + 20, self.height + 20), pygame.SRCALPHA)
            pygame.draw.rect(shadow, (0, 0, 0, 50),
                             (10, 10, self.width, self.height),
                             border_radius=25)
            surface.blit(shadow, (self.x - 10, self.y - 10))

            # Основное окно
            bg_color = WHITE if not self.dark_mode else NIGHT_BLACK
            pygame.draw.rect(surface, bg_color, self.rect, border_radius=20)

            # Заголовок с градиентом
            title_height = int(80 * self.scale)
            title_gradient = pygame.Surface((self.width, title_height))
            for y in range(title_height):
                if self.dark_mode:
                    color = (
                        int(NIGHT_PRIMARY[0] * (1 - y / title_height) + NIGHT_BLACK[0] * (y / title_height)),
                        int(NIGHT_PRIMARY[1] * (1 - y / title_height) + NIGHT_BLACK[1] * (y / title_height)),
                        int(NIGHT_PRIMARY[2] * (1 - y / title_height) + NIGHT_BLACK[2] * (y / title_height))
                    )
                else:
                    color = (
                        int(PRIMARY[0] * (1 - y / title_height) + WHITE[0] * (y / title_height)),
                        int(PRIMARY[1] * (1 - y / title_height) + WHITE[1] * (y / title_height)),
                        int(PRIMARY[2] * (1 - y / title_height) + WHITE[2] * (y / title_height))
                    )
                pygame.draw.line(title_gradient, color, (0, y), (self.width, y))

            surface.blit(title_gradient, (self.x, self.y))

            # Текст заголовка
            title_color = NIGHT_WHITE if self.dark_mode else WHITE
            title_font = pygame.font.SysFont('Arial', int(28 * self.scale), bold=True)
            title = title_font.render("История вычислений", True, title_color)
            title_x = self.x + (self.width - title.get_width()) // 2
            surface.blit(title, (title_x, self.y + int(25 * self.scale)))

            # Кнопки
            if self.close_button:
                self.close_button.draw(surface)
            if self.clear_button:
                self.clear_button.draw(surface)
            if self.print_button:
                self.print_button.draw(surface)
            if self.export_button:
                self.export_button.draw(surface)

            # Область истории
            history_rect = pygame.Rect(self.x + int(40 * self.scale), self.y + int(90 * self.scale),
                                       max(0, self.width - int(80 * self.scale)),
                                       max(0, self.height - int(160 * self.scale)))

            # Фон области истории с эффектом карточки
            card_bg = pygame.Surface((history_rect.width, history_rect.height), pygame.SRCALPHA)
            card_color = LIGHT_GRAY if not self.dark_mode else NIGHT_LIGHT_GRAY
            shadow_color = (0, 0, 0, 30) if not self.dark_mode else (0, 0, 0, 60)

            # Тень карточки
            shadow_offset = 5
            shadow_surf = pygame.Surface((history_rect.width, history_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(shadow_surf, shadow_color,
                             (shadow_offset, shadow_offset,
                              history_rect.width - shadow_offset * 2,
                              history_rect.height - shadow_offset * 2),
                             border_radius=int(15 * self.scale))
            surface.blit(shadow_surf, (history_rect.x + shadow_offset, history_rect.y + shadow_offset))

            # Карточка
            pygame.draw.rect(surface, card_color, history_rect, border_radius=int(15 * self.scale))
            pygame.draw.rect(surface, DARK_GRAY if not self.dark_mode else NIGHT_DARK_GRAY,
                             history_rect, 2, border_radius=int(15 * self.scale))

            if not history:
                empty_color = DARK_GRAY if not self.dark_mode else NIGHT_DARK_GRAY
                empty_font = pygame.font.SysFont('Arial', int(24 * self.scale))
                empty_text = empty_font.render("История пуста", True, empty_color)
                empty_x = history_rect.x + (history_rect.width - empty_text.get_width()) // 2
                empty_y = history_rect.y + (history_rect.height - empty_text.get_height()) // 2
                surface.blit(empty_text, (empty_x, empty_y))
            else:
                available_height = max(0, history_rect.height - 20)
                item_height = max(int(30 * self.scale), min(int(50 * self.scale),
                                                            available_height // max(1, len(history) // 2)))

                max_items = max(1, available_height // item_height)
                start_index = max(0, len(history) - max_items - self.scroll_offset)
                end_index = min(len(history), start_index + max_items)

                y_offset = history_rect.y + int(10 * self.scale)
                last_mode = None

                for i in range(start_index, end_index):
                    if i >= len(history):
                        break

                    item = history[i]

                    show_mode = False
                    if i == 0:
                        show_mode = True
                    elif i > 0 and item.get('mode') != history[i - 1].get('mode'):
                        show_mode = True

                    if show_mode:
                        mode_color = self._get_mode_color(item.get('mode', ''))
                        mode_font = pygame.font.SysFont('Arial', int(18 * self.scale), bold=True)
                        mode_text = mode_font.render(f"В режиме: {item.get('mode', 'Неизвестно')}", True, mode_color)
                        surface.blit(mode_text, (history_rect.x + int(10 * self.scale), y_offset - 5))
                        y_offset += int(30 * self.scale)

                    text_color = NIGHT_WHITE if self.dark_mode else BLACK
                    display_text = item.get('text', '')

                    max_width = max(0, history_rect.width - int(40 * self.scale))
                    item_font = pygame.font.SysFont('Arial', int(20 * self.scale))

                    if item_font.size(display_text)[0] > max_width and len(display_text) > 10:
                        display_text = display_text[:max(10, max_width // 10)] + "..."

                    text = item_font.render(display_text, True, text_color)
                    surface.blit(text, (history_rect.x + int(20 * self.scale), y_offset))
                    y_offset += item_height
        except Exception as e:
            print(f"Ошибка в ModernHistoryWindow.draw: {e}")

    def _get_mode_color(self, mode):
        mode_lower = str(mode).lower()
        if 'базовый' in mode_lower:
            return NIGHT_PRIMARY if self.dark_mode else PRIMARY
        elif 'валюта' in mode_lower:
            return NIGHT_SECONDARY if self.dark_mode else SECONDARY
        elif 'длина' in mode_lower:
            return NIGHT_ACCENT if self.dark_mode else ACCENT
        elif 'масса' in mode_lower:
            return (150, 100, 220) if self.dark_mode else (150, 70, 220)
        elif 'площадь' in mode_lower:
            return (220, 100, 150) if self.dark_mode else (220, 70, 150)
        elif 'время' in mode_lower:
            return (200, 160, 30) if self.dark_mode else (200, 160, 30)
        elif 'данные' in mode_lower:
            return (40, 200, 220) if self.dark_mode else (40, 200, 220)
        elif 'скидка' in mode_lower:
            return (230, 90, 90) if self.dark_mode else (230, 90, 90)
        elif 'объем' in mode_lower:
            return (30, 160, 160) if self.dark_mode else (30, 160, 160)
        elif 'систем' in mode_lower:
            return (180, 150, 230) if self.dark_mode else (180, 150, 230)
        elif 'скорость' in mode_lower:
            return (255, 127, 80) if self.dark_mode else (255, 127, 80)
        elif 'температура' in mode_lower:
            return (100, 100, 220) if self.dark_mode else (100, 100, 220)
        else:
            return NIGHT_WHITE if self.dark_mode else BLACK

    def handle_event(self, event, mouse_pos, history):
        try:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.close_button and self.close_button.rect.collidepoint(mouse_pos):
                    return "close"
                elif self.clear_button and self.clear_button.rect.collidepoint(mouse_pos):
                    return "clear"
                elif self.print_button and self.print_button.rect.collidepoint(mouse_pos):
                    return "print"
                elif self.export_button and self.export_button.rect.collidepoint(mouse_pos):
                    return "export"

                if event.button == 4:
                    max_scroll = max(0, len(history) - 10)
                    self.scroll_offset = min(max_scroll, self.scroll_offset + 1)
                elif event.button == 5:
                    self.scroll_offset = max(0, self.scroll_offset - 1)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    max_scroll = max(0, len(history) - 10)
                    self.scroll_offset = min(max_scroll, self.scroll_offset + 1)
                elif event.key == pygame.K_DOWN:
                    self.scroll_offset = max(0, self.scroll_offset - 1)
                elif event.key == pygame.K_ESCAPE or event.key == pygame.K_h:
                    return "close"
        except Exception as e:
            print(f"Ошибка в ModernHistoryWindow.handle_event: {e}")

        return None


class ShareManager:
    """Менеджер для публикации расчетов"""

    def __init__(self, database):
        self.database = database
        self.server = None
        self.server_thread = None
        self.port = 8080

    def create_share_link(self, expression, result, steps=None, variables=None):
        """Создание публичной ссылки на расчет"""
        try:
            # Сохраняем расчет в базу данных
            share_id = self.database.save_shared_calculation(expression, result, steps, variables)

            if share_id:
                # В реальном приложении здесь был бы URL сервера
                # Для локальной демонстрации создаем HTML файл
                html_content = self._create_share_html(expression, result, steps, variables, share_id)

                # Сохраняем HTML файл
                temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
                temp_file.write(html_content)
                temp_file.close()

                # Открываем в браузере
                webbrowser.open(f'file://{temp_file.name}')

                # Также показываем ссылку для копирования
                share_link = f"file://{temp_file.name}"
                return {
                    'success': True,
                    'share_id': share_id,
                    'link': share_link,
                    'message': f"Расчет опубликован! Файл: {temp_file.name}"
                }
            else:
                return {'success': False, 'message': "Ошибка сохранения расчета"}

        except Exception as e:
            print(f"Ошибка создания ссылки: {e}")
            return {'success': False, 'message': f"Ошибка: {str(e)}"}

    def _create_share_html(self, expression, result, steps, variables, share_id):
        """Создание HTML страницы для просмотра расчета"""

        steps_html = ""
        if steps:
            steps_html = "<h3>Пошаговое решение:</h3><ol>"
            for step in steps:
                steps_html += f"<li>{step}</li>"
            steps_html += "</ol>"

        variables_html = ""
        if variables:
            variables_html = "<h3>Найденные переменные:</h3><ul>"
            for var, value in variables.items():
                variables_html += f"<li>{var} = {value}</li>"
            variables_html += "</ul>"

        html = f"""
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Расчет #{share_id} - Умный калькулятор</title>
            <style>
                body {{
                    font-family: 'Arial', sans-serif;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                }}

                .container {{
                    background: white;
                    border-radius: 20px;
                    padding: 40px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    margin-top: 20px;
                }}

                h1 {{
                    color: #333;
                    text-align: center;
                    margin-bottom: 30px;
                    font-size: 2.5em;
                }}

                .calculation {{
                    background: #f8f9fa;
                    padding: 25px;
                    border-radius: 15px;
                    margin: 25px 0;
                    border-left: 5px solid #667eea;
                }}

                .expression {{
                    font-size: 1.8em;
                    color: #333;
                    margin-bottom: 10px;
                    word-break: break-all;
                }}

                .result {{
                    font-size: 2.2em;
                    color: #28a745;
                    font-weight: bold;
                    margin-top: 15px;
                }}

                .info {{
                    background: #e9ecef;
                    padding: 20px;
                    border-radius: 10px;
                    margin-top: 30px;
                    font-size: 0.9em;
                    color: #666;
                }}

                .share-id {{
                    display: inline-block;
                    background: #667eea;
                    color: white;
                    padding: 5px 15px;
                    border-radius: 20px;
                    font-weight: bold;
                    margin-bottom: 20px;
                }}

                .steps-container, .variables-container {{
                    background: #f1f8ff;
                    padding: 20px;
                    border-radius: 10px;
                    margin: 20px 0;
                }}

                ol, ul {{
                    padding-left: 20px;
                }}

                li {{
                    margin-bottom: 10px;
                    line-height: 1.5;
                }}

                @media (max-width: 600px) {{
                    .container {{
                        padding: 20px;
                    }}

                    .expression {{
                        font-size: 1.4em;
                    }}

                    .result {{
                        font-size: 1.8em;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="share-id">Расчет #{share_id}</div>
                <h1>Публичный расчет</h1>

                <div class="calculation">
                    <div class="expression">{expression}</div>
                    <div class="result">= {result}</div>
                </div>

                {steps_html}
                {variables_html}

                <div class="info">
                    <p><strong>Информация:</strong></p>
                    <p>• Создано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>• Приложение: Умный калькулятор</p>
                    <p>• Для создания своих расчетов скачайте приложение</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html

    def create_history_share(self, history):
        """Создание публичной ссылки на историю"""
        try:
            share_id = str(uuid.uuid4())[:8]

            # Создаем HTML с историей
            html_content = self._create_history_html(history, share_id)

            temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8')
            temp_file.write(html_content)
            temp_file.close()

            webbrowser.open(f'file://{temp_file.name}')

            return {
                'success': True,
                'share_id': share_id,
                'link': f'file://{temp_file.name}',
                'message': f'История опубликована! Файл: {temp_file.name}'
            }

        except Exception as e:
            print(f"Ошибка создания истории: {e}")
            return {'success': False, 'message': f"Ошибка: {str(e)}"}

    def _create_history_html(self, history, share_id):
        """Создание HTML страницы с историей"""

        history_items = ""
        for i, item in enumerate(reversed(history[-50:]), 1):
            history_items += f"""
            <div class="history-item">
                <div class="history-index">#{i}</div>
                <div class="history-content">
                    <div class="history-expression">{item.get('text', '')}</div>
                    <div class="history-meta">
                        <span class="history-mode">{item.get('mode', 'Неизвестно')}</span>
                        <span class="history-time">{item.get('timestamp', '')}</span>
                    </div>
                </div>
            </div>
            """

        html = f"""
        <!DOCTYPE html>
        <html lang="ru">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>История #{share_id} - Умный калькулятор</title>
            <style>
                body {{
                    font-family: 'Arial', sans-serif;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    min-height: 100vh;
                }}

                .container {{
                    background: white;
                    border-radius: 20px;
                    padding: 40px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                }}

                h1 {{
                    color: #333;
                    text-align: center;
                    margin-bottom: 30px;
                    font-size: 2.5em;
                }}

                .share-id {{
                    display: inline-block;
                    background: #f5576c;
                    color: white;
                    padding: 5px 15px;
                    border-radius: 20px;
                    font-weight: bold;
                    margin-bottom: 20px;
                }}

                .history-stats {{
                    background: #f8f9fa;
                    padding: 15px;
                    border-radius: 10px;
                    margin-bottom: 30px;
                    text-align: center;
                    font-size: 1.1em;
                }}

                .history-item {{
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 10px;
                    margin-bottom: 15px;
                    border-left: 5px solid #f5576c;
                    display: flex;
                    align-items: flex-start;
                }}

                .history-index {{
                    background: #f5576c;
                    color: white;
                    width: 40px;
                    height: 40px;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-weight: bold;
                    margin-right: 15px;
                    flex-shrink: 0;
                }}

                .history-content {{
                    flex-grow: 1;
                }}

                .history-expression {{
                    font-size: 1.2em;
                    margin-bottom: 8px;
                    color: #333;
                    word-break: break-all;
                }}

                .history-meta {{
                    display: flex;
                    justify-content: space-between;
                    font-size: 0.9em;
                    color: #666;
                }}

                .history-mode {{
                    background: #e9ecef;
                    padding: 3px 10px;
                    border-radius: 15px;
                }}

                .history-time {{
                    font-style: italic;
                }}

                .info {{
                    background: #e9ecef;
                    padding: 20px;
                    border-radius: 10px;
                    margin-top: 30px;
                    font-size: 0.9em;
                    color: #666;
                }}

                @media (max-width: 600px) {{
                    .container {{
                        padding: 20px;
                    }}

                    .history-meta {{
                        flex-direction: column;
                        gap: 5px;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="share-id">История #{share_id}</div>
                <h1>История вычислений</h1>

                <div class="history-stats">
                    Всего записей: {len(history)} | Последние 50 расчетов
                </div>

                {history_items}

                <div class="info">
                    <p><strong>Информация:</strong></p>
                    <p>• Создано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>• Приложение: Умный калькулятор</p>
                    <p>• Для создания своих расчетов скачайте приложение</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html


class Calculator:
    def __init__(self):
        self.input_text = "0"
        self.result_text = ""
        self.history = []
        self.full_history = []
        self.error = ""
        self.cursor_pos = 0
        self.cursor_timer = 0
        self.current_mode = "basic"
        self.converter = Converter()
        self.show_result_border = False
        self.result_border_timer = 0
        self.dark_mode = False
        self.is_history_visible = False
        self.history_window = None

        # Инициализация базы данных
        self.database = Database()
        self.load_from_database()

        # Менеджер публикации
        self.share_manager = ShareManager(self.database)

        # Настройки анимаций
        self.falling_symbols = []  # Изменено с falling_digits на falling_symbols
        self.shake_animation = 0
        self.shake_intensity = 0
        self.step_solver = StepByStepSolver(scale_factor)
        self.share_mode = False
        self.share_animation_progress = 0
        self.share_animation_duration = 60
        self.scale_factor = scale_factor

        # Панель подсказок
        self.tips_panel = TipsPanel(scale_factor)
        self.tips_panel.set_mode(self.current_mode)

        # Решатель уравнений
        self.equation_solver = EquationSolver(scale_factor)

        # Настройки геометрии
        self.geometry_params = {
            'param1': "0",
            'param2': "0",
            'active_param': 'Q',
            'selected_shape': None
        }

        # Данные конвертера
        self.converter_data = {
            'from_unit': 'RUB',
            'to_unit': 'USD',
            'discount_percent': 10,
            'time': 1,
            'speed_dist_unit': 'км',
            'speed_time_unit': 'hour'
        }

        # Настройки для быстрого удаления
        self.key_hold_timers = {}
        self.rapid_delete_speed = 5

        self.basic_buttons = []
        self.converter_buttons = []
        self.mode_buttons = []
        self.night_mode_button = None
        self.share_button = None
        self.share_history_button = None
        self.exit_button = None
        self.currency_rate_button = None
        self.fullscreen_button = None
        self.solve_equation_button = None

        self.create_buttons()
        self.create_converter_buttons()

    def load_from_database(self):
        """Загрузка данных из базы данных"""
        try:
            db_history = self.database.get_history()
            self.full_history = db_history
            self.dark_mode = self.database.load_setting('dark_mode', False)
            print(f"Загружено {len(db_history)} записей из базы данных")
        except Exception as e:
            print(f"Ошибка загрузки из базы данных: {e}")

    def save_to_database(self):
        """Сохранение настроек в базу данных"""
        try:
            self.database.save_setting('dark_mode', self.dark_mode)
        except Exception as e:
            print(f"Ошибка сохранения в базу данных: {e}")

    def create_adaptive_grid(self):
        """Создание адаптивной сетки для кнопок"""
        available_width = WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - 100

        if available_width > 800:
            columns = 6
        elif available_width > 600:
            columns = 5
        else:
            columns = 4

        btn_width = (available_width - (columns - 1) * 10) // columns
        btn_height = int(btn_width * 0.7)

        return columns, btn_width, btn_height

    def create_buttons(self):
        try:
            columns, btn_w, btn_h = self.create_adaptive_grid()
            spacing = int(12 * self.scale_factor)

            available_width = WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(80 * self.scale_factor)
            if available_width > 0:
                btn_w = max(40, min(btn_w, available_width // 7 - spacing))

            total_width = 6 * btn_w + 5 * spacing
            start_x = max(0, CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)

            start_y = TOP_BAR_HEIGHT + int(500 * self.scale_factor) + 35

            # Добавлена кнопка "solve" для решения уравнений
            basic_grid = [
                ["C", "DEL", "%", "÷", "√", "^"],
                ["7", "8", "9", "×", "sin", "cos"],
                ["4", "5", "6", "-", "tan", "log"],
                ["1", "2", "3", "+", "π", "("],
                ["0", ".", "=", ")", "Hist", "±"],
                ["x", "y", "solve", "(", ")", ""],  # Новая строка с переменными
            ]

            basic_colors = {
                "C": (SECONDARY, SECONDARY_DARK),
                "DEL": (SECONDARY, SECONDARY_DARK),
                "%": (PRIMARY, PRIMARY_DARK),
                "÷": (PRIMARY, PRIMARY_DARK),
                "√": (ACCENT, ACCENT_DARK),
                "^": (ACCENT, ACCENT_DARK),
                "sin": (ACCENT, ACCENT_DARK),
                "cos": (ACCENT, ACCENT_DARK),
                "tan": (ACCENT, ACCENT_DARK),
                "log": (ACCENT, ACCENT_DARK),
                "π": (ACCENT, ACCENT_DARK),
                "(": (ACCENT, ACCENT_DARK),
                ")": (ACCENT, ACCENT_DARK),
                "=": (SECONDARY, SECONDARY_DARK),
                "Hist": (PRIMARY, PRIMARY_DARK),
                "±": (PRIMARY, PRIMARY_DARK),
                "x": (PRIMARY, PRIMARY_DARK),
                "y": (PRIMARY, PRIMARY_DARK),
                "solve": (ACCENT, ACCENT_DARK),  # Новый цвет для кнопки solve
            }

            self.basic_buttons = []
            for row_idx, row in enumerate(basic_grid):
                for col_idx, text in enumerate(row):
                    if text == "":  # Пропускаем пустые кнопки
                        continue
                    x = start_x + col_idx * (btn_w + spacing)
                    y = start_y + row_idx * (btn_h + spacing)
                    color_pair = basic_colors.get(text, (GRAY, DARK_GRAY))
                    color, hover_color = color_pair
                    text_color = WHITE if text in ["C", "DEL", "=", "solve"] else BLACK
                    self.basic_buttons.append(ModernButton(x, y, btn_w, btn_h, text, color,
                                                           text_color, hover_color,
                                                           border_radius=15, dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))

            # Кнопки режимов
            mode_w = max(int(100 * self.scale_factor), 60)
            mode_h = max(int(40 * self.scale_factor), 30)
            mode_spacing = int(8 * self.scale_factor)

            mode_start_x = CHEAT_SHEET_WIDTH + int(40 * self.scale_factor)
            mode_start_y = TOP_BAR_HEIGHT + int(275 * self.scale_factor)

            modes = [
                ("Базовый", "basic", PRIMARY, PRIMARY_DARK),
                ("Валюта", "currency", SECONDARY, SECONDARY_DARK),
                ("Длина", "length", ACCENT, ACCENT_DARK),
                ("Масса", "mass", (150, 70, 220), (120, 50, 190)),
                ("Площадь", "area", (220, 70, 150), (180, 50, 120)),
                ("Время", "time", (200, 160, 30), (170, 130, 20)),
                ("Данные", "data", (40, 200, 220), (30, 170, 190)),
                ("Скидка", "discount", (230, 90, 90), (190, 60, 60)),
                ("Объем", "volume", (30, 160, 160), (20, 130, 130)),
                ("Системы", "number", (180, 150, 230), (150, 120, 200)),
                ("Скорость", "speed", (255, 127, 80), (220, 100, 60)),
                ("Температура", "temp", (100, 100, 220), (80, 80, 190)),
            ]

            self.mode_buttons = []
            max_buttons_per_row = max(3, (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - mode_start_x) // (
                    mode_w + mode_spacing))
            max_buttons_per_row = min(max_buttons_per_row, 4)

            for i, (text, mode, color, hover_color) in enumerate(modes):
                col = i % max_buttons_per_row
                row = i // max_buttons_per_row
                x = mode_start_x + col * (mode_w + mode_spacing)
                y = mode_start_y + row * (mode_h + mode_spacing)
                text_color = WHITE if mode == self.current_mode else BLACK
                self.mode_buttons.append(ModernButton(x, y, mode_w, mode_h, text, color,
                                                      text_color, hover_color,
                                                      border_radius=12, dark_mode=self.dark_mode,
                                                      scale=self.scale_factor))

            # Кнопки в верхней панели
            button_size = max(int(35 * self.scale_factor), 25)
            button_y = int(5 * self.scale_factor)
            button_spacing = int(8 * self.scale_factor)

            exit_x = WIDTH - button_size - int(10 * self.scale_factor)
            self.exit_button = ModernButton(exit_x, button_y, button_size, button_size, "X",
                                            SECONDARY, WHITE, SECONDARY_DARK,
                                            border_radius=10, dark_mode=self.dark_mode,
                                            scale=self.scale_factor, tooltip="Выход")

            share_x = exit_x - button_size - button_spacing
            self.share_button = ModernButton(share_x, button_y, button_size, button_size, "S",
                                             (40, 200, 220), WHITE, (30, 170, 190),
                                             border_radius=10, dark_mode=self.dark_mode,
                                             scale=self.scale_factor,
                                             tooltip="Поделиться текущим расчетом")

            share_history_x = share_x - button_size - button_spacing
            self.share_history_button = ModernButton(share_history_x, button_y, button_size, button_size, "H",
                                                     SECONDARY, WHITE, SECONDARY_DARK,
                                                     border_radius=10, dark_mode=self.dark_mode,
                                                     scale=self.scale_factor,
                                                     tooltip="Поделиться всей историей")

            night_x = share_history_x - button_size - button_spacing
            self.night_mode_button = ModernButton(night_x, button_y, button_size, button_size,
                                                  "N" if not self.dark_mode else "D",
                                                  PRIMARY if not self.dark_mode else ACCENT,
                                                  WHITE, PRIMARY_DARK if not self.dark_mode else ACCENT_DARK,
                                                  border_radius=10, dark_mode=self.dark_mode,
                                                  scale=self.scale_factor, tooltip="Ночной/дневной режим")

            currency_x = night_x - button_size - button_spacing
            self.currency_rate_button = ModernButton(currency_x, button_y, button_size, button_size, "U",
                                                     SECONDARY, WHITE, SECONDARY_DARK,
                                                     border_radius=10, dark_mode=self.dark_mode,
                                                     scale=self.scale_factor,
                                                     tooltip="Обновить курс валют")

            fullscreen_x = currency_x - button_size - button_spacing
            self.fullscreen_button = ModernButton(fullscreen_x, button_y, button_size, button_size, "F",
                                                  PRIMARY, WHITE, PRIMARY_DARK,
                                                  border_radius=10, dark_mode=self.dark_mode,
                                                  scale=self.scale_factor,
                                                  tooltip="Полноэкранный режим (F11)")
        except Exception as e:
            print(f"Ошибка в create_buttons: {e}")

    def create_converter_buttons(self):
        try:
            self.converter_buttons = []

            if not hasattr(self, 'converter_data'):
                self.converter_data = {
                    'from_unit': 'RUB',
                    'to_unit': 'USD',
                    'discount_percent': 10,
                    'time': 1,
                    'speed_dist_unit': 'км',
                    'speed_time_unit': 'hour'
                }

            btn_w = max(int(80 * self.scale_factor), 50)
            btn_h = max(int(50 * self.scale_factor), 30)
            spacing = int(10 * self.scale_factor)

            base_y = TOP_BAR_HEIGHT + int(500 * self.scale_factor)

            if self.current_mode in ["area", "volume"]:
                base_y += 35
                btn_h = max(int(30 * self.scale_factor), 20)

            if self.current_mode in ["currency", "length", "mass", "time", "data", "temp", "number"]:
                units_map = {
                    "currency": ['RUB', 'USD', 'EUR', 'GBP', 'CNY'],
                    "length": ['mm', 'cm', 'm', 'km', 'in', 'ft'],
                    "mass": ['mg', 'g', 'kg', 'ton', 'oz', 'lb'],
                    "time": ['sec', 'min', 'hour', 'day', 'week'],
                    "data": ['byte', 'KB', 'MB', 'GB', 'TB'],
                    "temp": ['C', 'F', 'K'],
                    "number": ['2', '8', '10', '16']
                }
                units = units_map.get(self.current_mode, [])
                num_per_row = min(5, len(units))
                total_width = num_per_row * btn_w + (num_per_row - 1) * spacing
                start_x = max(0,
                              CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)
                if self.current_mode in ["area", "volume"]:
                    start_x += 10
                start_y = base_y

                for i, unit in enumerate(units[:num_per_row]):
                    x = start_x + i * (btn_w + spacing)
                    y = start_y
                    color = SECONDARY if unit == self.converter_data.get('from_unit',
                                                                         units[0] if units else '') else PRIMARY
                    hover_color = SECONDARY_DARK if unit == self.converter_data.get('from_unit', units[
                        0] if units else '') else PRIMARY_DARK
                    self.converter_buttons.append(ModernButton(x, y, btn_w, btn_h, f"Из {unit}",
                                                               color, WHITE, hover_color,
                                                               dark_mode=self.dark_mode,
                                                               scale=self.scale_factor))

                for i, unit in enumerate(units[:num_per_row]):
                    x = start_x + i * (btn_w + spacing)
                    y = start_y + btn_h + spacing
                    color = SECONDARY if unit == self.converter_data.get('to_unit',
                                                                         units[1] if len(units) > 1 else units[
                                                                             0]) else PRIMARY
                    hover_color = SECONDARY_DARK if unit == self.converter_data.get('to_unit',
                                                                                    units[1] if len(units) > 1 else
                                                                                    units[
                                                                                        0]) else PRIMARY_DARK
                    self.converter_buttons.append(ModernButton(x, y, btn_w, btn_h, f"В {unit}",
                                                               color, WHITE, hover_color,
                                                               dark_mode=self.dark_mode,
                                                               scale=self.scale_factor))

                self.converter_buttons.append(ModernButton(start_x + total_width + int(20 * self.scale_factor),
                                                           start_y, btn_w + int(15 * self.scale_factor), btn_h,
                                                           "Перевести", SECONDARY, WHITE, SECONDARY_DARK,
                                                           dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))

            elif self.current_mode == "area":
                shapes = [('Квадрат', 'square'), ('Прямоуг', 'rectangle'),
                          ('Треугол', 'triangle'), ('Круг', 'circle'), ('Ромб', 'rhombus')]
                total_width = min(5 * btn_w + 4 * spacing, WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - 100)
                start_x = max(0,
                              CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)
                start_x += 10
                start_y = base_y

                for i, (text, shape) in enumerate(shapes):
                    if i >= 5:
                        break
                    x = start_x + i * (btn_w + spacing)
                    y = start_y+50
                    color = SECONDARY if shape == self.geometry_params.get('selected_shape') else (220, 70, 150)
                    hover_color = SECONDARY_DARK if shape == self.geometry_params.get('selected_shape') else (180, 50,
                                                                                                              120)
                    self.converter_buttons.append(
                        ModernButton(x, y, btn_w, btn_h, text, color, WHITE, hover_color,
                                     dark_mode=self.dark_mode, scale=self.scale_factor))

                self.converter_buttons.append(ModernButton(start_x + total_width + int(20 * self.scale_factor),
                                                           start_y+50, btn_w + int(15 * self.scale_factor), btn_h,
                                                           "Рассчитать", SECONDARY, WHITE, SECONDARY_DARK,
                                                           dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))

            elif self.current_mode == "volume":
                shapes = [('Куб', 'cube'), ('Цилиндр', 'cylinder'), ('Шар', 'sphere')]
                total_width = 3 * btn_w + 2 * spacing
                start_x = max(0,
                              CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)
                start_x += 10
                start_y = base_y

                for i, (text, shape) in enumerate(shapes):
                    x = start_x + i * (btn_w + spacing)
                    y = start_y+50
                    color = SECONDARY if shape == self.geometry_params.get('selected_shape') else (30, 160, 160)
                    hover_color = SECONDARY_DARK if shape == self.geometry_params.get('selected_shape') else (20, 130,
                                                                                                              130)
                    self.converter_buttons.append(
                        ModernButton(x, y, btn_w, btn_h, text, color, WHITE, hover_color,
                                     dark_mode=self.dark_mode, scale=self.scale_factor))

                self.converter_buttons.append(ModernButton(start_x + total_width + int(20 * self.scale_factor),
                                                           start_y+50, btn_w + int(15 * self.scale_factor), btn_h,
                                                           "Рассчитать", SECONDARY, WHITE, SECONDARY_DARK,
                                                           dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))

            elif self.current_mode == "discount":
                btn_w2 = max(int(50 * self.scale_factor), 30)
                btn_h2 = max(int(45 * self.scale_factor), 25)
                total_width = min(9 * btn_w2 + 8 * spacing, WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - 100)
                start_x = max(0,
                              CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)
                start_y = base_y

                discounts = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90]

                for i, discount in enumerate(discounts):
                    col = i % 9
                    row = i // 9
                    x = start_x + col * (btn_w2 + spacing)
                    y = start_y + row * (btn_h2 + spacing)
                    color = SECONDARY if discount == self.converter_data.get('discount_percent', 10) else (230, 90, 90)
                    hover_color = SECONDARY_DARK if discount == self.converter_data.get('discount_percent',
                                                                                        10) else (190, 60, 60)
                    self.converter_buttons.append(ModernButton(x, y, btn_w2, btn_h2, f"{discount}%",
                                                               color, WHITE, hover_color,
                                                               dark_mode=self.dark_mode,
                                                               scale=self.scale_factor))

                self.converter_buttons.append(ModernButton(start_x + total_width + int(20 * self.scale_factor),
                                                           start_y, btn_w + int(15 * self.scale_factor), btn_h,
                                                           "Рассчитать", SECONDARY, WHITE, SECONDARY_DARK,
                                                           dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))

            elif self.current_mode == "speed":
                total_width = 4 * btn_w + 3 * spacing
                start_x = max(0,
                              CHEAT_SHEET_WIDTH + (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - total_width) // 2)
                start_y = base_y

                times = [("15 мин", 0.25), ("30 мин", 0.5), ("1 час", 1),
                         ("2 часа", 2), ("3 часа", 3), ("6 часов", 6)]

                for i, (text, time_val) in enumerate(times[:3]):
                    x = start_x + i * (btn_w + spacing)
                    y = start_y
                    color = SECONDARY if time_val == self.converter_data.get('time', 1) else (255, 127, 80)
                    hover_color = SECONDARY_DARK if time_val == self.converter_data.get('time', 1) else (220, 100, 60)
                    self.converter_buttons.append(
                        ModernButton(x, y, btn_w, btn_h, text, color, WHITE, hover_color,
                                     dark_mode=self.dark_mode, scale=self.scale_factor))

                for i, (text, time_val) in enumerate(times[3:]):
                    x = start_x + i * (btn_w + spacing)
                    y = start_y + btn_h + spacing
                    color = SECONDARY if time_val == self.converter_data.get('time', 1) else (255, 127, 80)
                    hover_color = SECONDARY_DARK if time_val == self.converter_data.get('time', 1) else (220, 100, 60)
                    self.converter_buttons.append(
                        ModernButton(x, y, btn_w, btn_h, text, color, WHITE, hover_color,
                                     dark_mode=self.dark_mode, scale=self.scale_factor))

                dist_units = ["км", "м", "мили"]
                dist_y = start_y + 2 * (btn_h + spacing) + int(15 * self.scale_factor)
                for i, unit in enumerate(dist_units):
                    x = start_x + i * (btn_w + spacing)
                    color = SECONDARY if unit == self.converter_data.get('speed_dist_unit', 'км') else (255, 127, 80)
                    hover_color = SECONDARY_DARK if unit == self.converter_data.get('speed_dist_unit', 'км') else (220,
                                                                                                                   100,
                                                                                                                   60)
                    self.converter_buttons.append(ModernButton(x, dist_y, btn_w, btn_h, f"Расст. {unit}",
                                                               color, WHITE, hover_color,
                                                               dark_mode=self.dark_mode,
                                                               scale=self.scale_factor))

                self.converter_buttons.append(ModernButton(start_x + total_width + int(20 * self.scale_factor),
                                                           start_y, btn_w + int(15 * self.scale_factor), btn_h,
                                                           "Рассчитать", SECONDARY, WHITE, SECONDARY_DARK,
                                                           dark_mode=self.dark_mode,
                                                           scale=self.scale_factor))
        except Exception as e:
            print(f"Ошибка в create_converter_buttons: {e}")

    def draw_input_display(self, surface, dark_mode):
        """Улучшенный дисплей ввода"""
        try:
            # Область для дисплея
            mode_card_height = int(60 * self.scale_factor)
            mode_card_y = TOP_BAR_HEIGHT + int(20 * self.scale_factor)
            mode_card_width = max(0, WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(80 * self.scale_factor))
            mode_card_x = max(0, CHEAT_SHEET_WIDTH + int(40 * self.scale_factor))

            input_card_height = int(80 * self.scale_factor)
            input_card_y = mode_card_y + mode_card_height + int(20 * self.scale_factor)

            # Фон с градиентом
            gradient_rect = pygame.Rect(mode_card_x, input_card_y, mode_card_width, input_card_height)
            gradient_surface = get_gradient_surface(gradient_rect.width, gradient_rect.height, dark_mode)
            surface.blit(gradient_surface, gradient_rect)

            # Карточка с тенью
            card_rect = pygame.Rect(mode_card_x, input_card_y, mode_card_width, input_card_height)
            shadow_surface = pygame.Surface((card_rect.width, card_rect.height), pygame.SRCALPHA)
            shadow_color = (0, 0, 0, 30) if not dark_mode else (0, 0, 0, 60)
            pygame.draw.rect(shadow_surface, shadow_color,
                             (3, 3, card_rect.width, card_rect.height),
                             border_radius=int(15 * self.scale_factor))
            surface.blit(shadow_surface, (card_rect.x + 3, card_rect.y + 3))

            # Основная карточка
            bg_color = WHITE if not dark_mode else NIGHT_BLACK
            pygame.draw.rect(surface, bg_color, card_rect, border_radius=int(15 * self.scale_factor))
            border_color = PRIMARY if not dark_mode else NIGHT_PRIMARY
            pygame.draw.rect(surface, border_color, card_rect, 2, border_radius=int(15 * self.scale_factor))

            # Текст с лучшим форматированием
            display_text = self.input_text if self.input_text else "0"
            if len(display_text) > 40:
                display_text = "..." + display_text[-37:]

            # Разделяем выражение для лучшего отображения
            text_before = display_text[:self.cursor_pos]
            text_after = display_text[self.cursor_pos:]

            text_x = card_rect.x + int(25 * self.scale_factor)
            text_y = card_rect.y + int(27 * self.scale_factor)

            # Подсветка синтаксиса
            self.draw_syntax_highlighted_text(surface, text_before, text_after, text_x, text_y, dark_mode)

            # Анимация курсора
            if self.cursor_timer % 60 < 30:
                cursor_x = text_x
                if text_before:
                    font = pygame.font.SysFont('Arial', int(24 * self.scale_factor))
                    cursor_x += font.size(text_before)[0]

                cursor_height = int(30 * self.scale_factor)
                cursor_alpha = abs(math.sin(pygame.time.get_ticks() * 0.005)) * 255
                cursor_color = (*PRIMARY, int(cursor_alpha)) if not dark_mode else (*NIGHT_PRIMARY, int(cursor_alpha))

                cursor_surface = pygame.Surface((int(4 * self.scale_factor), cursor_height), pygame.SRCALPHA)
                pygame.draw.rect(cursor_surface, cursor_color,
                                 (0, 0, int(4 * self.scale_factor), cursor_height))
                surface.blit(cursor_surface, (cursor_x, text_y))

        except Exception as e:
            print(f"Ошибка в draw_input_display: {e}")

    def draw_syntax_highlighted_text(self, surface, text_before, text_after, x, y, dark_mode):
        """Подсветка синтаксиса для текста ввода"""
        try:
            font = pygame.font.SysFont('Arial', int(24 * self.scale_factor))

            if dark_mode:
                colors = {
                    'digit': NIGHT_WHITE,
                    'operator': NIGHT_PRIMARY,
                    'function': NIGHT_SECONDARY,
                    'constant': NIGHT_ACCENT,
                    'parenthesis': NEUTRAL_3,
                    'variable': (255, 100, 100),  # Красный для переменных
                    'other': NIGHT_WHITE
                }
            else:
                colors = {
                    'digit': BLACK,
                    'operator': PRIMARY,
                    'function': SECONDARY,
                    'constant': ACCENT,
                    'parenthesis': NEUTRAL_2,
                    'variable': (220, 50, 50),  # Красный для переменных
                    'other': BLACK
                }

            # Обрабатываем текст перед курсором
            current_x = x
            for char in text_before:
                char_type = 'other'
                if char.isdigit() or char == '.':
                    char_type = 'digit'
                elif char in '+-*/÷×':
                    char_type = 'operator'
                elif char in 'sincostanlogsqrtabsπ':
                    char_type = 'function'
                elif char == 'π' or char == 'e':
                    char_type = 'constant'
                elif char in '()':
                    char_type = 'parenthesis'
                elif char in 'xy':  # Переменные x и y
                    char_type = 'variable'

                char_surface = font.render(char, True, colors[char_type])
                surface.blit(char_surface, (current_x, y))
                current_x += char_surface.get_width()

            # Обрабатываем текст после курсор
            for char in text_after:
                char_type = 'other'
                if char.isdigit() or char == '.':
                    char_type = 'digit'
                elif char in '+-*/÷×':
                    char_type = 'operator'
                elif char in 'sincostanlogsqrtabsπ':
                    char_type = 'function'
                elif char == 'π' or char == 'e':
                    char_type = 'constant'
                elif char in '()':
                    char_type = 'parenthesis'
                elif char in 'xy':  # Переменные x и y
                    char_type = 'variable'

                char_surface = font.render(char, True, colors[char_type])
                surface.blit(char_surface, (current_x, y))
                current_x += char_surface.get_width()

        except Exception as e:
            print(f"Ошибка в draw_syntax_highlighted_text: {e}")

    def add_to_history(self, calculation_text):
        try:
            mode_names = {
                'basic': 'Базовый',
                'currency': 'Валюта',
                'length': 'Длина',
                'mass': 'Масса',
                'area': 'Площадь',
                'time': 'Время',
                'data': 'Данные',
                'discount': 'Скидка',
                'volume': 'Объем',
                'number': 'Системы счисления',
                'speed': 'Скорость',
                'temp': 'Температура'
            }

            mode_name = mode_names.get(self.current_mode, 'Неизвестный')
            timestamp = datetime.now().strftime("%H:%M:%S")

            if len(calculation_text) > 60:
                calculation_text = calculation_text[:57] + "..."

            history_entry = {
                'text': f"{calculation_text}",
                'mode': mode_name,
                'timestamp': timestamp,
                'mode_code': self.current_mode
            }

            self.full_history.append(history_entry)

            # Сохраняем в базу данных
            if "=" in calculation_text:
                parts = calculation_text.split("=")
                if len(parts) == 2:
                    expression = parts[0].strip()
                    result = parts[1].strip()
                    self.database.save_calculation(expression, result, mode_name)

            if len(self.full_history) > 100:
                self.full_history.pop(0)
        except Exception as e:
            print(f"Ошибка в add_to_history: {e}")

    def print_history(self):
        try:
            if not self.full_history:
                self.result_text = "История пуста"
                return

            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>История вычислений - Умный калькулятор</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 40px; }
                    h1 { color: #2c3e50; text-align: center; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
                    .info { text-align: center; color: #7f8c8d; margin-bottom: 30px; }
                    .history-item { margin: 15px 0; padding: 15px; border-left: 4px solid #3498db; background-color: #f9f9f9; }
                    .mode-header { font-weight: bold; color: #2c3e50; margin-bottom: 5px; font-size: 16px; }
                    .calculation { margin: 5px 0; color: #333; }
                    .timestamp { font-size: 12px; color: #7f8c8d; margin-top: 5px; }
                    .summary { margin-top: 30px; padding: 15px; background-color: #ecf0f1; border-radius: 5px; }
                    @media print {
                        .no-print { display: none; }
                        body { margin: 20px; }
                    }
                </style>
            </head>
            <body>
                <h1>История вычислений</h1>
                <div class="info">
                    Отчет сгенерирован: {current_time}<br>
                    Всего записей: {total_count}
                </div>
            """

            for i, item in enumerate(self.full_history, 1):
                mode_colors = {
                    'Базовый': '#3498db',
                    'Валюта': '#2ecc71',
                    'Длина': '#e67e22',
                    'Масса': '#9b59b6',
                    'Площадь': '#e74c3c',
                    'Время': '#f1c40f',
                    'Данные': '#1abc9c',
                    'Скидка': '#c0392b',
                    'Объем': '#16a085',
                    'Системы счисления': '#8e44ad',
                    'Скорость': '#d35400',
                    'Температура': '#34495e'
                }

                color = mode_colors.get(item.get('mode', 'Базовый'), '#3498db')

                html_content += f"""
                <div class="history-item" style="border-left-color: {color};">
                    <div class="mode-header">[{item.get('mode', 'Неизвестно')}]</div>
                    <div class="calculation">{item.get('text', '')}</div>
                    <div class="timestamp">Время: {item.get('timestamp', '')}</div>
                </div>
                """

            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            html_content += f"""
                <div class="summary">
                    <strong>Итоговая информация:</strong><br>
                    • Всего вычислений: {len(self.full_history)}<br>
                    • Дата создания отчета: {current_time}<br>
                    • Приложение: Умный калькулятор
                </div>
                <div class="no-print" style="margin-top: 30px; text-align: center; padding: 20px; background-color: #f8f9fa;">
                    <button onclick="window.print()" style="padding: 10px 20px; background-color: #3498db; color: white; border: none; border-radius: 5px; cursor: pointer;">
                        Печатать
                    </button>
                    <button onclick="window.close()" style="padding: 10px 20px; background-color: #e74c3c; color: white; border: none; border-radius: 5px; cursor: pointer; margin-left: 10px;">
                        Закрыть
                    </button>
                </div>
            </body>
            </html>
            """.format(current_time=current_time, total_count=len(self.full_history))

            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
                f.write(html_content)
                temp_file = f.name

            webbrowser.open('file://' + os.path.realpath(temp_file))

            self.result_text = f"Открыт отчет для печати ({len(self.full_history)} записей)"

            print_entry = {
                'text': f"Отправлено на печати: {len(self.full_history)} записей",
                'mode': 'Система',
                'timestamp': datetime.now().strftime("%H:%M:%S"),
                'mode_code': 'system'
            }
            self.full_history.append(print_entry)

        except Exception as e:
            self.result_text = f"Ошибка при печати: {str(e)}"

    def share_current_calculation(self):
        """Поделиться текущим расчетом"""
        try:
            if not self.input_text or self.input_text == "0":
                self.result_text = "Нет данных для отправки"
                return

            self.share_mode = True
            self.share_animation_progress = 0

            # Собираем данные для публикации
            expression = self.input_text
            result = self.result_text if self.result_text and "Ошибка" not in self.result_text else ""
            steps = self.step_solver.steps if self.step_solver.showing else None

            # Проверяем, есть ли решение уравнений с переменными
            variables = None
            if 'x' in expression or 'y' in expression:
                solution = self.equation_solver.solve_for_variables(expression)
                if solution:
                    variables = solution
                    steps = self.equation_solver.solution_steps

            # Публикуем через ShareManager
            share_result = self.share_manager.create_share_link(
                expression=expression,
                result=result,
                steps=steps,
                variables=variables
            )

            if share_result['success']:
                self.result_text = share_result['message']

                # Добавляем в историю
                share_entry = {
                    'text': f"Поделился расчетом: {expression} = {result}",
                    'mode': 'Поделиться',
                    'timestamp': datetime.now().strftime("%H:%M:%S"),
                    'mode_code': 'share'
                }
                self.full_history.append(share_entry)
            else:
                self.result_text = share_result['message']

        except Exception as e:
            self.result_text = f"Ошибка при создании ссылки: {str(e)}"

    def share_full_history(self):
        """Поделиться всей историей"""
        try:
            if not self.full_history:
                self.result_text = "История пуста"
                return

            self.share_mode = True
            self.share_animation_progress = 0

            # Публикуем историю через ShareManager
            share_result = self.share_manager.create_history_share(self.full_history)

            if share_result['success']:
                self.result_text = share_result['message']

                # Добавляем в историю
                history_entry = {
                    'text': f"Поделился всей историей ({len(self.full_history)} записей)",
                    'mode': 'Поделиться',
                    'timestamp': datetime.now().strftime("%H:%M:%S"),
                    'mode_code': 'share'
                }
                self.full_history.append(history_entry)
            else:
                self.result_text = share_result['message']

        except Exception as e:
            self.result_text = f"Ошибка при создании истории: {str(e)}"

    def update_currency_rates(self):
        try:
            if self.converter.currency_updater.fetch_exchange_rates():
                self.result_text = "Курсы валют обновлены!"
            else:
                self.result_text = "Не удалось обновить курсы валют"
        except Exception as e:
            self.result_text = f"Ошибка: {str(e)}"

    def toggle_dark_mode(self):
        try:
            self.dark_mode = not self.dark_mode

            self.night_mode_button.text = "D" if self.dark_mode else "N"
            self.night_mode_button.color = ACCENT if self.dark_mode else PRIMARY
            self.night_mode_button.hover_color = ACCENT_DARK if self.dark_mode else PRIMARY_DARK
            self.night_mode_button.update_font_surface()

            for btn in self.basic_buttons:
                btn.set_dark_mode(self.dark_mode)

            for btn in self.mode_buttons:
                btn.set_dark_mode(self.dark_mode)

            for btn in self.converter_buttons:
                btn.set_dark_mode(self.dark_mode)

            self.night_mode_button.set_dark_mode(self.dark_mode)
            self.share_button.set_dark_mode(self.dark_mode)
            self.share_history_button.set_dark_mode(self.dark_mode)
            self.exit_button.set_dark_mode(self.dark_mode)
            self.currency_rate_button.set_dark_mode(self.dark_mode)
            self.fullscreen_button.set_dark_mode(self.dark_mode)

            if self.history_window:
                self.history_window.set_dark_mode(self.dark_mode)

            # Сохраняем настройку в базу данных
            self.save_to_database()

            self.result_text = f"Включен {'ночной' if self.dark_mode else 'дневной'} режим"

        except Exception as e:
            print(f"Ошибка в toggle_dark_mode: {e}")

    def show_history(self):
        try:
            if self.history_window is None:
                self.history_window = ModernHistoryWindow(self.dark_mode, WIDTH, HEIGHT, self.scale_factor)
            self.is_history_visible = True
        except Exception as e:
            print(f"Ошибка в show_history: {e}")

    def close_history(self):
        self.is_history_visible = False
        if self.history_window:
            self.history_window.scroll_offset = 0

    def clear_history(self):
        self.full_history = []
        self.history = []
        self.database.clear_history()
        self.result_text = "История очищена"

    def insert_at_cursor(self, text):
        try:
            if text and text not in ["=", "C"] and self.show_result_border:
                self.show_result_border = False

            if self.current_mode == "basic":
                if self.input_text == "0" and text not in ["C", "DEL", "=", "Hist", "±", "%", "solve", "x", "y"]:
                    if text == ".":
                        self.input_text = "0."
                        self.cursor_pos = 2
                    else:
                        self.input_text = text
                        self.cursor_pos = len(text)
                    return

                new_input = self.input_text[:self.cursor_pos] + text + self.input_text[self.cursor_pos:]

            if self.current_mode in ["area", "volume"]:
                self._handle_geometry_input(text)
            else:
                if self.current_mode == "basic" and text == ".":
                    i = self.cursor_pos - 1
                    while i >= 0 and self.input_text[i] in "0123456789.":
                        if self.input_text[i] == ".":
                            return
                        i -= 1

                    if self.input_text == "0":
                        self.input_text = "0."
                        self.cursor_pos = 2
                    else:
                        left_part = self.input_text[:self.cursor_pos]
                        right_part = self.input_text[self.cursor_pos:]
                        self.input_text = left_part + "." + right_part
                        self.cursor_pos += 1
                elif self.input_text == "0" and text in "0123456789xy":
                    self.input_text = text
                    self.cursor_pos = 1
                elif text in "0123456789xy+-*/().":
                    left_part = self.input_text[:self.cursor_pos]
                    right_part = self.input_text[self.cursor_pos:]
                    self.input_text = left_part + text + right_part
                    self.cursor_pos += len(text)
                elif text in ["sin(", "cos(", "tan(", "log10(", "sqrt(", "π", "abs(", "**", "/"]:
                    self.input_text = self.input_text[:self.cursor_pos] + text + self.input_text[self.cursor_pos:]
                    self.cursor_pos += len(text)

        except Exception as e:
            print(f"Ошибка в insert_at_cursor: {e}")

    def _handle_geometry_input(self, text):
        try:
            if self.geometry_params['active_param'] == 'Q':
                if self.geometry_params['param1'] == "0" and text in "0123456789.":
                    self.geometry_params['param1'] = text
                elif text in "0123456789.":
                    self.geometry_params['param1'] += text
            else:
                if self.geometry_params['param2'] == "0" and text in "0123456789.":
                    self.geometry_params['param2'] = text
                elif text in "0123456789.":
                    self.geometry_params['param2'] += text
        except Exception as e:
            print(f"Ошибка в _handle_geometry_input: {e}")

    def delete_at_cursor(self, rapid_delete=False):
        try:
            if self.show_result_border:
                self.show_result_border = False

            if self.current_mode in ["area", "volume"]:
                self._handle_geometry_backspace()
            else:
                if self.cursor_pos > 0 and len(self.input_text) > 0:
                    functions = ["sin(", "cos(", "tan(", "log10(", "sqrt(", "π", "abs("]

                    for func in sorted(functions, key=len, reverse=True):
                        func_len = len(func)
                        if self.cursor_pos >= func_len and self.input_text[
                                                           self.cursor_pos - func_len:self.cursor_pos] == func:
                            left_part = self.input_text[:self.cursor_pos - func_len]
                            right_part = self.input_text[self.cursor_pos:]
                            self.input_text = left_part + right_part
                            self.cursor_pos -= func_len

                            if not self.input_text:
                                self.input_text = "0"
                                self.cursor_pos = 0
                            return

                    char_to_delete = self.input_text[self.cursor_pos - 1]

                    # СОЗДАЕМ АНИМАЦИЮ ПАДЕНИЯ СИМВОЛА
                    # Вычисляем позицию символа на экране
                    font = pygame.font.SysFont('Arial', int(24 * self.scale_factor))
                    text_before = self.input_text[:self.cursor_pos - 1]
                    text_surface = font.render(text_before, True, (0, 0, 0))

                    # Координаты дисплея
                    mode_card_x = max(0, CHEAT_SHEET_WIDTH + int(40 * self.scale_factor))
                    input_card_y = TOP_BAR_HEIGHT + int(20 * self.scale_factor) + int(60 * self.scale_factor) + int(
                        20 * self.scale_factor)

                    char_x = mode_card_x + int(25 * self.scale_factor) + text_surface.get_width()
                    char_y = input_card_y + int(27 * self.scale_factor)

                    # Создаем анимированный символ
                    symbol_color = NIGHT_WHITE if self.dark_mode else BLACK
                    falling_symbol = FallingSymbol(char_to_delete, char_x, char_y, symbol_color, self.dark_mode,
                                                   self.scale_factor)
                    self.falling_symbols.append(falling_symbol)

                    # Удаляем символ из строки
                    left_part = self.input_text[:self.cursor_pos - 1]
                    right_part = self.input_text[self.cursor_pos:]
                    self.input_text = left_part + right_part
                    self.cursor_pos -= 1

                    if not self.input_text:
                        self.input_text = "0"
                        self.cursor_pos = 0
        except Exception as e:
            print(f"Ошибка в delete_at_cursor: {e}")

    def _get_digit_position(self, pos):
        """Вычисляет точную позицию цифры для анимации"""
        try:
            font = pygame.font.SysFont('Arial', int(24 * self.scale_factor))
            text_before = self.input_text[:pos]
            text_surface = font.render(text_before, True, (0, 0, 0))
            return text_surface.get_width()
        except:
            return 0

    def _handle_geometry_backspace(self):
        try:
            if self.geometry_params['active_param'] == 'Q':
                if len(self.geometry_params['param1']) > 1:
                    self.geometry_params['param1'] = self.geometry_params['param1'][:-1]
                else:
                    self.geometry_params['param1'] = "0"
            else:
                if len(self.geometry_params['param2']) > 1:
                    self.geometry_params['param2'] = self.geometry_params['param2'][:-1]
                else:
                    self.geometry_params['param2'] = "0"
        except Exception as e:
            print(f"Ошибка в _handle_geometry_backspace: {e}")

    def handle_button(self, text):
        try:
            if self.error:
                self.error = ""

            if text == "C":
                if self.current_mode in ["area", "volume"]:
                    self.geometry_params = {'param1': "0", 'param2': "0", 'active_param': 'Q', 'selected_shape': None}
                else:
                    self.input_text = "0"
                    self.result_text = ""
                    self.cursor_pos = 0
                    self.show_result_border = False
                    self.step_solver.reset()

            elif text == "DEL":
                self.delete_at_cursor()

            elif text == "=":
                if self.current_mode == "basic":
                    self.calculate_basic()
                else:
                    self.perform_conversion()
                if self.current_mode not in ["area", "volume"]:
                    self.cursor_pos = len(self.input_text)

                if self.result_text and "Ошибка" not in self.result_text:
                    self.show_result_border = True
                    self.result_border_timer = 0

            elif text == "±":
                if self.current_mode in ["area", "volume"]:
                    target = 'param1' if self.geometry_params['active_param'] == 'Q' else 'param2'
                    if self.geometry_params[target] != "0":
                        if self.geometry_params[target][0] == '-':
                            self.geometry_params[target] = self.geometry_params[target][1:]
                        else:
                            self.geometry_params[target] = '-' + self.geometry_params[target]
                else:
                    if self.input_text and self.input_text != "0":
                        if self.input_text[0] == '-':
                            self.input_text = self.input_text[1:]
                        else:
                            self.input_text = '-' + self.input_text
                        self.cursor_pos = len(self.input_text)

                self.show_result_border = False

            elif text == "√":
                self.insert_at_cursor("sqrt(")

            elif text == "^":
                self.insert_at_cursor("**")

            elif text == "sin":
                self.insert_at_cursor("sin(")

            elif text == "cos":
                self.insert_at_cursor("cos(")

            elif text == "tan":
                self.insert_at_cursor("tan(")

            elif text == "log":
                self.insert_at_cursor("log10(")

            elif text == "π":
                if self.input_text == "0":
                    self.input_text = "π"
                    self.cursor_pos = len(self.input_text)
                else:
                    self.insert_at_cursor("π")

            elif text == "%":
                if self.current_mode == "basic":
                    try:
                        if self.input_text and self.input_text != "0":
                            val = self.safe_eval(self.input_text)
                            if val is not None:
                                result = val / 100
                                self.input_text = str(result)
                                self.cursor_pos = len(self.input_text)
                                self.result_text = f"{val}% = {result}"
                    except:
                        pass

            elif text == "÷":
                self.insert_at_cursor("/")

            elif text == "×":
                self.insert_at_cursor("*")

            elif text == "Hist":
                self.show_history()

            elif text == "solve":
                self.solve_equation()

            elif text in "0123456789.+-()xy":
                self.insert_at_cursor(text)

            else:
                self.insert_at_cursor(text)
        except Exception as e:
            print(f"Ошибка в handle_button: {e}")

    def solve_equation(self):
        """Решение уравнений с переменными x и y"""
        try:
            expression = self.input_text

            if not expression or expression == "0":
                self.result_text = "Введите уравнение"
                return

            # Пытаемся решить уравнение
            solution = self.equation_solver.solve_for_variables(expression)

            if solution:
                result_str = ""
                for var, value in solution.items():
                    result_str += f"{var} = {value}; "
                self.result_text = result_str.strip()

                # Добавляем пошаговое решение
                if self.equation_solver.solution_steps:
                    self.step_solver.steps = self.equation_solver.solution_steps
                    self.step_solver.showing = True
                    self.step_solver.current_step = 0
                    self.step_solver.animation_timer = 0

                # Добавляем в историю
                hist_entry = f"Решено: {expression} → {result_str}"
                self.add_to_history(hist_entry)

            else:
                # Если не удалось решить уравнение, пытаемся вычислить как обычное выражение
                self.calculate_basic()

        except Exception as e:
            self.result_text = f"Ошибка решения: {str(e)}"

    def handle_converter_button(self, text):
        try:
            if text.startswith("Из "):
                unit = text[3:]
                self.converter_data['from_unit'] = unit
                self.create_converter_buttons()
            elif text.startswith("В "):
                unit = text[2:]
                self.converter_data['to_unit'] = unit
                self.create_converter_buttons()
            elif "Перевести" in text or "Рассчитать" in text:
                self.perform_conversion()
                if self.result_text and "Ошибка" not in self.result_text:
                    self.show_result_border = True
                    self.result_border_timer = 0
            elif text.endswith("%"):
                percent = int(text[:-1])
                self.converter_data['discount_percent'] = percent
                self.result_text = f"Скидка: {percent}%"
                self.create_converter_buttons()
            elif text in ["15 мин", "30 мин", "1 час", "2 часа", "3 часа", "6 часов"]:
                time_map = {
                    "15 мин": 0.25,
                    "30 мин": 0.5,
                    "1 час": 1,
                    "2 часа": 2,
                    "3 часа": 3,
                    "6 часов": 6
                }
                self.converter_data['time'] = time_map.get(text, 1)
                self.result_text = f"Время: {text}"
                self.create_converter_buttons()
            elif text.startswith("Расст. "):
                unit = text[7:]
                self.converter_data['speed_dist_unit'] = unit
                self.result_text = f"Расстояние в {unit}"
                self.create_converter_buttons()
            elif text in ['Квадрат', 'Прямоуг', 'Треугол', 'Круг', 'Ромб', 'Куб', 'Цилиндр', 'Шар']:
                shape_map = {
                    'Квадрат': 'square',
                    'Прямоуг': 'rectangle',
                    'Треугол': 'triangle',
                    'Круг': 'circle',
                    'Ромб': 'rhombus',
                    'Куб': 'cube',
                    'Цилиндр': 'cylinder',
                    'Шар': 'sphere'
                }
                self.geometry_params['selected_shape'] = shape_map.get(text)
                self.result_text = f"Выбрана фигура: {text}"
                self.create_converter_buttons()
        except Exception as e:
            self.result_text = f"Ошибка: {str(e)}"

    def safe_eval(self, expr):
        try:
            if not expr or expr == "0":
                return None

            # Автоматическое добавление * между числом и скобкой
            expr = re.sub(r'(\d)(\()', r'\1*\2', expr)
            expr = re.sub(r'(\))(\d)', r'\1*\2', expr)
            expr = re.sub(r'(\))(\()', r'\1*\2', expr)

            expr = expr.replace("π", "math.pi")
            expr = expr.replace("÷", "/")
            expr = expr.replace("×", "*")
            expr = expr.replace("^", "**")

            replacements = {
                "sin(": "math.sin(math.radians(",
                "cos(": "math.cos(math.radians(",
                "tan(": "math.tan(math.radians(",
                "log10(": "math.log10(",
                "sqrt(": "math.sqrt(",
                "abs(": "abs("
            }

            for old, new in replacements.items():
                expr = expr.replace(old, new)

            open_count = expr.count('(')
            close_count = expr.count(')')
            if open_count > close_count:
                expr += ')' * (open_count - close_count)
            elif close_count > open_count:
                expr = '(' * (close_count - open_count) + expr

            safe_dict = {
                'math': math,
                '__builtins__': None,
                'sin': lambda x: math.sin(math.radians(x)),
                'cos': lambda x: math.cos(math.radians(x)),
                'tan': lambda x: math.tan(math.radians(x)),
                'log10': math.log10,
                'sqrt': math.sqrt,
                'abs': abs,
                'pi': math.pi,
                'e': math.e
            }

            dangerous = ['import', 'exec', 'eval', 'open', 'file', 'os.', 'sys.', '__']
            for danger in dangerous:
                if danger in expr.lower():
                    raise ValueError(f"Обнаружена опасная конструкция: {danger}")

            result = eval(expr, {"__builtins__": None}, safe_dict)
            return float(result)

        except ZeroDivisionError:
            self.error = "Деление на ноль"
            self.shake_animation = 30
            self.shake_intensity = int(15 * self.scale_factor)
            return None
        except SyntaxError as e:
            self.error = f"Синтаксическая ошибка: {str(e)}"
            return None
        except NameError as e:
            self.error = f"Неизвестная функция или переменная: {str(e)}"
            return None
        except ValueError as e:
            self.error = str(e)
            return None
        except Exception as e:
            self.error = f"Ошибка вычисления: {str(e)}"
            return None

    def calculate_basic(self):
        try:
            if not self.input_text or self.input_text == "0":
                return

            # Автоматически добавляем * между числом и скобкой для выражений типа "2(sqrt(6*80))"
            processed_expr = self.input_text
            processed_expr = re.sub(r'(\d)(\()', r'\1*\2', processed_expr)

            result = self.safe_eval(processed_expr)

            if result is not None:
                if abs(result - int(result)) < 1e-10:
                    result_str = str(int(result))
                else:
                    try:
                        formatted = f"{result:.10f}"
                        formatted = formatted.rstrip('0').rstrip('.')
                        if formatted == "":
                            formatted = "0"
                        result_str = formatted
                    except:
                        result_str = str(result)

                self.result_text = result_str

                input_display = self.input_text
                if len(input_display) > 30:
                    input_display = input_display[:27] + "..."

                hist_entry = f"{input_display} = {result_str}"

                if not self.history or self.history[-1] != hist_entry:
                    self.history.append(hist_entry)
                    if len(self.history) > 10:
                        self.history.pop(0)

                self.add_to_history(hist_entry)

                if self.step_solver.showing:
                    self.step_solver.reset()
            else:
                self.result_text = self.error if self.error else "Ошибка вычисления"
        except Exception as e:
            self.result_text = f"Ошибка: {str(e)}"

    def perform_conversion(self):
        try:
            if self.current_mode in ["area", "volume"]:
                shape = self.geometry_params.get('selected_shape')
                if not shape:
                    self.result_text = "Выберите фигуру"
                    return

                try:
                    param1 = float(self.geometry_params['param1']) if self.geometry_params['param1'] else 0
                    param2 = float(self.geometry_params['param2']) if self.geometry_params['param2'] else 0

                    kwargs = {}
                    if shape in ['square', 'cube']:
                        kwargs['side'] = param1
                    elif shape == 'rectangle':
                        kwargs['length'] = param1
                        kwargs['width'] = param2
                    elif shape == 'triangle':
                        kwargs['base'] = param1
                        kwargs['height'] = param2
                    elif shape in ['circle', 'sphere']:
                        kwargs['radius'] = param1
                    elif shape == 'rhombus':
                        kwargs['diag1'] = param1
                        kwargs['diag2'] = param2
                    elif shape == 'cylinder':
                        kwargs['radius'] = param1
                        kwargs['height'] = param2

                    result = self.converter.calculate_geometry(shape, **kwargs)
                    if result:
                        self.result_text = ""
                        for key, val in result.items():
                            if abs(val - int(val)) < 1e-10:
                                val_str = str(int(val))
                            else:
                                val_str = f"{val:.4f}"
                            self.result_text += f"{key}: {val_str}  "
                        self.result_text = self.result_text.strip()
                        history_text = f"{shape}: {param1}" + (
                            f", {param2}" if param2 != 0 else "") + f" → {self.result_text}"
                        self.add_to_history(history_text)
                    else:
                        self.result_text = "Ошибка расчета"
                except ValueError:
                    self.result_text = "Введите числовые значения"
                return

            if not self.input_text or self.input_text == "0":
                self.result_text = "Введите значение"
                return

            value = float(self.input_text)
            result = None
            history_text = ""

            if self.current_mode == "currency":
                currency_rates = self.converter.get_current_rates()
                result = self.converter.convert(value, 'currency',
                                                self.converter_data.get('from_unit', 'RUB'),
                                                self.converter_data.get('to_unit', 'USD'),
                                                currency_rates)
                if result is not None:
                    self.result_text = f"{value:.2f} {self.converter_data.get('from_unit', 'RUB')} = {result:.4f} {self.converter_data.get('to_unit', 'USD')}"
                    history_text = f"{value:.2f} {self.converter_data.get('from_unit', 'RUB')} → {result:.4f} {self.converter_data.get('to_unit', 'USD')}"

            elif self.current_mode == "length":
                result = self.converter.convert(value, 'length',
                                                self.converter_data.get('from_unit', 'm'),
                                                self.converter_data.get('to_unit', 'km'))
                if result is not None:
                    self.result_text = f"{value} {self.converter_data.get('from_unit', 'm')} = {result:.6f} {self.converter_data.get('to_unit', 'km')}"
                    history_text = f"{value} {self.converter_data.get('from_unit', 'm')} → {result:.6f} {self.converter_data.get('to_unit', 'km')}"

            elif self.current_mode == "mass":
                result = self.converter.convert(value, 'mass',
                                                self.converter_data.get('from_unit', 'kg'),
                                                self.converter_data.get('to_unit', 'g'))
                if result is not None:
                    self.result_text = f"{value} {self.converter_data.get('from_unit', 'kg')} = {result:.6f} {self.converter_data.get('to_unit', 'g')}"
                    history_text = f"{value} {self.converter_data.get('from_unit', 'kg')} → {result:.6f} {self.converter_data.get('to_unit', 'g')}"

            elif self.current_mode == "time":
                result = self.converter.convert(value, 'time',
                                                self.converter_data.get('from_unit', 'hour'),
                                                self.converter_data.get('to_unit', 'min'))
                if result is not None:
                    self.result_text = f"{value} {self.converter_data.get('from_unit', 'hour')} = {result:.6f} {self.converter_data.get('to_unit', 'min')}"
                    history_text = f"{value} {self.converter_data.get('from_unit', 'hour')} → {result:.6f} {self.converter_data.get('to_unit', 'min')}"

            elif self.current_mode == "data":
                result = self.converter.convert(value, 'data',
                                                self.converter_data.get('from_unit', 'MB'),
                                                self.converter_data.get('to_unit', 'GB'))
                if result is not None:
                    self.result_text = f"{value} {self.converter_data.get('from_unit', 'MB')} = {result:.6f} {self.converter_data.get('to_unit', 'GB')}"
                    history_text = f"{value} {self.converter_data.get('from_unit', 'MB')} → {result:.6f} {self.converter_data.get('to_unit', 'GB')}"

            elif self.current_mode == "temp":
                result = self.converter.convert(value, 'temperature',
                                                self.converter_data.get('from_unit', 'C'),
                                                self.converter_data.get('to_unit', 'F'))
                if result is not None:
                    self.result_text = f"{value}°{self.converter_data.get('from_unit', 'C')} = {result:.2f}°{self.converter_data.get('to_unit', 'F')}"
                    history_text = f"{value}°{self.converter_data.get('from_unit', 'C')} → {result:.2f}°{self.converter_data.get('to_unit', 'F')}"

            elif self.current_mode == "number":
                from_base = int(self.converter_data.get('from_unit', 10))
                to_base = int(self.converter_data.get('to_unit', 2))
                result = self.converter.number_systems(self.input_text, from_base, to_base)
                if result is not None:
                    self.result_text = f"{self.input_text}({from_base}) = {result}({to_base})"
                    history_text = f"{self.input_text}({from_base}) → {result}({to_base})"

            elif self.current_mode == "discount":
                discount, final_price = self.converter.calculate_discount(value,
                                                                          self.converter_data.get('discount_percent',
                                                                                                  10))
                if discount is not None and final_price is not None:
                    self.result_text = f"Цена: {value:.2f}, Скидка {self.converter_data.get('discount_percent', 10)}%: {discount:.2f}, Итог: {final_price:.2f}"
                    history_text = f"Цена: {value:.2f} (-{self.converter_data.get('discount_percent', 10)}%) → {final_price:.2f}"

            elif self.current_mode == "speed":
                result = self.converter.calculate_speed(value,
                                                        self.converter_data.get('time', 1),
                                                        self.converter_data.get('speed_dist_unit', 'км'),
                                                        self.converter_data.get('speed_time_unit', 'hour'))
                if result is not None:
                    if self.converter_data.get('speed_dist_unit', 'км') == 'км':
                        unit = "км/ч"
                    elif self.converter_data.get('speed_dist_unit', 'км') == 'м':
                        result_ms = result * 1000 / 3600
                        self.result_text = f"Скорость: {result:.2f} км/ч ({result_ms:.2f} м/с)"
                        unit = "км/ч и м/с"
                    else:
                        unit = "миль/ч"
                        self.result_text = f"Скорость: {result:.2f} {unit}"

                    if unit != "км/ч и м/с":
                        self.result_text = f"Скорость: {result:.2f} {unit}"

                    history_text = f"{value} {self.converter_data.get('speed_dist_unit', 'км')} за {self.converter_data.get('time', 1)} ч → {result:.2f} {unit}"

            if result is None and self.current_mode not in ["discount", "area", "volume", "speed"]:
                self.result_text = "Ошибка конвертации"
            else:
                if history_text:
                    if len(history_text) > 60:
                        parts = history_text.split(" → ")
                        if len(parts) == 2:
                            history_text = parts[0][:30] + "..." + parts[1][-27:]
                    self.add_to_history(history_text)

        except ValueError:
            self.result_text = "Ошибка: неверное число"
        except Exception as e:
            self.result_text = f"Ошибка: {str(e)}"

    def draw_tips_panel(self):
        try:
            if CHEAT_SHEET_WIDTH <= 0:
                return

            self.tips_panel.draw(screen, self.dark_mode)

        except Exception as e:
            print(f"Ошибка в draw_tips_panel: {e}")

    def draw_geometry_inputs(self):
        if self.current_mode in ["area", "volume"]:
            try:
                hints = {
                    'square': {'param1': 'Сторона', 'param2': 'Не используется'},
                    'rectangle': {'param1': 'Длина', 'param2': 'Ширина'},
                    'triangle': {'param1': 'Основание', 'param2': 'Высота'},
                    'circle': {'param1': 'Радиус', 'param2': 'Не используется'},
                    'rhombus': {'param1': 'Диагональ 1', 'param2': 'Диагональ 2'},
                    'cube': {'param1': 'Ребро', 'param2': 'Не используется'},
                    'cylinder': {'param1': 'Радиус', 'param2': 'Высота'},
                    'sphere': {'param1': 'Радиус', 'param2': 'Не используется'}
                }

                shape = self.geometry_params.get('selected_shape')
                if shape in hints:
                    hint1 = hints[shape]['param1']
                    hint2 = hints[shape]['param2']
                else:
                    hint1 = 'Параметр 1'
                    hint2 = 'Параметр 2'

                bg_color = LIGHT_GRAY if not self.dark_mode else NIGHT_LIGHT_GRAY
                border_color = DARK_GRAY if not self.dark_mode else NIGHT_DARK_GRAY
                bg_height = int(130 * self.scale_factor)
                bg_x = max(0, CHEAT_SHEET_WIDTH + int(40 * self.scale_factor))
                bg_rect = pygame.Rect(bg_x, TOP_BAR_HEIGHT + int(450 * self.scale_factor),
                                      max(0,
                                          WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(80 * self.scale_factor)),
                                      bg_height)

                # Тень карточки
                shadow_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                shadow_color = (0, 0, 0, 30) if not self.dark_mode else (0, 0, 0, 60)
                pygame.draw.rect(shadow_surface, shadow_color,
                                 (5, 5, bg_rect.width, bg_rect.height),
                                 border_radius=int(15 * self.scale_factor))
                screen.blit(shadow_surface, (bg_rect.x + 5, bg_rect.y + 5))

                pygame.draw.rect(screen, bg_color, bg_rect, border_radius=int(15 * self.scale_factor))
                pygame.draw.rect(screen, border_color, bg_rect, 2, border_radius=int(15 * self.scale_factor))

                param1_height = int(55 * self.scale_factor)
                param1_x = bg_x + int(20 * self.scale_factor)
                param1_rect = pygame.Rect(param1_x, TOP_BAR_HEIGHT + int(460 * self.scale_factor),
                                          max(0, (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(
                                              140 * self.scale_factor)) // 2), param1_height)

                if self.dark_mode:
                    if self.geometry_params['active_param'] == 'Q':
                        param1_color = NIGHT_PRIMARY
                    else:
                        param1_color = NIGHT_GRAY
                else:
                    if self.geometry_params['active_param'] == 'Q':
                        param1_color = PRIMARY
                    else:
                        param1_color = GRAY

                field_bg = WHITE if not self.dark_mode else NIGHT_BLACK

                # Тень поля ввода
                shadow_surface = pygame.Surface((param1_rect.width, param1_rect.height), pygame.SRCALPHA)
                shadow_color = (0, 0, 0, 20) if not self.dark_mode else (0, 0, 0, 40)
                pygame.draw.rect(shadow_surface, shadow_color,
                                 (3, 3, param1_rect.width, param1_rect.height),
                                 border_radius=int(12 * self.scale_factor))
                screen.blit(shadow_surface, (param1_rect.x + 3, param1_rect.y + 3))

                pygame.draw.rect(screen, field_bg, param1_rect, border_radius=int(12 * self.scale_factor))
                pygame.draw.rect(screen, param1_color, param1_rect, 3, border_radius=int(12 * self.scale_factor))

                param1_text = self.geometry_params['param1'] if self.geometry_params['param1'] else "0"
                if len(param1_text) > 15:
                    param1_text = "..." + param1_text[-12:]
                text_color = NIGHT_WHITE if self.dark_mode else BLACK
                param1_font = pygame.font.SysFont('Arial', int(20 * self.scale_factor))
                param1_surf = param1_font.render(f"{hint1}: {param1_text}", True, text_color)
                screen.blit(param1_surf,
                            (param1_rect.x + int(20 * self.scale_factor), param1_rect.y + int(17 * self.scale_factor)))

                param2_x = param1_x + param1_rect.width + int(20 * self.scale_factor)
                param2_rect = pygame.Rect(param2_x, TOP_BAR_HEIGHT + int(460 * self.scale_factor),
                                          max(0, (WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(
                                              140 * self.scale_factor)) // 2), param1_height)

                if self.dark_mode:
                    if self.geometry_params['active_param'] == 'W':
                        param2_color = NIGHT_PRIMARY
                    else:
                        param2_color = NIGHT_GRAY
                else:
                    if self.geometry_params['active_param'] == 'W':
                        param2_color = PRIMARY
                    else:
                        param2_color = GRAY

                # Тень поля ввода
                shadow_surface = pygame.Surface((param2_rect.width, param2_rect.height), pygame.SRCALPHA)
                pygame.draw.rect(shadow_surface, shadow_color,
                                 (3, 3, param2_rect.width, param2_rect.height),
                                 border_radius=int(12 * self.scale_factor))
                screen.blit(shadow_surface, (param2_rect.x + 3, param2_rect.y + 3))

                pygame.draw.rect(screen, field_bg, param2_rect, border_radius=int(12 * self.scale_factor))
                pygame.draw.rect(screen, param2_color, param2_rect, 3, border_radius=int(12 * self.scale_factor))

                param2_text = self.geometry_params['param2'] if self.geometry_params['param2'] else "0"
                if len(param2_text) > 15:
                    param2_text = "..." + param2_text[-12:]
                param2_surf = param1_font.render(f"{hint2}: {param2_text}", True, text_color)
                screen.blit(param2_surf,
                            (param2_rect.x + int(20 * self.scale_factor), param2_rect.y + int(17 * self.scale_factor)))

                instr_color = NIGHT_PRIMARY if self.dark_mode else PRIMARY_DARK
                instr_text = "Нажмите Q или W для выбора поля ввода"
                instr_font = pygame.font.SysFont('Arial', int(18 * self.scale_factor))
                instr_surf = instr_font.render(instr_text, True, instr_color)
                screen.blit(instr_surf, (bg_x + (bg_rect.width - instr_surf.get_width()) // 2,
                                         TOP_BAR_HEIGHT + int(530 * self.scale_factor)))
            except Exception as e:
                print(f"Ошибка в draw_geometry_inputs: {e}")

    def draw(self):
        try:
            # Обновление анимаций
            self.cursor_timer += 1
            self.step_solver.update()

            # Обновление анимированных символов
            falling_symbols_to_remove = []
            for i, symbol in enumerate(self.falling_symbols):
                if not symbol.update():
                    falling_symbols_to_remove.append(i)
            for i in reversed(falling_symbols_to_remove):
                del self.falling_symbols[i]

            # Фон с градиентом
            gradient_surface = get_gradient_surface(WIDTH, HEIGHT, self.dark_mode)
            screen.blit(gradient_surface, (0, 0))

            if self.is_history_visible:
                if self.history_window:
                    self.history_window.draw(screen, self.full_history, WIDTH, HEIGHT)
                return

            shake_offset_x = 0
            shake_offset_y = 0
            red_overlay = None

            if self.shake_animation > 0:
                intensity = self.shake_intensity * (self.shake_animation / 30)
                shake_offset_x = random.randint(-int(intensity), int(intensity))
                shake_offset_y = random.randint(-int(intensity // 2), int(intensity // 2))
                self.shake_animation -= 1

                red_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                red_alpha = min(100, int(150 * (self.shake_animation / 30)))
                red_overlay.fill((255, 50, 50, red_alpha))

            draw_surface = screen

            if red_overlay:
                draw_surface.blit(red_overlay, (0, 0))

            # Верхняя панель
            header_rect = pygame.Rect(0 + shake_offset_x, 0 + shake_offset_y, WIDTH, TOP_BAR_HEIGHT)
            header_color = NIGHT_PRIMARY_DARK if self.dark_mode else PRIMARY_DARK

            # Градиент для верхней панели
            header_surface = pygame.Surface((WIDTH, TOP_BAR_HEIGHT))
            for y in range(TOP_BAR_HEIGHT):
                if self.dark_mode:
                    color = (
                        int(NIGHT_PRIMARY_DARK[0] * (1 - y / TOP_BAR_HEIGHT) + NIGHT_BLACK[0] * (y / TOP_BAR_HEIGHT)),
                        int(NIGHT_PRIMARY_DARK[1] * (1 - y / TOP_BAR_HEIGHT) + NIGHT_BLACK[1] * (y / TOP_BAR_HEIGHT)),
                        int(NIGHT_PRIMARY_DARK[2] * (1 - y / TOP_BAR_HEIGHT) + NIGHT_BLACK[2] * (y / TOP_BAR_HEIGHT))
                    )
                else:
                    color = (
                        int(PRIMARY_DARK[0] * (1 - y / TOP_BAR_HEIGHT) + WHITE[0] * (y / TOP_BAR_HEIGHT)),
                        int(PRIMARY_DARK[1] * (1 - y / TOP_BAR_HEIGHT) + WHITE[1] * (y / TOP_BAR_HEIGHT)),
                        int(PRIMARY_DARK[2] * (1 - y / TOP_BAR_HEIGHT) + WHITE[2] * (y / TOP_BAR_HEIGHT))
                    )
                pygame.draw.line(header_surface, color, (0, y), (WIDTH, y))

            draw_surface.blit(header_surface, (0 + shake_offset_x, 0 + shake_offset_y))

            title_color = NIGHT_WHITE if self.dark_mode else WHITE
            title_font = pygame.font.SysFont('Arial', int(32 * self.scale_factor), bold=True)
            title = title_font.render("Умный калькулятор", True, title_color)

            left_boundary = CHEAT_SHEET_WIDTH
            right_boundary = self.fullscreen_button.rect.x if hasattr(self,
                                                                      'fullscreen_button') and self.fullscreen_button else WIDTH
            title_area_center = left_boundary + (right_boundary - left_boundary) // 2
            title_x = title_area_center - title.get_width() // 2

            draw_surface.blit(title, (title_x + shake_offset_x,
                                      TOP_BAR_HEIGHT // 2 - title.get_height() // 2 + shake_offset_y))

            self.draw_tips_panel()

            if self.share_mode:
                self.share_animation_progress += 1
                if self.share_animation_progress >= self.share_animation_duration:
                    self.share_mode = False

            # Рисуем анимированные символы
            for symbol in self.falling_symbols:
                symbol.draw(draw_surface)

            # Карточка режима
            mode_card_height = int(60 * self.scale_factor)
            mode_card_y = TOP_BAR_HEIGHT + int(20 * self.scale_factor)
            mode_card_bg = WHITE if not self.dark_mode else NIGHT_BLACK
            mode_card_border = PRIMARY if not self.dark_mode else NIGHT_PRIMARY
            mode_card_x = max(0, CHEAT_SHEET_WIDTH + int(40 * self.scale_factor)) + shake_offset_x
            mode_card_width = max(0, WIDTH - CHEAT_SHEET_WIDTH - STEP_BY_STEP_WIDTH - int(80 * self.scale_factor))
            if mode_card_width <= 0:
                mode_card_width = WIDTH - CHEAT_SHEET_WIDTH - int(80 * self.scale_factor)
                if mode_card_width <= 0:
                    mode_card_width = 0

            if mode_card_width > 0:
                mode_card = pygame.Rect(mode_card_x, mode_card_y + shake_offset_y,
                                        mode_card_width, mode_card_height)

                # Тень карточки
                shadow_surface = pygame.Surface((mode_card_width, mode_card_height), pygame.SRCALPHA)
                shadow_color = (0, 0, 0, 30) if not self.dark_mode else (0, 0, 0, 60)
                pygame.draw.rect(shadow_surface, shadow_color,
                                 (3, 3, mode_card_width, mode_card_height),
                                 border_radius=int(15 * self.scale_factor))
                draw_surface.blit(shadow_surface, (mode_card.x + 3, mode_card.y + 3))

                pygame.draw.rect(draw_surface, mode_card_bg, mode_card, border_radius=int(15 * self.scale_factor))
                pygame.draw.rect(draw_surface, mode_card_border, mode_card, 3,
                                 border_radius=int(15 * self.scale_factor))

                mode_text_color = NIGHT_PRIMARY if self.dark_mode else PRIMARY_DARK
                mode_font = pygame.font.SysFont('Arial', int(28 * self.scale_factor), bold=True)
                mode_text = mode_font.render(f"Режим: {self.current_mode}", True, mode_text_color)
                draw_surface.blit(mode_text, (mode_card.x + int(30 * self.scale_factor),
                                              mode_card.y + int(17 * self.scale_factor)))

            # Дисплей ввода
            if self.current_mode not in ["area", "volume"]:
                self.draw_input_display(draw_surface, self.dark_mode)

            # Карточка результата
            result_card_height = int(70 * self.scale_factor)
            result_card_y = TOP_BAR_HEIGHT + int(200 * self.scale_factor) if self.current_mode not in [
                "area", "volume"] else mode_card_y + mode_card_height + int(20 * self.scale_factor)
            result_card_bg = WHITE if not self.dark_mode else NIGHT_BLACK
            result_card = pygame.Rect(mode_card_x, result_card_y + shake_offset_y,
                                      mode_card_width, result_card_height)

            if self.show_result_border:
                self.result_border_timer += 1
                if self.result_border_timer < 180:
                    pulse = abs(math.sin(self.result_border_timer * 0.1)) * 50 + 100
                    border_color = (30, min(255, int(pulse)), 30) if self.dark_mode else (50, min(255, int(pulse)), 50)
                    border_width = 4
                else:
                    border_color = NIGHT_SECONDARY_DARK if self.dark_mode else SECONDARY_DARK
                    border_width = 3
            elif self.result_text and "Ошибка" not in self.result_text:
                border_color = NIGHT_SECONDARY_DARK if self.dark_mode else SECONDARY_DARK
                border_width = 3
            elif self.result_text:
                border_color = SECONDARY if self.dark_mode else SECONDARY
                border_width = 3
            else:
                border_color = NIGHT_DARK_GRAY if self.dark_mode else DARK_GRAY
                border_width = 3

            # Тень карточки результата
            shadow_surface = pygame.Surface((mode_card_width, result_card_height), pygame.SRCALPHA)
            shadow_color = (0, 0, 0, 30) if not self.dark_mode else (0, 0, 0, 60)
            pygame.draw.rect(shadow_surface, shadow_color,
                             (3, 3, mode_card_width, result_card_height),
                             border_radius=int(15 * self.scale_factor))
            draw_surface.blit(shadow_surface, (result_card.x + 3, result_card.y + 3))

            pygame.draw.rect(draw_surface, result_card_bg, result_card, border_radius=int(15 * self.scale_factor))
            pygame.draw.rect(draw_surface, border_color, result_card, border_width,
                             border_radius=int(15 * self.scale_factor))

            result_display = self.result_text if self.result_text else "Результат появится здесь"
            if len(result_display) > 40:
                result_display = result_display[:37] + "..."

            result_color = NIGHT_WHITE if self.dark_mode else BLACK
            result_font = pygame.font.SysFont('Arial', int(20 * self.scale_factor))
            result_surf = result_font.render(result_display, True, result_color)
            draw_surface.blit(result_surf, (result_card.x + int(25 * self.scale_factor),
                                            result_card.y + int(23 * self.scale_factor)))

            if self.error:
                error_card_height = int(50 * self.scale_factor)
                error_card_y = TOP_BAR_HEIGHT + int(280 * self.scale_factor) if self.current_mode not in ["area",
                                                                                                          "volume"] else mode_card_y + mode_card_height + int(
                    20 * self.scale_factor)
                error_bg = (60, 40, 40) if self.dark_mode else (255, 230, 230)
                error_border = SECONDARY if self.dark_mode else SECONDARY
                error_card = pygame.Rect(mode_card_x, error_card_y + shake_offset_y,
                                         mode_card_width, error_card_height)
                pygame.draw.rect(draw_surface, error_bg, error_card, border_radius=int(10 * self.scale_factor))
                pygame.draw.rect(draw_surface, error_border, error_card, 2, border_radius=int(10 * self.scale_factor))

                error_text_color = NIGHT_SECONDARY if self.dark_mode else SECONDARY_DARK
                error_font = pygame.font.SysFont('Arial', int(18 * self.scale_factor))
                error_text = error_font.render(f"Ошибка: {self.error}", True, error_text_color)
                draw_surface.blit(error_text, (error_card.x + int(20 * self.scale_factor),
                                               error_card.y + int(17 * self.scale_factor)))

            self.step_solver.draw(draw_surface, self.dark_mode)

            for btn in self.mode_buttons:
                btn.rect.x += shake_offset_x
                btn.rect.y += shake_offset_y
                btn.draw(draw_surface)
                btn.rect.x -= shake_offset_x
                btn.rect.y -= shake_offset_y

            if self.current_mode == "basic":
                for btn in self.basic_buttons:
                    btn.rect.x += shake_offset_x
                    btn.rect.y += shake_offset_y
                    btn.draw(draw_surface)
                    btn.rect.x -= shake_offset_x
                    btn.rect.y -= shake_offset_y
            else:
                if self.current_mode in ["area", "volume"]:
                    self.draw_geometry_inputs()

                for btn in self.converter_buttons:
                    btn.rect.x += shake_offset_x
                    btn.rect.y += shake_offset_y
                    btn.draw(draw_surface)
                    btn.rect.x -= shake_offset_x
                    btn.rect.y -= shake_offset_y

                if self.current_mode not in ['area', 'volume', 'discount', 'speed']:
                    info_y = TOP_BAR_HEIGHT + int(450 * self.scale_factor)
                    info_color = NIGHT_PRIMARY if self.dark_mode else PRIMARY_DARK
                    info_text = f"Из: {self.converter_data.get('from_unit', '')}  →  В: {self.converter_data.get('to_unit', '')}"
                    info_font = pygame.font.SysFont('Arial', int(20 * self.scale_factor))
                    info_surf = info_font.render(info_text, True, info_color)
                    draw_surface.blit(info_surf,
                                      ((WIDTH - STEP_BY_STEP_WIDTH - info_surf.get_width()) // 2 + shake_offset_x,
                                       info_y + shake_offset_y))

            # Кнопки верхней панели
            if hasattr(self, 'currency_rate_button'):
                self.currency_rate_button.rect.x += shake_offset_x
                self.currency_rate_button.rect.y += shake_offset_y
                self.currency_rate_button.draw(draw_surface)
                self.currency_rate_button.rect.x -= shake_offset_x
                self.currency_rate_button.rect.y -= shake_offset_y

            if hasattr(self, 'night_mode_button'):
                self.night_mode_button.rect.x += shake_offset_x
                self.night_mode_button.rect.y += shake_offset_y
                self.night_mode_button.draw(draw_surface)
                self.night_mode_button.rect.x -= shake_offset_x
                self.night_mode_button.rect.y -= shake_offset_y

            if hasattr(self, 'share_button'):
                self.share_button.rect.x += shake_offset_x
                self.share_button.rect.y += shake_offset_y
                self.share_button.draw(draw_surface)
                self.share_button.rect.x -= shake_offset_x
                self.share_button.rect.y -= shake_offset_y

            if hasattr(self, 'share_history_button'):
                self.share_history_button.rect.x += shake_offset_x
                self.share_history_button.rect.y += shake_offset_y
                self.share_history_button.draw(draw_surface)
                self.share_history_button.rect.x -= shake_offset_x
                self.share_history_button.rect.y -= shake_offset_y

            if hasattr(self, 'exit_button'):
                self.exit_button.rect.x += shake_offset_x
                self.exit_button.rect.y += shake_offset_y
                self.exit_button.draw(draw_surface)
                self.exit_button.rect.x -= shake_offset_x
                self.exit_button.rect.y -= shake_offset_y

            if hasattr(self, 'fullscreen_button'):
                self.fullscreen_button.rect.x += shake_offset_x
                self.fullscreen_button.rect.y += shake_offset_y
                self.fullscreen_button.draw(draw_surface)
                self.fullscreen_button.rect.x -= shake_offset_x
                self.fullscreen_button.rect.y -= shake_offset_y

            if self.share_mode:
                progress = self.share_animation_progress / self.share_animation_duration
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, int(150 * (1 - progress))))
                draw_surface.blit(overlay, (0, 0))

                message_font = pygame.font.SysFont('Arial', int(28 * self.scale_factor), bold=True)
                message = message_font.render("Создание решения...", True,
                                              SECONDARY if not self.dark_mode else NIGHT_SECONDARY)
                draw_surface.blit(message,
                                  (WIDTH // 2 - message.get_width() // 2, HEIGHT // 2 - message.get_height() // 2))

            footer_height = int(50 * self.scale_factor)
            footer_color = NIGHT_PRIMARY_DARK if self.dark_mode else PRIMARY_DARK
            footer_rect = pygame.Rect(0 + shake_offset_x, HEIGHT - footer_height + shake_offset_y, WIDTH, footer_height)

            # Градиент для нижней панели
            footer_surface = pygame.Surface((WIDTH, footer_height))
            for y in range(footer_height):
                if self.dark_mode:
                    color = (
                        int(NIGHT_BLACK[0] * (1 - y / footer_height) + NIGHT_PRIMARY_DARK[0] * (y / footer_height)),
                        int(NIGHT_BLACK[1] * (1 - y / footer_height) + NIGHT_PRIMARY_DARK[1] * (y / footer_height)),
                        int(NIGHT_BLACK[2] * (1 - y / footer_height) + NIGHT_PRIMARY_DARK[2] * (y / footer_height))
                    )
                else:
                    color = (
                        int(WHITE[0] * (1 - y / footer_height) + PRIMARY_DARK[0] * (y / footer_height)),
                        int(WHITE[1] * (1 - y / footer_height) + PRIMARY_DARK[1] * (y / footer_height)),
                        int(WHITE[2] * (1 - y / footer_height) + PRIMARY_DARK[2] * (y / footer_height))
                    )
                pygame.draw.line(footer_surface, color, (0, y), (WIDTH, y))

            draw_surface.blit(footer_surface, (0 + shake_offset_x, HEIGHT - footer_height + shake_offset_y))

            instruction = "Выберите режим | Enter для вычисления | Esc для выхода | N - ночной режим | H - история | P - печать | F11 - полноэкранный | Долгое нажатие = для пошагового решения "
            inst_color = NIGHT_WHITE if self.dark_mode else WHITE
            inst_font = pygame.font.SysFont('Arial', int(18 * self.scale_factor))
            inst_surf = inst_font.render(instruction, True, inst_color)
            draw_surface.blit(inst_surf, (WIDTH // 2 - inst_surf.get_width() // 2 + shake_offset_x,
                                          HEIGHT - footer_height // 2 - 10 + shake_offset_y))
        except Exception as e:
            print(f"Ошибка в Calculator.draw: {e}")

    def run(self):
        global WIDTH, HEIGHT, screen, fonts, scale_factor, TOP_BAR_HEIGHT, STEP_BY_STEP_WIDTH, CHEAT_SHEET_WIDTH

        clock = pygame.time.Clock()
        running = True
        fullscreen = False

        mouse_pressed = False
        long_press_button = None
        long_press_timer = 0

        # Переменные для быстрого удаления
        rapid_delete_timer = 0
        rapid_delete_delay = 30
        rapid_delete_active = False
        rapid_delete_key = None

        while running:
            try:
                mouse_pos = pygame.mouse.get_pos()

                if self.is_history_visible:
                    if self.history_window:
                        if self.history_window.close_button:
                            self.history_window.close_button.check_hover(mouse_pos)
                        if self.history_window.clear_button:
                            self.history_window.clear_button.check_hover(mouse_pos)
                        if self.history_window.print_button:
                            self.history_window.print_button.check_hover(mouse_pos)
                        if self.history_window.export_button:
                            self.history_window.export_button.check_hover(mouse_pos)

                        for event in pygame.event.get():
                            if event.type == pygame.QUIT:
                                running = False

                            elif event.type == pygame.KEYDOWN:
                                if event.key == pygame.K_ESCAPE or event.key == pygame.K_h:
                                    self.close_history()
                                elif event.key == pygame.K_n:
                                    self.toggle_dark_mode()
                                elif event.key == pygame.K_p:
                                    self.print_history()
                                elif event.key == pygame.K_F11:
                                    fullscreen = not fullscreen
                                    if fullscreen:
                                        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT),
                                                                         pygame.FULLSCREEN)
                                    else:
                                        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

                            elif event.type == pygame.MOUSEBUTTONDOWN:
                                result = self.history_window.handle_event(event, mouse_pos, self.full_history)
                                if result == "close":
                                    self.close_history()
                                elif result == "clear":
                                    self.clear_history()
                                elif result == "print":
                                    self.print_history()
                                elif result == "export":
                                    self.share_full_history()

                            elif event.type == pygame.VIDEORESIZE:
                                new_width = max(MIN_WIDTH, event.w)
                                new_height = max(MIN_HEIGHT, event.h)
                                WIDTH, HEIGHT = new_width, new_height
                                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

                                scale_factor = min(WIDTH / BASE_WIDTH, HEIGHT / BASE_HEIGHT)
                                scale_factor = max(0.7, min(scale_factor, 2.0))

                                TOP_BAR_HEIGHT = int(60 * scale_factor)
                                CHEAT_SHEET_WIDTH = int(350 * scale_factor)
                                STEP_BY_STEP_WIDTH = int(450 * scale_factor)
                                fonts = create_scaled_fonts(scale_factor)

                                self.step_solver.scale = scale_factor
                                self.scale_factor = scale_factor
                                self.tips_panel.scale = scale_factor
                                self.equation_solver.scale = scale_factor

                                self.basic_buttons = []
                                self.converter_buttons = []
                                self.mode_buttons = []
                                self.create_buttons()
                                self.create_converter_buttons()

                                self.show_history()

                    self.draw()
                    pygame.display.flip()
                    clock.tick(60)
                    continue

                for btn in self.mode_buttons + self.basic_buttons + self.converter_buttons:
                    btn.check_hover(mouse_pos)

                if hasattr(self, 'night_mode_button'):
                    self.night_mode_button.check_hover(mouse_pos)
                if hasattr(self, 'share_button'):
                    self.share_button.check_hover(mouse_pos)
                if hasattr(self, 'share_history_button'):
                    self.share_history_button.check_hover(mouse_pos)
                if hasattr(self, 'exit_button'):
                    self.exit_button.check_hover(mouse_pos)
                if hasattr(self, 'currency_rate_button'):
                    self.currency_rate_button.check_hover(mouse_pos)
                if hasattr(self, 'fullscreen_button'):
                    self.fullscreen_button.check_hover(mouse_pos)

                # Обработка быстрого удаления
                if rapid_delete_active and rapid_delete_timer >= rapid_delete_delay:
                    if rapid_delete_key == pygame.K_BACKSPACE:
                        self.delete_at_cursor(rapid_delete=True)
                        rapid_delete_timer = 0
                    elif rapid_delete_key == pygame.K_DELETE:
                        if self.cursor_pos < len(self.input_text):
                            self.input_text = self.input_text[:self.cursor_pos] + self.input_text[self.cursor_pos + 1:]
                            rapid_delete_timer = 0

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False

                    elif event.type == pygame.VIDEORESIZE:
                        if not fullscreen:
                            new_width = max(MIN_WIDTH, event.w)
                            new_height = max(MIN_HEIGHT, event.h)
                            WIDTH, HEIGHT = new_width, new_height
                            screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

                            scale_factor = min(WIDTH / BASE_WIDTH, HEIGHT / BASE_HEIGHT)
                            scale_factor = max(0.7, min(scale_factor, 2.0))

                            TOP_BAR_HEIGHT = int(60 * scale_factor)
                            CHEAT_SHEET_WIDTH = int(350 * scale_factor)
                            STEP_BY_STEP_WIDTH = int(450 * scale_factor)
                            fonts = create_scaled_fonts(scale_factor)

                            self.step_solver.scale = scale_factor
                            self.scale_factor = scale_factor
                            self.tips_panel.scale = scale_factor
                            self.equation_solver.scale = scale_factor

                            self.basic_buttons = []
                            self.converter_buttons = []
                            self.mode_buttons = []
                            self.create_buttons()
                            self.create_converter_buttons()

                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        if event.button == 1:
                            mouse_pressed = True
                            long_press_timer = 0

                            if self.exit_button and self.exit_button.rect.collidepoint(mouse_pos):
                                running = False
                                self.exit_button.click()
                                continue
                            elif self.share_button and self.share_button.rect.collidepoint(mouse_pos):
                                self.share_current_calculation()
                                self.share_button.click()
                                continue
                            elif self.share_history_button and self.share_history_button.rect.collidepoint(mouse_pos):
                                self.share_full_history()
                                self.share_history_button.click()
                                continue
                            elif self.currency_rate_button and self.currency_rate_button.rect.collidepoint(mouse_pos):
                                self.update_currency_rates()
                                self.currency_rate_button.click()
                                continue
                            elif self.night_mode_button and self.night_mode_button.rect.collidepoint(mouse_pos):
                                self.toggle_dark_mode()
                                self.night_mode_button.click()
                                continue
                            elif self.fullscreen_button and self.fullscreen_button.rect.collidepoint(mouse_pos):
                                fullscreen = not fullscreen
                                if fullscreen:
                                    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
                                else:
                                    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
                                self.fullscreen_button.click()
                                continue

                            mode_clicked = False
                            for btn in self.mode_buttons:
                                if btn.rect.collidepoint(mouse_pos):
                                    modes_map = {
                                        "Базовый": "basic",
                                        "Валюта": "currency",
                                        "Длина": "length",
                                        "Масса": "mass",
                                        "Площадь": "area",
                                        "Время": "time",
                                        "Данные": "data",
                                        "Скидка": "discount",
                                        "Объем": "volume",
                                        "Системы": "number",
                                        "Скорость": "speed",
                                        "Температура": "temp"
                                    }

                                    self.current_mode = modes_map.get(btn.text, "basic")
                                    self.result_text = ""
                                    self.input_text = "0"
                                    self.cursor_pos = 0
                                    self.geometry_params = {'param1': "0", 'param2': "0", 'active_param': 'Q',
                                                            'selected_shape': None}
                                    self.show_result_border = False
                                    self.step_solver.reset()
                                    self.equation_solver = EquationSolver(self.scale_factor)

                                    # Обновляем подсказки
                                    self.tips_panel.set_mode(self.current_mode)

                                    default_values = {
                                        'currency': {'from': 'RUB', 'to': 'USD'},
                                        'temp': {'from': 'C', 'to': 'F'},
                                        'number': {'from': '10', 'to': '2'},
                                        'length': {'from': 'm', 'to': 'km'},
                                        'mass': {'from': 'kg', 'to': 'g'},
                                        'time': {'from': 'hour', 'to': 'min'},
                                        'data': {'from': 'MB', 'to': 'GB'},
                                        'discount': {'from': '', 'to': ''},
                                        'area': {'from': '', 'to': ''},
                                        'volume': {'from': '', 'to': ''},
                                        'speed': {'from': '', 'to': ''}
                                    }

                                    defaults = default_values.get(self.current_mode, {'from': '', 'to': ''})
                                    self.converter_data['from_unit'] = defaults.get('from', '')
                                    self.converter_data['to_unit'] = defaults.get('to', '')

                                    for b in self.mode_buttons:
                                        b.text_color = WHITE if b.text == btn.text else (
                                            NIGHT_WHITE if self.dark_mode else BLACK)

                                    self.create_converter_buttons()
                                    btn.click()
                                    mode_clicked = True
                                    break

                            if mode_clicked:
                                continue

                            if self.current_mode == "basic":
                                for btn in self.basic_buttons:
                                    if btn.rect.collidepoint(mouse_pos):
                                        long_press_button = btn if btn.text == "=" else None
                                        if btn.text != "=":
                                            self.handle_button(btn.text)
                                            btn.click()
                                        break
                            else:
                                for btn in self.converter_buttons:
                                    if btn.rect.collidepoint(mouse_pos):
                                        self.handle_converter_button(btn.text)
                                        btn.click()
                                        break

                    elif event.type == pygame.MOUSEBUTTONUP:
                        if event.button == 1:
                            mouse_pressed = False
                            if long_press_button:
                                if long_press_button.text == "=" and long_press_timer < 60:
                                    self.handle_button("=")
                                    long_press_button.click()
                                long_press_button.reset_long_press()
                                long_press_button = None

                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            if self.is_history_visible:
                                self.close_history()
                            else:
                                running = False

                        elif event.key == pygame.K_n:
                            self.toggle_dark_mode()

                        elif event.key == pygame.K_h:
                            if self.is_history_visible:
                                self.close_history()
                            else:
                                self.show_history()

                        elif event.key == pygame.K_p:
                            if not self.is_history_visible:
                                self.show_history()
                            self.print_history()

                        elif event.key == pygame.K_F11:
                            fullscreen = not fullscreen
                            if fullscreen:
                                screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
                            else:
                                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

                        elif event.key == pygame.K_RETURN:
                            if self.current_mode == "basic":
                                # Проверяем, есть ли переменные в уравнении
                                if 'x' in self.input_text or 'y' in self.input_text:
                                    self.solve_equation()
                                else:
                                    self.handle_button("=")
                            else:
                                self.perform_conversion()

                        elif event.key == pygame.K_BACKSPACE:
                            self.delete_at_cursor()
                            rapid_delete_active = True
                            rapid_delete_key = pygame.K_BACKSPACE
                            rapid_delete_timer = 0

                        elif event.key == pygame.K_DELETE:
                            if self.cursor_pos < len(self.input_text):
                                self.input_text = self.input_text[:self.cursor_pos] + self.input_text[
                                                                                      self.cursor_pos + 1:]
                            rapid_delete_active = True
                            rapid_delete_key = pygame.K_DELETE
                            rapid_delete_timer = 0

                        elif event.key == pygame.K_c and pygame.key.get_mods() & pygame.KMOD_CTRL:
                            self.handle_button("C")

                        elif event.key == pygame.K_q:
                            if self.current_mode in ["area", "volume"]:
                                self.geometry_params['active_param'] = 'Q'

                        elif event.key == pygame.K_w:
                            if self.current_mode in ["area", "volume"]:
                                self.geometry_params['active_param'] = 'W'

                        elif event.key in range(pygame.K_0, pygame.K_9 + 1):
                            self.insert_at_cursor(chr(event.key))

                        elif event.key == pygame.K_PERIOD or event.key == pygame.K_KP_PERIOD:
                            self.insert_at_cursor(".")

                        elif event.key in [pygame.K_PLUS, pygame.K_KP_PLUS]:
                            self.insert_at_cursor("+")

                        elif event.key in [pygame.K_MINUS, pygame.K_KP_MINUS]:
                            self.insert_at_cursor("-")

                        elif event.key in [pygame.K_ASTERISK, pygame.K_KP_MULTIPLY]:
                            self.insert_at_cursor("*")

                        elif event.key in [pygame.K_SLASH, pygame.K_KP_DIVIDE]:
                            self.insert_at_cursor("/")

                        elif event.key == pygame.K_x:
                            self.insert_at_cursor("x")

                        elif event.key == pygame.K_y:
                            self.insert_at_cursor("y")

                        elif event.key == pygame.K_LEFT:
                            if self.current_mode not in ["area", "volume"]:
                                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                                    self.cursor_pos = max(0, self.cursor_pos - 5)
                                elif rapid_delete_active:
                                    self.cursor_pos = max(0, self.cursor_pos - self.rapid_delete_speed)
                                else:
                                    self.cursor_pos = max(0, self.cursor_pos - 1)

                        elif event.key == pygame.K_RIGHT:
                            if self.current_mode not in ["area", "volume"]:
                                if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                                    self.cursor_pos = min(len(self.input_text), self.cursor_pos + 5)
                                elif rapid_delete_active:
                                    self.cursor_pos = min(len(self.input_text),
                                                          self.cursor_pos + self.rapid_delete_speed)
                                else:
                                    self.cursor_pos = min(len(self.input_text), self.cursor_pos + 1)

                        elif event.key in [pygame.K_a, pygame.K_b, pygame.K_c, pygame.K_d,
                                           pygame.K_e, pygame.K_f] and self.current_mode == "number":
                            char = chr(event.key).upper()
                            self.insert_at_cursor(char)

                    elif event.type == pygame.KEYUP:
                        if event.key == pygame.K_BACKSPACE or event.key == pygame.K_DELETE:
                            rapid_delete_active = False
                            rapid_delete_key = None

                if mouse_pressed and long_press_button:
                    long_press_timer += 1
                    long_press_button.start_long_press()

                    if long_press_button.is_long_pressed():
                        if long_press_button.text == "=" and self.current_mode == "basic":
                            if not self.step_solver.showing:
                                self.step_solver.solve_expression(self.input_text)
                            mouse_pressed = False
                            long_press_button.reset_long_press()
                            long_press_button = None

                # Обновление таймера быстрого удаления
                if rapid_delete_active:
                    rapid_delete_timer += 1

                self.draw()
                pygame.display.flip()
                clock.tick(60)

            except Exception as e:
                print(f"Критическая ошибка в основном цикле: {e}")
                import traceback
                traceback.print_exc()
                try:
                    pygame.display.flip()
                    clock.tick(60)
                except:
                    running = False

        try:
            if hasattr(self, 'converter') and hasattr(self.converter, 'currency_updater'):
                self.converter.currency_updater.stop_auto_update()
        except:
            pass

        # Сохраняем настройки при выходе
        self.save_to_database()

        pygame.quit()
        sys.exit()


# Вспомогательные классы
class Converter:
    def __init__(self):
        self.currency_updater = CurrencyUpdater()
        try:
            self.currency_updater.start_auto_update()
        except:
            pass

    def get_current_rates(self):
        return self.currency_updater.rates

    @staticmethod
    def convert(value, conversion_type, from_unit, to_unit, currency_rates=None):
        try:
            if conversion_type == 'temperature':
                if from_unit == to_unit:
                    return value
                if from_unit == 'C':
                    if to_unit == 'F':
                        return value * 9 / 5 + 32
                    elif to_unit == 'K':
                        return value + 273.15
                elif from_unit == 'F':
                    if to_unit == 'C':
                        return (value - 32) * 5 / 9
                    elif to_unit == 'K':
                        return (value - 32) * 5 / 9 + 273.15
                elif from_unit == 'K':
                    if to_unit == 'C':
                        return value - 273.15
                    elif to_unit == 'F':
                        return (value - 273.15) * 9 / 5 + 32
                return None

            conversion_dicts = {
                'currency': {
                    'RUB': 1.0, 'USD': 0.011, 'EUR': 0.010, 'GBP': 0.0085, 'CNY': 0.079,
                    'USD->RUB': 91.0, 'EUR->RUB': 100.0, 'GBP->RUB': 117.0, 'CNY->RUB': 12.7
                },
                'length': {
                    'mm': 0.001, 'cm': 0.01, 'm': 1.0, 'km': 1000.0,
                    'in': 0.0254, 'ft': 0.3048, 'yd': 0.9144, 'mile': 1609.34
                },
                'mass': {
                    'mg': 0.000001, 'g': 0.001, 'kg': 1.0, 'ton': 1000.0,
                    'oz': 0.0283495, 'lb': 0.453592
                },
                'time': {
                    'sec': 1.0, 'min': 60.0, 'hour': 3600.0,
                    'day': 86400.0, 'week': 604800.0
                },
                'data': {
                    'byte': 1.0, 'KB': 1024.0, 'MB': 1024.0 ** 2,
                    'GB': 1024.0 ** 3, 'TB': 1024.0 ** 4
                }
            }

            if conversion_type not in conversion_dicts:
                return None

            if conversion_type == 'currency' and currency_rates:
                rates = currency_rates
            else:
                rates = conversion_dicts[conversion_type]

            if conversion_type == 'currency':
                if from_unit == to_unit:
                    return value
                if from_unit == 'RUB':
                    return value * rates.get(to_unit, 0)
                elif to_unit == 'RUB':
                    return value * rates.get(f"{from_unit}->RUB", 0)
                else:
                    in_rub = value * rates.get(f"{from_unit}->RUB", 0)
                    return in_rub * rates.get(to_unit, 0) if in_rub != 0 else 0
            else:
                if from_unit not in rates or to_unit not in rates:
                    return None
                if from_unit == to_unit:
                    return value
                return value * rates[from_unit] / rates[to_unit]
        except Exception as e:
            print(f"Ошибка в Converter.convert: {e}")
            return None

    @staticmethod
    def number_systems(value, from_base, to_base):
        try:
            value_str = str(value).strip().upper()

            if from_base == 2 and value_str.startswith('0B'):
                value_str = value_str[2:]
            elif from_base == 8 and value_str.startswith('0O'):
                value_str = value_str[2:]
            elif from_base == 16 and value_str.startswith('0X'):
                value_str = value_str[2:]

            if from_base == 10:
                num = int(value_str)
            else:
                num = int(value_str, from_base)

            if to_base == 10:
                return str(num)
            elif to_base == 2:
                return bin(num)[2:]
            elif to_base == 8:
                return oct(num)[2:]
            elif to_base == 16:
                return hex(num)[2:].upper()
        except Exception as e:
            print(f"Ошибка в Converter.number_systems: {e}")
            return None

    @staticmethod
    def calculate_discount(price, discount_percent):
        try:
            discount = price * discount_percent / 100
            final_price = price - discount
            return discount, final_price
        except Exception as e:
            print(f"Ошибка в Converter.calculate_discount: {e}")
            return None, None

    @staticmethod
    def calculate_geometry(shape, **kwargs):
        try:
            if shape == 'square':
                if 'side' in kwargs:
                    side = kwargs['side']
                    return {
                        'Площадь': side ** 2,
                        'Периметр': 4 * side
                    }
            elif shape == 'rectangle':
                if 'length' in kwargs and 'width' in kwargs:
                    length = kwargs['length']
                    width = kwargs['width']
                    return {
                        'Площадь': length * width,
                        'Периметр': 2 * (length + width)
                    }
            elif shape == 'triangle':
                if 'base' in kwargs and 'height' in kwargs:
                    base = kwargs['base']
                    height = kwargs['height']
                    return {
                        'Площадь': 0.5 * base * height
                    }
            elif shape == 'circle':
                if 'radius' in kwargs:
                    radius = kwargs['radius']
                    return {
                        'Площадь': math.pi * radius ** 2,
                        'Длина окружности': 2 * math.pi * radius
                    }
            elif shape == 'rhombus':
                if 'diag1' in kwargs and 'diag2' in kwargs:
                    diag1 = kwargs['diag1']
                    diag2 = kwargs['diag2']
                    return {
                        'Площадь': 0.5 * diag1 * diag2
                    }
            elif shape == 'cube':
                if 'side' in kwargs:
                    side = kwargs['side']
                    return {
                        'Объем': side ** 3,
                        'Площадь поверхности': 6 * side ** 2
                    }
            elif shape == 'cylinder':
                if 'radius' in kwargs and 'height' in kwargs:
                    radius = kwargs['radius']
                    height = kwargs['height']
                    return {
                        'Объем': math.pi * radius ** 2 * height,
                        'Площадь боковой поверхности': 2 * math.pi * radius * height
                    }
            elif shape == 'sphere':
                if 'radius' in kwargs:
                    radius = kwargs['radius']
                    return {
                        'Объем': (4 / 3) * math.pi * radius ** 3,
                        'Площадь поверхности': 4 * math.pi * radius ** 2
                    }
        except Exception as e:
            print(f"Ошибка в Converter.calculate_geometry: {e}")
            return None

    @staticmethod
    def calculate_speed(distance, time, distance_unit='км', time_unit='hour'):
        try:
            if time == 0:
                return None

            if distance_unit == 'мили':
                distance_km = distance * 1.60934
            elif distance_unit == 'м':
                distance_km = distance / 1000
            else:
                distance_km = distance

            if time_unit == 'min':
                time_hours = time / 60
            elif time_unit == 'sec':
                time_hours = time / 3600
            else:
                time_hours = time

            if time_hours == 0:
                return None

            speed_kmh = distance_km / time_hours

            if distance_unit == 'мили':
                return speed_kmh / 1.60934
            elif distance_unit == 'м':
                return (distance / 1000) / time_hours
            else:
                return speed_kmh
        except Exception as e:
            print(f"Ошибка в Converter.calculate_speed: {e}")
            return None


if __name__ == "__main__":
    try:
        calc = Calculator()
        calc.run()
    except Exception as e:
        print(f"Ошибка при запуске: {e}")
        import traceback

        traceback.print_exc()
        input("Нажмите Enter для выхода...")#прямоуг