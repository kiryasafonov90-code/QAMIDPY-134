import json
import os
import requests

# --- Константы ---
GROUP_NAME = "CatImages"
REPORT_FILENAME = "report.json"

# --- Функции для работы с JSON ---
def load_json_report(filename=REPORT_FILENAME):
    """Загружает данные из JSON-файла или возвращает пустой список."""
    if not os.path.exists(filename):
        return []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f"Ошибка чтения файла {filename}: {e}")
        return []

def save_json_report(data, filename=REPORT_FILENAME):
    """Сохраняет данные в JSON-файл. Перезаписывает весь файл для атомарности."""
    existing_data = load_json_report(filename)
    existing_data.append(data)

    try:
        # Записываем все данные разом. Это более надёжно, чем дозапись.
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, ensure_ascii=False, indent=4)
        return True
    except OSError as e:
        print(f"Ошибка записи в файл {filename}: {e}")
        return False

# --- Функции для работы с API ---
def create_yandex_disk_folder(token, folder_name):
    """Создаёт папку на Яндекс.Диске. Возвращает True в случае успеха или если папка уже есть."""
    url = "https://cloud-api.yandex.net/v1/disk/resources"
    headers = {"Authorization": f"OAuth {token}"}
    params = {"path": folder_name}

    try:
        response = requests.put(url, headers=headers, params=params)
        # 201 — создано, 409 — уже существует
        if response.status_code in (201, 409):
            print(f"Папка '{folder_name}' готова на Яндекс.Диске.")
            return True
        else:
            print(f"Ошибка создания папки: {response.status_code} - {response.text}")
            return False
    except requests.RequestException as e:
        print(f"Сетевая ошибка при создании папки: {e}")
        return False

def download_cat_image(text):
    """Загружает картинку с cataas.com."""
    url = f"https://cataas.com/cat/says/{text}"

    try:
        response = requests.get(url)
        if response.status_code == 200:
            # Формируем безопасное имя файла
            safe_text = text.replace(' ', '_').replace('/', '_')
            filename = f"cat_{safe_text}.jpg"
            file_size = len(response.content)
            if file_size > 10 * 1024 * 1024:  # 10 МБ
                print("Файл слишком большой (более 10 МБ).")
                return None
            return {
                "filename": filename,
                "image_data": response.content,
                "file_size": file_size
            }
        else:
            print(f"Ошибка загрузки картинки: {response.status_code} - {response.reason}")
            return None
    except requests.RequestException as e:
        print(f"Сетевая ошибка при загрузке картинки: {e}")
        return None

def upload_to_yandex_disk(token, folder_name, filename, image_data):
    """Загружает файл на Яндекс.Диск."""
    upload_url = "https://cloud-api.yandex.net/v1/disk/resources/upload"
    headers = {"Authorization": f"OAuth {token}"}
    params = {"path": f"{folder_name}/{filename}", "overwrite": "true"}

    try:
        # Получаем ссылку для загрузки
        response = requests.get(upload_url, headers=headers, params=params)
        if response.status_code != 200:
            print(f"Ошибка получения ссылки для загрузки: {response.status_code} - {response.text}")
            return False

        response_data = response.json()
        href = response_data.get("href")
        if not href:
            print("Не удалось получить ссылку для загрузки.")
            return False

        # Загружаем файл по полученной ссылке
        upload_response = requests.put(href, data=image_data)
        if upload_response.status_code in (201, 202):
            print("Файл успешно загружен на Яндекс.Диск.")
            return True
        else:
            print(f"Ошибка загрузки файла: {upload_response.status_code} - {upload_response.text}")
            return False
    except requests.RequestException as e:
        print(f"Сетевая ошибка при загрузке на Яндекс.Диск: {e}")
        return False

# --- Основная логика ---
def main():
    text = input("Введите текст для картинки: ").strip()
    token = input("Введите токен Яндекс.Диска: ").strip()

    if not text or not token:
        print("Ошибка: текст и токен не могут быть пустыми.")
        return

    # Шаг 1: Создаём папку
    if not create_yandex_disk_folder(token, GROUP_NAME):
        return  # Прерываем выполнение при ошибке

    # Шаг 2: Загружаем картинку
    cat_data = download_cat_image(text)
    if not cat_data:
        return  # Прерываем выполнение при ошибке

    filename = cat_data['filename']
    image_data = cat_data['image_data']

    # Шаг 3: Загружаем на Яндекс.Диск
    if not upload_to_yandex_disk(token, GROUP_NAME, filename, image_data):
        return  # Прерываем выполнение при ошибке
    # Шаг 4: Сохраняем информацию в JSON (только если все предыдущие шаги успешны)
    report_data = {
        "filename": filename,
        "size_bytes": cat_data['file_size']
    }

    if save_json_report(report_data):
        print("\nРезервное копирование завершено успешно!")
        print(f"Отчёт сохранён в '{REPORT_FILENAME}'.")
    else:
        # Этот блок выполнится только в случае сбоя записи JSON после успешной загрузки файла.
        print("Файл загружен на Диск, но произошла ошибка сохранения отчёта в JSON.")

if __name__ == "__main__":
    main()
