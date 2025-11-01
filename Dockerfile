FROM python:3.11-slim AS python-base

ENV PYTHONUNBUFFERED=1 \
  PYTHONDONTWRITEBYTECODE=1 \
  PIP_NO_CACHE_DIR=off \
  PIP_DISABLE_PIP_VERSION_CHECK=on \
  PIP_DEFAULT_TIMEOUT=100 \
  POETRY_VERSION=1.2.2  \
  POETRY_HOME="/opt/poetry" \
  POETRY_VIRTUALENVS_IN_PROJECT=true \
  POETRY_NO_INTERACTION=1 \
  PYSETUP_PATH="/code" \
  VENV_PATH="/code/.venv" \
  PYTHONPATH="/code"

ENV PATH="$POETRY_HOME/bin:$VENV_PATH/bin:$PATH"

FROM python-base AS builder-base
RUN apt-get update \
  && apt-get install --no-install-recommends -y \
  curl \
  build-essential \
  && rm -rf /var/lib/apt/lists/*

RUN curl -sSL https://install.python-poetry.org | python3 -

WORKDIR $PYSETUP_PATH
COPY backend/poetry.lock backend/pyproject.toml ./

RUN poetry install --no-interaction --no-ansi --no-root

FROM python-base AS production
COPY --from=builder-base $PYSETUP_PATH $PYSETUP_PATH

RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

COPY frontend/package*.json /app/frontend/
WORKDIR /app/frontend
RUN npm install

WORKDIR $PYSETUP_PATH
COPY frontend $PYSETUP_PATH/frontend
RUN npm run build

COPY backend/src $PYSETUP_PATH/backend/src
COPY backend/alembic $PYSETUP_PATH/backend/alembic
COPY backend/alembic.ini $PYSETUP_PATH/backend/alembic.ini

RUN mkdir -p $PYSETUP_PATH/data $PYSETUP_PATH/data/media

EXPOSE 8000

CMD python3.11 backend/src/main.py
