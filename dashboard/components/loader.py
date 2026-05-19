import streamlit as st
import os

def inject_css():
    css_path = os.path.join(os.path.dirname(__file__), "styles.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def inject_login_css():
    css_path = os.path.join(os.path.dirname(__file__), "login_styles.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def html(content: str):
    """Render raw HTML without Markdown processing.

    Uses st.html() (Streamlit ≥ 1.35) which bypasses the Markdown parser
    entirely — no risk of blank lines terminating an HTML block and causing
    subsequent markup to appear as a code block.
    Falls back to st.markdown() with blank-line collapsing for older builds.
    """
    if hasattr(st, "html"):
        st.html(content)
    else:
        import re
        # Collapse whitespace-only lines so the Markdown parser never sees a
        # blank line inside an HTML block (blank lines end HTML blocks per spec).
        content = re.sub(r"\n[ \t]*\n", "\n", content)
        st.markdown(content, unsafe_allow_html=True)
