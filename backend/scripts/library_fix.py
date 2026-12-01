"""Replace flagged library drafts with corrected hand-written versions (still drafts, for review.py).

Run from the repo root:  python backend/scripts/library_fix.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import delete, select  # noqa: E402

import library_pipeline as lp  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models import LibraryChunk, LibraryTopic  # noqa: E402
from app.services import content  # noqa: E402

S = lp.Section
A = lp.ArticleDraft

FIXES = {
    "carbohydrates": A(
        title="Carbohydrates",
        intro="Carbohydrates, or carbs, are one of the three main nutrients in food. Your body uses them mainly for energy. They are found in foods such as rice, bread, fruit, milk and potatoes.",
        sections=[
            S(heading="Sugars", body="Sugars are the simplest carbs. Glucose and fructose are single sugar units. Sucrose, or table sugar, is made of two units joined together. Lactose is the sugar in milk. Sugars break down quickly in the body, so they give fast energy."),
            S(heading="Starch", body="Starch is a longer chain of sugar units. It is found in rice, wheat, potatoes, maize and legumes. The body breaks starch down into glucose. This usually happens more slowly than with sugars."),
            S(heading="Fibre", body="Fibre is a carb that the body cannot fully digest. It is found in whole grains, fruit, vegetables and legumes. It supports digestion. A separate article covers fibre in more detail."),
            S(heading="How the body uses carbs", body="Glucose is the body's main quick fuel. Your muscles and brain use it. The body can store some extra glucose as glycogen in the muscles and liver. It can use this store later, for example during longer exercise. Carbs give about 4 calories per gram."),
        ],
        key_takeaways=[
            "Carbs are a main source of energy for the body.",
            "Sugars, starch and fibre are the three main types.",
            "The body stores some glucose as glycogen in muscles and the liver.",
            "Carbs provide about 4 calories per gram.",
        ],
        safety_note="This is general education, not personal nutrition advice. Talk to a doctor or registered dietitian if you have diabetes or another health condition that affects what you should eat.",
    ),
    "cardio-basics": A(
        title="Cardio Basics",
        intro="Cardio, short for cardiovascular exercise, is activity that raises your heart rate and breathing for a sustained time. Walking, cycling, swimming and jogging are common examples. It is also called aerobic exercise.",
        sections=[
            S(heading="What cardio means", body="Aerobic means using oxygen. During cardio, your heart and lungs work harder to deliver oxygen to your muscles. Your muscles use that oxygen to make energy. You can usually keep going for a while at a steady effort."),
            S(heading="Common cardio activities", body="Brisk walking, easy cycling, swimming, dancing and jogging all count. You can do cardio at a moderate effort, where you can talk but not sing. At a vigorous effort, you can only say a few words at a time. Pick something you enjoy so you will keep doing it."),
            S(heading="How it differs from strength training", body="Strength training works your muscles against resistance, such as weights or your body weight. It is done in short sets with rests in between. Cardio works your heart and lungs over a longer time at a steadier pace. The two types train your body in different ways, and many people do both."),
            S(heading="How much to do", body="Public health guidance for adults commonly suggests about 150 minutes of moderate activity a week. You can split this into shorter sessions. If you are new to exercise, start with 10 minutes at an easy pace and build up gradually."),
        ],
        key_takeaways=[
            "Cardio raises your heart rate and breathing for a sustained time.",
            "Walking, cycling, swimming and jogging all count.",
            "Strength training and cardio train the body in different ways.",
            "Start with short, easy sessions and build up gradually.",
        ],
        safety_note="Stop and rest if you feel chest pain, dizziness or unusual breathlessness, and get medical help if it does not pass. Check with a doctor before starting if you have a heart or lung condition.",
    ),
    "gym-equipment-basics": A(
        title="Gym Equipment Basics",
        intro="A gym can look confusing at first. Most equipment falls into a few simple groups. Knowing them helps you feel more at ease and use things safely.",
        sections=[
            S(heading="Free weights", body="Dumbbells are short handheld weights. Barbells are long bars that hold weight plates on each end. Kettlebells are weights with a handle. They are called free weights because you control the movement yourself. Plates on a barbell should be held in place with collars."),
            S(heading="Weight machines", body="Weight machines guide your movement along a fixed path. You usually pick the weight by moving a pin in a stack of plates. Common examples are the leg press, chest press and lat pulldown. Most have a picture on them that shows how to sit and which muscles they train."),
            S(heading="Cardio machines", body="Treadmills, exercise bikes, cross-trainers and rowing machines are common cardio equipment. You set the speed or resistance yourself. Start at an easy level, and learn where the stop button or safety clip is before you begin."),
            S(heading="Other useful items", body="Exercise mats are used for floor work such as planks. Resistance bands add light resistance. Benches support you when lifting. Wear flat, supportive shoes and bring a water bottle."),
        ],
        key_takeaways=[
            "Free weights include dumbbells, barbells and kettlebells.",
            "Machines guide the movement and are easy to adjust.",
            "Cardio machines include treadmills, bikes and rowers.",
            "Start light, and ask gym staff if you are unsure how to use something.",
        ],
        safety_note="Ask gym staff for a demonstration if you are unsure how to use a piece of equipment. Stop if you feel sharp pain or dizziness. Put weights back and secure plates with collars to keep yourself and others safe.",
    ),
    "free-weights-vs-machines": A(
        title="Free Weights vs Machines",
        intro="Gyms offer two main ways to add resistance: free weights and weight machines. Both can build strength. They differ in how much the equipment guides you. Neither is better for everyone.",
        sections=[
            S(heading="Free weights", body="Free weights are dumbbells, barbells and similar items. Nothing guides the path of the weight, so you control it yourself. This makes you use smaller muscles that keep your body steady, called stabilising muscles. It also means you need to learn the movement before using heavy weights."),
            S(heading="Weight machines", body="Machines guide the weight along a set path. They support your body, so you can focus on pushing or pulling with the target muscle. Changing the weight is quick, usually by moving a pin. Many beginners find machines easier to learn on."),
            S(heading="Trade-offs", body="Free weights train balance and coordination along with strength. They can be used for many exercises with little space. Machines are easier to learn and adjust. They train a set movement, so they fit your body size less well if the machine is not adjusted."),
            S(heading="What beginners can do", body="A mix is a good choice. You can start with machines to learn the basics, and add light dumbbells as you gain confidence. Learn each movement with a light weight first, and ask a trainer to check your form."),
        ],
        key_takeaways=[
            "Free weights are controlled by you, which trains balance as well.",
            "Machines guide the movement and are simple to adjust.",
            "Both can build strength, and many people use both.",
            "Learn each exercise with light weights first.",
        ],
        safety_note="Adjust machines to fit your body before you start. Use a spotter or safety bars when lifting heavy free weights, and stop if you feel sharp pain.",
    ),
    "movement-patterns": A(
        title="Basic Movement Patterns",
        intro="Most strength exercises are built from a few basic movements. Learning these patterns helps you understand new exercises and plan a balanced session. The five common ones are push, pull, squat, hinge and carry.",
        sections=[
            S(heading="Push", body="A push moves weight away from your body or pushes your body away from something. Push-ups and shoulder presses are examples. They mainly use the chest, shoulders and the back of the arms."),
            S(heading="Pull", body="A pull brings weight toward your body or brings your body toward something. Rows and pull-ups are examples. They mainly use the back and the front of the arms."),
            S(heading="Squat", body="A squat means bending the hips and knees to lower your body, then standing back up. It is the pattern you use to sit down and stand up from a chair. It mainly trains the thighs and glutes."),
            S(heading="Hinge", body="A hinge means bending forward at the hips while your back stays straight and your knees bend only a little. A deadlift is an example. It mainly trains the glutes and the back of the thighs. It is the pattern you use to pick something up from the floor."),
            S(heading="Carry", body="A carry means holding weight while you walk. Carrying shopping bags is an everyday example. It trains your grip, your core and your posture."),
        ],
        key_takeaways=[
            "Push, pull, squat, hinge and carry are the five basic patterns.",
            "Push and pull train the upper body.",
            "Squat and hinge train the legs and hips.",
            "A balanced session includes a mix of patterns.",
        ],
        safety_note="Learn each pattern with body weight or light weights first. Stop if you feel sharp pain, and ask a qualified trainer to check your form, especially for hinges.",
    ),
    "major-muscle-groups": A(
        title="Major Muscle Groups",
        intro="Your body has hundreds of muscles, but workouts focus on a few major groups. Knowing them helps you read exercise instructions. This article also explains primary and secondary muscles.",
        sections=[
            S(heading="Upper body", body="The chest muscles push your arms forward. The back muscles pull your arms and hold your posture. The shoulder muscles lift your arms in many directions. The front of the upper arm bends the elbow. The back of the upper arm straightens it."),
            S(heading="Core", body="The core is the group of muscles around your middle. It includes the abdominal muscles at the front and the muscles along your spine. It keeps your trunk steady when you move."),
            S(heading="Lower body", body="The thighs have muscles on the front, which straighten the knee, and muscles on the back, which bend it. The glutes are the buttock muscles that extend the hip. The calves are at the back of the lower leg and lift your heel."),
            S(heading="Primary and secondary muscles", body="In an exercise, the primary muscle does most of the work. Secondary muscles help. In a push-up, the chest is the primary muscle. The shoulders and the back of the arms are secondary muscles. Exercise pages in this app list both."),
        ],
        key_takeaways=[
            "The main groups are the chest, back, shoulders, arms, core, glutes and legs.",
            "The core keeps your trunk steady.",
            "A primary muscle does most of the work in an exercise.",
            "Secondary muscles help the primary muscle.",
        ],
        safety_note="A balanced routine works muscles on the front and back of the body. Stop if you feel sharp pain, and ask a qualified trainer about any concerns.",
    ),
    "fibre": A(
        title="Dietary Fibre",
        intro="Fibre is the part of plant food that your body cannot fully digest. It passes through your gut and supports digestion. Fibre is found in fruit, vegetables, whole grains, legumes, nuts and seeds.",
        sections=[
            S(heading="Two main types", body="Soluble fibre dissolves in water and forms a gel. Oats, beans, lentils and many fruits contain it. Insoluble fibre does not dissolve. Wheat bran, whole grains and vegetable skins contain it. Most plant foods contain a mix of both."),
            S(heading="What fibre does", body="Fibre adds bulk to stool and helps food move through the gut. Soluble fibre can slow digestion, which may help you feel full for longer. Some fibre is food for the bacteria that live in your gut."),
            S(heading="Getting enough", body="Many people eat less fibre than recommended. Choose whole grains, add fruit and vegetables to meals, and include beans or lentils. Increase fibre slowly, because a sudden jump can cause gas or bloating."),
            S(heading="Drink water", body="Fibre works best with enough fluid. Drink water through the day, especially if you increase fibre."),
        ],
        key_takeaways=[
            "Fibre is plant material that the body cannot fully digest.",
            "Soluble and insoluble fibre do different jobs, and most plants have both.",
            "Fibre supports digestion and can help you feel full.",
            "Increase fibre slowly and drink enough water.",
        ],
        safety_note="This is general education, not personal nutrition advice. Talk to a doctor or registered dietitian if you have a digestive condition or ongoing stomach problems.",
    ),
    "exercise-intensity": A(
        title="Exercise Intensity",
        intro="Exercise intensity is how hard you are working. Knowing your intensity helps you pick a pace that is safe and useful. A simple way to judge it is to notice how you feel.",
        sections=[
            S(heading="Low, moderate and vigorous", body="At low intensity you can talk and even sing easily. At moderate intensity your breathing is faster and you can talk, but not sing. At vigorous intensity you can say only a few words before you need a breath."),
            S(heading="Rating of perceived exertion", body="Rating of perceived exertion, or RPE, is a simple scale for how hard the effort feels. A common version runs from 1 to 10. A 1 is very easy and a 10 is the hardest effort you can give. Most beginner sessions should feel like a 3 to 6."),
            S(heading="Using it", body="Check in with yourself during the session. If you are at an 8 or above and just started, slow down. If you feel you could do much more, you can increase the effort a little. The same activity can feel harder on some days, for example when you are tired or it is hot."),
            S(heading="Building up", body="Start easy and raise intensity gradually over weeks. Hard sessions are best mixed with easier ones, so your body can recover."),
        ],
        key_takeaways=[
            "Intensity is how hard you are working.",
            "The talk test is a simple guide: you can talk at moderate effort but not sing.",
            "RPE rates effort from 1 (very easy) to 10 (hardest).",
            "Beginners should mostly work at an easy to moderate effort.",
        ],
        safety_note="Stop and rest if you feel chest pain, dizziness or faintness. Check with a doctor before starting if you have a health condition or have not exercised for a long time.",
    ),
    "food-portions": A(
        title="Food Portions and Serving Sizes",
        intro="A serving size is the amount of food that the nutrition label's numbers are based on. Your portion is what you actually eat. These can be different, and that matters when you read a label.",
        sections=[
            S(heading="Serving and portion", body="A serving size is a set amount, such as 30 grams or one cup. It is chosen by the food maker or by guidelines. A portion is the amount you put on your plate. You can eat half a serving, or three servings."),
            S(heading="Reading labels", body="Labels list calories and nutrients per serving. Many also list values per 100 grams, which makes it easier to compare foods. If you eat two servings, double the numbers."),
            S(heading="Estimating portions", body="You do not need to weigh everything. Household measures such as cups, spoons, one roti or one slice are useful. Your hand is a rough guide: a fist is about one cup, and a palm is about one portion of meat or fish."),
            S(heading="Why portions matter", body="People tend to eat more from larger plates and bigger packs. Putting a portion on a plate, instead of eating from the package, can help you notice how much you are eating."),
        ],
        key_takeaways=[
            "A serving size is the amount the label numbers are based on.",
            "Your portion may be smaller or larger than a serving.",
            "Per-100-gram values make foods easier to compare.",
            "Cups, spoons and your hand give a rough guide.",
        ],
        safety_note="Portion advice here is general. If you are managing a health condition or have a history of disordered eating, talk to a doctor or registered dietitian before counting or restricting portions.",
    ),
    "sleep-and-recovery": A(
        title="Sleep and Recovery",
        intro="Sleep is when your body does a lot of its recovery. Getting enough sleep helps you train well and feel better. Poor sleep can make workouts feel harder.",
        sections=[
            S(heading="What happens during sleep", body="While you sleep, your body is at rest and many systems recover. Your body releases hormones that support normal growth and repair. Your brain also rests and sorts out what you learned during the day."),
            S(heading="How much sleep", body="Most adults do well with about 7 to 9 hours a night. Needs vary from person to person. If you wake up tired most days, you may need more."),
            S(heading="Sleep and training", body="After a short night, effort can feel harder and focus can drop. Sleep is one of the ways your body recovers from training, together with food and rest days. Regular sleep supports steady progress."),
            S(heading="Tips for better sleep", body="Go to bed and wake up at similar times each day. Keep your room dark, quiet and cool. Try to avoid screens and large meals close to bedtime. Caffeine late in the day can make it harder to fall asleep."),
        ],
        key_takeaways=[
            "Sleep is a key part of recovery.",
            "Most adults need about 7 to 9 hours a night.",
            "A short night can make training feel harder.",
            "A regular schedule and a calm bedroom help.",
        ],
        safety_note="See a doctor if you often cannot sleep, snore loudly, or feel very sleepy during the day. These can be signs of a sleep problem.",
    ),
    "sets-reps-and-rest": A(
        title="Sets, Reps and Rest",
        intro="Strength workouts are organised into reps, sets and rest. Knowing these words helps you follow any workout plan. You can also use them to build your own.",
        sections=[
            S(heading="Repetitions", body="A repetition, or rep, is one full movement of an exercise. One push-up, from start to finish, is one rep. Each rep usually has a lowering phase and a lifting phase."),
            S(heading="Sets", body="A set is a group of reps done one after another. Ten push-ups in a row is one set of ten reps. After a set, you rest, and then you can do another set."),
            S(heading="Rest", body="Rest between sets lets your muscles recover so that you can do the next set well. Rests of one to three minutes are common. Heavier or harder exercises usually need longer rests. If you feel out of breath or shaky, rest a little longer."),
            S(heading="A simple starting point", body="Many beginner plans use two or three sets of eight to twelve reps. Choose a weight that lets you finish the last reps with good form, but feels challenging. If you can do many more reps, you can increase the weight a little. These numbers are a common guide, not a rule."),
        ],
        key_takeaways=[
            "A rep is one full movement.",
            "A set is a group of reps done in a row.",
            "Rest between sets lets your muscles recover.",
            "Two or three sets of eight to twelve reps is a common beginner guide.",
        ],
        safety_note="Use a weight that lets you keep good form on every rep. Stop a set if you feel sharp pain, and ask a qualified trainer to check your technique.",
    ),
    "progressive-overload": A(
        title="Progressive Overload",
        intro="Progressive overload means gradually making your training a little harder over time. Your body adapts to the effort you give it. To keep improving, the effort needs to increase slowly.",
        sections=[
            S(heading="The idea", body="When you train, you place a stress on your body. With rest, your body adapts and becomes a little stronger. If you keep doing exactly the same workout, there is little new for the body to adapt to. A small, steady increase gives it a reason to keep improving."),
            S(heading="Ways to progress", body="You can lift a slightly heavier weight. You can do one or two more reps. You can add a set. You can shorten your rest a little, or move more slowly and with more control. Change only one thing at a time."),
            S(heading="A simple example", body="Say you can do three sets of eight reps with a certain weight. Next time, try for nine reps in each set. When you can do twelve reps in each set with good form, increase the weight a little and go back to eight reps."),
            S(heading="Go slowly", body="Progress is not a straight line. Some weeks you will feel strong and others you will not. Keep good form and do not add too much too soon. Rest days and sleep are part of the process."),
        ],
        key_takeaways=[
            "Progressive overload means slowly making training harder.",
            "You can add weight, reps, sets or control.",
            "Change one thing at a time and keep good form.",
            "Rest and sleep are part of progress.",
        ],
        safety_note="Increase effort slowly. If you feel sharp pain, or are tired all the time, take extra rest and ask a doctor or qualified trainer for advice.",
    ),
}


def main() -> None:
    with SessionLocal() as db:
        for slug, article in FIXES.items():
            t = db.scalar(select(LibraryTopic).where(LibraryTopic.slug == slug))
            if not t:
                print(f"! {slug} missing")
                continue
            body = lp.render(article)
            checks = content.check_text(body)
            t.body = body
            t.check_report = {"schema_ok": True, "checks": checks, "critic": {"ok": None, "issues": []},
                              "written_by": "assistant (manual rewrite after review, no LLM critic)",
                              "passed": not checks["issues"]}
            t.review_status, t.reviewed_by, t.reviewed_at = "draft", None, None
            db.execute(delete(LibraryChunk).where(LibraryChunk.topic_id == t.id))
            db.commit()
            print(f"~ {slug}: grade {checks['grade']} issues {checks['issues']}")


if __name__ == "__main__":
    main()
