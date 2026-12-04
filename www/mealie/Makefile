PORTNAME=	mealie
DISTVERSIONPREFIX=	v
DISTVERSION=	3.32.0
CATEGORIES=	www

MAINTAINER=	patrick@crandol.com
COMMENT=	Self-hosted recipe manager and meal planner
WWW=		https://mealie.io/

LICENSE=	AGPLv3
LICENSE_FILE=	${WRKSRC}/LICENSE

ONLY_FOR_ARCHS=		amd64
ONLY_FOR_ARCHS_REASON=	prefetched node modules are only prepared for amd64

# RUN_DEPENDS: upstream's dependencies (pyproject.toml), with uvicorn's
# [standard] extra spelled out (the port's STANDARD option is off by
# default), plus py-sqlite3, which is part of Python elsewhere; openai and
# yt-dlp are in the AI option.
BUILD_DEPENDS=	${PY_SETUPTOOLS} \
		${PYTHON_PKGNAMEPREFIX}wheel>0:devel/py-wheel@${PY_FLAVOR} \
		dart-sass>0:textproc/dart-sass
RUN_DEPENDS=	${PYTHON_PKGNAMEPREFIX}alembic>0:databases/py-alembic@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}apprise>0:net-im/py-apprise@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}authlib>0:security/py-authlib@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}bcrypt>0:security/py-bcrypt@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}beautifulsoup4>0:www/py-beautifulsoup4@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}curl-cffi>0:ftp/py-curl-cffi@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}extruct>0:www/py-extruct@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}fastapi>0:www/py-fastapi@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}fpdf2>0:print/py-fpdf2@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}html2text>0:textproc/py-html2text@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}httptools>0:www/py-httptools@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}httpx>0:www/py-httpx@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}httpx-curl-cffi>0:www/py-httpx-curl-cffi@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}ingredient-parser-nlp>0:textproc/py-ingredient-parser-nlp@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}isodate>0:devel/py-isodate@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}itsdangerous>0:security/py-itsdangerous@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}Jinja2>0:devel/py-Jinja2@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}lxml>0:devel/py-lxml@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}odfpy>0:devel/py-odfpy@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}orjson>0:devel/py-orjson@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}paho-mqtt>0:net/py-paho-mqtt@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pillow>0:graphics/py-pillow@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pillow-heif>0:graphics/py-pillow-heif@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pint>0:devel/py-pint@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pydantic2>=2:devel/py-pydantic2@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pydantic-settings>0:devel/py-pydantic-settings@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pyhumps>0:textproc/py-humps@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pyjwt>0:www/py-pyjwt@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pypdf>0:print/py-pypdf@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-dateutil>0:devel/py-python-dateutil@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-docx>0:textproc/py-python-docx@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-dotenv>0:www/py-python-dotenv@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-ldap>0:net/py-python-ldap@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-multipart>0:www/py-python-multipart@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}python-slugify>0:textproc/py-python-slugify@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pyyaml>0:devel/py-pyyaml@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}rapidfuzz>0:devel/py-rapidfuzz@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}recipe-scrapers>0:www/py-recipe-scrapers@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}requests>0:www/py-requests@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}sqlalchemy20>=2:databases/py-sqlalchemy20@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}sqlite3>0:databases/py-sqlite3@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}striprtf>0:textproc/py-striprtf@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}text-unidecode>0:converters/py-text-unidecode@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}typing-extensions>0:devel/py-typing-extensions@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}tzdata>0:devel/py-tzdata@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}uvicorn>0:www/py-uvicorn@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}uvloop>0:devel/py-uvloop@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}watchfiles>0:devel/py-watchfiles@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}websockets>0:devel/py-websockets@${PY_FLAVOR}

# Mealie requires Python 3.14 (PEP 758 except clauses). Until 3.14 is the
# default, build it with DEFAULT_VERSIONS+=python=3.14, which builds every
# py-* dependency for 3.14.
USES=		nodejs:26,build npm:pnpm python:3.14+
USE_GITHUB=	yes
GH_ACCOUNT=	mealie-recipes
USE_PYTHON=	autoplist concurrent pep517
USE_RC_SUBR=	${PORTNAME}

SUB_FILES=	pkg-message
SUB_LIST=	MEALIE_COMMIT=${MEALIE_COMMIT} \
		PYTHON_CMD=${PYTHON_CMD}

USERS=		${PORTNAME}
GROUPS=		${PORTNAME}

# The frontend compiles its styles with sass-embedded, which has no
# compiler package for FreeBSD on npm; textproc/dart-sass ships one
# (sass-embedded-freebsd-x64) in a directory NODE_PATH points at.
MAKE_ENV+=	CI=true \
		NODE_OPTIONS=--max-old-space-size=4096 \
		NODE_PATH=${LOCALBASE}/share/dart-sass/node_modules \
		NUXT_TELEMETRY_DISABLED=1

# frontend/package.json also has devEngines.packageManager, which npm.mk's
# version detection doesn't read cleanly
NPM_VER=		12.24.0
NPM_EXTRACT_WRKSRC=	${WRKSRC}/frontend

# AI is off by default: the AI features (an AI provider set up in a group)
# use openai, and the recipe import from videos also yt-dlp (which brings
# deno, for YouTube), so a server without AI would carry them for nothing.
# The video import has yt-dlp extract the audio with ffmpeg, so AI lists
# ffmpeg too, though it is usually installed already (graphics/libheif,
# through pillow-heif, depends on it by default). Without these mealie
# reports AI as not enabled and offers no video import
# (files/patch-mealie_services_openai_*).
OPTIONS_DEFINE=		AI PGSQL

AI_DESC=		AI features: OpenAI-compatible providers, recipe import from videos
AI_RUN_DEPENDS=		ffmpeg:multimedia/ffmpeg \
			${PYTHON_PKGNAMEPREFIX}openai>0:misc/py-openai@${PY_FLAVOR} \
			${PYTHON_PKGNAMEPREFIX}yt-dlp>0:www/py-yt-dlp@${PY_FLAVOR}
PGSQL_DESC=		PostgreSQL database support (default: SQLite)
PGSQL_RUN_DEPENDS=	${PYTHON_PKGNAMEPREFIX}psycopg2>0:databases/py-psycopg2@${PY_FLAVOR}

# short hash of the release tag, shown on the About page
MEALIE_COMMIT=		8cc506baa

post-patch:
	@${REINPLACE_CMD} -e 's|^__version__ = .*|__version__ = "${DISTVERSIONFULL}"|' \
		${WRKSRC}/mealie/__init__.py

# The frontend is a static Nuxt SPA, which mealie serves from mealie/frontend
# (package data, so it goes into the wheel).
pre-build:
	cd ${NPM_EXTRACT_WRKSRC} && ${SETENV} ${MAKE_ENV} ${NPM_CMDNAME} generate
	${RM} -r ${WRKSRC}/mealie/frontend
	${CP} -RL ${NPM_EXTRACT_WRKSRC}/dist ${WRKSRC}/mealie/frontend

.include <bsd.port.mk>
