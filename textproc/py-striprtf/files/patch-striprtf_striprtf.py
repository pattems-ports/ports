-- The striprtf command (pyproject: striprtf.striprtf:main) needs a main()
-- in this module; upstream's lives in the script striprtf/striprtf, which
-- the sdist doesn't include, so the installed command fails to import.
-- This is that main(), unchanged apart from the relative import.
-- Drop once striprtf ships https://github.com/joshy/striprtf/pull/83.

--- striprtf/striprtf.py.orig	2026-12-04 16:49:11 UTC
+++ striprtf/striprtf.py
@@ -340,3 +340,19 @@ def rtf_to_text(text, encoding="cp1252", errors="stric
                 out += tchar
 
     return out
+
+
+def main():
+    import argparse
+
+    from ._version import __version__ as version
+
+    parser = argparse.ArgumentParser()
+    parser.add_argument("rtf_file", type=argparse.FileType("r", encoding="UTF-8"))
+    parser.add_argument("--version", action="version", version="%s" % version)
+    args = parser.parse_args()
+    in_rtf = args.rtf_file.read()
+    args.rtf_file.close()
+
+    content = rtf_to_text(in_rtf)
+    print(content)
