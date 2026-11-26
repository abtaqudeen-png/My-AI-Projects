import os
from workers import WorkerEntrypoint
import asgi


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        keys = [
            "SUPABASE_URL",
            "SUPABASE_PUBLISHABLE_KEY",
            "GROQ_API_KEY",
            "GROQ_MODEL",
        ]

        for key in keys:
            value = getattr(self.env, key, None)
            if value is not None:
                os.environ[key] = str(value)

        from main import app

        return await asgi.fetch(
            app,
            request.js_object,
            self.env,
        )