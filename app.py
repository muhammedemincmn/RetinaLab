"""RetinaLab yerel uygulaması."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from retinalab.dashboard import main  # noqa: E402

st.set_page_config(page_title="RetinaLab", page_icon=":material/visibility:", layout="wide")
main()
