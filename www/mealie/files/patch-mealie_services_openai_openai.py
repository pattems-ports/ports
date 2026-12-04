-- openai is optional in the port (AI option): without it, AI features report
-- "AI not enabled" (OpenAINotEnabledException) instead of an ImportError.

--- mealie/services/openai/openai.py.orig	2026-12-04 17:43:09 UTC
+++ mealie/services/openai/openai.py
@@ -57,6 +57,14 @@ class OpenAINotEnabledException(Exception):
         super().__init__(self.message)
 
 
+def _require_openai() -> None:
+    """The openai package is optional (FreeBSD port: AI option)."""
+    try:
+        import openai  # noqa: F401
+    except ImportError as e:
+        raise OpenAINotEnabledException("The openai Python package is not installed") from e
+
+
 class OpenAIDataInjection(BaseModel):
     description: str
     value: str
@@ -167,6 +175,7 @@ class OpenAIService(BaseService):
         super().__init__()
 
     def get_client(self, provider: AIProviderOut) -> AsyncOpenAI:
+        _require_openai()
         from openai import AsyncOpenAI
 
         return AsyncOpenAI(
@@ -485,6 +494,7 @@ class OpenAIService(BaseService):
         *,
         use_system_message: bool = True,
     ) -> T | None:
+        _require_openai()
         import openai
         from openai.types.chat import ChatCompletion
 
@@ -532,6 +542,7 @@ class OpenAIService(BaseService):
         use_system_message: bool = True,
     ) -> T | None:
         """Send data to OpenAI and return the response message content"""
+        _require_openai()
         import openai
 
         try:
@@ -551,6 +562,7 @@ class OpenAIService(BaseService):
             raise Exception(f"OpenAI Request Failed. {e.__class__.__name__}: {e}") from e
 
     async def transcribe_audio(self, audio_file_path: Path) -> str | None:
+        _require_openai()
         import openai
 
         if not self.audio_provider:
