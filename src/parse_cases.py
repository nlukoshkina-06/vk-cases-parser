# Я использую библиотеки BeautifulSoup для парсинга HTML,
# json для сохранения результата в файл,
# и dateparser для преобразования дат в нормальный формат.
from bs4 import BeautifulSoup
import json
from pathlib import Path
from urllib.parse import urljoin
import dateparser


# Базовый URL сайта. С его помощью я превращаю относительные ссылки в абсолютные.
BASE_URL = "https://ads.vk.com"


# Функция нормализации даты: превращает строку "12 мая 2024" в формат "2024-05-12".
def normalize_date(date_str):
    if not date_str:
        return None

    # dateparser сам понимает русские даты
    parsed = dateparser.parse(date_str, languages=['ru'])

    if not parsed:
        return None

    # Превращаю дату в формат YYYY-MM-DD
    return parsed.date().isoformat()


# Основная функция парсинга HTML-файла
def parse_cases(html_path):
    # Читаю HTML-файл
    html = Path(html_path).read_text(encoding="utf-8")

    # Создаю объект BeautifulSoup для удобной работы с HTML
    soup = BeautifulSoup(html, "lxml")

    # ---- ДОБАВЛЕНЫ ТОЧНЫЕ СЕЛЕКТОРЫ ДЛЯ ТВОЕГО cases.html ----
    exact_card_selector = "a.case-card_wrapper__F9fy_"
    exact_title_selector = "div.case-card_title__sh4Oi"
    exact_date_selector = "div.case-card_date__iKVQv time"

    case_cards = soup.select(exact_card_selector)

    # Если по точному селектору ничего не найдено — fallback на твой старый механизм
    if not case_cards:
        # На сайте карточки кейсов имеют классы, которые нужно подсмотреть заранее в "Inspect".
        # Здесь я перечисляю самые частые варианты. Программа переберёт их по очереди.
        possible_selectors = [
            ".case-card",
            ".cases__item",
            ".case-item",
            ".card",
            ".vkuiCard",  # часто используется на сайтах ВК
        ]

        # Пробую найти карточки кейсов по каждому селектору
        for selector in possible_selectors:
            found = soup.select(selector)
            if found:
                case_cards = found
                break

        # Если не нашлось — использую запасной вариант:
        if not case_cards:
            fallback = []
            tags = soup.find_all(True)
            for tag in tags:
                if tag.find("a") and (tag.find("h2") or tag.find("h3")):
                    fallback.append(tag)
            case_cards = fallback
    # --------------------------------------------------------------------

    # Список для хранения финального результата
    results = []

    # Перебираю каждую найденную карточку кейса
    for card in case_cards:

        # 1. НАЗВАНИЕ КЕЙСА
        # Сначала пытаюсь найти по точному селектору
        title_tag = card.select_one(exact_title_selector)

        # Если не нашлось — fallback на твою старую стратегию
        if not title_tag:
            title_tag = card.find("h2") or card.find("h3") or card.find("a")

        title = title_tag.get_text(strip=True) if title_tag else None

        # 2. ССЫЛКА НА КЕЙС
        # В твоём HTML ссылка — это сам тег <a> карточки
        href = card.get("href")
        if href:
            link = urljoin(BASE_URL, href.strip())
        else:
            # fallback вариант
            link_tag = card.find("a", href=True)
            link = urljoin(BASE_URL, link_tag["href"].strip()) if link_tag else None

        # 3. ДАТА ПУБЛИКАЦИИ
        # Сначала пытаюсь по точному селектору
        date_tag = card.select_one(exact_date_selector)

        # fallback на твой старый способ
        if not date_tag:
            date_tag = (
                card.find("time")
                or card.find(class_="date")
                or card.find(class_="case-date")
            )

        raw_date = date_tag.get_text(strip=True) if date_tag else None
        date = normalize_date(raw_date)

        # Добавляю данные по кейсу в список
        results.append(
            {
                "title": title,
                "link": link,
                "date": date
            }
        )

    return results


# Функция, которая запускает программу
def main():
    # Путь до входного HTML-файла
    input_file = "cases.html"

    # Путь до файла, куда я запишу результат
    output_file = "results.json"

    # Парсю данные
    parsed_data = parse_cases(input_file)

    # Сохраняю результат в JSON
    Path(output_file).write_text(
        json.dumps(parsed_data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Готово! Найдено кейсов: {len(parsed_data)}")
    print(f"Результат сохранён в {output_file}")


# Условие, чтобы код запускался только если файл запускают напрямую
if __name__ == "__main__":
    main()
