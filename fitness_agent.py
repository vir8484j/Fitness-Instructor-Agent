import streamlit as st
from agno.agent import Agent
from agno.models.groq import Groq

# ------------------ APP CONFIG ------------------
st.set_page_config(
    page_title="Wellness AI Coach",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ------------------ HELPERS ------------------
def show_meal_strategy(data):
    with st.expander("🥗 Nutrition Strategy", expanded=True):
        left, right = st.columns([3, 1])

        with left:
            st.markdown("### ✅ Why this approach works")
            st.info(data.get("plan_rationale", "No explanation available"))
            st.markdown("### 🍴 Daily Menu")
            st.write(data.get("menu", "No meal plan provided"))

        with right:
            st.markdown("### ⚠️ Things to Keep in Mind")
            notes = data.get("notes", "").split("\n")
            for n in notes:
                if n.strip():
                    st.warning(n)

def show_workout_strategy(data):
    with st.expander("🏋️ Training Strategy", expanded=True):
        left, right = st.columns([3, 1])

        with left:
            st.markdown("### 🎯 Training Focus")
            st.success(data.get("targets", "No goals specified"))
            st.markdown("### 🏃 Routine")
            st.write(data.get("schedule", "No workout available"))

        with right:
            st.markdown("### 💡 Suggestions")
            tips = data.get("guidelines", "").split("\n")
            for t in tips:
                if t.strip():
                    st.info(t)

# ------------------ MAIN ------------------
def app():
    if "nutrition" not in st.session_state:
        st.session_state.nutrition = {}
        st.session_state.training = {}
        st.session_state.history = []
        st.session_state.generated = False

    st.title("💡 Wellness AI Coach")
    st.markdown("""
        <div style='background-color:#2E8B57; padding:1rem; border-radius:0.5rem; margin-bottom:2rem; color:white'>
        A personalized **nutrition and fitness** assistant powered by AI.  
        Input your details to get a complete lifestyle plan tailored to your profile.
        </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.subheader("🔑 Setup API Access")
        groq_key = st.text_input("Enter Groq API Key", type="password")

        if not groq_key:
            st.error("API key required!")
            st.markdown("[Get an API key here](https://console.groq.com/keys)")
            return
        else:
            st.success("API connected ✅")

    try:
        model = Groq(id="openai/gpt-oss-20b", api_key=groq_key)
    except Exception as e:
        st.error(f"Failed to initialize model: {e}")
        return

    st.subheader("👤 Personal Info")

    col_a, col_b = st.columns(2)

    with col_a:
        user_age = st.number_input("Age (years)", min_value=10, max_value=100, step=1)
        user_height = st.number_input("Height (cm)", min_value=100.0, max_value=250.0)
        activity = st.selectbox(
            "Daily Activity Level",
            ["Sedentary", "Light", "Moderate", "High", "Athlete"]
        )
        diet_type = st.selectbox(
            "Preferred Diet",
            ["Vegetarian", "Keto", "Low Carb", "Gluten-Free", "Pescatarian"]
        )

    with col_b:
        user_weight = st.number_input("Weight (kg)", min_value=20.0, max_value=300.0)
        gender = st.selectbox("Gender", ["Male", "Female", "Non-binary", "Other"])
        main_goal = st.selectbox(
            "Primary Wellness Goal",
            ["Lose Fat", "Build Muscle", "Improve Stamina", "Stay Healthy", "Strength Training"]
        )
        sleep_hours = st.number_input("Average Sleep (hours/night)", min_value=3, max_value=12, step=1)

    if st.button("🚀 Generate My Wellness Plan", use_container_width=True):
        with st.spinner("Crafting your lifestyle plan..."):
            try:
                diet_expert = Agent(
                    name="Nutritionist",
                    role="Creates personalized diet recommendations",
                    model=model,
                    instructions=[
                        "Consider dietary preferences, lifestyle, and goals.",
                        "Provide a balanced daily meal plan.",
                        "Explain why this nutrition suits the user."
                    ]
                )

                workout_expert = Agent(
                    name="Coach",
                    role="Creates personalized fitness programs",
                    model=model,
                    instructions=[
                        "Provide workouts tailored to user goals and profile.",
                        "Include warm-up, training, and recovery.",
                        "Explain the value of the chosen exercises."
                    ]
                )

                profile = f"""
                Age: {user_age}
                Weight: {user_weight}kg
                Height: {user_height}cm
                Gender: {gender}
                Activity: {activity}
                Diet: {diet_type}
                Goal: {main_goal}
                Avg Sleep: {sleep_hours} hrs
                """

                diet_output = diet_expert.run(profile)
                nutrition_plan = {
                    "plan_rationale": "Balanced macros, proper hydration, and meal timing considered.",
                    "menu": diet_output.content,
                    "notes": """
                    - Stay hydrated with at least 2L water
                    - Balance micronutrients (vitamins, minerals)
                    - Adjust carbs on training vs rest days
                    - Monitor sleep quality alongside diet
                    """
                }

                workout_output = workout_expert.run(profile)
                workout_plan = {
                    "targets": "Boost endurance, enhance strength, and improve overall vitality.",
                    "schedule": workout_output.content,
                    "guidelines": """
                    - Track workouts and progress
                    - Allow recovery days
                    - Prioritize proper form
                    - Sleep is part of recovery
                    """
                }

                st.session_state.nutrition = nutrition_plan
                st.session_state.training = workout_plan
                st.session_state.generated = True
                st.session_state.history = []

                show_meal_strategy(nutrition_plan)
                show_workout_strategy(workout_plan)

            except Exception as e:
                st.error(f"Error while generating plan: {e}")

    if st.session_state.generated:
        st.subheader("❓ Ask About Your Plan")
        q = st.text_input("Enter a question")

        if st.button("Get Answer"):
            if q:
                with st.spinner("Analyzing your question..."):
                    try:
                        combined_context = (
                            f"Nutrition: {st.session_state.nutrition.get('menu','')}\n"
                            f"Workout: {st.session_state.training.get('schedule','')}\n"
                            f"User Question: {q}"
                        )
                        answer_agent = Agent(model=model, markdown=True)
                        result = answer_agent.run(combined_context)

                        reply = getattr(result, "content", "Sorry, no answer generated.")
                        st.session_state.history.append((q, reply))
                    except Exception as e:
                        st.error(f"Error answering question: {e}")

        if st.session_state.history:
            st.subheader("💬 Q&A Log")
            for q, a in st.session_state.history:
                st.markdown(f"**Q:** {q}")
                st.markdown(f"**A:** {a}")

if __name__ == "__main__":
    app()
