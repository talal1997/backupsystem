# BackupSystem (мини Dropbox) — шифрование + ссылка

Простое учебное веб‑приложение:
- загрузка/список/скачивание файлов
- хранение **в зашифрованном виде** на диске (AES‑GCM)
- выдача **публичной ссылки** на скачивание (токен)
- метаданные в SQLite

## Быстрый старт (Windows / PowerShell)

Перейдите в папку проекта:

```powershell
cd c:\Users\user\Desktop\backupsystem\backupsystem
```

Создайте и активируйте виртуальное окружение:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Установите зависимости:

```powershell
pip install -r requirements.txt
```

Задайте секреты (в текущей консоли):

```powershell
$env:BACKUP_MASTER_PASSWORD = "change-me"
$env:FLASK_SECRET_KEY = "change-me-too"
```

Запуск:

```powershell
py -m app
```

Откройте в браузере:
- `http://127.0.0.1:5000`

## Как работает шифрование

Файлы на диске лежат в `data/storage/` в виде бинарных зашифрованных blobs.
Ключ шифрования получаем из `BACKUP_MASTER_PASSWORD` через PBKDF2 (salt хранится в БД),
а каждый файл шифруется AES‑GCM с уникальным nonce.

## Данные

- База: `data/db/backupsystem.sqlite3`
- Хранилище: `data/storage/`


