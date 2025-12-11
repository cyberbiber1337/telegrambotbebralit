import logging
import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters, CallbackContext

from config import BOT_TOKEN

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Данные для бота (в реальном проекте лучше использовать базу данных)
USER_BOOKS: Dict[int, List[Dict]] = {}  # user_id -> список книг пользователя
USER_REMINDERS: Dict[int, Dict] = {}  # user_id -> настройки напоминаний

# Ежедневные отрывки из книг
DAILY_EXCERPTS = [
    {
        "book": "Мастер и Маргарита",
        "author": "Михаил Булгаков",
        "excerpt": "Однажды весною, в час небывало жаркого заката, в Москве, на Патриарших прудах, появились два гражданина...",
        "thought": "Начало романа погружает нас в мистическую атмосферу Москвы 1930-х годов."
    },
    {
        "book": "Преступление и наказание",
        "author": "Фёдор Достоевский",
        "excerpt": "В начале июля, в чрезвычайно жаркое время, под вечер, один молодой человек вышел из своей каморки...",
        "thought": "Достоевский сразу задаёт тревожную, духоту и напряжение."
    },
    {
        "book": "1984",
        "author": "Джордж Оруэлл",
        "excerpt": "Был яркий холодный апрельский день, часы били тринадцать. Уинстон Смит, прижав подбородок к груди...",
        "thought": "Знаменитое начало антиутопии, где даже время подчинено тоталитарному режиму."
    },
    {
        "book": "Маленький принц",
        "author": "Антуан де Сент-Экзюпери",
        "excerpt": "Когда мне было шесть лет, в книге под названием «Правдивые истории», где рассказывалось про девственные леса...",
        "thought": "Детская непосредственность и мудрость в одном флаконе."
    },
    {
        "book": "Гарри Поттер и философский камень",
        "author": "Джоан Роулинг",
        "excerpt": "Мистер и миссис Дурсль проживали в доме номер четыре по Тисовой улице и всегда с гордостью заявляли...",
        "thought": "С этого невинного начала началась одна из величайших саг современности."
    }
]

# Рекомендации книг по жанрам
BOOK_RECOMMENDATIONS = {
    "классика": [
        {"title": "Война и мир", "author": "Лев Толстой", "description": "Эпическое полотно о войне 1812 года"},
        {"title": "Анна Каренина", "author": "Лев Толстой", "description": "Трагическая история любви"},
        {"title": "Братья Карамазовы", "author": "Фёдор Достоевский",
         "description": "Философский роман о вере и морали"}
    ],
    "фантастика": [
        {"title": "Дюна", "author": "Фрэнк Герберт", "description": "Эпическая космическая опера"},
        {"title": "Основание", "author": "Айзек Азимов", "description": "Классика научной фантастики"},
        {"title": "Автостопом по галактике", "author": "Дуглас Адамс", "description": "Юмористическая фантастика"}
    ],
    "детектив": [
        {"title": "Убийство в «Восточном экспрессе»", "author": "Агата Кристи",
         "description": "Знаменитый детектив Эркюля Пуаро"},
        {"title": "Шерлок Холмс", "author": "Артур Конан Дойл", "description": "Сборник рассказов о великом сыщике"},
        {"title": "Десять негритят", "author": "Агата Кристи", "description": "Классический детектив-изолятор"}
    ],
    "фэнтези": [
        {"title": "Властелин колец", "author": "Дж. Р. Р. Толкин", "description": "Эпическая трилогия о Средиземье"},
        {"title": "Игра престолов", "author": "Джордж Мартин", "description": "Политические интриги в Вестеросе"},
        {"title": "Ведьмак", "author": "Анджей Сапковский", "description": "Приключения Геральта из Ривии"}
    ],
    "современная проза": [
        {"title": "Нормальные люди", "author": "Салли Руни", "description": "История сложных отношений"},
        {"title": "Щегол", "author": "Донна Тартт", "description": "Роман о искусстве и потере"},
        {"title": "Книжный вор", "author": "Маркус Зусак", "description": "История девочки в нацистской Германии"}
    ]
}

# Рецензии на популярные произведения
REVIEWS = [
    {
        "book": "Мастер и Маргарита",
        "author": "Михаил Булгаков",
        "rating": "★★★★★",
        "review": "Гениальный роман, сочетающий сатиру, мистику и глубокую философию. Булгаков создал уникальный мир, где реальность переплетается с фантастикой.",
        "tags": ["классика", "мистика", "сатира"]
    },
    {
        "book": "1984",
        "author": "Джордж Оруэлл",
        "rating": "★★★★★",
        "review": "Антиутопия, которая с каждым годом становится всё актуальнее. Оруэлл предсказал многие черты современного общества контроля.",
        "tags": ["антиутопия", "политика", "классика"]
    },
    {
        "book": "Преступление и наказание",
        "author": "Фёдор Достоевский",
        "rating": "★★★★☆",
        "review": "Глубокий психологический роман о морали, совести и искуплении. Раскольников - один из самых сложных персонажей мировой литературы.",
        "tags": ["классика", "психология", "философия"]
    },
    {
        "book": "Гарри Поттер и философский камень",
        "author": "Джоан Роулинг",
        "rating": "★★★★★",
        "review": "Волшебное начало культовой серии. Книга, которая пробудила любовь к чтению у целого поколения.",
        "tags": ["фэнтези", "детская литература", "приключения"]
    },
    {
        "book": "Три товарища",
        "author": "Эрих Мария Ремарк",
        "rating": "★★★★★",
        "review": "Пронзительная история дружбы и любви в послевоенной Германии. Ремарк мастерски описывает человеческие чувства.",
        "tags": ["классика", "драма", "любовь"]
    },
    {
        "book": "Сто лет одиночества",
        "author": "Габриэль Гарсиа Маркес",
        "rating": "★★★★☆",
        "review": "Магический реализм в лучшем его проявлении. Сложная, многослойная сага о семье Буэндиа.",
        "tags": ["магический реализм", "классика", "семейная сага"]
    }
]


# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отправляет приветственное сообщение при команде /start."""
    user = update.effective_user
    welcome_text = (
        f"Привет, {user.first_name}! 👋\n\n"
        "Я бот для чтения, который поможет тебе:\n\n"
        "📖 /daily - получить ежедневный отрывок из книги\n"
        "📚 /rec - получить рекомендации книг\n"
        "📝 /litlist - отслеживать прочитанное\n"
        "⭐ /review - прочитать рецензии на книги\n"
        "⏰ /remind - настроить напоминания о чтении\n"
        "➕ /addbook - добавить книгу в свой список\n"
        "ℹ️ /help - получить справку по командам\n\n"
        "Давай начнём наше литературное путешествие!"
    )


    keyboard = [
        ["/daily", "/rec"],
        ["/litlist", "/review"],
        ["/remind", "/help"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    await update.message.reply_html(welcome_text, reply_markup=reply_markup)


# Команда /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отправляет справку по командам."""
    help_text = (
        "📚 *Список доступных команд:*\n\n"
        "*/start* - начать работу с ботом\n"
        "*/daily* - получить ежедневный отрывок из книги\n"
        "*/rec [жанр]* - рекомендации книг (жанры: классика, фантастика, детектив, фэнтези, современная проза)\n"
        "*/litlist* - посмотреть список прочитанных книг\n"
        "*/review* - прочитать рецензии на популярные книги\n"
        "*/remind* - настроить напоминания о чтении\n"
        "*/addbook [название]* - добавить книгу в свой список\n"
        "*/stats* - статистика чтения\n"
        "*/help* - эта справка\n\n"
        "Пример: `/rec фантастика`"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')


# Команда /daily
async def daily(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отправляет ежедневный отрывок из книги."""
    # Используем текущую дату для выбора отрывка (чтобы каждый день разный)
    day_of_year = datetime.now().timetuple().tm_yday
    excerpt_index = day_of_year % len(DAILY_EXCERPTS)
    excerpt = DAILY_EXCERPTS[excerpt_index]

    text = (
        f"📖 *Ежедневный отрывок*\n\n"
        f"*Книга:* {excerpt['book']}\n"
        f"*Автор:* {excerpt['author']}\n\n"
        f"*Отрывок:*\n{excerpt['excerpt']}\n\n"
        f"💭 *Мысль дня:*\n{excerpt['thought']}\n\n"
        f"_Приятного чтения!_"
    )
    await update.message.reply_text(text, parse_mode='Markdown')


# Команда /rec
async def recommend(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Рекомендует книги по жанру."""
    genre = context.args[0].lower() if context.args else None

    if not genre or genre not in BOOK_RECOMMENDATIONS:
        # Показываем доступные жанры
        genres = " | ".join(BOOK_RECOMMENDATIONS.keys())
        text = (
            f"📚 *Рекомендации книг*\n\n"
            f"Доступные жанры: {genres}\n\n"
            f"Используйте: `/rec [жанр]`\n"
            f"Пример: `/rec фантастика`"
        )
    else:
        books = BOOK_RECOMMENDATIONS[genre]
        text = f"📚 *Рекомендации: {genre}*\n\n"

        for i, book in enumerate(books, 1):
            text += f"{i}. *{book['title']}*\n"
            text += f"   Автор: {book['author']}\n"
            text += f"   Описание: {book['description']}\n\n"

        text += "_Надеюсь, найдёте что-то по душе!_"

    await update.message.reply_text(text, parse_mode='Markdown')


# Команда /litlist
async def literature_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает список прочитанных книг пользователя."""
    user_id = update.effective_user.id

    if user_id not in USER_BOOKS or not USER_BOOKS[user_id]:
        text = (
            "📝 *Ваш список прочитанного*\n\n"
            "Список пуст. Добавьте книги командой:\n"
            "`/addbook [название книги]`\n\n"
            "Например: `/addbook Мастер и Маргарита`"
        )
    else:
        books = USER_BOOKS[user_id]
        text = "📝 *Ваш список прочитанного*\n\n"

        for i, book in enumerate(books, 1):
            status = "✅ Прочитано" if book.get('read', False) else "📖 Читаю сейчас"
            rating = f"Оценка: {book.get('rating', 'нет')}" if book.get('rating') else ""
            text += f"{i}. *{book['title']}*\n"
            text += f"   {status} | {rating}\n"
            if book.get('notes'):
                text += f"   Заметки: {book['notes']}\n"
            text += "\n"

        text += f"Всего книг: {len(books)}"

    await update.message.reply_text(text, parse_mode='Markdown')


# Команда /review
async def review(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает рецензии на книги."""
    # Выбираем случайные 3 рецензии
    selected_reviews = random.sample(REVIEWS, min(3, len(REVIEWS)))

    text = "⭐ *Рецензии на книги*\n\n"

    for i, rev in enumerate(selected_reviews, 1):
        tags = " ".join([f"#{tag}" for tag in rev['tags']])
        text += f"{i}. *{rev['book']}*\n"
        text += f"   Автор: {rev['author']}\n"
        text += f"   Рейтинг: {rev['rating']}\n"
        text += f"   Рецензия: {rev['review']}\n"
        text += f"   {tags}\n\n"

    text += "_Хотите добавить свою рецензию? Напишите нам!_"

    await update.message.reply_text(text, parse_mode='Markdown')


# Команда /addbook
async def add_book(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Добавляет книгу в список пользователя."""
    user_id = update.effective_user.id

    if not context.args:
        await update.message.reply_text(
            "Используйте: `/addbook [название книги]`\n"
            "Пример: `/addbook 1984`",
            parse_mode='Markdown'
        )
        return

    book_title = " ".join(context.args)

    if user_id not in USER_BOOKS:
        USER_BOOKS[user_id] = []


    for book in USER_BOOKS[user_id]:
        if book['title'].lower() == book_title.lower():
            await update.message.reply_text(
                f"Книга *{book_title}* уже есть в вашем списке!",
                parse_mode='Markdown'
            )
            return

    # Добавляем новую книгу
    new_book = {
        'title': book_title,
        'added_date': datetime.now().strftime("%d.%m.%Y"),
        'read': False,
        'notes': ''
    }

    USER_BOOKS[user_id].append(new_book)

    await update.message.reply_text(
        f"✅ Книга *{book_title}* добавлена в ваш список!\n"
        f"Используйте /litlist чтобы посмотреть все книги.",
        parse_mode='Markdown'
    )


# Команда /remind
async def remind(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Настраивает напоминания о чтении."""
    user_id = update.effective_user.id

    if user_id not in USER_REMINDERS:
        USER_REMINDERS[user_id] = {
            'enabled': False,
            'time': "20:00",
            'days': ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
        }

    reminder = USER_REMINDERS[user_id]
    status = "✅ Включены" if reminder['enabled'] else "❌ Выключены"

    text = (
        "⏰ *Напоминания о чтении*\n\n"
        f"Статус: {status}\n"
        f"Время: {reminder['time']}\n"
        f"Дни: {', '.join(reminder['days'])}\n\n"
        "Используйте:\n"
        "`/remind on` - включить напоминания\n"
        "`/remind off` - выключить напоминания\n"
        "`/remind время` - изменить время (например: `/remind 21:30`)"
    )

    await update.message.reply_text(text, parse_mode='Markdown')



async def handle_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает аргументы команды /remind."""
    user_id = update.effective_user.id

    if not context.args:
        await remind(update, context)
        return

    arg = context.args[0].lower()

    if user_id not in USER_REMINDERS:
        USER_REMINDERS[user_id] = {
            'enabled': False,
            'time': "20:00",
            'days': ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
        }

    if arg == 'on':
        USER_REMINDERS[user_id]['enabled'] = True
        await update.message.reply_text("✅ Напоминания включены!")
    elif arg == 'off':
        USER_REMINDERS[user_id]['enabled'] = False
        await update.message.reply_text("❌ Напоминания выключены!")
    elif ':' in arg and len(arg.split(':')) == 2:
        try:
            hours, minutes = map(int, arg.split(':'))
            if 0 <= hours < 24 and 0 <= minutes < 60:
                USER_REMINDERS[user_id]['time'] = arg
                await update.message.reply_text(f"🕐 Время напоминаний изменено на {arg}")
            else:
                await update.message.reply_text("❌ Некорректное время. Используйте формат ЧЧ:ММ")
        except ValueError:
            await update.message.reply_text("❌ Некорректное время. Используйте формат ЧЧ:ММ")
    else:
        await update.message.reply_text(
            "Некорректный аргумент. Используйте:\n"
            "`/remind on` - включить\n"
            "`/remind off` - выключить\n"
            "`/remind 21:30` - изменить время",
            parse_mode='Markdown'
        )


# Команда /stats
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает статистику чтения."""
    user_id = update.effective_user.id

    if user_id not in USER_BOOKS or not USER_BOOKS[user_id]:
        text = "У вас пока нет статистики. Добавьте книги командой /addbook"
    else:
        books = USER_BOOKS[user_id]
        total_books = len(books)
        read_books = sum(1 for book in books if book.get('read', False))
        reading_books = total_books - read_books

        text = (
            f"📊 *Ваша статистика чтения*\n\n"
            f"📚 Всего книг в списке: {total_books}\n"
            f"✅ Прочитано: {read_books}\n"
            f"📖 Читаю сейчас: {reading_books}\n"
        )

        if read_books > 0:
            progress = (read_books / total_books) * 100
            text += f"📈 Прогресс: {progress:.1f}%\n"


        if books:
            last_book = books[-1]
            text += f"\n📌 Последняя добавленная: *{last_book['title']}*"

    await update.message.reply_text(text, parse_mode='Markdown')



async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает текстовые сообщения."""
    text = update.message.text


    if not text.startswith('/'):
        await update.message.reply_text(
            "Напишите /help чтобы увидеть список доступных команд"
        )



async def send_reminders(context: CallbackContext) -> None:
    """Отправляет напоминания пользователям."""
    job = context.job
    current_time = datetime.now().strftime("%H:%M")
    current_day = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"][datetime.now().weekday()]

    for user_id, reminder in USER_REMINDERS.items():
        if (reminder['enabled'] and
                reminder['time'] == current_time and
                current_day in reminder['days']):

            try:
                await context.bot.send_message(
                    chat_id=user_id,
                    text="⏰ *Время почитать!*\n\nОткройте книгу и проведите 15 минут в удивительном мире литературы! 📖\n\nИспользуйте /daily для сегодняшнего отрывка.",
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Ошибка при отправке напоминания пользователю {user_id}: {e}")



def main() -> None:
    """Запускает бота."""

    application = Application.builder().token(BOT_TOKEN).build()


    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("daily", daily))
    application.add_handler(CommandHandler("rec", recommend))
    application.add_handler(CommandHandler("litlist", literature_list))
    application.add_handler(CommandHandler("review", review))
    application.add_handler(CommandHandler("addbook", add_book))
    application.add_handler(CommandHandler("remind", handle_reminder))
    application.add_handler(CommandHandler("stats", stats))


    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))


    job_queue = application.job_queue
    if job_queue:

        job_queue.run_repeating(send_reminders, interval=60, first=10)


    application.run_polling()


if __name__ == '__main__':
    main()