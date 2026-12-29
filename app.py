import json
import os
import re
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

import streamlit as st
from google import genai

# ============================================================
# BUSINESS MINDSET KH — AI VIDEO STUDIO (PHASE 2)
# Gemini Khmer Script + automatic Voice Studio sync + Kiri Bora
# ============================================================

APP_DIR = Path(__file__).parent
PROJECTS_DIR = APP_DIR / "projects"
AUDIO_DIR = PROJECTS_DIR / "audio"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Gemini 3.8 Flash is the current model configured for this app.
MODEL_NAME = "gemini-3.8-flash"
KIRI_SPEECH_URL = "https://api.kiritts.com/v1/audio/speech"
KIRI_VOICE = "Bora"
MAX_KIRI_CHARS = 4096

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
st.caption("Mobile-first workspace • Gemini Khmer Script • Kiri Bora Voice")

PAGES = ["Dashboard", "New project", "Project library", "Settings"]
with st.sidebar:
    st.markdown("### BUSINESS MINDSET KH")
    sidebar_page = st.radio("Menu", PAGES)
    st.caption("Designed for Android browser use.")
page = st.segmented_control(
    "Navigation", options=PAGES, default="Dashboard", label_visibility="collapsed"
)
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


def safe_project_id(project_id):
    return "".join(c for c in str(project_id) if c.isalnum() or c in "-_")


def save_project(project):
    safe_id = safe_project_id(project["id"])
    (PROJECTS_DIR / f"{safe_id}.json").write_text(
        json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def audio_file_for(project_id):
    return AUDIO_DIR / f"{safe_project_id(project_id)}_Bora.mp3"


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
6. Every scene must include these clearly labeled fields:
   - Scene number and timestamp
   - Scene Purpose
   - Khmer Voice-Over Narration:
   - On-Screen Text (Khmer):
   - Cinematic Visual Direction:
   - AI Image Prompt (English):
   - AI Video Motion Prompt (English):
7. IMPORTANT: Put the spoken Khmer narration immediately after the exact label
   "Khmer Voice-Over Narration:". Do not put image/video directions inside it.
8. Keep narration concise enough for the scene timing.
9. Include a final call to action for BUSINESS MINDSET KH.
10. Do not claim AI images, voice, or video clips have already been generated.
11. End with Production Notes.
Additional user instructions: {notes if notes else "None."}
Return clearly formatted Markdown. Do not introduce yourself.
"""


def generate_script(project):
    api_key = get_gemini_api_key()
    if not api_key:
        raise RuntimeError("រកមិនឃើញ GEMINI_API_KEY ក្នុង Streamlit Secrets។")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=build_script_prompt(project),
    )
    result = getattr(response, "text", None)
    if not result or not result.strip():
        raise RuntimeError("Gemini មិនបានផ្ញើ Script ត្រឡប់មកវិញទេ។")
    return result.strip()


def clean_narration_text(value):
    """Remove Markdown list markers and formatting from extracted narration."""
    lines = []
    for line in value.splitlines():
        line = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", line)
        line = line.replace("**", "").replace("__", "")
        line = line.strip()
        if line:
            lines.append(line)
    return "\n".join(lines).strip()


def extract_voiceover(script):
    """Extract only Khmer spoken narration from all scenes, not visual prompts."""
    if not script:
        return ""

    text = script.replace("\r\n", "\n").replace("\r", "\n")
    # Allow Markdown bold around the label and optional language notes.
    label = (
        r"(?:Khmer\s+)?Voice\s*[- ]?\s*Over\s+Narration"
        r"(?:\s*\([^\n)]*\))?"
    )
    stop_labels = (
        r"On\s*[- ]?\s*Screen\s+Text|Cinematic\s+Visual\s+Direction|"
        r"AI\s+Image\s+Prompt|AI\s+Video\s+Motion\s+Prompt|"
        r"Scene\s+Purpose|Production\s+Notes|SCENE\s+\d+"
    )
    pattern = re.compile(
        r"(?:^|\n)\s*(?:[-*•]\s*)?(?:\*\*)?\s*" + label +
        r"\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.*?)"
        r"(?=\n\s*(?:[-*•]\s*)?(?:\*\*)?\s*(?:" + stop_labels +
        r")|\n\s*#{1,4}\s*SCENE\s+\d+|\Z)",
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )

    parts = []
    for match in pattern.finditer(text):
        section = clean_narration_text(match.group(1))
        if section:
            parts.append(section)

    # A fallback for scripts where the label and narration share one Markdown line.
    if not parts:
        fallback = re.compile(
            r"(?:\*\*)?" + label + r"(?:\*\*)?\s*[:：]\s*(.+?)(?=\n\s*(?:[-*•]\s*)?(?:\*\*)?(?:" + stop_labels + r")|\Z)",
            re.IGNORECASE | re.DOTALL,
        )
        for match in fallback.finditer(text):
            section = clean_narration_text(match.group(1))
            if section:
                parts.append(section)

    # Remove accidental duplicates while preserving scene order.
    unique_parts = []
    for part in parts:
        if not unique_parts or part != unique_parts[-1]:
            unique_parts.append(part)
    return "\n\n".join(unique_parts).strip()


def generate_bora_voice(text):
    api_key = get_kiri_api_key()
    if not api_key:
        raise RuntimeError("រកមិនឃើញ KIRI_API_KEY ក្នុង Streamlit Secrets។")
    narration = text.strip()
    if not narration:
        raise RuntimeError("សូមបញ្ចូលអត្ថបទសំឡេងជាភាសាខ្មែរជាមុនសិន។")
    if len(narration) > MAX_KIRI_CHARS:
        raise RuntimeError(
            f"អត្ថបទមាន {len(narration):,} តួអក្សរ។ Kiri TTS អនុញ្ញាតអតិបរមា "
            f"{MAX_KIRI_CHARS:,} តួអក្សរក្នុងមួយសំណើ។ សូមកាត់អត្ថបទឱ្យខ្លីជាងនេះ។"
        )

    payload = {
        "model": "kiritts",
        "input": narration,
        "voice": KIRI_VOICE,
        "response_format": "mp3",
        "instructions": "Deep, smooth, confident male narration.",
        "speed": 1.0,
    }
    request = urllib.request.Request(
        KIRI_SPEECH_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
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


def sync_voice_text_from_script(project, project_id):
    extracted = extract_voiceover(project.get("script", ""))
    if not extracted:
        raise RuntimeError(
            "រកមិនឃើញផ្នែក Khmer Voice-Over Narration ក្នុង Script ទេ។ "
            "សូមពិនិត្យថា Script មានស្លាកនេះនៅគ្រប់ឈុត។"
        )
    project["voice_text"] = extracted
    project["voice_sync_status"] = "Synced from Khmer script"
    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_project(project)
    st.session_state[f"voice_text_{project_id}"] = extracted
    return extracted


# ============================================================
# DASHBOARD
# ============================================================
projects = load_projects()
if page == "Dashboard":
    st.subheader("Your production workspace")
    col1, col2 = st.columns(2)
    col1.metric("Saved projects", len(projects))
    col2.metric("Standard video", "90 sec")
    st.markdown("### Production workflow")
    for number, label, detail in [
        ("01", "Khmer script", "Generate Khmer business scripts with Google Gemini."),
        ("02", "Khmer voice", "Automatically transfer narration into Voice Studio and generate Bora voice."),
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
        st.success("Kiri TTS API key detected.")
    else:
        st.warning("Kiri TTS API key not detected. Check Settings → Secrets.")

# ============================================================
# NEW PROJECT
# ============================================================
elif page == "New project":
    st.subheader("Create a video project")
    with st.form("new_project_form", clear_on_submit=False):
        topic = st.text_input(
            "Business video topic",
            placeholder="e.g. The Secret of Successful Marketing",
        )
        duration = st.selectbox(
            "Video duration", [90, 60, 45, 30], index=0,
            format_func=lambda v: f"{v} seconds",
        )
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
                "id": now,
                "topic": topic.strip(),
                "duration_seconds": duration,
                "scenes": scenes,
                "aspect_ratio": ratio,
                "language": "Khmer",
                "notes": notes.strip(),
                "status": "Draft",
                "script": "",
                "voice_text": "",
                "voice_status": "Not generated",
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            save_project(project)
            st.success("Project saved successfully.")
            st.info("បើក Project library ដើម្បីបង្កើត Script ជាមួយ Gemini។")

# ============================================================
# PROJECT LIBRARY + KHMER VOICE STUDIO
# ============================================================
elif page == "Project library":
    st.subheader("Project library")
    projects = load_projects()
    if not projects:
        st.info("មិនទាន់មាន Project ទេ។ សូមបង្កើត Project ថ្មីជាមុន។")

    for project in projects:
        project_id = project.get("id", "unknown")
        with st.expander(
            f"{project.get('topic', 'Untitled')} · {project.get('status', 'Draft')}",
            expanded=False,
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
                        new_script = generate_script(project)
                        project["script"] = new_script
                        project["status"] = "Script generated"
                        # CRITICAL: extract narration immediately and set widget state
                        # BEFORE rerun so the Voice Studio text box is populated.
                        extracted_voice = extract_voiceover(new_script)
                        project["voice_text"] = extracted_voice
                        project["voice_sync_status"] = (
                            "Synced from Khmer script" if extracted_voice else "Needs review"
                        )
                        project["updated_at"] = datetime.now().isoformat(timespec="seconds")
                        save_project(project)
                        st.session_state[f"voice_text_{project_id}"] = extracted_voice
                    if extracted_voice:
                        st.success("Script generated. Khmer narration was automatically added to Voice Studio.")
                    else:
                        st.warning(
                            "Script generated, but the narration labels could not be detected. "
                            "Open the script and use Sync Voice Text below."
                        )
                    st.rerun()
                except Exception as error:
                    st.error(f"មិនអាចបង្កើត Script បានទេ៖ {error}")

            if project.get("script"):
                st.markdown("### Generated Khmer Script")
                st.markdown(project["script"])

                script_key = f"script_{project_id}"
                if script_key not in st.session_state:
                    st.session_state[script_key] = project.get("script", "")
                edited_script = st.text_area(
                    "Edit script / production notes",
                    key=script_key,
                    height=280,
                )
                if st.button("Save script edits", key=f"save_script_{project_id}"):
                    project["script"] = edited_script
                    extracted_voice = extract_voiceover(edited_script)
                    if extracted_voice:
                        project["voice_text"] = extracted_voice
                        project["voice_sync_status"] = "Synced from edited Khmer script"
                        st.session_state[f"voice_text_{project_id}"] = extracted_voice
                    save_project(project)
                    if extracted_voice:
                        st.success("Script saved. Voice Studio text was automatically updated.")
                    else:
                        st.warning("Script saved, but no narration text was detected for Voice Studio.")
                    st.rerun()

                st.divider()
                st.markdown("### Khmer Voice Studio")
                st.caption("Kiri TTS · Bora Male Voice · MP3")

                voice_key = f"voice_text_{project_id}"
                saved_voice = project.get("voice_text", "")
                # Set the value before creating the text_area widget.
                if not st.session_state.get(voice_key):
                    st.session_state[voice_key] = saved_voice or extract_voiceover(
                        project.get("script", "")
                    )
                voice_text = st.text_area(
                    "Khmer Voice-Over Text",
                    key=voice_key,
                    height=240,
                    help="អត្ថបទនេះត្រូវបានបញ្ចូលដោយស្វ័យប្រវត្តិពី Khmer Script។ អ្នកអាចកែសម្រួលមុនបង្កើតសំឡេងបាន។",
                )
                if project.get("voice_sync_status"):
                    st.caption(f"Voice text status: {project['voice_sync_status']}")

                col_sync, col_count = st.columns([1, 1])
                def _sync_voice_callback(project_data, pid):
                    try:
                        sync_voice_text_from_script(project_data, pid)
                        st.session_state[f"sync_message_{pid}"] = (
                            f"បានបញ្ចូលអត្ថបទសំឡេង {len(project_data.get('voice_text', '')):,} "
                            "តួអក្សរដោយជោគជ័យ។"
                        )
                        st.session_state.pop(f"sync_error_{pid}", None)
                    except Exception as exc:
                        st.session_state[f"sync_error_{pid}"] = str(exc)

                with col_sync:
                    st.button(
                        "Sync voice text from script",
                        key=f"sync_voice_{project_id}",
                        on_click=_sync_voice_callback,
                        args=(project, project_id),
                    )
                    sync_message = st.session_state.pop(f"sync_message_{project_id}", None)
                    sync_error = st.session_state.pop(f"sync_error_{project_id}", None)
                    if sync_message:
                        st.success(sync_message)
                    if sync_error:
                        st.error(sync_error)
                with col_count:
                    st.metric("Characters", f"{len(voice_text):,} / {MAX_KIRI_CHARS:,}")

                if st.button("Save voice text", key=f"save_voice_{project_id}"):
                    project["voice_text"] = voice_text
                    project["voice_sync_status"] = "Manually edited and saved"
                    project["updated_at"] = datetime.now().isoformat(timespec="seconds")
                    save_project(project)
                    st.success("Voice text saved.")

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
                        "Download Bora Voice MP3",
                        data=audio_data,
                        file_name=f"Bora_{project_id}.mp3",
                        mime="audio/mpeg",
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
                mime="application/json",
                key=f"download_project_{project_id}",
            )

# ============================================================
# SETTINGS
# ============================================================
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
    st.warning(
        "កុំបង្ហោះ API Keys ទៅ GitHub ឬដាក់ក្នុង Project Notes។ "
        "រក្សាទុក Keys នៅក្នុង Streamlit Secrets តែប៉ុណ្ណោះ។"
    )

st.divider()
st.markdown(
    '<p class="small-note">Business Mindset KH • Gemini Khmer Script Generator • Automatic Voice Sync • Kiri TTS Bora Voice</p>',
    unsafe_allow_html=True,
)

