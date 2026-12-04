-- yt-dlp is optional in the port (AI option): without it, offer no video
-- import instead of failing with ImportError when a URL is checked.

--- mealie/services/openai/transcription.py.orig	2026-12-04 03:25:35 UTC
+++ mealie/services/openai/transcription.py
@@ -27,8 +27,12 @@ def get_yt_dlp_extractors() -> list:
 @functools.cache
 def get_yt_dlp_extractors() -> list:
     """Build and cache the yt-dlp extractor list once per process lifetime."""
-    import yt_dlp
-    from yt_dlp.extractor.generic import GenericIE
+    try:
+        import yt_dlp
+        from yt_dlp.extractor.generic import GenericIE
+    except ImportError:
+        logger.warning("yt-dlp is not installed: recipe import from videos is unavailable")
+        return []
 
     return [ie for ie in yt_dlp.extractor.gen_extractors() if ie.working() and not isinstance(ie, GenericIE)]
 
