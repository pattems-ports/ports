--- server/libs/jwa/buffer-equal-constant-time/index.js.orig	2026-12-20 17:18:32 UTC
+++ server/libs/jwa/buffer-equal-constant-time/index.js
@@ -1,7 +1,7 @@ var Buffer = require('buffer').Buffer; // browserify
 /*jshint node:true */
 'use strict';
 var Buffer = require('buffer').Buffer; // browserify
-var SlowBuffer = require('buffer').SlowBuffer;
+var SlowBuffer = require('buffer').SlowBuffer || Buffer;
 
 module.exports = bufferEq;
 
