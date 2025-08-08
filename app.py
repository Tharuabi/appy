# app.py
import streamlit as st
import requests

st.set_page_config(page_title="LLM Query System", layout="wide")

# Fixed endpoint path to match backend
API_RUN = "http://localhost:8000/api/v1/hackrx/run"
API_UPLOAD = "http://localhost:8000/upload"
API_UPLOAD_MULTIPLE = "http://localhost:8000/upload-multiple"

# Session state
if "doc_source_type" not in st.session_state:
    st.session_state.doc_source_type = None
if "doc_ref" not in st.session_state:
    st.session_state.doc_ref = ""   # contains document_id or URL
if "questions" not in st.session_state:
    st.session_state.questions = []
if "answers" not in st.session_state:
    st.session_state.answers = []

# Sidebar - Document Handler
st.sidebar.title("📎 Document Handler")
st.sidebar.subheader("Upload or Link Document")
doc_source = st.sidebar.radio(
    "Select input method:",
    ["📤 Upload File", "📂 Upload Multiple Files", "🌐 Document URL"]
)

if doc_source == "📤 Upload File":
    uploaded_file = st.sidebar.file_uploader(
        "Upload a single PDF/XLSX/XLS",
        type=["pdf", "xlsx", "xls"],
        accept_multiple_files=False
    )
    if uploaded_file and st.sidebar.button("📄 Process Uploaded File"):
        with st.spinner("Uploading and processing file..."):
            try:
                files_data = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                resp = requests.post(API_UPLOAD, files=files_data, timeout=300)
                if resp.status_code == 200:
                    body = resp.json()
                    doc_id = body.get("document_id")
                    if doc_id:
                        st.session_state.doc_ref = doc_id
                        st.session_state.doc_source_type = "upload"
                        st.success(f"✅ File processed! ID: {doc_id}")
                    else:
                        st.error(f"Upload succeeded but no document_id returned: {body}")
                else:
                    st.error(f"Upload failed ({resp.status_code}): {resp.text}")
            except Exception as e:
                st.error(f"Single upload error: {str(e)}")

if doc_source == "📂 Upload Multiple Files":
    uploaded_files = st.sidebar.file_uploader(
        "Upload multiple PDFs/XLSX/XLS",
        type=["pdf", "xlsx", "xls"],
        accept_multiple_files=True
    )
    if uploaded_files and st.sidebar.button("📄 Process Uploaded Files"):
        with st.spinner("Uploading and processing multiple documents..."):
            try:
                files_data = [
                    ("files", (f.name, f.getvalue(), f.type))
                    for f in uploaded_files
                ]
                resp = requests.post(API_UPLOAD_MULTIPLE, files=files_data, timeout=300)
                if resp.status_code == 200:
                    body = resp.json()
                    doc_id = body.get("document_id")
                    if doc_id:
                        st.session_state.doc_ref = doc_id
                        st.session_state.doc_source_type = "upload"
                        st.success(f"✅ Multiple documents processed! ID: {doc_id}")
                    else:
                        st.error(f"Upload succeeded but no document_id returned: {body}")
                else:
                    st.error(f"Upload failed ({resp.status_code}): {resp.text}")
            except Exception as e:
                st.error(f"Multiple upload error: {str(e)}")

elif doc_source == "🌐 Document URL":
    input_url = st.sidebar.text_input("Enter document PDF URL")
    if st.sidebar.button("🔗 Use Document URL"):
        if not input_url or not input_url.startswith("http"):
            st.error("❌ Please enter a valid URL starting with http/https.")
        else:
            st.session_state.doc_ref = input_url
            st.session_state.doc_source_type = "url"
            st.success("✅ Document URL set successfully!")

# Main UI
st.title("🔍 LLM-Powered Query Retrieval System")
question_input = st.text_area(
    "Enter one or more questions (one per line):",
    """What is the grace period for premium payment?
What is the waiting period for pre-existing diseases?
Does this policy cover maternity expenses?""",
    height=180
)

if st.button("🚀 Submit Questions"):
    st.session_state.questions = [q.strip() for q in question_input.splitlines() if q.strip()]
    if not st.session_state.questions:
        st.error("❗ Please enter at least one question.")
    elif not st.session_state.doc_ref:
        st.error("📎 Please upload a document or enter a URL first.")
    else:
        payload = {
            "document_id": st.session_state.doc_ref if st.session_state.doc_source_type == "upload" else None,
            "document_url": st.session_state.doc_ref if st.session_state.doc_source_type == "url" else None,
            "questions": st.session_state.questions
        }
        try:
            resp = requests.post(API_RUN, json=payload, timeout=180)
            if resp.status_code == 200:
                st.session_state.answers = resp.json().get("answers", [])
                st.success("✅ Answers generated successfully!")
            else:
                try:
                    st.error(f"API Error ({resp.status_code}): {resp.json()}")
                except Exception:
                    st.error(f"API Error ({resp.status_code}): {resp.text}")
        except Exception as e:
            st.error(f"Request error: {e}")

# Display results
if st.session_state.answers:
    st.markdown("---")
    st.subheader("📋 Answers")
    for i, ans in enumerate(st.session_state.answers):
        q = st.session_state.questions[i] if i < len(st.session_state.questions) else "(question)"
        st.markdown(f"### ❓ {q}")
        st.success(ans)
        st.markdown("---")

# Footer
st.markdown("""
---
📘 Powered by FastAPI + FAISS + Groq | Developed 2025
""")