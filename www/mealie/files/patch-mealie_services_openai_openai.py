-- openai is optional in the port (AI option): without it, AI features report
-- "AI not enabled" (OpenAINotEnabledException) instead of an ImportError.

--- mealie/services/openai/openai.py.orig	2026-12-04 03:27:59 UTC
+++ mealie/services/openai/openai.py
@@ -35,6 +35,14 @@ class OpenAINotEnabledException(Exception):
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
@@ -148,6 +156,7 @@ class OpenAIService(BaseService):
         super().__init__()
 
     def get_client(self, provider: AIProviderOut) -> AsyncOpenAI:
+        _require_openai()
         from openai import AsyncOpenAI
 
         return AsyncOpenAI(
@@ -344,6 +353,7 @@ class OpenAIService(BaseService):
     async def _get_raw_response(
         self, prompt: str, content: list[dict], response_schema: type[T], provider: AIProviderOut
     ) -> T | None:
+        _require_openai()
         import openai
         from openai.types.chat import ChatCompletion
 
@@ -389,6 +399,7 @@ class OpenAIService(BaseService):
         provider: AIProviderOut | None = None,
     ) -> T | None:
         """Send data to OpenAI and return the response message content"""
+        _require_openai()
         import openai
 
         try:
@@ -404,6 +415,7 @@ class OpenAIService(BaseService):
             raise Exception(f"OpenAI Request Failed. {e.__class__.__name__}: {e}") from e
 
     async def transcribe_audio(self, audio_file_path: Path) -> str | None:
+        _require_openai()
         import openai
 
         if not self.audio_provider:
