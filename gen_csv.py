with open("stress_test.csv", "w", encoding="utf-8-sig") as f:
    f.write("Название;Дата;Важность;Статус\n")
    for i in range(10000):
        f.write(f"Задача №{i};;обычная;В работе\n")