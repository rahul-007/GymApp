"""Store hand-written library drafts (B2 fallback when no LLM is available).

Runs the same automated checks as library_pipeline.py and stores topics as drafts for review.py.
Run from the repo root:  python backend/scripts/library_manual.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import select  # noqa: E402

import library_pipeline as lp  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.models import DataSource, LibraryCategory, LibraryTopic  # noqa: E402
from app.services import content  # noqa: E402

ARTICLES = {
    "training-frequency": lp.ArticleDraft(
        title="Training Frequency",
        intro="Training frequency means how many days per week you exercise. More is not always better. Your body needs time to recover between sessions, and a plan you can keep up is worth more than a perfect plan you drop after two weeks.",
        sections=[
            lp.Section(heading="What frequency means", body="Frequency is the number of training sessions you do in a week. You can also think about it per muscle group, which is how many times a week you work the same muscles. A full-body plan trains most muscle groups in every session. A split plan trains different muscle groups on different days."),
            lp.Section(heading="Starting out", body="Beginners often do well with two to three full-body sessions a week, with a rest day between them. This gives each muscle group regular practice and plenty of time to recover. As exercises feel easier and your energy stays good, you can add a session if you want to. There is no single correct number, so pick a schedule that fits your week."),
            lp.Section(heading="Why more is not always better", body="Muscles get stronger while you recover, not only while you train. If you train hard every day without enough rest, you may feel tired all the time, and your performance may drop. This is sometimes called overtraining. Poor sleep, low energy and lasting soreness can be signs that you need more rest."),
            lp.Section(heading="Making it stick", body="Choose days you can realistically keep. Missing a session now and then is normal, so just carry on with your next planned day. Over weeks and months, steady training matters more than any single workout."),
        ],
        key_takeaways=[
            "Frequency is how many sessions you train per week.",
            "Two to three full-body sessions a week is a common starting point for beginners.",
            "Recovery between sessions is part of getting stronger.",
            "A schedule you can keep up is better than an ambitious one you drop.",
        ],
        safety_note="If you feel unusually tired, or something hurts, take extra rest. Talk to a doctor or qualified coach if you are unsure how much training is right for you.",
    ),
    "chest-and-shoulder-muscles": lp.ArticleDraft(
        title="Chest and Shoulder Muscles",
        intro="The chest and shoulders help you push, lift and reach. Knowing the main muscles makes it easier to follow exercise instructions and to understand what a movement is working.",
        sections=[
            lp.Section(heading="The chest: pectoralis major", body="The main chest muscle is the pectoralis major, often called the pecs. It is a large, fan-shaped muscle on the front of the upper body. It pulls the arm across the body and helps push the arm forward and inward. You use it when you push a door, do a push-up or press a weight away from your chest."),
            lp.Section(heading="The shoulders: deltoids", body="The deltoid is the rounded muscle that caps the shoulder. It has three parts. The front part helps lift the arm forward. The middle part helps lift the arm out to the side. The rear part helps move the arm backward. Together they let you raise your arm in many directions."),
            lp.Section(heading="How they work together", body="Many pushing exercises use the chest and shoulders at the same time. The chest usually does most of the work in a bench press or push-up, while the front of the shoulder helps. In an overhead press, the shoulders lead and the chest assists. The muscle that does most of the work is called the primary muscle. The helpers are called secondary muscles."),
            lp.Section(heading="Training them well", body="Start with light weights or your own body weight so you can learn smooth, controlled movement. Balanced training matters too. Working the muscles of the upper back as well helps keep the shoulders supported."),
        ],
        key_takeaways=[
            "The pectoralis major is the main chest muscle.",
            "The deltoid has front, middle and rear parts.",
            "Pushing exercises usually use the chest and shoulders together.",
            "Learn control with light loads before adding weight.",
        ],
        safety_note="Stop an exercise if you feel sharp or lasting pain in the shoulder or chest. See a doctor or physiotherapist if pain continues.",
    ),
    "back-muscles": lp.ArticleDraft(
        title="Back Muscles",
        intro="Your back is made of many muscles. They help you pull, stand tall and keep your spine steady. You cannot see them in the mirror, so they are easy to forget when planning workouts.",
        sections=[
            lp.Section(heading="Latissimus dorsi", body="The latissimus dorsi, or lats, is a broad muscle that runs from the middle and lower back up to the upper arm. It pulls the arm down and back. You use it when you pull yourself up on a bar, row a weight toward your body or pull a heavy door open."),
            lp.Section(heading="Trapezius", body="The trapezius, or traps, is a large, flat, diamond-shaped muscle across the upper back and neck. It moves and steadies the shoulder blades. It helps you shrug your shoulders, pull them back and hold your head and neck in position."),
            lp.Section(heading="Other helpers", body="Smaller muscles sit between and below the shoulder blades. They help with rowing movements and hold your shoulders in a good position. Muscles along the spine help keep your trunk upright and steady when you lift."),
            lp.Section(heading="Why train the back", body="Pulling exercises such as rows balance out pushing exercises such as push-ups. A strong back supports good posture and helps you carry and lift everyday objects. For beginners, light rows and pulldowns are a simple way to start."),
        ],
        key_takeaways=[
            "The lats pull the arm down and back.",
            "The traps move and steady the shoulder blades.",
            "Smaller back muscles help with posture and stability.",
            "Pulling exercises balance pushing exercises.",
        ],
        safety_note="Keep your movements smooth and controlled, and do not use a weight that makes you twist or jerk. Stop if you feel sharp back pain, and see a doctor if it lasts.",
    ),
    "leg-and-glute-muscles": lp.ArticleDraft(
        title="Leg and Glute Muscles",
        intro="The muscles of your legs and hips are the largest in your body. They help you stand, walk, climb stairs and lift things from the floor. Many beginner exercises, such as squats, train them.",
        sections=[
            lp.Section(heading="Quadriceps", body="The quadriceps, or quads, are four muscles on the front of the thigh. Their main job is to straighten the knee. You use them when you stand up from a chair, climb stairs or push through your legs in a squat."),
            lp.Section(heading="Hamstrings", body="The hamstrings are a group of muscles on the back of the thigh. They bend the knee and help extend the hip, which means moving the thigh backward. You use them when you walk, run or bend forward and stand back up."),
            lp.Section(heading="Glutes", body="The gluteus maximus is the largest of the buttock muscles. It is a major muscle for extending the hip. It works hard when you climb stairs, stand up from a low seat or lift something from the ground. Smaller glute muscles help steady the hips as you walk."),
            lp.Section(heading="Working them together", body="Squats, lunges and hip hinges use the quads, hamstrings and glutes together. Start with body weight to learn the movement. Move slowly, keep your feet flat and add weight only when the movement feels smooth."),
        ],
        key_takeaways=[
            "The quads, on the front of the thigh, straighten the knee.",
            "The hamstrings, on the back of the thigh, bend the knee and help extend the hip.",
            "The glutes extend the hip and help steady the pelvis.",
            "Squats and lunges train all three groups together.",
        ],
        safety_note="Stop if you feel sharp pain in your knees, hips or back. Ask a qualified coach to check your form if you are unsure.",
    ),
    "core-muscles": lp.ArticleDraft(
        title="Core Muscles",
        intro="The core is more than the abs you see on the front of your stomach. It is a group of muscles around your trunk that help you balance, stand tall and move safely.",
        sections=[
            lp.Section(heading="What the core is", body="The core is the set of muscles around the middle of your body. It includes the muscles at the front of the abdomen, the sides of the trunk and the muscles along the spine. Some muscles are near the surface and others are deeper inside."),
            lp.Section(heading="Rectus abdominis", body="The rectus abdominis is the muscle at the front of the abdomen. It is the one often called the six-pack. It helps bend the trunk forward and helps keep the trunk steady."),
            lp.Section(heading="What the core does", body="The core helps keep your spine steady when your arms and legs move. This is called core stability. A stable core lets you carry bags, lift weights and walk upright. Most of the time the core works to resist movement, rather than to create it."),
            lp.Section(heading="Training the core", body="Many exercises train the core without being called core exercises. Squats, rows and carrying a weight all use it. Simple moves such as planks and dead bugs also work it. Hold a position with steady, normal breathing instead of holding your breath."),
        ],
        key_takeaways=[
            "The core includes the abdomen, sides of the trunk and the muscles along the spine.",
            "The rectus abdominis is the front muscle often called the six-pack.",
            "Core stability keeps your spine steady while you move.",
            "Many full-body exercises also train the core.",
        ],
        safety_note="Stop an exercise if you feel sharp pain in the back or stomach. Check with a doctor before core exercises if you have back problems or are pregnant or recovering from surgery.",
    ),
    "fats": lp.ArticleDraft(
        title="Dietary Fats",
        intro="Fat is one of the three main nutrients in food, along with protein and carbohydrates. Your body needs some fat to work well. Learning about the types of fat helps you read food labels with confidence.",
        sections=[
            lp.Section(heading="What fat does", body="Fat is a source of energy. It provides about 9 calories per gram, which is more than protein or carbohydrates provide per gram. Fat also helps the body absorb some vitamins, supports cell structure and is needed for normal body function."),
            lp.Section(heading="Types of fat", body="Fats are often grouped as saturated and unsaturated. Saturated fats are more common in animal foods such as butter, cheese and fatty meat. Unsaturated fats are found in foods such as nuts, seeds, avocado, fish and many vegetable oils. Many health guidelines suggest choosing unsaturated fats more often."),
            lp.Section(heading="Essential fatty acids", body="Some fats are called essential because the body cannot make them. You must get them from food. Omega-3 and omega-6 fatty acids are two examples. Fish, nuts and seeds are common sources."),
            lp.Section(heading="Fat in your day", body="Fat is dense in energy, so small amounts add up quickly. A spoon of oil used in cooking is a good example. You do not need to avoid fat. A varied diet with a mix of foods usually gives your body what it needs."),
        ],
        key_takeaways=[
            "Fat provides about 9 calories per gram.",
            "Fat helps the body absorb some vitamins and supports normal body function.",
            "Unsaturated fats come from sources such as nuts, seeds, fish and plant oils.",
            "Some fats are essential and must come from food.",
        ],
        safety_note="This is general education, not personal nutrition advice. Talk to a doctor or a registered dietitian if you have a health condition or need a special diet.",
    ),
    "hydration": lp.ArticleDraft(
        title="Hydration",
        intro="Water makes up a large part of your body. You lose water all day through breathing, sweat and waste. Drinking enough keeps you feeling well, and it matters even more when you exercise.",
        sections=[
            lp.Section(heading="Why water matters", body="Your body uses water in almost everything it does. It helps control body temperature, move nutrients and remove waste. When you exercise, you sweat to cool down. Sweating loses water, so you need to replace it."),
            lp.Section(heading="Signs you may need more fluid", body="Thirst is the first and most common sign. Other signs of mild dehydration include dry mouth, feeling tired, headache and darker urine than usual. Pale yellow urine is often a sign that you are drinking enough."),
            lp.Section(heading="Drinking around exercise", body="Drink water through the day, and not only during your workout. Have a few sips before you start. Take small drinks during the session when you feel thirsty. Drink again afterward, especially if you sweated a lot or trained in the heat."),
            lp.Section(heading="Other sources", body="Water is the simplest choice. Other drinks and many foods, such as fruit and vegetables, also add fluid. How much you need depends on your body size, the weather and how hard you train."),
        ],
        key_takeaways=[
            "Water helps control body temperature and supports many body functions.",
            "Thirst, dry mouth and dark urine can be signs you need more fluid.",
            "Sip water before, during and after exercise.",
            "How much you need changes with weather, body size and effort.",
        ],
        safety_note="Stop exercise and rest in a cool place if you feel dizzy, faint or very unwell. Get medical help if symptoms are strong or do not pass. Ask a doctor about fluids if you have a health condition.",
    ),
    "muscle-soreness": lp.ArticleDraft(
        title="Muscle Soreness",
        intro="Feeling sore a day or two after a new workout is common. This is called delayed onset muscle soreness, or DOMS. It is usually mild and goes away on its own. It is also important to know when pain is something different.",
        sections=[
            lp.Section(heading="What DOMS is", body="DOMS is a dull ache or tightness in muscles after unfamiliar or hard exercise. It often starts several hours after the session and is usually strongest one to three days later. It tends to appear when you try a new exercise or increase your effort."),
            lp.Section(heading="What helps", body="Soreness usually fades in a few days as your body adapts. Light movement, such as an easy walk, may help you feel better. Rest, enough sleep and regular meals support recovery. Doing the same exercise again after a few weeks often brings less soreness, because your body has adapted."),
            lp.Section(heading="Soreness is not a goal", body="You do not need to feel very sore for a workout to be useful. Starting with light weights and building up slowly usually keeps soreness mild."),
            lp.Section(heading="When to be careful", body="Soreness feels like a dull ache across the muscle. Sharp, sudden or one-sided pain during an exercise is different. So are swelling, pain in a joint, or pain that gets worse over several days. Stop training the affected area if you notice these signs."),
        ],
        key_takeaways=[
            "DOMS is a dull ache that peaks one to three days after new or hard exercise.",
            "It usually fades in a few days without special treatment.",
            "Light movement, rest and sleep support recovery.",
            "Sharp, sudden, joint or worsening pain is not normal soreness.",
        ],
        safety_note="Do not exercise through sharp or lasting pain. See a doctor if pain is severe, causes swelling, or if your urine becomes very dark after hard exercise.",
    ),
    "warm-up-cool-down-mobility": lp.ArticleDraft(
        title="Warm-up, Cool-down and Mobility",
        intro="A good session has a start and an end. The warm-up gets your body ready. The cool-down helps you wind down. Mobility work helps your joints move through their full range.",
        sections=[
            lp.Section(heading="Warm-up", body="A warm-up is a short period of easy activity before your main workout. It raises your heart rate and body temperature a little and prepares your muscles for harder work. Five to ten minutes is common. You can walk briskly, cycle gently, or do easy versions of the exercises you plan to do."),
            lp.Section(heading="Cool-down", body="A cool-down is a few minutes of easy activity after your workout. You slow down gradually, such as with a gentle walk, so that your heart rate and breathing return toward normal. Some people add light stretching at the end."),
            lp.Section(heading="Stretching", body="Stretching means gently lengthening a muscle and holding the position. Hold a stretch for around 20 to 30 seconds without bouncing. You should feel a mild pull, not pain. Stretching can help you feel looser and can support flexibility over time."),
            lp.Section(heading="Mobility", body="Mobility is how freely a joint can move. Simple mobility drills include arm circles, hip circles and slow bodyweight squats. They are a good way to warm up, and doing them regularly helps you keep a comfortable range of motion."),
        ],
        key_takeaways=[
            "Warm up for about five to ten minutes with easy movement.",
            "Cool down by slowing your pace gradually.",
            "Stretch gently and never bounce or force a stretch.",
            "Mobility drills help your joints move freely.",
        ],
        safety_note="Stretching should never cause sharp pain. If a movement hurts, ease off and stop. Ask a doctor or physiotherapist about the right routine if you are recovering from an injury.",
    ),
}


def main() -> None:
    init_db()
    meta = {t[1]: t for t in lp.TOPICS}
    with SessionLocal() as db:
        source = db.scalar(select(DataSource).where(DataSource.name == lp.SOURCE_NAME))
        for slug, article in ARTICLES.items():
            if db.scalar(select(LibraryTopic).where(LibraryTopic.slug == slug)):
                print(f"= {slug} exists")
                continue
            cat, _, title, _, pages = meta[slug]
            refs = []
            for page in pages:
                refs.append({
                    "title": page,
                    "url": "https://en.wikipedia.org/wiki/" + page.replace(" ", "_"),
                    "source": lp.SOURCE_NAME,
                    "license": source.license,
                })
            body = lp.render(article)
            checks = content.check_text(body)
            report = {"schema_ok": True, "checks": checks, "critic": {"ok": None, "issues": []},
                      "written_by": "assistant (manual draft, no LLM critic)", "passed": not checks["issues"]}
            category = db.scalar(select(LibraryCategory).where(LibraryCategory.slug == cat))
            db.add(LibraryTopic(category_id=category.id, slug=slug, title=title, body=body,
                                source_refs=refs, check_report=report, review_status="draft"))
            db.commit()
            print(f"+ {slug}: grade {checks['grade']} issues {checks['issues']}")


if __name__ == "__main__":
    main()
