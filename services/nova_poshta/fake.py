# Demo data with the same response format as real.py
_DATA = {
    "Вінниця": ("Вінницька", ["Соборна, 32", "Хмельницьке шосе, 1", "Київська, 2", "Келецька, 57"]),
    "Київ": ("Київська", ["Хрещатик, 22", "Велика Васильківська, 5", "Оболонський пр., 19", "Здолбунівська, 7"]),
    "Львів": ("Львівська", ["Городоцька, 3", "Стрийська, 10", "Зелена, 115", "пр. Чорновола, 45"]),
    "Одеса": ("Одеська", ["Дерибасівська, 5", "Преображенська, 18", "Корольова, 44", "Балківська, 120"]),
    "Харків": ("Харківська", ["Сумська, 12", "пр. Науки, 7", "Полтавський Шлях, 56", "Академіка Павлова, 120"]),
    "Дніпро": ("Дніпропетровська", ["пр. Яворницького, 3", "Робоча, 4", "пр. Поля, 59", "Калинова, 9"]),
    "Запоріжжя": ("Запорізька", ["пр. Соборний, 14", "Перемоги, 51", "Патріотична, 62", "Чарівна, 74"]),
    "Житомир": ("Житомирська", ["Київська, 77", "Велика Бердичівська, 30", "пр. Миру, 15"]),
    "Хмельницький": ("Хмельницька", ["Проскурівська, 40", "Кам'янецька, 21", "пр. Миру, 61"]),
    "Полтава": ("Полтавська", ["Соборності, 19", "Європейська, 66", "Половка, 90"]),
}


def search_cities(query: str) -> list:
    query = query.strip().casefold()
    return [
        {"ref": str(number), "name": f"{city} ({region} обл.)"}
        for number, (city, (region, _)) in enumerate(_DATA.items(), start=1)
        if city.casefold().startswith(query)
    ]


def get_warehouses(city_ref: str) -> list:
    streets_by_ref = {str(n): v[1] for n, v in enumerate(_DATA.values(), start=1)}
    streets = streets_by_ref.get(city_ref, [])
    branches = [
        {"ref": f"w{city_ref}-{n}", "name": f"Відділення №{n}: вул. {street}"}
        for n, street in enumerate(streets, start=1)
    ]
    postomats = [
        {"ref": f"p{city_ref}-{n}", "name": f"Поштомат №{5000 + n}: вул. {street}"}
        for n, street in enumerate(streets[:2], start=1)
    ]
    return branches + postomats
