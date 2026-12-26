import json
import os
import re
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

import streamlit as st
from google import genai

# BUSINESS MINDSET KH - Gemini Khmer Script + Kiri TTS Bora Voice
APP_DIR = Path(__file__).parent
PROJECTS_DIR = APP_DIR / "projects"
AUDIO_DIR = PROJECTS_DIR / "audio"
PROJECTS_DIR.mkdir(exist_ok=True)
AUDIO_DIR.mkdir(exist_ok=True)

MODEL_NAME = "gemini-3.8-flash"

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
.block-container { max-width: 820px; padding: 1rem 0.9rem 3rem; }
h1,h2,h3 { color: #e7c56b !important; }
div[data-testid="stMetric"] { background:#171717; border:1px solid #3b321d; padding:12px; border-radius:14px; }
.stButton>button, .stDownloadButton>button { min-height:46px; width:100%; border-radius:12px; border:1px solid #c6a34d; background:#c6a34d; color:#111; font-weight:700; }
.stTextInput input, .stTextArea textarea, .stSelectbox div, .stNumberInput input { border-radius:10px !important; }
section[data-testid="stSidebar"] { background:#111; }
div[data-testid="stExpander"] { border:1px solid #393020; border-radius:12px; }
.small-note { color:#b8b1a1; font-size:.88rem; }
.brand { color:#e7c56b; letter-spacing:.08em; font-weight:800; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="brand">BUSINESS MINDSET KH</div>', unsafe_allow_html=True)
st.title("AI VIDEO STUDIO")
st.caption("Mobile-first workspace • Khmer business video production")

PAGES = ["Dashboard", "New project", "Project library", "Settings"]
with st.sidebar:
    st.markdown("### BUSINESS MINDSET KH")
    sidebar_page = st.radio("Menu", PAGES)
    st.caption("Designed for Android browser use.")
page = st.segmented_control("Navigation", options=PAGES, default="Dashboard", label_visibility="collapsed")
if page is None:
    page = sidebar_page or "Dashboard"


def get_secret(name):
    try:
        value = st.secrets.get(name, "")
    except Exception:
        value = ""
    return value or os.environ.get(name, "")


def get_gemini_api_key():
    return get_secret("GEMINI_API_KEY")


def get_kiri_api_key():
    return get_secret("KIRI_API_KEY")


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
        json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def audio_file_for(project_id):
    safe_id = "".join(c for c in str(project_id) if c.isalnum() or c in "-_")
    return AUDIO_DIR / f"{safe_id}_Bora.mp3"


def build_script_prompt(project):
    topic = project.get("topic", "Business topic")
    duration = int(project.get("duration_seconds", 90))
    scene_count = int(project.get("scenes", 7))
    notes = project.get("notes", "").strip()
    ratio = project.get("aspect_ratio", "9:16 Vertical")
    return f"""
You are an expert Khmer-language business educator, entrepreneurship researcher,
motivational storyteller, and cinematic short-form video scriptwriter.
Create a complete production-ready video package for BUSINESS MINDSET KH.
VIDEO DETAILS
- Topic: {topic}
- Total duration: {duration} seconds
- Number of scenes: exactly {scene_count}
- Format: {ratio}
- Spoken narration: natural, professional Khmer
- Audience: Cambodian entrepreneurs, small-business owners, startup founders,
  and people interested in business and personal development.
- Brand slogan: គិតឱ្យឆ្លាតវៃ បង្កើតអាជីវកម្មឱ្យរីកចម្រើន។
- Visual identity: premium cinematic, matte black, metallic gold, white.
REQUIREMENTS
1. Write natural, professional Khmer narration.
2. Give practical and realistic business education; do not invent statistics.
3. Use a compelling opening hook and memorable closing message.
4. Divide the video into exactly {scene_count} connected scenes.
5. Scene durations must add up to exactly {duration} seconds.
6. Every scene must include: scene number/timestamp, scene purpose,
   Khmer Voice-Over Narration:, On-Screen Text (Khmer):,
   Cinematic Visual Direction:, AI Image Prompt (English):,
   and AI Video Motion Prompt (English):.
7. Keep narration concise enough for the scene timing.
8. Include a final call to action for BUSINESS MINDSET KH.
9. Do not claim AI images, voice, or video clips have already been generated.
10. End with Production Notes.
Additional user instructions: {notes if notes else "None."}
Return clearly formatted Markdown. Do not introduce yourself.
"""


def generate_script(project):
    api_key = get_gemini_api_key()
    if not api_key:
        raise RuntimeError("រកមិនឃើញ GEMINI_API_KEY ក្នុង Streamlit Secrets។")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model=MODEL_NAME, contents=build_script_prompt(project))
    result = getattr(response, "text", None)
    if not result or not result.strip():
        raise RuntimeError("Gemini មិនបានផ្ញើ Script ត្រឡប់មកវិញទេ។")
    return result.strip()


def extract_voiceover(script):
    if not script:
        return ""
    pattern = re.compile(
        r"(?:Khmer\s+Voice[- ]Over\s+Narration|Voice[- ]Over\s+Narration)\s*[:：]\s*(.*?)"
        r"(?=\n\s*(?:[-*]\s*)?(?:On[- ]Screen\s+Text|Cinematic\s+Visual\s+Direction|"
        r"AI\s+Image\s+Prompt|AI\s+Video\s+Motion\s+Prompt|Scene\s+Purpose|"
        r"SCENE\s+\d+|Production\s+Notes)\s*[:：]|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    parts = []
    for match in pattern.finditer(script):
        section = re.sub(r"^\s*[-*]\s*", "", match.group(1).strip())
        if section:
            parts.append(section)
    return "\n\n".join(parts).strip()


def generate_bora_voice(text):
    api_key = get_kiri_api_key()
    if not api_key:
        raise RuntimeError("រកមិនឃើញ KIRI_API_KEY ក្នុង Streamlit Secrets។")
    narration = text.strip()
    if not narration:
        raise RuntimeError("សូមបញ្ចូលអត្ថបទសំឡេងជាភាសាខ្មែរ។")
    if len(narration) > 4096:
        raise RuntimeError("អត្ថបទលើស 4,096 តួអក្សរ។ សូមបំបែកជាផ្នែកខ្លីៗ។")
    payload = {
        "model": "kiritts",
        "input": narration,
        "voice": "Bora",
        "response_format": "mp3",
        "instructions": "Deep, smooth, confident male narration.",
        "speed": 1.0,
    }
    request = urllib.request.Request(
        "https://api.kiritts.com/v1/audio/speech",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            audio_data = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Kiri API Error {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"មិនអាចភ្ជាប់ទៅ Kiri TTS បានទេ៖ {error.reason}") from error
    if not audio_data:
        raise RuntimeError("Kiri API បានត្រឡប់ឯកសារសំឡេងទទេ។")
    return audio_data


# DASHBOARD
projects = load_projects()
if page == "Dashboard":
    st.subheader("Your production workspace")
    col1, col2 = st.columns(2)
    col1.metric("Saved projects", len(projects))
    col2.metric("Standard video", "90 sec")
    st.markdown("### Production workflow")
    for number, label, detail in [
        ("01", "Khmer script", "Generate Khmer business scripts with Google Gemini."),
        ("02", "Khmer voice", "Generate male Bora voice with Kiri TTS."),
        ("03", "AI video scenes", "Prepare cinematic prompts for each scene."),
        ("04", "Final MP4", "Download voice and prepare assets for video editing."),
    ]:
        with st.container(border=True):
            st.markdown(f"**{number} · {label}**")
            st.caption(detail)
    if get_gemini_api_key():
        st.success("Gemini API key detected.")
    else:
        st.warning("Gemini API key not detected. Check Settings → Secrets.")
    if get_kiri_api_key():
        st.success("Kiri API key detected.")
    else:
        st.warning("Kiri API key not detected. Check Settings → Secrets.")

# NEW PROJECT
elif page == "New project":
    st.subheader("Create a video project")
    with st.form("new_project_form", clear_on_submit=False):
        topic = st.text_input("Business video topic", placeholder="e.g. The Secret of Successful Marketing")
        duration = st.selectbox("Video duration", [90, 60, 45, 30], index=0, format_func=lambda v: f"{v} seconds")
        scenes = st.selectbox("Number of scenes", [7, 5, 4, 3], index=0)
        ratio = st.selectbox("Video format", ["9:16 Vertical", "16:9 Landscape", "1:1 Square"])
        notes = st.text_area("Extra instructions (optional)", placeholder="Add key ideas or examples...")
        submitted = st.form_submit_button("Save project")
    if submitted:
        if not topic.strip():
            st.error("សូមបញ្ចូលប្រធានបទវីដេអូជាមុនសិន។")
        else:
            now = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            project = {
                "id": now, "topic": topic.strip(), "duration_seconds": duration,
                "scenes": scenes, "aspect_ratio": ratio, "language": "Khmer",
                "notes": notes.strip(), "status": "Draft", "script": "",
                "voice_text": "", "voice_status": "Not generated",
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            save_project(project)
            st.success("Project saved successfully.")
            st.info("បើក Project library ដើម្បីបង្កើត Script ជាមួយ Gemini។")

# PROJECT LIBRARY
elif page == "Project library":
    st.subheader("Project library")
    projects = load_projects()
    if not projects:
        st.info("មិនទាន់មាន Project ទេ។ សូមបង្កើត Project ថ្មីជាមុន។")
    for project in projects:
        project_id = project.get("id", "unknown")
        with st.expander(f"{project.get('topic', 'Untitled')} · {project.get('status', 'Draft')}"):
            st.caption(
                f"{project.get('duration_seconds', 90)} sec · "
                f"{project.get('scenes', 7)} scenes · "
                f"{project.get('aspect_ratio', '9:16 Vertical')}"
            )
            st.write(project.get("notes") or "No extra instructions.")
            if st.button("Generate Khmer script with Gemini", key=f"generate_{project_id}"):
                try:
                    with st.spinner("Gemini កំពុងសរសេរ Script ជាភាសាខ្មែរ..."):
                        project["script"] = generate_script(project)
                    project["status"] = "Script generated"
                    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
                    save_project(project)
                    st.success("Khmer script generated successfully.")
                    st.rerun()
                except Exception as error:
                    st.error(f"មិនអាចបង្កើត Script បានទេ៖ {error}")

            if project.get("script"):
                st.markdown("### Generated Khmer Script")
                st.markdown(project["script"])
                edited_script = st.text_area(
                    "Edit script / production notes", value=project.get("script", ""),
                    key=f"script_{project_id}", height=280,
                )
                if st.button("Save script edits", key=f"save_script_{project_id}"):
                    project["script"] = edited_script
                    save_project(project)
                    st.success("Script edits saved.")

                st.divider()
                st.markdown("### Khmer Voice Studio")
                st.caption("Kiri TTS · Bora Male Voice · MP3")
                default_voice_text = project.get("voice_text", "") or extract_voiceover(project.get("script", ""))
                voice_text = st.text_area(
                    "Khmer Voice-Over Text", value=default_voice_text,
                    key=f"voice_text_{project_id}", height=240,
                    help="អាចកែសម្រួលអត្ថបទសំឡេងមុនពេលបង្កើតបាន។",
                )
                if st.button("Generate Bora Voice", key=f"bora_{project_id}"):
                    try:
                        with st.spinner("Kiri កំពុងបង្កើតសំឡេង Bora..."):
                            audio_data = generate_bora_voice(voice_text)
                        audio_path = audio_file_for(project_id)
                        audio_path.write_bytes(audio_data)
                        project["voice_text"] = voice_text
                        project["voice_status"] = "Generated"
                        project["audio_file"] = str(audio_path.relative_to(APP_DIR))
                        project["updated_at"] = datetime.now().isoformat(timespec="seconds")
                        save_project(project)
                        st.success("សំឡេង Bora ត្រូវបានបង្កើតរួចរាល់!")
                        st.rerun()
                    except Exception as error:
                        st.error(f"មិនអាចបង្កើតសំឡេងបានទេ៖ {error}")

                audio_path = audio_file_for(project_id)
                if audio_path.exists():
                    audio_data = audio_path.read_bytes()
                    st.markdown("**Bora Voice Preview**")
                    st.audio(audio_data, format="audio/mp3")
                    st.download_button(
                        "Download Bora Voice MP3", data=audio_data,
                        file_name=f"Bora_{project_id}.mp3", mime="audio/mpeg",
                        key=f"download_bora_{project_id}",
                    )
                else:
                    st.info("មិនទាន់មានសំឡេង MP3 ទេ។ ចុច Generate Bora Voice ដើម្បីបង្កើត។")
            else:
                st.info("មិនទាន់មាន Script ទេ។ សូមចុច Generate Khmer script with Gemini។")

            st.download_button(
                "Download project JSON",
                data=json.dumps(project, ensure_ascii=False, indent=2),
                file_name=f"business_mindset_project_{project_id}.json",
                mime="application/json", key=f"download_project_{project_id}",
            )

# SETTINGS
elif page == "Settings":
    st.subheader("Studio settings")
    st.markdown("**Brand:** BUSINESS MINDSET KH")
    st.markdown("**Slogan:** គិតឱ្យឆ្លាតវៃ បង្កើតអាជីវកម្មឱ្យរីកចម្រើន។")
    st.markdown("**Colors:** Matte Black · Metallic Gold · White · Dark Charcoal")
    st.markdown("**Default format:** 90 seconds · 7 scenes · 9:16 · Khmer")
    st.divider()
    st.markdown("### API connection status")
    if get_gemini_api_key():
        st.success("Google Gemini API key detected.")
    else:
        st.error("GEMINI_API_KEY not detected in Streamlit Secrets.")
    if get_kiri_api_key():
        st.success("Kiri TTS API key detected.")
    else:
        st.error("KIRI_API_KEY not detected in Streamlit Secrets.")
    st.caption(f"Gemini model: {MODEL_NAME}")
    st.caption("Kiri TTS voice: Bora")
    st.warning("កុំបង្ហោះ API Keys ទៅ GitHub ឬដាក់ក្នុង Project Notes។ រក្សាទុក Keys នៅក្នុង Streamlit Secrets តែប៉ុណ្ណោះ។")

st.divider()
st.markdown(
    '<p class="small-note">Business Mindset KH • Gemini Khmer Script Generator • Kiri TTS Bora Voice</p>',
    unsafe_allow_html=True,
)
