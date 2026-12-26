import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime
import streamlit as st
from google import genai

APP_DIR = Path(__file__).parent
PROJECTS_DIR = APP_DIR / "projects"
PROJECTS_DIR.mkdir(exist_ok=True)

MODEL_NAME = "gemini-3.5-flash-lite"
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

PAGES = ["Dashboard", "New project", "Project library", "Settings"]
with st.sidebar:
    st.markdown("### BUSINESS MINDSET KH")
    sidebar_page = st.radio("Menu", PAGES)
    st.caption("Designed for Android browser use.")

page = st.segmented_control(
    "Navigation",
    options=PAGES,
    default="Dashboard",
    label_visibility="collapsed",
)
if page is None:
    page = "Dashboard"


def load_projects():
    items = []
    for file_path in sorted(PROJECTS_DIR.glob("*.json"), reverse=True):
        try:
            items.append(json.loads(file_path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return items


def save_project(project):
    safe_id = "".join(c for c in str(project["id"]) if c.isalnum() or c in "-_")
    (PROJECTS_DIR / f"{safe_id}.json").write_text(
        json.dumps(project, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_api_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    return key or os.environ.get("GEMINI_API_KEY", "")

def get_kiri_api_key():
    try:
        key = st.secrets.get("KIRI_API_KEY", "")
    except Exception:
        key = ""
    return key or os.environ.get("KIRI_API_KEY", "")


def generate_bora_voice(text):
    api_key = get_kiri_api_key()

    if not api_key:
        raise RuntimeError("KIRI_API_KEY not found.")

    text = text.strip()

    if not text:
        raise RuntimeError("Please enter Khmer narration.")

    if len(text) > 4096:
        raise RuntimeError("Text exceeds 4096 characters.")

    payload = {
        "model": "kiritts",
        "input": text,
        "voice": "Bora",
        "response_format": "mp3",
        "instructions": "Deep, smooth, confident male narration.",
        "speed": 1.0
    }

    request = urllib.request.Request(
        "https://api.kiritts.com/v1/audio/speech",
        data=json.dumps(
            payload, ensure_ascii=False
        ).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Kiri API Error {error.code}: {detail}")


def build_script_prompt(project):
    topic = project.get("topic", "Business topic")
    duration = int(project.get("duration_seconds", 90))
    scene_count = int(project.get("scenes", 7))
    notes = project.get("notes", "").strip()
    ratio = project.get("aspect_ratio", "9:16 Vertical")

    prompt = f"""
You are an expert Khmer-language business educator, entrepreneurship researcher,
motivational storyteller, and cinematic short-form video scriptwriter.

Create a complete production-ready video package for the channel BUSINESS MINDSET KH.

VIDEO DETAILS
- Topic: {topic}
- Total duration: {duration} seconds
- Number of scenes: exactly {scene_count}
- Format: {ratio}
- Spoken narration language: natural, professional Khmer
- Audience: Cambodian entrepreneurs, small-business owners, startup founders,
  and people interested in business and personal development.
- Brand slogan: គិតឱ្យឆ្លាតវៃ បង្កើតអាជីវកម្មឱ្យរីកចម្រើន។
- Visual identity: premium cinematic, matte black, metallic gold, white,
  realistic business environments, polished professional look.

REQUIREMENTS
1. Write in natural Khmer. Keep proper nouns and standard technical terms in English
   only when that is clearer.
2. Give practical, realistic business education. Do not invent statistics,
   quotations, or claims about real people.
3. Use a compelling opening hook and a memorable closing message.
4. Divide the video into exactly {scene_count} connected scenes.
5. The scene durations must add up to exactly {duration} seconds.
6. Each scene must include:
   - Scene number and timestamp range
   - Scene purpose
   - Khmer voice-over narration
   - Short on-screen text (Khmer)
   - Cinematic visual direction
   - AI image prompt in English
   - AI video motion prompt in English
7. Keep the narration concise enough to fit the scene timing when spoken naturally.
8. Include a final call to action appropriate for Business Mindset KH.
9. Do not claim that AI images, voice, or video clips have already been generated.
10. End with a short section titled "Production Notes" with practical editing advice.

Additional user instructions:
{notes if notes else "None."}

Return the result in clearly formatted Markdown. Do not add an introduction about yourself.
"""
    return prompt


def generate_script(project):
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "Gemini API Key មិនទាន់ត្រូវបានកំណត់ក្នុង Streamlit Secrets។ "
            "សូមពិនិត្យ Settings → Secrets។"
        )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=build_script_prompt(project),
    )
    text = getattr(response, "text", None)
    if not text or not text.strip():
        raise RuntimeError("Gemini មិនបានផ្ញើអត្ថបទត្រឡប់មកវិញទេ។ សូមសាកល្បងម្ដងទៀត។")
    return text.strip()


projects = load_projects()

if page == "Dashboard":
    st.subheader("Your production workspace")
    col1, col2 = st.columns(2)
    col1.metric("Saved projects", len(projects))
    col2.metric("Standard video", "90 sec")
    st.markdown("### Production workflow")
    for number, label, detail in [
        ("01", "Khmer script", "Generate a Khmer business script with Google Gemini."),
        ("02", "Khmer voice", "Connect a Khmer text-to-speech provider in a later phase."),
        ("03", "AI video scenes", "Generate cinematic clips in a later phase."),
        ("04", "Final MP4", "Combine voice, clips, music, subtitles and logo in a later phase."),
    ]:
        with st.container(border=True):
            st.markdown(f"**{number} · {label}**")
            st.caption(detail)
    st.success("Phase 2: Google Gemini Khmer Script Generator is ready to use.")
    st.info("Phase 2 generates and saves scripts. Khmer voice generation, AI video generation and MP4 export are later phases.")

elif page == "New project":
    st.subheader("Create a video project")
    with st.form("new_project", clear_on_submit=False):
        topic = st.text_input(
            "Business video topic",
            placeholder="e.g. The Secret of Successful Marketing",
        )
        duration = st.selectbox(
            "Video duration",
            [90, 60, 45, 30],
            index=0,
            format_func=lambda value: f"{value} seconds",
        )
        scenes = st.selectbox("Number of scenes", [7, 5, 4, 3], index=0)
        ratio = st.selectbox(
            "Video format",
            ["9:16 Vertical", "16:9 Landscape", "1:1 Square"],
        )
        language = st.selectbox("Narration language", ["Khmer"])
        notes = st.text_area(
            "Extra instructions (optional)",
            placeholder="Add key ideas or examples...",
        )
        submitted = st.form_submit_button("Save project")

    if submitted:
        if not topic.strip():
            st.error("Please enter a topic first.")
        else:
            now = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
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
            st.info("Open Project library to generate the Khmer script with Gemini.")

elif page == "Project library":
    st.subheader("Project library")
    projects = load_projects()
    if not projects:
        st.info("No projects yet. Create your first project.")

    for project in projects:
        project_id = project.get("id", "unknown")
        with st.expander(
            f"{project.get('topic', 'Untitled')} · {project.get('status', 'Draft')}"
        ):
            st.caption(
                f"{project.get('duration_seconds', 90)} sec · "
                f"{project.get('scenes', 7)} scenes · "
                f"{project.get('aspect_ratio', '9:16 Vertical')}"
            )
            st.write(project.get("notes") or "No extra instructions.")

            if st.button("Generate Khmer script with Gemini", key=f"generate_{project_id}"):
                try:
                    with st.spinner("Gemini កំពុងសរសេរ Script ជាភាសាខ្មែរ..."):
                        generated = generate_script(project)
                    project["script"] = generated
                    project["status"] = "Script generated"
                    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
                    save_project(project)
                    st.success("Khmer script generated and saved successfully.")
                    st.rerun()
                except Exception as error:
                    st.error(f"មិនអាចបង្កើត Script បានទេ៖ {error}")

            if project.get("script"):
                st.markdown("### Generated Khmer Script")
                st.markdown(project["script"])
                edited_script = st.text_area(
                    "Edit script / production notes",
                    value=project.get("script", ""),
                    key=f"script_{project_id}",
                    height=260,
                )
                if st.button("Save script edits", key=f"save_{project_id}"):
                    project["script"] = edited_script
                    save_project(project)
                    st.success("Script edits saved.")
            else:
                st.info("No script generated yet. Tap the Gemini button above.")

            st.download_button(
                "Download project JSON",
                data=json.dumps(project, ensure_ascii=False, indent=2),
                file_name=f"business_mindset_project_{project_id}.json",
                mime="application/json",
                key=f"download_{project_id}",
            )

elif page == "Settings":
    st.subheader("Studio settings")
    st.markdown("**Brand:** BUSINESS MINDSET KH")
    st.markdown("**Slogan:** គិតឱ្យឆ្លាតវៃ បង្កើតអាជីវកម្មឱ្យរីកចម្រើន។")
    st.markdown("**Colors:** Matte Black · Metallic Gold · White · Dark Charcoal")
    st.markdown("**Default format:** 90 seconds · 7 scenes · 9:16 · Khmer")
    if get_api_key():
        st.success("Gemini API Key detected in Streamlit Secrets.")
    else:
        st.error("Gemini API Key not detected. Add GEMINI_API_KEY in Streamlit app Secrets.")
    st.caption(f"Text generation model: {MODEL_NAME}")
    st.warning("Never share your API key or add it to GitHub code, project notes, or screenshots.")

st.divider()
st.markdown(
    '<p class="small-note">Phase 2 • Gemini Khmer Script Generator • '
    'Voice, AI video and MP4 export are planned for later phases.</p>',
    unsafe_allow_html=True,
)
