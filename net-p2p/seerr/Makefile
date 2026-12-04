PORTNAME=	seerr
DISTVERSIONPREFIX=	v
DISTVERSION=	3.5.2
CATEGORIES=	net-p2p www multimedia
MASTER_SITES=	https://registry.npmjs.org/@next/swc-wasm-nodejs/-/:swcwasm
DISTFILES=	swc-wasm-nodejs-${NEXT_VERSION}.tgz:swcwasm

MAINTAINER=	patrick@crandol.com
COMMENT=	Media request and discovery manager for Jellyfin, Plex, and Emby
WWW=		https://docs.seerr.dev/

LICENSE=	MIT
LICENSE_FILE=	${WRKSRC}/LICENSE

ONLY_FOR_ARCHS=		amd64
ONLY_FOR_ARCHS_REASON=	prefetched node modules are only prepared for amd64

LIB_DEPENDS=	libvips.so:graphics/vips

USES=		compiler:c++17-lang gettext-runtime gmake gnome nodejs:22,build,run \
		npm:pnpm pkgconfig python:build sqlite
USE_GITHUB=	yes
GH_ACCOUNT=	seerr-team
USE_GNOME=	glib20
USE_RC_SUBR=	${PORTNAME}

SUB_FILES=	pkg-message
SUB_LIST=	APPDIR=${APPDIR} \
		CACHEDIR=${CACHEDIR} \
		USERS=${USERS}

USERS=		${PORTNAME}
GROUPS=		${PORTNAME}

MAKE_ENV+=	CI=true \
		CYPRESS_INSTALL_BINARY=0 \
		NEXT_TELEMETRY_DISABLED=1

BINARY_ALIAS=	python=${PYTHON_CMD}

# must match the next version in pnpm-lock.yaml
NEXT_VERSION=	16.4.2

APPDIR=		${PREFIX}/libexec/${PORTNAME}
CACHEDIR=	/var/cache/${PORTNAME}
NODE_GYP=	${LOCALBASE}/bin/node ${WRKSRC}/node_modules/node-gyp/bin/node-gyp.js
NODE_GYP_ARGS=	--nodedir=${LOCALBASE} --jobs=${MAKE_JOBS_NUMBER}
NODE_GYP_ENV=	${MAKE_ENV} MAKE=${GMAKE} SHARP_FORCE_GLOBAL_LIBVIPS=1
WASM_DIR=	${WRKSRC}/node_modules/next/wasm/@next/swc-wasm-nodejs

# Next.js has no native SWC or Turbopack for FreeBSD and treats
# x86_64-unknown-freebsd as a WASM-first target.  Put the WASM SWC where
# Next.js looks for its on-demand download, so neither the build nor the
# server tries the network.
post-extract:
	@${MKDIR} ${WASM_DIR:H}
	${CP} -R ${WRKDIR}/package ${WASM_DIR}

do-build:
	cd ${WRKSRC} && ${SETENV} ${MAKE_ENV} \
		${NPM_EXEC_CMD} next build --webpack
	cd ${WRKSRC} && ${SETENV} ${MAKE_ENV} \
		${NPM_CMDNAME} run build:server
	# drop devDependencies; this relinks node_modules from the store, and
	# a zero cache age makes pnpm delete the orphans in node_modules/.pnpm
	cd ${WRKSRC} && ${SETENV} ${MAKE_ENV} \
		${NPM_EXTRACT_CMD} --prod --config.modules-cache-max-age=0 \
		${NPM_EXTRACT_FLAGS}
	@${RM} -r ${WASM_DIR}
	@${MKDIR} ${WASM_DIR:H}
	${CP} -R ${WRKDIR}/package ${WASM_DIR}
	# native addons; sqlite3 links against databases/sqlite3 and sharp
	# against graphics/vips instead of their bundled copies
	cd ${WRKSRC}/node_modules/sqlite3 && ${SETENV} ${NODE_GYP_ENV} \
		${NODE_GYP} rebuild ${NODE_GYP_ARGS} --sqlite=${LOCALBASE}
	cd ${WRKSRC}/node_modules/bcrypt && ${SETENV} ${NODE_GYP_ENV} \
		${NODE_GYP} rebuild ${NODE_GYP_ARGS}
	cd ${WRKSRC}/node_modules/sharp/src && ${SETENV} ${NODE_GYP_ENV} \
		${NODE_GYP} rebuild ${NODE_GYP_ARGS}

# keep only the built addons, drop build leftovers and foreign binaries
post-build:
	${RM} -r ${WRKSRC}/.next/cache ${WRKSRC}/dist/test \
		${WRKSRC}/dist/tsconfig.tsbuildinfo
.for d in sqlite3 bcrypt sharp/src
	cd ${WRKSRC}/node_modules/${d}/build && \
		${FIND} . -mindepth 1 -maxdepth 1 ! -name Release -exec ${RM} -r {} + && \
		${FIND} Release -mindepth 1 -maxdepth 1 ! -name '*.node' -exec ${RM} -r {} +
.endfor
	${RM} -r ${WRKSRC}/node_modules/sqlite3/deps \
		${WRKSRC}/node_modules/bcrypt/prebuilds
	# the --prod reinstall leaves empty @scope directories behind
	${FIND} ${WRKSRC}/node_modules/ -type d -empty -delete

do-install:
	@${MKDIR} ${STAGEDIR}${APPDIR}
	cd ${WRKSRC} && ${INSTALL_DATA} LICENSE next.config.mjs package.json \
		seerr-api.yml ${STAGEDIR}${APPDIR}
	cd ${WRKSRC} && ${COPYTREE_SHARE} ".next dist node_modules public" \
		${STAGEDIR}${APPDIR}
	${FIND} ${STAGEDIR}${APPDIR}/node_modules/ -name '*.node' -type f \
		-exec ${STRIP_CMD} {} +
	# Next.js keeps its runtime cache (/_next/image results) in .next/cache;
	# the rc script makes ${CACHEDIR} for the service user
	${LN} -s ${CACHEDIR} ${STAGEDIR}${APPDIR}/.next/cache

post-install:
	@cd ${STAGEDIR}${PREFIX} && ${FIND} libexec/${PORTNAME} \
		\( -type f -o -type l \) | ${SORT} >> ${TMPPLIST}

.include <bsd.port.mk>
