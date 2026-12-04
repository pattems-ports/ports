PORTNAME=	recipe-scrapers
DISTVERSION=	15.14.0
CATEGORIES=	www python
MASTER_SITES=	PYPI
PKGNAMEPREFIX=	${PYTHON_PKGNAMEPREFIX}
DISTNAME=	recipe_scrapers-${DISTVERSION}

MAINTAINER=	patrick@crandol.com
COMMENT=	Scrape recipes from recipe websites
WWW=		https://github.com/hhursev/recipe-scrapers

LICENSE=	MIT
LICENSE_FILE=	${WRKSRC}/LICENSE

BUILD_DEPENDS=	${PY_SETUPTOOLS} \
		${PYTHON_PKGNAMEPREFIX}wheel>0:devel/py-wheel@${PY_FLAVOR}
RUN_DEPENDS=	${PYTHON_PKGNAMEPREFIX}beautifulsoup4>=4.13.1:www/py-beautifulsoup4@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}extruct>=0.18.0:www/py-extruct@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}isodate>=0.7.2:devel/py-isodate@${PY_FLAVOR}

USES=		python
USE_PYTHON=	autoplist concurrent pep517

NO_ARCH=	yes

.include <bsd.port.mk>
