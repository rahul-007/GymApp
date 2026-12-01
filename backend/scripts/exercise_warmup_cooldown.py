"""Add hand-written warm-up and cool-down exercises as drafts (no LLM, no external dataset).

They stay 'draft' until approved with review.py. Run from the repo root:
  python backend/scripts/exercise_warmup_cooldown.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import Exercise  # noqa: E402
from app.services import content  # noqa: E402

SECTIONS = ["setup", "execution", "common_mistakes", "technique_tips", "safety_notes"]

# slug -> (name, phase, primary muscles, steps, setup, mistakes, tips, safety)
DATA = {
    "arm-circles": (
        "Arm Circles", "warmup", ["shoulders"],
        ["Stand tall and raise both arms out to the sides at shoulder height.", "Make small circles forward for about 10 reps.", "Make the circles a little bigger.", "Reverse the direction and repeat."],
        ["Stand with your feet hip-width apart.", "Leave enough room so your hands do not hit anything."],
        ["Shrugging your shoulders up to your ears.", "Moving too fast and swinging the arms."],
        ["Keep your arms level with your shoulders.", "Start with small circles and build up slowly."],
        ["Stop if you feel a pinch or sharp pain in your shoulder."],
    ),
    "leg-swings": (
        "Leg Swings", "warmup", ["hamstrings", "quadriceps", "glutes"],
        ["Hold a wall or rack for balance.", "Swing one leg forward and back about 10 times.", "Face the wall and swing the same leg side to side about 10 times.", "Switch legs and repeat."],
        ["Stand next to a wall or sturdy rack.", "Stand tall on one leg."],
        ["Leaning the upper body forward and back.", "Swinging so hard that you lose balance."],
        ["Start with small swings and let them grow a little each rep.", "Keep your standing knee soft."],
        ["Keep a hand on the support at all times.", "Stop if you feel pain in your hip or back."],
    ),
    "cat-cow": (
        "Cat-Cow", "warmup", ["lower back", "abdominals"],
        ["Get on your hands and knees, with your hands under your shoulders and your knees under your hips.", "Breathe in and let your belly drop as you look slightly up.", "Breathe out and round your back toward the ceiling, tucking your chin.", "Repeat slowly for 8 to 10 reps."],
        ["Use a mat or a soft floor.", "Keep your head in line with your spine."],
        ["Moving too fast.", "Pushing the movement into pain."],
        ["Match each movement with your breath.", "Move one bone of the spine at a time."],
        ["Stop if you feel sharp pain in your back, wrists or knees.", "Place a folded towel under your knees if they feel sore."],
    ),
    "bodyweight-squat": (
        "Bodyweight Squat", "warmup", ["quadriceps", "glutes"],
        ["Stand with your feet about shoulder-width apart.", "Push your hips back and bend your knees as if sitting in a chair.", "Go down as far as you can with a flat back and heels on the floor.", "Stand up and repeat for 10 reps."],
        ["Point your toes slightly outward.", "Hold your arms out in front for balance."],
        ["Letting your knees cave inward.", "Lifting your heels off the floor.", "Rounding your lower back."],
        ["Keep your chest up and look straight ahead.", "Push your knees out in line with your toes."],
        ["Stop if you feel pain in your knees or back.", "Squat to a chair if you cannot keep your balance."],
    ),
    "hip-circles": (
        "Hip Circles", "warmup", ["glutes", "abductors"],
        ["Stand with your feet slightly wider than your hips and your hands on your hips.", "Slowly draw a big circle with your hips for about 8 reps.", "Reverse the direction and repeat."],
        ["Keep your knees soft.", "Keep your shoulders still and relaxed."],
        ["Making the circles too small.", "Moving the shoulders instead of the hips."],
        ["Imagine the hips drawing a circle on the floor.", "Move smoothly, not in jerks."],
        ["Stop if you feel pain in your hips or lower back."],
    ),
    "standing-hamstring-stretch": (
        "Standing Hamstring Stretch", "cooldown", ["hamstrings"],
        ["Stand and place one heel on a low step, with your leg straight.", "Keep your back straight and lean forward from the hips until you feel a mild stretch behind the thigh.", "Hold for 20 to 30 seconds, breathing slowly.", "Switch legs."],
        ["Use a low, stable step or bench.", "Stand close enough to a wall to steady yourself."],
        ["Rounding your back to reach further.", "Bouncing in the stretch.", "Locking the knee hard."],
        ["Keep a tiny bend in the knee if it feels better.", "Breathe out as you lean forward."],
        ["You should feel a mild pull, never pain.", "Stop if you feel sharp pain or tingling down the leg."],
    ),
    "standing-quad-stretch": (
        "Standing Quad Stretch", "cooldown", ["quadriceps"],
        ["Hold a wall for balance.", "Bend one knee and hold that foot behind you.", "Keep your knees close together and your hips pushed slightly forward.", "Hold for 20 to 30 seconds, then switch legs."],
        ["Stand tall next to a wall.", "Keep your standing knee soft."],
        ["Arching your lower back.", "Pulling the heel hard into the glute.", "Letting the knee drift out to the side."],
        ["Squeeze your glute on the stretching side.", "Look at a fixed point to help your balance."],
        ["Stop if you feel pain in your knee.", "Use a strap or towel around the ankle if you cannot reach your foot."],
    ),
    "chest-doorway-stretch": (
        "Doorway Chest Stretch", "cooldown", ["chest", "shoulders"],
        ["Stand in a doorway and place your forearm on the frame, with your elbow bent at about 90 degrees.", "Step forward gently with one foot until you feel a mild stretch across your chest.", "Hold for 20 to 30 seconds, then switch arms."],
        ["Keep your elbow near shoulder height.", "Stand tall with your ribs down."],
        ["Stepping too far forward.", "Arching your lower back.", "Shrugging your shoulder."],
        ["Try a slightly higher or lower elbow to feel different parts of the chest.", "Breathe slowly."],
        ["Stop if you feel pain in the front of your shoulder or numbness in your arm."],
    ),
    "childs-pose": (
        "Child's Pose", "cooldown", ["lower back", "lats"],
        ["Kneel on the floor with your big toes together and your knees apart.", "Sit your hips back toward your heels.", "Reach your arms forward on the floor and rest your forehead down.", "Hold for 30 to 60 seconds, breathing slowly."],
        ["Use a mat or a soft floor.", "Place a pillow under your hips or knees if needed."],
        ["Forcing the hips down.", "Holding your breath."],
        ["Breathe into your back and let it relax.", "Walk your hands a little to one side to stretch the side of your body."],
        ["Skip this pose if it hurts your knees.", "Stop if you feel sharp pain in your back or hips."],
    ),
    "standing-calf-stretch": (
        "Wall Calf Stretch", "cooldown", ["calves"],
        ["Stand facing a wall with your hands on it at chest height.", "Step one foot back and keep that leg straight, with the heel on the floor.", "Bend the front knee until you feel a mild stretch in the back calf.", "Hold for 20 to 30 seconds, then switch legs."],
        ["Point both feet straight ahead.", "Keep your back heel down."],
        ["Lifting the back heel.", "Turning the back foot outward.", "Bouncing."],
        ["Move the back foot further away for a stronger stretch.", "Bend the back knee slightly to reach the lower calf."],
        ["Stop if you feel pain in your Achilles tendon or the back of your knee."],
    ),
}


def bullets(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


def main() -> None:
    init_db()
    with SessionLocal() as db:
        for slug, (name, phase, muscles, steps, setup, mistakes, tips, safety) in DATA.items():
            if db.scalar(select(Exercise).where(Exercise.slug == slug)):
                print(f"= {slug} exists")
                continue
            e = Exercise(
                slug=slug, name=name, phase=phase, category="stretching", equipment="body only",
                primary_muscles=muscles, secondary_muscles=[],
                setup=bullets(setup), execution="\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)),
                common_mistakes=bullets(mistakes), technique_tips=bullets(tips), safety_notes=bullets(safety),
                ai_filled_sections=list(SECTIONS), review_status="draft",
            )
            text = "\n\n".join([e.setup, e.execution, e.common_mistakes, e.technique_tips, e.safety_notes])
            checks = content.check_text(text, max_grade=12)
            e.check_report = {"checks": checks, "critic": {"ok": None, "issues": []},
                              "written_by": "assistant (manual, no LLM critic)", "passed": not checks["issues"]}
            db.add(e)
            print(f"+ {slug} ({phase}): grade {checks['grade']} issues {checks['issues']}")
        db.commit()


if __name__ == "__main__":
    main()
