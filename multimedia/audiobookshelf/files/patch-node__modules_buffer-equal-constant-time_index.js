--- node_modules/buffer-equal-constant-time/index.js.orig	1971-12-10 00:00:00 UTC
+++ node_modules/buffer-equal-constant-time/index.js
@@ -1,7 +1,7 @@ var Buffer = require('buffer').Buffer; // browserify
 /*jshint node:true */
 'use strict';
 var Buffer = require('buffer').Buffer; // browserify
-var SlowBuffer = require('buffer').SlowBuffer;
+var SlowBuffer = require('buffer').SlowBuffer || Buffer;
 
 module.exports = bufferEq;
 
