PORTNAME=	fpdf2
DISTVERSION=	2.9.0
CATEGORIES=	print python
MASTER_SITES=	PYPI
PKGNAMEPREFIX=	${PYTHON_PKGNAMEPREFIX}

MAINTAINER=	patrick@crandol.com
COMMENT=	Simple and fast PDF generation for Python
WWW=		https://py-pdf.github.io/fpdf2/

LICENSE=	LGPL3
LICENSE_FILE=	${WRKSRC}/LICENSE

BUILD_DEPENDS=	${PY_SETUPTOOLS} \
		${PYTHON_PKGNAMEPREFIX}fonttools>0:print/py-fonttools@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}wheel>0:devel/py-wheel@${PY_FLAVOR}
RUN_DEPENDS=	${PYTHON_PKGNAMEPREFIX}fonttools>=4.34.0:print/py-fonttools@${PY_FLAVOR} \
		${PY_PILLOW}

USES=		python
USE_PYTHON=	autoplist concurrent pep517

NO_ARCH=	yes

# both install the fpdf module
CONFLICTS_INSTALL=	${PYTHON_PKGNAMEPREFIX}fpdf

.include <bsd.port.mk>
