import requests
import streamlit as st


API_BASE_URL = "http://127.0.0.1:8000"


# ===================================================
# PAGE CONFIG
# ===================================================

st.set_page_config(
    page_title="AI Health Assistant",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ===================================================
# SESSION STATE
# ===================================================

if "session_id" not in st.session_state:
    st.session_state.session_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []

if "report_processed" not in st.session_state:
    st.session_state.report_processed = False

if "show_upload_modal" not in st.session_state:
    st.session_state.show_upload_modal = False


# ===================================================
# CUSTOM CSS
# ===================================================

st.markdown(
    """
    <style>

    .stApp {
        background: linear-gradient(
            135deg,
            #0f172a 0%,
            #111827 40%,
            #1e293b 100%
        );
        color: white;
    }

    .main-title {
        text-align: center;
        margin-top: 110px;
    }

    .main-title h1 {
        font-size: 4rem;
        font-weight: 800;
        color: white;
        margin-bottom: 10px;
    }

    .main-subtitle {
        text-align: center;
        color: #cbd5e1;
        font-size: 1.2rem;
        margin-bottom: 45px;
    }

    .upload-card {
        background: rgba(17,24,39,0.92);
        border: 1px solid rgba(255,255,255,0.08);
        padding: 35px;
        border-radius: 24px;
        box-shadow: 0px 8px 32px rgba(0,0,0,0.35);
    }

    .chat-header {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.08);
        padding: 16px 24px;
        border-radius: 18px;
        margin-bottom: 10px;
    }

    .stButton > button {
        background: linear-gradient(
            90deg,
            #2563eb,
            #7c3aed
        );
        color: white;
        border: none;
        border-radius: 14px;
        height: 52px;
        font-size: 16px;
        font-weight: 600;
        transition: 0.3s ease;
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0px 8px 20px rgba(124,58,237,0.35);
    }

    .stChatMessage {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 18px;
        padding: 10px;
        margin-bottom: 14px;
    }

    .stFileUploader {
        background: rgba(255,255,255,0.03);
        border-radius: 16px;
        padding: 12px;
    }

    section[data-testid="stSidebar"] {
        display: none;
    }

    footer {
        visibility: hidden;
    }

    header {
        visibility: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ===================================================
# LANDING PAGE
# ===================================================

if not st.session_state.report_processed:

    st.markdown(
        """
        <div class="main-title">
            <h1>🩺 AI Health Assistant</h1>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="main-subtitle">
            Upload your medical reports and get intelligent health insights instantly
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns([1.2, 1.5, 1.2])

    with col2:

        if st.button(
            "Start Health Analysis",
            use_container_width=True
        ):

            st.session_state.show_upload_modal = True


    # ===============================================
    # UPLOAD MODAL
    # ===============================================

    if st.session_state.show_upload_modal:

        st.write("")
        st.write("")

        left, center, right = st.columns([1, 1.8, 1])

        with center:

            st.markdown(
                """
                <div class="upload-card">
                    <h2 style="text-align:center; color:white;">
                        Upload Medical Report
                    </h2>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.caption(
                "Supported formats: PDF, DOCX, XLSX"
            )

            st.write("")

            uploaded_file = st.file_uploader(
                "Upload File",
                type=[
                    "pdf",
                    "docx",
                    "xlsx",
                    "xls"
                ],
                label_visibility="collapsed"
            )

            if uploaded_file:

                st.success(
                    f"Selected: {uploaded_file.name}"
                )

                if st.button(
                    "Analyze Report",
                    use_container_width=True
                ):

                    with st.spinner(
                        "Processing medical report..."
                    ):

                        try:

                            files = {
                                "file": (
                                    uploaded_file.name,
                                    uploaded_file.getvalue()
                                )
                            }

                            response = requests.post(
                                f"{API_BASE_URL}/upload",
                                files=files
                            )

                            if response.status_code != 200:

                                st.error(
                                    "Failed to process report."
                                )

                            else:

                                data = response.json()

                                st.session_state.session_id = (
                                    data["session_id"]
                                )

                                st.session_state.report_processed = True

                                st.rerun()

                        except Exception as e:

                            st.error(str(e))


# ===================================================
# CHAT INTERFACE
# ===================================================

else:

    top_left, top_right = st.columns([8,1])

    with top_left:

        st.markdown(
            """
            <div class="chat-header">
                <h2 style="margin:0; color:white;">
                    🩺 AI Health Assistant
                </h2>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption(
            "Ask questions about your uploaded medical report"
        )

    with top_right:

        st.write("")

        if st.button("New Chat"):

            st.session_state.session_id = None

            st.session_state.messages = []

            st.session_state.report_processed = False

            st.session_state.show_upload_modal = False

            st.rerun()


    # ===============================================
    # CHAT HISTORY
    # ===============================================

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])


    # ===============================================
    # CHAT INPUT
    # ===============================================

    user_question = st.chat_input(
        "Ask about your medical report..."
    )

    if user_question:

        st.session_state.messages.append({
            "role": "user",
            "content": user_question
        })

        with st.chat_message("user"):

            st.markdown(user_question)


        # ===========================================
        # ASSISTANT RESPONSE
        # ===========================================

        with st.chat_message("assistant"):

            with st.spinner("Analyzing report..."):

                try:

                    response = requests.post(
                        f"{API_BASE_URL}/chat",
                        json={
                            "question": user_question,
                            "session_id": (
                                st.session_state.session_id
                            )
                        }
                    )

                    if response.status_code != 200:

                        answer = (
                            "Failed to generate response."
                        )

                        sources = []

                    else:

                        data = response.json()

                        answer = data["response"]

                        sources = data.get(
                            "sources",
                            []
                        )

                except Exception as e:

                    answer = str(e)

                    sources = []


                st.markdown(answer)


                # ===================================
                # SOURCE CITATIONS
                # ===================================

                if sources:

                    st.write("")

                    st.markdown("#### Sources")

                    for source in sources:

                        st.markdown(
                            f"- {source}"
                        )


        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })