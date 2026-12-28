PORTNAME=	audiobookshelf
DISTVERSIONPREFIX=	v
DISTVERSION=	3.0.1
CATEGORIES=	multimedia audio www
MASTER_SITES=	https://github.com/audiobookshelf/audiobookshelf-client-react/releases/download/v${CLIENT_VERSION}/:client
DISTFILES=	audiobookshelf-client-runtime.tar.gz:client
DIST_SUBDIR=	${PORTNAME}-${DISTVERSION}

MAINTAINER=	patrick@crandol.com
COMMENT=	Self-hosted audiobook and podcast server
WWW=		https://www.audiobookshelf.org/

LICENSE=	GPLv3
LICENSE_FILE=	${WRKSRC}/LICENSE

RUN_DEPENDS=	ffmpeg:multimedia/ffmpeg

USES=		cpe nodejs:build,run npm:npm python:build sqlite
USE_GITHUB=	yes
GH_ACCOUNT=	advplyr
USE_RC_SUBR=	${PORTNAME}

CLIENT_VERSION=	1.1.0

BINARY_ALIAS=	python=${PYTHON_CMD}
SUB_FILES=	newsyslog.conf pkg-message
SUB_LIST=	APPDIR=${APPDIR} \
		USERS=${USERS}

USERS=		${PORTNAME}
GROUPS=		${PORTNAME}

PLIST_FILES=	"@sample etc/newsyslog.conf.d/${PORTNAME}.conf.sample"

APPDIR=		${PREFIX}/libexec/${PORTNAME}
NODE_GYP=	${LOCALBASE}/lib/node_modules/npm/node_modules/node-gyp/bin/node-gyp.js

OPTIONS_DEFINE=		NUNICODE
OPTIONS_DEFAULT=	NUNICODE

NUNICODE_DESC=		Accent- and case-insensitive search (libnusqlite3 SQLite extension)
NUNICODE_RUN_DEPENDS=	${LOCALBASE}/lib/libnusqlite3.so:databases/libnusqlite3

do-build:
	cd ${WRKSRC} && ${SETENV} ${MAKE_ENV} npm run build:server
	# build the sqlite3 binding against databases/sqlite3 instead of the
	# bundled amalgamation; node-gyp passes --sqlite through as a gyp variable
	cd ${WRKSRC}/node_modules/sqlite3 && ${SETENV} ${MAKE_ENV} \
		${LOCALBASE}/bin/node ${NODE_GYP} rebuild \
		--nodedir=${LOCALBASE} --sqlite=${LOCALBASE} --jobs=${MAKE_JOBS_NUMBER}
	cd ${WRKSRC} && ${SETENV} ${MAKE_ENV} \
		npm prune --omit=dev --offline --no-audit --no-fund

# drop compiled tests and sqlite3 build leftovers; keep only the binding
post-build:
	${RM} -r ${WRKSRC}/dist-server/test ${WRKSRC}/dist-server/.tsbuildinfo
	cd ${WRKSRC}/node_modules/sqlite3 && \
		${MV} build/Release/node_sqlite3.node . && \
		${RM} -r build deps src && \
		${MKDIR} build/Release && \
		${MV} node_sqlite3.node build/Release
	# npm prune leaves empty @scope directories behind
	${FIND} ${WRKSRC}/node_modules -type d -empty -delete

do-install:
	@${MKDIR} ${STAGEDIR}${APPDIR}/client-react
	${INSTALL_DATA} ${WRKSRC}/package.json ${STAGEDIR}${APPDIR}
	cd ${WRKSRC} && ${COPYTREE_SHARE} "dist-server node_modules" \
		${STAGEDIR}${APPDIR}
	cd ${WRKDIR}/client-react && ${COPYTREE_SHARE} . ${STAGEDIR}${APPDIR}/client-react
	${STRIP_CMD} \
		${STAGEDIR}${APPDIR}/node_modules/sqlite3/build/Release/node_sqlite3.node
	@${MKDIR} ${STAGEDIR}${PREFIX}/etc/newsyslog.conf.d
	${INSTALL_DATA} ${WRKDIR}/newsyslog.conf \
		${STAGEDIR}${PREFIX}/etc/newsyslog.conf.d/${PORTNAME}.conf.sample

post-install:
	@cd ${STAGEDIR}${PREFIX} && ${FIND} libexec/${PORTNAME} \
		\( -type f -o -type l \) | ${SORT} >> ${TMPPLIST}

.include <bsd.port.mk>
