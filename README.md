# venezuela-tasas-bot

A Telegram bot for checking the official exchange rates published by the Central Bank of Venezuela. It shows the value of the US dollar, euro, Turkish lira, and Russian ruble in bolívares, and lets users subscribe to daily notifications with updated rates.

## How it works

The bot fetches its data from the public [Venezuela Tasas API](https://venezuela-tasas.onrender.com/redoc), which exposes the official exchange rates published by the BCV. On top of that, it offers:

- On-demand queries for a single currency or all of them at once.
- Daily subscriptions: the bot sends a message with all rates every day at 8:00 AM (Venezuela time).
- Subscriber persistence in PostgreSQL so scheduled reminders survive restarts.

### Available commands

| Command | Description |
| --- | --- |
| `/start`, `/help` | Welcome message with the list of commands |
| `/rates` | Shows a menu to pick the currency to check |
| `/subscribe` | Enables daily notifications |
| `/unsubscribe` | Disables daily notifications |

## Tech stack

- [Python 3.14](https://www.python.org/)
- [python-telegram-bot](https://docs.python-telegram-bot.org/) — core bot framework, including `job-queue` for scheduled reminders
- [httpx](https://www.python-httpx.org/) — async HTTP client used to consume the API
- [Pydantic](https://docs.pydantic.dev/) — validation and modeling of API responses
- [SQLAlchemy](https://docs.sqlalchemy.org/) (asyncio) + [asyncpg](https://magicstack.github.io/asyncpg/) — async ORM and driver for PostgreSQL
- [Alembic](https://alembic.sqlalchemy.org/) — database migrations
- [python-dotenv](https://saurabh-kumar.com/python-dotenv/) — environment variable loading
- [uv](https://docs.astral.sh/uv/) — dependency management
- [Ruff](https://docs.astral.sh/ruff/) — linter and formatter

## Requirements

- Python 3.14+
- PostgreSQL
- A Telegram bot token (get one from [@BotFather](https://t.me/BotFather))
- [uv](https://docs.astral.sh/uv/getting-started/installation/) installed

## Getting started

1. Clone the repository and install dependencies:

   ```bash
   git clone https://github.com/Yisusocanto/venezuela-tasas-bot.git
   cd venezuela-tasas-bot
   uv sync
   ```

2. Create the database tables with Alembic:

   ```bash
   alembic upgrade head
   ```

3. Set up the environment variables. Copy `.env.example` to `.env` and fill it in, or create it directly:

   ```dotenv
   TELEGRAM_TOKEN=token-from-botfather
   DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/database
   API_URL=https://venezuela-tasas.onrender.com/api/v1
   ```

4. Run the bot:

   ```bash
   uv run main.py
   ```

If everything went well, find your bot on Telegram, send `/start`, and try `/rates`.

## Contributing

Contributions are welcome. The workflow is the standard one:

1. Fork the repository.
2. Create a branch for your change:

   ```bash
   git checkout -b feature/my-improvement
   ```

3. Install dev dependencies and make sure your code passes the linter before committing:

   ```bash
   uv sync --dev
   uv run ruff check .
   uv run ruff format .
   ```

4. Make your changes with clear, descriptive commits.
5. Open a Pull Request describing what problem it solves and how to test it.

Some ideas where help would be appreciated: adding tests, support for more currencies, configurable notification schedules, or caching API responses.

## License

This project is distributed under the [MIT license](LICENSE.txt).
