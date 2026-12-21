"""Reserved extension point for the future AI assistant.

Nothing in this package calls an AI provider yet, and no API key is read
anywhere. The package only fixes the seams the AI phase will plug into:

- ``schemas``  -- the request/response contract the frontend already uses;
- ``service``  -- ``AiAssistantService`` protocol + the disabled default;
- ``router``   -- ``GET /api/ai/status`` and ``POST /api/ai/chat`` routes.

Storage is reserved in ``app/models/ai_conversation.py``
(``ai_conversations`` / ``ai_messages`` tables).

To enable the assistant later:
1. Implement a provider class satisfying ``AiAssistantService`` in
   ``service.py`` (read its key from environment variables only, e.g.
   ``AI_API_KEY`` in ``.env`` -- never commit a key).
2. Persist the customer message and the assistant reply in
   ``ai_conversations`` / ``ai_messages``, always scoped by the
   authenticated customer's id.
3. Set ``AI_ENABLED=true`` and ``AI_PROVIDER=<name>`` in ``.env`` and
   return the real service from ``get_ai_service()``.
"""
