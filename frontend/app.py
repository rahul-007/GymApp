from datetime import date

import streamlit as st
import streamlit.components.v1 as components

import api_client
import learn_images
from applog import get_logger
from legal import SUPPORT, TERMS
from privacy import POLICY

log = get_logger("ui")
st.set_page_config(page_title="AI Fitness Companion", page_icon="💪", layout="centered")

# Streamlit cannot edit <head>, so the PWA manifest is attached from the parent document.
components.html(
    """
    <script>
      const d = window.parent.document;
      if (!d.querySelector('link[rel="manifest"]')) {
        const m = d.createElement('link');
        m.rel = 'manifest'; m.href = '/app/static/manifest.json';
        d.head.appendChild(m);
        const t = d.createElement('meta');
        t.name = 'theme-color'; t.content = '#16a34a';
        d.head.appendChild(t);
        const i = d.createElement('link');
        i.rel = 'apple-touch-icon'; i.href = '/app/static/icon-192.png';
        d.head.appendChild(i);
      }
    </script>
    """,
    height=0,
)


AI_OFF_NOTICE = "AI features are temporarily unavailable. The library and exercise pages still work."
REPORT_CATEGORIES = {"content": "Wrong or unclear article or exercise", "ai_answer": "Bad AI answer",
                     "food_data": "Wrong food or nutrition value", "bug": "Something is broken", "other": "Other"}


@st.cache_data(ttl=30)
def ai_on() -> bool:
    return api_client.ai_enabled()


def auth_screen() -> None:
    st.title("AI Fitness Companion")
    st.caption("Learn the basics, perform exercises with confidence, and track what you eat.")
    st.caption("Educational content only. Not medical advice.")
    login_tab, signup_tab = st.tabs(["Log in", "Sign up"])

    with login_tab:
        with st.form("login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Log in"):
                try:
                    st.session_state.token = api_client.login(email, password)
                    st.rerun()
                except api_client.ApiError as e:
                    st.error(str(e))

    with signup_tab:
        with st.form("signup"):
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password (min 8 characters)", type="password", key="signup_pw")
            if st.form_submit_button("Create account"):
                try:
                    st.session_state.token = api_client.signup(email, password)
                    st.rerun()
                except api_client.ApiError as e:
                    st.error(str(e))
    with st.expander("Privacy policy"):
        st.markdown(POLICY)
    with st.expander("Terms and disclaimer"):
        st.markdown(TERMS)


def profile_form(token: str, current: dict | None) -> None:
    experience = {"beginner": "Complete beginner", "some_experience": "Some experience", "intermediate": "Intermediate"}
    goals = {"general_fitness": "General fitness", "build_muscle": "Build muscle", "lose_fat": "Lose fat", "learn_basics": "Just learn the basics"}
    diets = {"no_preference": "No preference", "vegetarian": "Vegetarian", "eggetarian": "Eggetarian", "vegan": "Vegan", "non_vegetarian": "Non-vegetarian"}
    units = {"metric": "Metric (kg, cm)", "imperial": "Imperial (lb, in)"}
    cur = current or {}

    def pick(label: str, options: dict, key: str) -> str:
        keys = list(options)
        idx = keys.index(cur[key]) if cur.get(key) in keys else 0
        return st.selectbox(label, keys, index=idx, format_func=options.get)

    with st.form("profile"):
        values = {
            "experience_level": pick("Experience level", experience, "experience_level"),
            "goal": pick("Main goal", goals, "goal"),
            "diet_preference": pick("Diet preference", diets, "diet_preference"),
            "units": pick("Units", units, "units"),
        }
        st.caption(
            "We ask for these only to adjust explanations to your level and to set up food logging. "
            "You can change them at any time. You do not need to share anything else to use the app."
        )
        values["consent"] = st.checkbox(
            "I agree to the app storing these preferences to personalise my experience, as described in the privacy policy.", value=bool(current)
        )
        if st.form_submit_button("Save"):
            if not values["consent"]:
                st.error("Please agree to save your preferences.")
                return
            try:
                api_client.save_profile(token, values)
                st.rerun()
            except api_client.ApiError as e:
                st.error(str(e))


def onboarding_screen(token: str) -> None:
    st.title("Welcome")
    st.write("Tell us a little about you. This takes under a minute.")
    with st.expander("Privacy policy"):
        st.markdown(POLICY)
    profile_form(token, None)
    st.caption("Educational content only. Not medical advice.")


def remember(kind: str, slug: str, title: str) -> None:
    seen = [r for r in st.session_state.get("recent_views", []) if (r[0], r[1]) != (kind, slug)]
    st.session_state.recent_views = ([(kind, slug, title)] + seen)[:5]


def ai_overview(token: str, kind: str, query: str) -> None:
    if not ai_on():
        st.info(AI_OFF_NOTICE)
        return
    if len(query.strip()) < 2:
        st.warning("Type a topic first.")
        return
    # Cached per query: Streamlit reruns on every widget click and each miss costs LLM and web-search calls.
    cache = st.session_state.setdefault("overviews", {})
    key = (kind, query.strip().lower())
    if key not in cache:
        with st.spinner("Not in our library. Looking it up..."):
            try:
                cache[key] = ("ok", api_client.ai_answer(token, kind, query.strip()))
            except api_client.ApiError as e:
                cache[key] = ("error", str(e))
    status, ans = cache[key]
    if status == "error":
        st.error(ans)
        return
    st.info(ans["label"])
    st.markdown(ans["text"])
    if ans.get("sources"):
        st.subheader("Sources")
        for n, src in enumerate(ans["sources"], 1):
            st.markdown(f"{n}. [{src['title']}]({src['url']})")


def render_chat(token: str, key: str, exercise_slug: str | None = None) -> None:
    if not ai_on():
        st.info(AI_OFF_NOTICE)
        return
    mode_key, hist_key = f"{key}_mode", f"{key}_history"
    history = st.session_state.setdefault(hist_key, [])
    if exercise_slug:
        mode = "exercise"
    else:
        labels = {"library": "Library", "general": "General"}
        mode = st.radio("Chat mode", list(labels), format_func=labels.get, horizontal=True, key=mode_key)
    badges = {"library": "Library mode: answers come from reviewed articles",
              "general": "General mode: AI answer, not from the library and not reviewed",
              "exercise": "Exercise mode: based on this exercise page"}
    st.caption(badges[mode])
    st.caption("AI answers can be wrong. Educational only, not medical advice.")
    for turn in history:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])
            if turn.get("citations"):
                st.caption("Sources: " + ", ".join(c["title"] for c in turn["citations"]))
            if turn.get("badge"):
                st.caption(turn["badge"])
    if history and history[-1].get("suggest_general") and not exercise_slug:
        def switch() -> None:  # widget state may only change in a callback
            st.session_state[mode_key] = "general"
            st.session_state[f"{key}_retry"] = history[-2]["content"]

        st.button("Switch to General mode and ask again", key=f"{key}_switch", on_click=switch)
    # Inside a container the input renders inline; a root-level one is pinned to the bottom and auto-focused, which scrolls the page down.
    with st.container():
        typed = st.chat_input("Ask a question", key=f"{key}_input")
    message = typed or st.session_state.pop(f"{key}_retry", None)
    if not message:
        return
    prior = [{"role": t["role"], "content": t["content"]} for t in history]
    try:
        with st.spinner("Thinking..."):
            ans = api_client.chat(token, mode, message, prior, exercise_slug)
    except api_client.ApiError as e:
        st.error(str(e))
        return
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": ans["text"], "citations": ans["citations"],
                    "badge": ans["badge"], "suggest_general": ans["suggest_general"]})
    st.rerun()


def show_topic_image(slug: str) -> None:
    credit = learn_images.CREDITS.get(slug)
    path = learn_images.IMAGE_DIR / credit["file"] if credit else None
    if not path or not path.exists():
        return
    st.image(str(path), width="content")
    st.caption(f"Image: [{credit['title']}]({credit['url']}) by {credit['artist']}, {credit['license']}, via Wikimedia Commons")


def render_learn(token: str) -> None:
    st.header("Learn")
    slug = st.session_state.get("topic")
    if slug:
        if st.button("Back to library"):
            del st.session_state["topic"]
            st.rerun()
        topic = api_client.library_topic(token, slug)
        st.caption(topic["category"])
        st.title(topic["title"])
        show_topic_image(slug)
        st.markdown(topic["body"])
        st.divider()
        st.subheader("Sources")
        for ref in topic["source_refs"]:
            st.markdown(f"- [{ref['title']}]({ref['url']}), {ref['source']} ({ref['license']})")
        if topic["reviewed_by"]:
            st.caption(f"Reviewed by {topic['reviewed_by']}. Educational content only.")
        return

    st.write("Short guides for beginners. Pick a topic to start.")
    for cat in api_client.library_categories(token):
        with st.expander(f"{cat['name']} ({len(cat['topics'])})", expanded=False):
            st.caption(cat["description"])
            if not cat["topics"]:
                st.info("No articles in this category yet. Check back soon.")
            for t in cat["topics"]:
                if st.button(t["title"], key=f"topic-{t['slug']}"):
                    st.session_state.topic = t["slug"]
                    remember("topic", t["slug"], t["title"])
                    st.rerun()

    st.subheader("Ask a question")
    render_chat(token, "learn_chat")


def bullets(text: str) -> None:
    st.markdown(text if text.strip() else "_Not available._")


def render_exercises(token: str) -> None:
    st.header("Exercises")
    slug = st.session_state.get("exercise")
    if slug:
        if st.button("Back to exercises"):
            del st.session_state["exercise"]
            st.rerun()
        ex = api_client.exercise(token, slug)
        st.title(ex["name"])
        st.caption(f"Equipment: {ex['equipment'] or 'none'}  |  Primary: {', '.join(ex['primary_muscles'])}"
                   + (f"  |  Secondary: {', '.join(ex['secondary_muscles'])}" if ex["secondary_muscles"] else ""))
        st.success("✅ Content reviewed by a person before publishing.")
        if ex["media"]:
            cols = st.columns(len(ex["media"]))
            for col, m in zip(cols, ex["media"]):
                col.image(m["url"])
        ai = set(ex["ai_filled_sections"])
        for key, label, text in [
            ("setup", "Setup", ex["setup"]),
            ("execution", "How to do it", ex["execution"]),
            ("common_mistakes", "Common mistakes", ex["common_mistakes"]),
            ("technique_tips", "Technique tips", ex["technique_tips"]),
            ("safety_notes", "Safety notes", ex["safety_notes"]),
        ]:
            st.subheader(label)
            if key in ai:
                st.caption("AI-assisted draft, reviewed before publishing.")
            bullets(text)
        st.divider()
        st.subheader("Sources")
        if ex["source_name"]:
            st.markdown(f"Exercise data: [{ex['source_name']}]({ex['source_url']})")
        if ai:
            st.info("This content was generated using AI and reviewed by a person before publishing. "
                    "It may contain mistakes, so follow your own comfort and stop if anything hurts.")
        for m in ex["media"][:1]:
            st.caption(f"Images: {m['license']}")
        if ex["reviewed_by"]:
            st.caption(f"Reviewed by {ex['reviewed_by']}. Educational content only, not medical advice.")
        st.divider()
        st.subheader("Ask about this exercise")
        render_chat(token, f"ex_chat_{slug}", exercise_slug=slug)
        return

    st.caption("✅ Every exercise here is reviewed by a person before publishing.")
    q = st.text_input("Search exercises", placeholder="e.g. squat, curl, plank")
    groups = api_client.exercise_groups(token)
    phase_labels = {"warmup": "Warm-up", "main": "Main", "cooldown": "Cool-down"}
    phase = st.pills("Type", list(phase_labels), format_func=phase_labels.get, default=None) or ""
    group = st.pills("Muscle group", groups, default=None) or ""
    results = api_client.search_exercises(token, q, group, phase)
    if not results:
        st.info("No exercises match. Try another word or clear the muscle group.")
        # With filters on, the exercise may exist in the library but be filtered out, so only look it up when it does not.
        in_library = bool(api_client.search_exercises(token, q, "", "")) if group or phase else False
        if len(q.strip()) >= 2 and not in_library and ai_on():
            ai_overview(token, "exercise", q)
    for e in results:
        c1, c2 = st.columns([1, 3])
        if e["thumbnail"]:
            c1.image(e["thumbnail"])
        with c2:
            st.markdown(f"**{e['name']}**" + (f" ({phase_labels[e['phase']]})" if e["phase"] != "main" else ""))
            st.caption(f"{e['equipment'] or 'no equipment'}  |  {', '.join(e['primary_muscles'])}")
            if st.button("View", key=f"ex-{e['slug']}"):
                st.session_state.exercise = e["slug"]
                remember("exercise", e["slug"], e["name"])
                st.rerun()


NUTRIENTS = [("energy_kcal", "Calories", "kcal"), ("protein_g", "Protein", "g"), ("carbs_g", "Carbs", "g"),
             ("fat_g", "Fat", "g"), ("fibre_g", "Fibre", "g")]
MANUAL = "Not listed: enter the values myself"
AI_OPTION = "AI estimate (not from a verified database)"
AI_TAG = ":orange[AI estimate] "


def ai_note(day: dict) -> str:
    n = sum(1 for m in day["meals"] for i in m["items"] if i["is_ai_estimate"])
    return f" Includes {n} AI-estimated item{'s' if n != 1 else ''}, not from a verified database." if n else ""


def fmt(value: float) -> str:
    """Thousands separators and at most one decimal, never scientific notation."""
    return f"{value:,.1f}".removesuffix(".0")


def portion_inputs(key: str, base: dict) -> dict:
    # Two rows keep the boxes wide enough to show four- and five-digit values in full.
    cols = [*st.columns(3), *st.columns(3)]
    return {k: c.number_input(f"{lbl} ({u})", 0.0, 20000.0 if k == "energy_kcal" else 5000.0, float(base[k]), 1.0,
                              format="%.1f", key=f"{key}{k}")
            for c, (k, lbl, u) in zip(cols, NUTRIENTS)}


METRIC_CSS = """<style>
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
    font-size: 1.3rem !important; white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
[data-testid="stMetricLabel"] * { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }
</style>"""


def totals_row(totals: dict) -> None:
    st.markdown(METRIC_CSS, unsafe_allow_html=True)
    for col, (key, label, unit) in zip(st.columns(5), NUTRIENTS):
        col.metric(label, f"{fmt(totals[key])} {unit}")


def confirm_meal(token: str, day) -> None:
    items = st.session_state.proposed
    st.subheader("Check what we found")
    st.caption("Pick the right food and amount for each item. Nothing is saved until you press Save meal.")
    chosen = []
    for idx, it in enumerate(items):
        with st.container(border=True):
            keep = st.checkbox(f"{it['name'].title()}", value=True, key=f"keep{idx}")
            if not keep:
                continue
            if it["question"]:
                st.warning(it["question"])
            if it.get("summary"):
                st.write(it["summary"])
            if it.get("sources"):
                st.caption("Sources: " + "  ".join(f"[{s['title']}]({s['url']})" for s in it["sources"]))
            options = ([it["match"]] if it["match"] else []) + it["alternatives"]
            by_label = {f"{o['name']}  ({o['source_name']})": o for o in options}
            ai = it.get("ai_estimate")
            choices = list(by_label) + ([AI_OPTION] if ai else []) + [MANUAL]
            default = choices.index(AI_OPTION) if ai and not it["match"] else 0
            pick = st.selectbox("Food", choices, index=default, key=f"pick{idx}")
            grams = st.number_input("Amount (grams)", 1.0, 5000.0, float(it["grams"] or 100.0), 5.0, key=f"g{idx}")
            is_ai = pick == AI_OPTION
            per100 = ai if is_ai else {} if pick == MANUAL else by_label[pick]
            base = {k: round(float(per100.get(k, 0.0)) * grams / 100, 1) for k, _, _ in NUTRIENTS}
            if pick == MANUAL:
                st.caption("Enter the totals for this portion. It is saved as your own entry, not from a verified database.")
            else:
                st.caption("Totals for this portion. Edit any value if you know better; it is then saved as your own entry.")
            # The key carries food and amount so the fields reset to the new calculation when either changes.
            values = portion_inputs(f"p{idx}|{pick}|{grams}", base)
            edited = pick == MANUAL or any(round(values[k], 1) != base[k] for k in base)
            if pick in (MANUAL, AI_OPTION) or edited:
                name = it["name"] if pick in (MANUAL, AI_OPTION) else by_label[pick]["name"]
                chosen.append({"food_id": None, "name": name, "grams": grams, "nutrients": values,
                               "ai_estimate": is_ai and not edited})
            else:
                food = by_label[pick]
                chosen.append({"food_id": food["food_id"], "name": food["name"], "grams": grams})
            est = is_ai or it["basis"] in ("estimated", "unknown") or it["match_how"] != "alias"
            st.caption(("Your edited values  |  " if edited and pick != MANUAL else "")
                       + ("Estimate: portion or match is uncertain" if est else ""))
    meal_type = st.selectbox("Meal", ["", "breakfast", "lunch", "dinner", "snack"], format_func=lambda x: x.title() or "Not specified")
    save, cancel = st.columns(2)
    if save.button("Save meal", type="primary", disabled=not chosen):
        try:
            api_client.save_meal(token, {"meal_type": meal_type, "date": day.isoformat(), "items": chosen})
            del st.session_state["proposed"]
            st.rerun()
        except api_client.ApiError as e:
            st.error(str(e))
    if cancel.button("Cancel"):
        del st.session_state["proposed"]
        st.rerun()


def render_nutrition(token: str) -> None:
    st.header("Nutrition")
    day = st.date_input("Date", value=date.today(), max_value=date.today())
    data = api_client.nutrition_day(token, day.isoformat())
    totals_row(data["totals"])
    st.caption("Totals are estimates from food-database values and the amounts you confirm." + ai_note(data))

    st.subheader("Add food")
    if "proposed" in st.session_state:
        confirm_meal(token, day)
    else:
        with st.form("meal_text"):
            text = st.text_area("What did you eat?", placeholder="e.g. two boiled eggs, 3 rotis and a katori of dal")
            if st.form_submit_button("Find foods"):
                with st.spinner("Reading your meal..."):
                    try:
                        items = api_client.parse_meal(token, text)
                    except api_client.ApiError as e:
                        st.error(str(e))
                        items = None
                if items is not None:
                    if items:
                        st.session_state.proposed = items
                        st.rerun()
                    st.warning("We could not find any foods in that. Try listing them with amounts.")

    st.subheader("Your meals")
    if not data["meals"]:
        st.info("Nothing logged for this day yet.")
    for meal in data["meals"]:
        with st.container(border=True):
            st.markdown(f"**{meal['meal_type'].title() or 'Meal'}**")
            for it in meal["items"]:
                n = it["nutrients"]
                c1, c2 = st.columns([8, 1])
                c1.markdown(f"{AI_TAG if it['is_ai_estimate'] else ''}{it['name']} ({fmt(it['grams'])} g)  \n"
                            f":gray[{fmt(n['energy_kcal'])} kcal, P {fmt(n['protein_g'])} g, C {fmt(n['carbs_g'])} g, "
                            f"F {fmt(n['fat_g'])} g, Fibre {fmt(n['fibre_g'])} g  |  {it['source_label']}]")
                if c2.button("Delete", key=f"del{it['id']}"):
                    api_client.delete_item(token, it["id"])
                    st.rerun()
                with st.expander("Edit"):
                    grams = st.number_input("Amount (grams)", 1.0, 5000.0, float(it["grams"]), 5.0, key=f"eg{it['id']}")
                    ratio = grams / it["grams"]
                    base = {k: round(n[k] * ratio, 1) for k, _, _ in NUTRIENTS}
                    values = portion_inputs(f"en{it['id']}|{grams}", base)
                    macros_edited = any(round(values[k], 1) != base[k] for k in base)
                    st.caption("Totals for this portion. Changing them saves the item as your own entry.")
                    if st.button("Save changes", key=f"up{it['id']}", disabled=grams == it["grams"] and not macros_edited):
                        api_client.edit_item(token, it["id"], grams, values if macros_edited else None)
                        st.rerun()

    with st.expander("History (last 14 days)"):
        hist = api_client.nutrition_history(token)
        if not hist:
            st.write("No history yet.")
        else:
            st.caption("Daily totals are estimates.")
            st.dataframe(
                [{"Date": h["date"], "Meals": h["meals"], **{lbl: h["totals"][k] for k, lbl, _ in NUTRIENTS}} for h in hist],
                hide_index=True,
            )


def go(page: str, **state) -> None:
    st.session_state.nav = page
    st.session_state.update(state)


def render_home(token: str) -> None:
    st.header("Home")
    st.subheader("Today")
    data = api_client.nutrition_day(token, date.today().isoformat())
    totals_row(data["totals"])
    st.caption(f"{sum(len(m['items']) for m in data['meals'])} foods logged today. Totals are estimates." + ai_note(data))

    st.subheader("Quick actions")
    c1, c2, c3 = st.columns(3)
    c1.button("Log a meal", on_click=go, args=("Nutrition",), use_container_width=True)
    c2.button("Browse the library", on_click=go, args=("Learn",), use_container_width=True)
    c3.button("Find an exercise", on_click=go, args=("Exercises",), use_container_width=True)

    st.subheader("Recent")
    recent = api_client.nutrition_recent(token)
    views = st.session_state.get("recent_views", [])
    if not recent and not views:
        st.info("Foods you log and pages you open will show up here.")
    for it in recent:
        n = it["nutrients"]
        st.markdown(f"- {AI_TAG if it['is_ai_estimate'] else ''}{it['name']}: {fmt(n['energy_kcal'])} kcal  :gray[{it['source_label']}]")
    for kind, slug, title in views:
        page, key = ("Learn", "topic") if kind == "topic" else ("Exercises", "exercise")
        st.button(title, key=f"rv-{kind}-{slug}", on_click=go, args=(page,), kwargs={key: slug})


NAV = ["Home", "Learn", "Exercises", "Nutrition"]


def main_app(user: dict, profile: dict) -> None:
    with st.sidebar:
        st.write(user["email"])
        with st.expander("Edit profile"):
            profile_form(st.session_state.token, profile)
        with st.expander("Report a problem"):
            with st.form("report_problem", clear_on_submit=True):
                category = st.selectbox("What is wrong?", list(REPORT_CATEGORIES), format_func=REPORT_CATEGORIES.get)
                message = st.text_area("Describe it", max_chars=1000, placeholder="What did you see, and what should it say?")
                if st.form_submit_button("Send report"):
                    s = st.session_state
                    context = ": ".join(x for x in (s.get("nav", "Home"), s.get("topic") or s.get("exercise") or "") if x)
                    try:
                        api_client.report_problem(s.token, category, context, message)
                        st.success("Thanks, we received your report.")
                    except api_client.ApiError as e:
                        st.error(str(e))
        with st.expander("Terms and disclaimer"):
            st.markdown(TERMS)
        st.caption(SUPPORT)
        with st.expander("Privacy and data"):
            st.markdown(POLICY)
            with st.form("delete_account"):
                st.warning("Deleting your account permanently removes your profile, meals and consent records.")
                pw = st.text_input("Confirm your password", type="password")
                if st.form_submit_button("Delete my account and data"):
                    try:
                        api_client.delete_account(st.session_state.token, pw)
                        st.session_state.clear()
                        st.rerun()
                    except api_client.ApiError as e:
                        st.error(str(e))
        if st.button("Log out"):
            del st.session_state["token"]
            st.rerun()

    st.session_state.setdefault("nav", "Home")
    if not ai_on():
        st.warning(AI_OFF_NOTICE)
    page = st.segmented_control("Navigate", NAV, key="nav", label_visibility="collapsed") or "Home"
    token = st.session_state.token
    try:
        if page == "Home":
            render_home(token)
        elif page == "Learn":
            render_learn(token)
        elif page == "Exercises":
            render_exercises(token)
        else:
            render_nutrition(token)
    except Exception:
        log.exception("page render failed", extra={"extra_fields": {"page": page, "user_id": user.get("id")}})
        raise
    st.caption("Educational content only. Not medical advice.")


token = st.session_state.get("token")
user = None
if token:
    try:
        user = api_client.me(token)
    except api_client.ApiError as e:
        st.error(str(e))
        st.stop()
    if user is None:
        del st.session_state["token"]

if user:
    try:
        profile = api_client.get_profile(token)
    except api_client.ApiError as e:
        st.error(str(e))
        st.stop()
    if profile:
        main_app(user, profile)
    else:
        onboarding_screen(token)
else:
    auth_screen()
