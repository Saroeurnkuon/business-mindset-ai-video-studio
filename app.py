import json
from pathlib import Path
from datetime import datetime
import streamlit as st

APP_DIR = Path(__file__).parent
PROJECTS_DIR = APP_DIR / "projects"
PROJECTS_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Business Mindset AI Video Studio",
    page_icon="🎬",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #090909; color: #f5f2eb; }
.block-container { max-width: 760px; padding: 1rem 0.85rem 3rem; }
h1,h2,h3 { color: #e7c56b !important; }
div[data-testid="stMetric"] {
  background: #171717; border: 1px solid #3b321d;
  padding: 12px; border-radius: 14px;
}
.stButton>button, .stDownloadButton>button {
  min-height: 48px; width: 100%; border-radius: 12px;
  border: 1px solid #c6a34d; background: #c6a34d; color: #111;
  font-weight: 700;
}
.stTextInput input, .stTextArea textarea, .stSelectbox div,
.stNumberInput input { border-radius: 10px !important; }
section[data-testid="stSidebar"] { background: #111; }
div[data-testid="stExpander"] { border: 1px solid #393020; border-radius: 12px; }
.small-note { color:#b8b1a1; font-size: .88rem; }
.brand { color:#e7c56b; letter-spacing: .08em; font-weight:800; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="brand">BUSINESS MINDSET KH</div>', unsafe_allow_html=True)
st.title("AI VIDEO STUDIO")
st.caption("Mobile-first workspace • 90-second business videos")

with st.sidebar:
    st.markdown("### BUSINESS MINDSET KH")
    page = st.radio("Menu", ["Dashboard", "New project", "Project library", "Settings"])
    st.caption("Designed for Android browser use.")

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"
# Sidebar radio is retained for desktop; mobile navigation below is the main control.
page = st.segmented_control(
    "Navigation",
    options=["Dashboard", "New project", "Project library", "Settings"],
    default="Dashboard",
    label_visibility="collapsed",
)
if page is None:
    page = "Dashboard"

def load_projects():
    items = []
    for f in sorted(PROJECTS_DIR.glob("*.json"), reverse=True):
        try:
            items.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            pass
    return items

def save_project(project):
    safe = "".join(c for c in project["id"] if c.isalnum() or c in "-_")
    (PROJECTS_DIR / f"{safe}.json").write_text(
        json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8"
    )

projects = load_projects()

if page == "Dashboard":
    st.subheader("Your production workspace")
    c1, c2 = st.columns(2)
    c1.metric("Saved projects", len(projects))
    c2.metric("Standard video", "90 sec")
    st.markdown("### Production workflow")
    for n, label, detail in [
        ("01", "Khmer script", "Create a 7-scene script from one topic."),
        ("02", "Khmer voice", "Connect a Khmer text-to-speech provider."),
        ("03", "AI video scenes", "Generate cinematic clips for each scene."),
        ("04", "Final MP4", "Combine voice, clips, music, subtitles and logo."),
    ]:
        with st.container(border=True):
            st.markdown(f"**{n} · {label}**")
            st.caption(detail)
    st.info("Phase 1 creates and saves projects. AI generation and MP4 export will be connected in later phases.")

elif page == "New project":
    st.subheader("Create a video project")
    with st.form("new_project", clear_on_submit=False):
        topic = st.text_input("Business video topic", placeholder="e.g. The Secret of Successful Marketing")
        duration = st.selectbox("Video duration", [90, 60, 45, 30], index=0, format_func=lambda x: f"{x} seconds")
        scenes = st.selectbox("Number of scenes", [7, 5, 4, 3], index=0)
        ratio = st.selectbox("Video format", ["9:16 Vertical", "16:9 Landscape", "1:1 Square"])
        language = st.selectbox("Narration language", ["Khmer"])
        notes = st.text_area("Extra instructions (optional)", placeholder="Add key ideas or examples...")
        submitted = st.form_submit_button("Save project")
    if submitted:
        if not topic.strip():
            st.error("Please enter a topic first.")
        else:
            now = datetime.now().strftime("%Y%m%d-%H%M%S")
            project = {
                "id": now,
                "topic": topic.strip(),
                "duration_seconds": duration,
                "scenes": scenes,
                "aspect_ratio": ratio,
                "language": language,
                "notes": notes.strip(),
                "status": "Draft",
                "script": "",
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            save_project(project)
            st.success("Project saved successfully.")
            st.json({"topic": project["topic"], "scenes": scenes, "duration": duration})

elif page == "Project library":
    st.subheader("Project library")
    projects = load_projects()
    if not projects:
        st.info("No projects yet. Create your first project.")
    for p in projects:
        with st.expander(f"{p.get('topic','Untitled')} · {p.get('status','Draft')}"):
            st.caption(f"{p.get('duration_seconds',90)} sec · {p.get('scenes',7)} scenes · {p.get('aspect_ratio','9:16 Vertical')}")
            st.write(p.get("notes") or "No extra instructions.")
            edited_script = st.text_area("Script / production notes", value=p.get("script",""), key=f"script_{p['id']}", height=150)
            if st.button("Save notes", key=f"save_{p['id']}"):
                p["script"] = edited_script
                save_project(p)
                st.success("Saved.")
            st.download_button(
                "Download project JSON",
                data=json.dumps(p, ensure_ascii=False, indent=2),
                file_name=f"business_mindset_project_{p['id']}.json",
                mime="application/json",
                key=f"download_{p['id']}",
            )

else:
    st.subheader("Studio settings")
    st.markdown("**Brand:** BUSINESS MINDSET KH")
    st.markdown("**Slogan:** គិតឱ្យឆ្លាតវៃ បង្កើតអាជីវកម្មឱ្យរីកចម្រើន។")
    st.markdown("**Colors:** Matte Black · Metallic Gold · White · Dark Charcoal")
    st.markdown("**Default format:** 90 seconds · 7 scenes · 9:16 · Khmer")
    st.warning("Do not paste API keys into project notes or public code. We will configure secrets securely during the API integration phase.")

st.divider()
st.markdown('<p class="small-note">Phase 1 • Mobile-ready project workspace • AI services not connected yet</p>', unsafe_allow_html=True)
