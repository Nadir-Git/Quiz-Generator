import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API")

# Load API key from environment or sidebar input
api_key = os.getenv("GROQ_API_KEY", "").strip()
with st.sidebar:
    st.header("Settings")
    if not api_key:
        api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
    model = st.selectbox(
        "Model",
        options=["llama-3.1-8b-instant", "llama-3.3-70b-versatile"],
        index=0,
        help="Free tier applies rate limits (RPM/TPM/RPD) per model; check Groq Console if a model requires a paid/enterprise tier.",
    )

if not api_key:
    st.warning("Enter your `GROQ_API_KEY` in a `.env` file or in the sidebar to generate quizzes.")
    st.stop()

client = Groq(api_key=api_key)

# Quiz configuration
topic = st.text_input("Quiz Topic", placeholder="e.g., Python decorators, World War II, Photosynthesis")
col1, col2 = st.columns(2)
with col1:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)
with col2:
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

SYSTEM_PROMPT = """You are a quiz generator. Return ONLY valid JSON matching this exact schema:
{
  "questions": [
    {
      "question": "string",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "exact string matching one of the options",
      "explanation": "brief explanation of why the answer is correct"
    }
  ]
}
Every question must have exactly 4 distinct options and one unambiguous correct answer."""


def generate_quiz(quiz_topic: str, quiz_difficulty: str, count: int, selected_model: str) -> dict:
    user_prompt = (
        f"Create a {quiz_difficulty} multiple-choice quiz with {count} questions about: {quiz_topic}."
    )
    completion = client.chat.completions.create(
        model=selected_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )
    content = completion.choices[0].message.content
    return json.loads(content)


if st.button("Generate Quiz", type="primary", disabled=not topic.strip()):
    with st.spinner("Generating quiz..."):
        try:
            quiz_data = generate_quiz(topic.strip(), difficulty, num_questions, model)
            questions = quiz_data.get("questions", [])
            if not questions:
                st.error("No questions were returned. Try a more specific topic.")
            else:
                st.session_state["quiz_questions"] = questions
                st.session_state["submitted"] = False
        except json.JSONDecodeError:
            st.error("The model returned invalid JSON. Click Generate Quiz again.")
        except Exception as exc:
            st.error(f"API error: {exc}")

# Render interactive quiz if available
if "quiz_questions" in st.session_state:
    questions = st.session_state["quiz_questions"]
    st.divider()

    user_answers = {}
    for idx, q in enumerate(questions):
        q_text = q.get("question", f"Question {idx + 1}")
        options = q.get("options", [])
        choice = st.radio(
            f"**Q{idx + 1}. {q_text}**",
            options=options,
            key=f"q_{idx}",
            index=None,
        )
        user_answers[idx] = choice

    if st.button("Submit Answers"):
        st.session_state["submitted"] = True

    if st.session_state.get("submitted"):
        score = 0
        st.subheader("Results")
        for idx, q in enumerate(questions):
            correct = q.get("answer")
            picked = user_answers.get(idx)
            explanation = q.get("explanation", "")
            if picked == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {picked or 'None'} | Correct: {correct}")
            if explanation:
                st.caption(explanation)

        st.info(f"**Final Score:** {score} / {len(questions)}")