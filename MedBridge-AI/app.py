import streamlit as st
from html import escape
from backend.chatbot import get_reply

# ==========================================
# MEDBRIDGE AI - BILINGUAL MEDICAL CHATBOT
# Modern Minimalist Design
# ==========================================

st.set_page_config(
    page_title="MedBridge AI",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Styling: keep the existing app design and correct the language selector.
st.markdown("""
<style>
/* ===== GLOBAL PAGE ===== */
html, body, .stApp {
    background-color: #EEF3F8 !important;
    color: #17365D !important;
}
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background-color: #EEF3F8 !important;
}
.block-container {
    padding-top: 1.8rem !important;
    padding-bottom: 1.5rem !important;
    max-width: 1200px !important;
}
h1, h2, h3, p, div, span, label { color: #17365D; }

/* ===== TOP HEADER ===== */
header[data-testid="stHeader"] {
    background-color: #EEF3F8 !important;
    border-bottom: 1px solid #D6E0EA !important;
    box-shadow: none !important;
}
[data-testid="stToolbar"] { background-color: transparent !important; }
[data-testid="stToolbar"] button,
[data-testid="stToolbar"] button * { color: #17365D !important; }

/* ===== NAVY SIDEBAR ===== */
[data-testid="stSidebar"] {
    background-color: #183153 !important;
    border-right: 1px solid #27456C !important;
}
[data-testid="stSidebarContent"] { background-color: #183153 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div { color: #F8FBFF !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #C6D4E5 !important;
}
[data-testid="stSidebar"] hr { border-color: #35547D !important; }

/* ===== FIX: WHITE LANGUAGE SELECTOR WITH DARK TEXT ===== */
/* Old and newer selectbox implementations */
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] [aria-haspopup="listbox"] {
    background-color: #FFFFFF !important;
    color: #111827 !important;
    border-color: #D1D9E6 !important;
    border-radius: 12px !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="combobox"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] [aria-haspopup="listbox"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] input {
    background: transparent !important;
    caret-color: #111827 !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
    color: #111827 !important;
    fill: #111827 !important;
}

/* Newer Streamlit menus are rendered outside the sidebar. */
[data-testid="stSelectboxVirtualDropdown"],
[data-testid="stSelectboxVirtualDropdown"] [role="listbox"],
[data-testid="stSelectboxVirtualDropdown"] [role="option"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="popover"] [role="option"],
[data-baseweb="popover"] ul,
[data-baseweb="popover"] li {
    background-color: #FFFFFF !important;
    color: #111827 !important;
}
[data-testid="stSelectboxVirtualDropdown"] *,
[data-baseweb="popover"] [role="option"] *,
[data-baseweb="popover"] li * {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"],
[data-baseweb="popover"] [role="option"]:hover,
[data-baseweb="popover"] [role="option"][aria-selected="true"] {
    background-color: #EEF3F8 !important;
    color: #111827 !important;
}

/* ===== SIDEBAR BUTTON ===== */
[data-testid="stSidebar"] .stButton button {
    background-color: #102540 !important;
    color: #FFFFFF !important;
    border: 1px solid #FFFFFF !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
}
[data-testid="stSidebar"] .stButton button:hover {
    background-color: #214067 !important;
    border-color: #FFFFFF !important;
    color: #FFFFFF !important;
}
[data-testid="stSidebar"] .stButton button p { color: #FFFFFF !important; }

/* ===== ORIGINAL CHAT BUBBLES ===== */
[data-testid="stChatMessage"] {
    background-color: #FFFFFF !important;
    border: 1px solid #DCE5EF !important;
    border-radius: 18px !important;
    margin-bottom: 12px !important;
    padding: 10px 14px !important;
}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"],
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] * {
    color: #17365D !important;
    opacity: 1 !important;
    line-height: 1.7 !important;
    font-size: 16px !important;
}

/* ===== WELCOME AND STATUS ===== */
.welcome-box {
    background-color: #E8F1F8;
    border-left: 5px solid #1D7DB6;
    border-radius: 12px;
    padding: 18px;
    margin-top: 14px;
    margin-bottom: 18px;
    color: #17365D !important;
    font-size: 16px;
}
.status-label {
    color: #5B7087 !important;
    font-size: 14px;
    margin-bottom: 12px;
}

/* ===== LIGHT BOTTOM CHAT INPUT AREA ===== */
.stBottom,
[data-testid="stBottom"],
.stBottomBlockContainer,
[data-testid="stBottomBlockContainer"] {
    background-color: #E4EBF3 !important;
    border-top: 1px solid #C9D6E3 !important;
    box-shadow: none !important;
}
.stChatFloatingInputContainer {
    background-color: #E4EBF3 !important;
    padding-top: 18px !important;
    padding-bottom: 18px !important;
    border-top: 1px solid #C9D6E3 !important;
    box-shadow: none !important;
}
.stChatFloatingInputContainer > div { background-color: transparent !important; }
[data-testid="stChatInput"] {
    background-color: #FFFFFF !important;
    border: 1px solid #C8D5E2 !important;
    border-radius: 16px !important;
    box-shadow: 0 2px 10px rgba(23, 54, 93, 0.05) !important;
}
[data-testid="stChatInput"] > div {
    background-color: #FFFFFF !important;
    border-radius: 16px !important;
}
[data-testid="stChatInput"] textarea {
    background-color: #FFFFFF !important;
    color: #17365D !important;
    -webkit-text-fill-color: #17365D !important;
    caret-color: #17365D !important;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: #6B7F95 !important;
    opacity: 1 !important;
}
[data-testid="stChatInput"] button {
    color: #1D7DB6 !important;
    background-color: #F3F7FB !important;
    border-radius: 12px !important;
}
section[data-testid="stMain"] > div:last-child {
    background-color: #E4EBF3 !important;
}

/* ===== ARABIC TEXT ===== */
.arabic-text {
    direction: rtl;
    text-align: right;
    color: #17365D !important;
    font-size: 17px;
    line-height: 1.9;
}
</style>
""", unsafe_allow_html=True)

# 3. SESSION STATE
if "messages" not in st.session_state:
    st.session_state.messages = []

# 4. SIDEBAR: keep the same navy/white design; extend language choices.
LANGUAGE_OPTIONS = [
    "English",
    "Arabic (العربية)",
    "French (Français)",
    "Spanish (Español)",
]
ARABIC_VARIETIES = [
    "Modern Standard Arabic (الفصحى)",
    "Gulf Arabic (الخليجية)",
    "Egyptian Arabic (المصرية)",
    "Levantine Arabic (الشامية)",
    "Maghrebi Arabic (المغاربية)",
    "Auto / mixed Arabic (تلقائي)",
]

UI_TEXT = {
    "English": {
        "subtitle": "Your Multilingual Medical Assistant",
        "intro": "Communicate in English, Arabic, French or Spanish through one accessible platform.",
        "welcome": "Welcome to MedBridge AI! Ask in English, Arabic, French or Spanish.",
        "about": "A multilingual medical-language research prototype. Its medical knowledge base is still being developed.",
        "clear": "🗑️ Clear Conversation",
        "placeholder": "Type your question here...",
    },
    "Arabic (العربية)": {
        "subtitle": "مساعد طبي متعدد اللغات",
        "intro": "تواصل بالعربية أو الإنجليزية أو الفرنسية أو الإسبانية.",
        "welcome": "مرحباً! يمكنك كتابة السؤال بالعربية أو الإنجليزية أو الفرنسية أو الإسبانية.",
        "about": "نموذج بحثي لمساعد طبي متعدد اللغات. قاعدة المعرفة الطبية قيد التطوير.",
        "clear": "🗑️ مسح المحادثة",
        "placeholder": "اكتب سؤالك هنا...",
    },
    "French (Français)": {
        "subtitle": "Votre assistant médical multilingue",
        "intro": "Communiquez en français, en arabe, en anglais ou en espagnol.",
        "welcome": "Bienvenue sur MedBridge AI ! Posez votre question dans la langue de votre choix.",
        "about": "Prototype de recherche multilingue. La base documentaire médicale est en cours de préparation.",
        "clear": "🗑️ Effacer la conversation",
        "placeholder": "Écrivez votre question ici...",
    },
    "Spanish (Español)": {
        "subtitle": "Tu asistente médico multilingüe",
        "intro": "Comunícate en español, árabe, inglés o francés.",
        "welcome": "¡Bienvenido a MedBridge AI! Escribe tu pregunta en el idioma que prefieras.",
        "about": "Prototipo multilingüe de investigación. La base de conocimiento médico está en preparación.",
        "clear": "🗑️ Borrar conversación",
        "placeholder": "Escribe tu pregunta aquí...",
    },
}

with st.sidebar:
    st.title("🩺 MedBridge AI")
    st.caption("Multilingual Medical Assistant")
    st.divider()
    language = st.selectbox(
        "Interface Language / اختر اللغة / Langue / Idioma",
        LANGUAGE_OPTIONS,
    )
    arabic_variety = None
    if language == "Arabic (العربية)":
        arabic_variety = st.selectbox("Arabic variety / نوع العربية", ARABIC_VARIETIES)
    st.divider()
    st.subheader({
        "English": "About This Project",
        "Arabic (العربية)": "عن المشروع",
        "French (Français)": "À propos du projet",
        "Spanish (Español)": "Sobre el proyecto",
    }[language])
    st.write(UI_TEXT[language]["about"])
    st.divider()
    if st.button(UI_TEXT[language]["clear"], use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption("⚠️ Educational research prototype only. Not for diagnosis, treatment, or emergencies.")

# 5. MAIN HEADER - unchanged style
st.title("🩺 MedBridge AI")
st.subheader(UI_TEXT[language]["subtitle"])
st.write(UI_TEXT[language]["intro"])

st.markdown(
    '<div class="status-label">● Multilingual prototype | Evidence retrieval requires approved medical PDFs</div>',
    unsafe_allow_html=True,
)

# 6. WELCOME BOX - same original styling
st.markdown(
    f'<div class="welcome-box">{escape(UI_TEXT[language]["welcome"])}</div>',
    unsafe_allow_html=True,
)

# 7. HELPER FUNCTIONS
def contains_arabic(text):
    return any("\u0600" <= character <= "\u06FF" for character in text)


def show_message(message):
    role = message["role"]
    content = message["content"]
    with st.chat_message(role):
        if contains_arabic(content):
            safe_content = escape(content).replace("\n", "<br>")
            st.markdown(
                f'<div class="arabic-text">{safe_content}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.write(content)

# 8. HANDLE A NEW MESSAGE BEFORE REDRAWING THE CONVERSATION
# Streamlit calls this when the user submits the input. We update
# session state first, then display all messages in their proper order.
def send_message():
    user_input = st.session_state.get("medbridge_prompt", "")
    if not user_input or not user_input.strip():
        return

    # Send ONLY previous messages as context (not the current message twice).
    previous_messages = list(st.session_state.messages)
    st.session_state.messages.append({
        "role": "user",
        "content": user_input,
    })

    reply = get_reply(
        user_input,
        history=previous_messages,
        language=language,
        arabic_variety=arabic_variety,
    )
    st.session_state.messages.append({
        "role": "assistant",
        "content": reply,
    })

    # Enable scrolling only for the rerun caused by a new message.
    st.session_state.new_reply_arrived = True


# 9. CHAT HISTORY
# Short conversations take only the space the messages need. A fixed
# 420-pixel box was leaving a large blank area below the latest reply.
# Once the chat becomes long, we switch to a contained scroll area.
if st.session_state.messages:
    should_scroll = st.session_state.pop("new_reply_arrived", False)
    long_conversation = len(st.session_state.messages) >= 6

    with st.container(
        height=360 if long_conversation else "content",
        border=False,
        autoscroll=should_scroll if long_conversation else False,
        key="medbridge_chat_history",
    ):
        for message in st.session_state.messages:
            show_message(message)


# 10. CHAT INPUT (PINNED TO THE BOTTOM)
st.chat_input(
    UI_TEXT[language]["placeholder"],
    key="medbridge_prompt",
    on_submit=send_message,
)
