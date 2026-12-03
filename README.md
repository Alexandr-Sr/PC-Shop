# PC Shop — Django + PostgreSQL

Учебный интернет-магазин компьютерной техники для Казахстана. Тёмный игровой интерфейс, каталог, регистрация с email-подтверждением, профиль с аватаром, корзина, заказы, заявки на услуги, Telegram и Django Admin.

## Требования
- Python **3.11–3.13** (команды ниже используют `python3` на macOS, `py` на Windows).
- PostgreSQL 14+ **или** Docker Desktop для запуска PostgreSQL.
- Интернет при первой установке Python-пакетов.

## Быстрый запуск — macOS
```bash
cd PC_Shop
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
docker compose up -d db
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```
Откройте http://127.0.0.1:8000/ (админка: http://127.0.0.1:8000/admin/).

## Быстрый запуск — Windows (PowerShell)
```powershell
cd PC_Shop
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d db
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py createsuperuser
.venv\Scripts\python.exe manage.py runserver
```
Откройте http://127.0.0.1:8000/.

**Если Docker не установлен:** установите PostgreSQL локально, создайте пользователя и БД `pcshop`, укажите актуальные реквизиты в `.env` и пропустите `docker compose up -d db`.

## Настройки `.env`
Скопируйте `.env.example` в `.env`. В нём указаны демонстрационные параметры PostgreSQL, совпадающие с `docker-compose.yml`. Для реального сервера обязательно замените пароль БД, `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` и настройте HTTPS.

**Email:** по умолчанию ссылки подтверждения выводятся **в терминал**, где запущен Django. Чтобы отправлять реальные письма, задайте `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` и прочие EMAIL-поля в `.env`. После регистрации пользователь не сможет войти, пока не подтвердит email по ссылке.

**Telegram:** создайте бота через @BotFather, получите `TELEGRAM_BOT_TOKEN` и ID чата `TELEGRAM_CHAT_ID`; заполните оба поля в `.env`, перезапустите сервер. Без этих параметров магазин работает, но сообщения не отправляются. Уведомление о заказе отправляется после фиксации транзакции.

## Как пользоваться
1. `python manage.py seed_demo` добавляет **10 демонстрационных товаров** с ценами в тенге. Изображения для них не входят в проект: на витрине показываются стилизованные заглушки. Добавьте реальные фотографии в админке.
2. Создайте суперпользователя командой `createsuperuser` и войдите в `/admin/`.
3. Через Django Admin добавляйте категории/товары, меняйте статусы заказов, подтверждайте заказы и блокируйте пользователей через `is_active`.
4. Зарегистрируйте покупателя, скопируйте ссылку из терминала и подтвердите email.
5. Добавьте товары в корзину, оформите доставку с адресом или самовывоз без адреса.
6. В профиле доступны редактирование данных, аватар и история заказов.
7. В разделе «Услуги» принимаются заявки на сборку и диагностику.

## Структура
- `pcshop/` — конфигурация Django и маршруты
- `store/models.py` — товары, категории, профили, заказы, заявки
- `store/views.py`, `forms.py`, `urls.py` — логика магазина
- `store/admin.py` — административная панель
- `store/migrations/0001_initial.py` — начальная миграция
- `store/management/commands/seed_demo.py` — демо-каталог
- `templates/` — HTML-шаблоны
- `static/css/` — дизайн

## Ограничения и дальнейшая работа
Это **учебный MVP**, а не готовая к публичной эксплуатации платёжная платформа. Онлайн-оплата отсутствует. Не реализованы выбор тарифов доставки, расчёт стоимости доставки, восстановление пароля по email, очереди/повторные попытки Telegram, продавцы и статистика. Перед продакшеном добавьте автоматические тесты, HTTPS, мониторинг, rate limiting для регистрации/входа, хранение секретов и полноценную обработку персональных данных. Товары уже связаны с заказами через `OrderItem`, поэтому расширение до продавцов возможно отдельными моделями `Seller` и `SellerOrder`.
