--- next.config.mjs.orig	2026-12-03 23:52:52 UTC
+++ next.config.mjs
@@ -15,6 +15,17 @@ const nextConfig = {
     ],
   },
   transpilePackages: ['country-flag-icons'],
+  // FreeBSD has no Turbopack (no native next-swc), so the port builds with
+  // --webpack and needs the webpack equivalent of the svgr rule below
+  webpack(config) {
+    config.module.rules.push({
+      test: /\.svg$/,
+      issuer: /\.(js|ts)x?$/,
+      use: ['@svgr/webpack'],
+    });
+
+    return config;
+  },
   turbopack: {
     rules: {
       '*.svg': {
