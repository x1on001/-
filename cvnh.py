def count_alive_neighbors(field, r, c, n, m):
    cnt = 0
    for dr in [-1, 0, 1]:
        for dc in [-1, 0, 1]:
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < m:
                if field[nr][nc] == 1:
                    cnt += 1
    return cnt
def evolve(state, rows, cols):
    new_state = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            neighbors = count_alive_neighbors(state, r, c, rows, cols)
            if state[r][c] == 0:
                if neighbors == 3:
                    new_state[r][c] = 1
            elif state[r][c] == 1:
                if neighbors == 2 or neighbors == 3:
                    new_state[r][c] = 1
    return new_state
k = int(input())
n = int(input())
m = int(input())
snapshots = []
for i in range(k):
    grid = []
    for j in range(n):
        line = list(map(int, input().split()))
        grid.append(line)
    snapshots.append(grid)
sequence = []
current_state = snapshots[0]
used = set([0])
sequence.append(1)
for iteration in range(1, k + 1):
    current_state = evolve(current_state, n, m)
    for idx in range(k):
        if idx not in used:
            if current_state == snapshots[idx]:
                sequence.append(idx + 1)
                used.add(idx)
                break
    if len(sequence) == k:
        break
for i in range(len(sequence) - 1):
    print(sequence[i], end=' ')
if sequence:
    print(sequence[-1])







import math

a="""
    Поддерживаются операции: +, -, *, /, ^ (степень),
    sqrt(число в корне), sin(), cos(), tan().
    """
print(a)
def calculate(expression):
    """
    Обработка и вычисление математического выражения.
    Поддерживаются операции: +, -, *, /, ^ (степень),
    sqrt(), sin(), cos(), tan().
    """

    try:
        # Обработка функций тригонометрии
        if "sin" in expression:
            angle = float(expression.split("(")[1].split(")")[0])
            return math.sin(math.radians(angle))
        elif "cos" in expression:
            angle = float(expression.split("(")[1].split(")")[0])
            return math.cos(math.radians(angle))
        elif "tan" in expression:
            angle = float(expression.split("(")[1].split(")")[0])
            return math.tan(math.radians(angle))
        # Обработка извлечения корня
        elif "sqrt" in expression:
            num = float(expression.split("(")[1].split(")")[0])
            return math.sqrt(num)
        # Обработка возведения в степень
        elif "^" in expression:
            base, exponent = expression.split("^")
            return float(base) ** float(exponent)
        else:
            # Используем eval для вычисления арифметического выражения
            return eval(expression)
    except (SyntaxError, ZeroDivisionError, ValueError):
        return "Ошибка: неверное выражение"


def main():
    """
    Основная функция программы.
    Запускается цикл, в котором пользователь вводит выражения.
    Для выхода введите 'выход'.
    """
    print("Добро пожаловать в умный калькулятор!")
    print("Введите выражение (например: 2+2, 3^3, sqrt(16), sin(30), cos(45), tan(60)).")
    print("Для выхода введите 'выход'.\n")

    while True:
        user_input = input("Введите выражение: ").replace(" ", "").lower()
        if user_input == "выход":
            print("Спасибо за использование калькулятора. До свидания!")
            break
        result = calculate(user_input)
        print(f"Результат: {result}\n")


if __name__ == "__main__":
    main()