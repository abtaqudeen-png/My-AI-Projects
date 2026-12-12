
import streamlit as st

from utils.translations import get_language
from services.assistant_service import (
    generate_response,
    get_assistant_status,
)


def render_assistant():
    """Render the bilingual Retail Intelligence assistant."""

    language = get_language()
    is_ar = language == "ar"

    labels = {
        "title": "المساعد الذكي" if is_ar else "AI Assistant",
        "description": (
            "اسأل عن مبيعاتك وتوقعات الطلب والفئات وأداء النماذج، "
            "أو تحدث معي عن أي موضوع."
            if is_ar
            else "Ask about sales, demand forecasts, categories, model performance, or any other topic."
        ),
        "status": (
            "المساعد جاهز  "
            if is_ar
            else "Assistant configured with Groq and project services"
        ),
        "not_configured": (
            "مفتاح Groq غير موجود. تحقق من ملف .env"
            if is_ar
            else "Groq API key is missing. Check your .env file."
        ),
        "placeholder": (
            "اكتب سؤالك هنا..."
            if is_ar
            else "Type your question here..."
        ),
        "source": "المصدر" if is_ar else "Source",
        "references": "المراجع" if is_ar else "References",
        "page": "الصفحة" if is_ar else "Page",
        "error": "تعذر إنشاء الإجابة." if is_ar else "Could not generate an answer.",
        "clear": "مسح المحادثة" if is_ar else "Clear conversation",
    }

    st.title(labels["title"])
    st.caption(labels["description"])

    assistant_status = get_assistant_status()

    if assistant_status["status"] == "ready":
        st.success(f"● {labels['status']}")
    else:
        st.warning(labels["not_configured"])

    st.divider()

    if "ri_assistant_messages" not in st.session_state:
        st.session_state.ri_assistant_messages = []

    # Display conversation history.
    for message in st.session_state.ri_assistant_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message.get("source"):
                st.caption(
                    f"{labels['source']}: {message['source']}"
                )

            references = message.get("sources", [])

            if references:
                st.markdown(f"**{labels['references']}:**")

                for reference in references:
                    filename = reference.get("source_file", "Unknown")
                    page_number = reference.get("page_number")

                    if page_number is not None:
                        st.caption(
                            f"📄 {filename} — "
                            f"{labels['page']} {page_number}"
                        )
                    else:
                        st.caption(f"📄 {filename}")

    # Chat input.
    prompt = st.chat_input(labels["placeholder"])

    if prompt:
        st.session_state.ri_assistant_messages.append({
            "role": "user",
            "content": prompt,
        })

        # Exclude the current question because generate_response
        # adds it separately to the Groq messages.
        history = st.session_state.ri_assistant_messages[:-1]

        with st.spinner(
            "جاري التفكير..." if is_ar else "Thinking..."
        ):
            result = generate_response(
                question=prompt,
                language=language,
                history=history,
            )

        answer = result.get("answer") or result.get("message")

        if not answer:
            answer = labels["error"]

        st.session_state.ri_assistant_messages.append({
            "role": "assistant",
            "content": answer,
            "source": result.get("source"),
            "sources": result.get("sources", []),
        })

        st.rerun()

    # Clear conversation.
    if st.session_state.ri_assistant_messages:
        st.divider()

        if st.button(
            labels["clear"],
            key="ri_assistant_clear",
            width="stretch",
        ):
            st.session_state.ri_assistant_messages = []
            st.rerun()
