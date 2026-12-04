PORTNAME=	ingredient-parser-nlp
DISTVERSION=	2.10.0
CATEGORIES=	textproc python
MASTER_SITES=	PYPI \
		https://raw.githubusercontent.com/nltk/nltk_data/${NLTK_DATA_COMMIT}/packages/taggers/:nltk
PKGNAMEPREFIX=	${PYTHON_PKGNAMEPREFIX}
DISTNAME=	ingredient_parser_nlp-${DISTVERSION}
DISTFILES=	${DISTNAME}${EXTRACT_SUFX} \
		${NLTK_TAGGER}.zip:nltk
DIST_SUBDIR=	${PORTNAME}-${DISTVERSION}
EXTRACT_ONLY=	${DISTNAME}${EXTRACT_SUFX}

MAINTAINER=	patrick@crandol.com
COMMENT=	Parse structured information from recipe ingredient sentences
WWW=		https://ingredient-parser.readthedocs.io/

LICENSE=	MIT
LICENSE_FILE=	${WRKSRC}/LICENSE

BUILD_DEPENDS=	${PY_SETUPTOOLS} \
		${PYTHON_PKGNAMEPREFIX}wheel>0:devel/py-wheel@${PY_FLAVOR}
RUN_DEPENDS=	${PYTHON_PKGNAMEPREFIX}nltk>=3.9.1:textproc/py-nltk@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}numpy>0,1:math/py-numpy@${PY_FLAVOR} \
		${PYTHON_PKGNAMEPREFIX}pint>=0.25.0:devel/py-pint@${PY_FLAVOR}

USES=		python
USE_PYTHON=	autoplist concurrent pep517

NO_ARCH=	yes

# The NLTK part-of-speech tagger the parser needs (MIT, like the parser;
# see DATASET-LICENSES.md in nltk_data). Without it the parser downloads
# it at run time into the user's home directory. NLTK looks in
# ${PREFIX}/share/nltk_data by default.
NLTK_DATA_COMMIT=	550b6625bcef1f2abff2ff770a5a0d272c9c6b2a
NLTK_TAGGER=		averaged_perceptron_tagger_eng
NLTK_DIR=		share/nltk_data/taggers/${NLTK_TAGGER}

PLIST_FILES=	${NLTK_DIR}/${NLTK_TAGGER}.classes.json \
		${NLTK_DIR}/${NLTK_TAGGER}.tagdict.json \
		${NLTK_DIR}/${NLTK_TAGGER}.weights.json

post-extract:
	@${TAR} -xf ${DISTDIR}/${DIST_SUBDIR}/${NLTK_TAGGER}.zip -C ${WRKDIR}

post-install:
	@${MKDIR} ${STAGEDIR}${PREFIX}/${NLTK_DIR}
	${INSTALL_DATA} ${WRKDIR}/${NLTK_TAGGER}/*.json \
		${STAGEDIR}${PREFIX}/${NLTK_DIR}

.include <bsd.port.mk>
