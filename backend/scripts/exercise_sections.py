"""Fill the AI-written exercise sections by hand (B8 without an LLM) and run the automated checks (B9).

Sections are marked in ai_filled_sections so the UI can label them. Exercises stay 'draft' for review.py.
Run from the repo root:  python backend/scripts/exercise_sections.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.db import SessionLocal  # noqa: E402
from app.models import Exercise  # noqa: E402
from app.services import content  # noqa: E402

SECTIONS = ["setup", "common_mistakes", "technique_tips", "safety_notes"]

# slug -> (setup, common mistakes, tips, safety); each a list of bullet lines.
DATA = {
    "barbell-bench-press-medium-grip": (
        ["Set the bench flat and lie back with your eyes under the bar.", "Plant both feet flat on the floor.", "Grip the bar a little wider than shoulder width.", "Ask for a spotter or use safety bars, especially with heavier weights."],
        ["Bouncing the bar off your chest.", "Lifting your hips off the bench.", "Letting your wrists bend back.", "Flaring your elbows straight out to the sides."],
        ["Lower the bar slowly to the middle of your chest.", "Keep your shoulder blades pulled back and down.", "Breathe in on the way down and out as you press.", "Start with just the bar and add weight slowly."],
        ["Never lift heavy alone without a spotter or safety bars.", "Stop if you feel sharp pain in your shoulders or chest.", "Wrap your thumb around the bar so it cannot slip."],
    ),
    "dumbbell-bench-press": (
        ["Sit on the bench with a dumbbell on each thigh.", "Lie back and bring the dumbbells to chest level, with your palms facing forward.", "Plant both feet flat on the floor."],
        ["Letting the dumbbells drift too far apart.", "Dropping the weights too fast.", "Arching your lower back off the bench."],
        ["Press the dumbbells up until your arms are straight but not locked.", "Lower them slowly until your elbows are just below the bench.", "Start with light weights to learn the balance."],
        ["Use weights you can control for every rep.", "Ask a spotter to help you get the dumbbells into position when they are heavy.", "Stop if you feel sharp pain in your shoulders."],
    ),
    "pushups": (
        ["Place your hands on the floor slightly wider than your shoulders.", "Extend your legs behind you, with your weight on your toes.", "Make a straight line from your head to your heels."],
        ["Letting your hips sag or rise up.", "Lowering only a short way.", "Flaring your elbows straight out to the sides."],
        ["Brace your stomach and squeeze your glutes.", "Lower your chest toward the floor with control, then push back up.", "If it is too hard, do them with your hands on a bench or with your knees down."],
        ["Stop if you feel pain in your wrists or shoulders.", "Do not hold your breath.", "Choose an easier version if you cannot keep a straight body."],
    ),
    "dumbbell-flyes": (
        ["Lie on a flat bench with a dumbbell in each hand.", "Hold them above your chest with your palms facing each other.", "Keep a slight bend in your elbows."],
        ["Using weights that are too heavy.", "Bending and straightening the elbows during the movement.", "Lowering the weights too far."],
        ["Open your arms out in a wide arc, as if hugging a large tree.", "Lower until you feel a mild stretch in your chest.", "Bring the weights back together in the same arc.", "Use light weights."],
        ["Heavy flyes can strain the shoulders, so start light.", "Stop if you feel sharp pain in the front of your shoulder.", "Do not drop the dumbbells to the sides."],
    ),
    "incline-dumbbell-press": (
        ["Set the bench to a low incline, such as 30 to 45 degrees.", "Sit back with a dumbbell in each hand at shoulder height.", "Plant your feet flat on the floor."],
        ["Setting the bench too steep, which turns it into a shoulder press.", "Letting the weights drift apart.", "Arching your back."],
        ["Press up and slightly in until your arms are straight.", "Lower under control to your upper chest.", "Keep your shoulder blades pulled back."],
        ["Use light weights while you learn.", "Ask for help getting heavy dumbbells into position.", "Stop if you feel sharp shoulder pain."],
    ),
    "wide-grip-lat-pulldown": (
        ["Sit at the machine and adjust the thigh pad so your legs are held firmly.", "Grip the bar wider than your shoulders, with your palms facing forward.", "Lean back very slightly and keep your chest up."],
        ["Pulling the bar behind your neck.", "Leaning back too far and swinging.", "Shrugging your shoulders up to your ears."],
        ["Pull the bar down to your upper chest.", "Lead with your elbows, pulling them down and back.", "Return slowly until your arms are straight.", "Pick a weight you can control."],
        ["Do not pull the bar behind your head.", "Stop if you feel sharp pain in the shoulders.", "Do not let the weight stack slam down."],
    ),
    "seated-cable-rows": (
        ["Sit at the row machine with your feet on the footplates and your knees slightly bent.", "Hold the handle with your arms straight.", "Sit tall with your chest up."],
        ["Rocking your torso back and forth to move the weight.", "Shrugging your shoulders.", "Rounding your lower back."],
        ["Pull the handle toward your stomach.", "Squeeze your shoulder blades together at the end.", "Return slowly until your arms are straight.", "Keep your torso still."],
        ["Keep your back flat and do not round it.", "Stop if you feel sharp back pain.", "Use a weight you can control."],
    ),
    "bent-over-barbell-row": (
        ["Stand with your feet about shoulder width apart and the bar over your mid-foot.", "Bend your knees slightly and hinge forward at the hips.", "Grip the bar slightly wider than shoulder width, with your back flat."],
        ["Rounding your back.", "Standing up as you pull to swing the weight.", "Pulling the bar to the chest instead of the stomach."],
        ["Pull the bar toward your lower stomach.", "Keep your elbows close to your body.", "Lower slowly.", "Start with a very light bar until you learn the hip hinge."],
        ["Keep your back flat throughout.", "Use light weight first, since this can strain the lower back.", "Stop if you feel sharp back pain."],
    ),
    "one-arm-dumbbell-row": (
        ["Place one knee and the same-side hand on a bench.", "Hold a dumbbell in the other hand, with your arm straight.", "Keep your back flat and parallel to the floor."],
        ["Twisting your torso as you pull.", "Rounding your back.", "Using momentum to swing the weight."],
        ["Pull the dumbbell toward your hip.", "Keep your elbow close to your body.", "Lower the weight slowly.", "Do all reps on one side, then switch."],
        ["Choose a weight you can lift without twisting.", "Stop if you feel sharp pain in your back or shoulder.", "Place the weight down carefully."],
    ),
    "hyperextensions-back-extensions": (
        ["Position yourself face down on the bench with your ankles secured.", "Set the pad so that your hips can bend freely.", "Cross your arms over your chest."],
        ["Swinging up too fast.", "Arching your back past a straight line.", "Going down so far that your back rounds."],
        ["Lower slowly and come back up under control.", "Stop when your body is in a straight line.", "Start with body weight only."],
        ["Never swing your torso.", "Do not over-arch the lower back at the top.", "Stop if you feel sharp lower back pain, and check with a doctor if you have back problems."],
    ),
    "dumbbell-shoulder-press": (
        ["Sit on a bench with back support and a dumbbell in each hand.", "Hold the dumbbells at shoulder height with your palms facing forward.", "Plant your feet flat on the floor."],
        ["Arching your lower back as you press.", "Using weights that are too heavy.", "Pressing the dumbbells forward instead of up."],
        ["Press the dumbbells up until your arms are nearly straight.", "Lower slowly to shoulder height.", "Keep your stomach braced.", "Begin with light dumbbells."],
        ["Stop if you feel sharp shoulder pain or pinching.", "Do not lock your elbows hard at the top.", "Ask for help lifting heavy dumbbells into position."],
    ),
    "side-lateral-raise": (
        ["Stand with a dumbbell in each hand at your sides.", "Keep a slight bend in your elbows.", "Stand tall with your stomach braced."],
        ["Swinging the weights up with momentum.", "Raising your arms higher than shoulder height.", "Shrugging your shoulders."],
        ["Raise your arms out to the sides until they reach shoulder height.", "Lower slowly.", "Use very light weights."],
        ["Light weights are enough, since the shoulder muscles are small.", "Stop if you feel pinching in the shoulder."],
    ),
    "face-pull": (
        ["Set a rope attachment at a cable machine at about face height.", "Take the rope with both hands, palms facing in, and step back until your arms are straight.", "Stand tall with your feet shoulder width apart."],
        ["Using too much weight and leaning back.", "Pulling toward your chest instead of your face.", "Letting your elbows drop."],
        ["Pull the rope toward your face, spreading your hands apart as you pull.", "Keep your upper arms about parallel to the floor.", "Squeeze your shoulder blades together, then return slowly.", "Use a light weight."],
        ["Keep the weight light.", "Stop if you feel sharp shoulder pain.", "Do not lean back to pull."],
    ),
    "front-dumbbell-raise": (
        ["Stand with a dumbbell in each hand in front of your thighs.", "Keep a slight bend in your elbows.", "Stand tall and brace your stomach."],
        ["Swinging the weight up.", "Raising your arms above shoulder height.", "Leaning back."],
        ["Raise one or both arms to shoulder height.", "Lower slowly.", "Use light weights."],
        ["Use light weights and move with control.", "Stop if you feel pinching in the front of your shoulder."],
    ),
    "dumbbell-bicep-curl": (
        ["Stand with a dumbbell in each hand, arms by your sides.", "Turn your palms to face forward.", "Keep your elbows close to your body."],
        ["Swinging your body to lift the weight.", "Letting your elbows move forward.", "Dropping the weight quickly."],
        ["Curl the weights up toward your shoulders.", "Squeeze at the top, then lower slowly.", "Choose a weight you can lift with no swinging."],
        ["Do not arch your back.", "Stop if you feel sharp pain in your elbow or wrist."],
    ),
    "barbell-curl": (
        ["Stand holding a barbell with your palms facing up, hands shoulder width apart.", "Let the bar hang in front of your thighs.", "Keep your elbows by your sides."],
        ["Swinging your back to lift the bar.", "Moving your elbows forward.", "Using a bar that is too heavy."],
        ["Curl the bar up toward your chest.", "Lower slowly until your arms are straight.", "Keep your wrists straight."],
        ["Do not lean back.", "Stop if you feel sharp pain in your elbows or wrists.", "Start with a light bar."],
    ),
    "triceps-pushdown": (
        ["Attach a bar or rope to a high pulley.", "Stand close with your feet shoulder width apart and your elbows at your sides.", "Hold the handle with your forearms parallel to the floor."],
        ["Letting your elbows flare out.", "Leaning over the bar to push.", "Using momentum."],
        ["Press the handle down until your arms are straight.", "Return slowly, until your forearms are about parallel to the floor.", "Keep your elbows still."],
        ["Choose a weight you can control.", "Stop if you feel sharp elbow pain."],
    ),
    "standing-dumbbell-triceps-extension": (
        ["Stand holding one dumbbell with both hands.", "Raise it overhead with your arms straight.", "Stand tall and brace your stomach."],
        ["Letting your elbows flare outward.", "Arching your back.", "Using a heavy weight."],
        ["Lower the dumbbell behind your head by bending your elbows.", "Press it back up.", "Keep your upper arms still and close to your head."],
        ["Use a light weight first.", "Take care that the dumbbell does not hit your head.", "Stop if you feel sharp elbow or shoulder pain."],
    ),
    "triceps-overhead-extension-with-rope": (
        ["Attach a rope to a low pulley.", "Face away from the machine and grasp the rope with both hands.", "Stagger your stance and lean slightly forward for balance."],
        ["Letting your upper arms drift forward or flare out.", "Arching your lower back.", "Using a weight that makes you swing."],
        ["Start with your hands behind your head and your elbows pointing up.", "Straighten your elbows to raise the rope overhead, keeping your upper arms still.", "Squeeze your triceps at the top, then lower slowly."],
        ["Choose a light weight first.", "Stop if you feel sharp pain in your elbows or shoulders."],
    ),
    "reverse-grip-triceps-pushdown": (
        ["Attach a straight or e-z bar to a high pulley.", "Grip the bar with your palms facing up, hands shoulder width apart.", "Keep your elbows by your sides and your feet shoulder width apart."],
        ["Letting your elbows move away from your sides.", "Using your body to push the bar down.", "Raising the bar above chest height."],
        ["Lower the bar until your arms are straight, then raise it back toward your chest.", "Only your forearms should move.", "Squeeze your triceps as you push down."],
        ["Choose a weight you can control.", "Stop if you feel sharp elbow or wrist pain.", "Keep your grip relaxed to avoid wrist strain."],
    ),
    "lying-dumbbell-tricep-extension": (
        ["Lie on a flat bench holding two dumbbells above your chest.", "Keep your arms straight with your palms facing in.", "Tuck your elbows in and plant your feet firmly on the floor."],
        ["Letting your elbows flare out to the sides.", "Moving your upper arms during the lift.", "Lowering the weights too quickly."],
        ["Bend your elbows to lower the dumbbells toward your ears.", "Keep your upper arms still and straighten your arms back up.", "Start with light weights to learn the movement."],
        ["Use light weights and go only as low as you can control.", "Have a spotter help with the weights if they are heavy.", "Stop if you feel sharp elbow pain."],
    ),
    "tricep-dumbbell-kickback": (
        ["Hold a dumbbell in each hand, palms facing your body.", "Bend forward at the hips until your torso is almost parallel to the floor.", "Bend your elbows to 90 degrees, with your upper arms close to your sides."],
        ["Swinging your upper body to lift the weights.", "Letting your upper arms drop from their position.", "Arching your back or looking up."],
        ["Keep your upper arms still and straighten your arms behind you.", "Pause briefly with your arms fully extended.", "Lower slowly back to the starting position."],
        ["Keep your back straight and your head up.", "Use light weights while you learn.", "Stop if you feel sharp pain in your elbows or lower back."],
    ),
    "push-ups-close-triceps-position": (
        ["Start in a push-up position with your hands closer together than shoulder width.", "Keep your body in a straight line from head to heels.", "Hold your torso up at arm's length."],
        ["Letting your hips sag or rise up.", "Placing your hands too close, which strains the wrists.", "Lowering only a short way."],
        ["Lower your chest toward the floor, keeping your elbows close to your sides.", "Press back up using your triceps.", "If it is too hard, do them with your hands on a bench or with your knees down."],
        ["Stop if you feel pain in your wrists or elbows.", "Do not hold your breath.", "Choose an easier version if you cannot keep a straight body."],
    ),
    "bench-dips": (
        ["Sit on the edge of a sturdy bench and place your hands beside your hips, fingers pointing forward.", "Slide your hips off the bench and extend your legs in front of you.", "Keep your weight on your hands with your arms straight."],
        ["Letting your elbows flare out to the sides.", "Going too low, which strains the shoulders.", "Using a bench that can slide or tip."],
        ["Bend your elbows to lower your body until your upper arms are about parallel to the floor.", "Press back up using your triceps until your arms are straight.", "Keep your back close to the bench."],
        ["Make sure the bench is stable before you start.", "Bend your knees to make the exercise easier.", "Stop if you feel sharp pain in your shoulders or elbows."],
    ),
    "barbell-squat": (
        ["Set the bar on a rack at about shoulder height.", "Step under it and rest the bar across your upper back, not on your neck.", "Take a step back with your feet about shoulder width apart, toes slightly out."],
        ["Letting your knees cave in.", "Rounding your lower back.", "Lifting your heels off the floor.", "Leaning too far forward."],
        ["Sit down and back as if into a chair.", "Keep your chest up and your knees tracking over your toes.", "Go as low as you can with good form.", "Practise with body weight or just the bar first."],
        ["Use safety bars or a spotter.", "Never squat heavy without safety equipment.", "Stop if you feel sharp pain in your knees or back."],
    ),
    "goblet-squat": (
        ["Stand with your feet slightly wider than shoulder width, toes turned out a little.", "Hold a kettlebell or dumbbell close to your chest with both hands.", "Keep your elbows pointing down."],
        ["Letting your knees cave in.", "Leaning forward and dropping the weight.", "Lifting your heels."],
        ["Sit down between your legs, keeping your chest up.", "Use your elbows to nudge your knees out at the bottom.", "Push through your feet to stand.", "Good for learning the squat pattern."],
        ["Use a light weight first.", "Stop if you feel sharp knee or back pain.", "Go only as deep as you can with good form."],
    ),
    "leg-press": (
        ["Sit in the machine with your back flat against the seat.", "Place your feet on the platform about shoulder width apart.", "Release the safety handles."],
        ["Letting your lower back lift off the seat.", "Locking your knees at the top.", "Letting your knees cave inward."],
        ["Lower the platform slowly until your knees are bent to about 90 degrees.", "Push through your whole foot.", "Keep your knees in line with your toes."],
        ["Do not lock out your knees.", "Do not go so deep that your hips lift.", "Stop if you feel sharp knee pain."],
    ),
    "lying-leg-curls": (
        ["Lie face down on the machine with the pad above your heels.", "Line your knees up with the machine's pivot.", "Hold the handles."],
        ["Lifting your hips off the pad.", "Using momentum.", "Using a weight that is too heavy."],
        ["Curl your heels toward your glutes.", "Squeeze at the top.", "Lower slowly."],
        ["Stop if you feel a sharp pull in the back of the thigh.", "Choose a light weight and control the movement."],
    ),
    "leg-extensions": (
        ["Sit in the machine with your back against the pad.", "Place your ankles under the lower pad.", "Line your knees up with the machine's pivot."],
        ["Swinging the weight up.", "Locking your knees hard at the top.", "Lifting your hips off the seat."],
        ["Straighten your legs, pause, then lower slowly.", "Use a light weight."],
        ["Stop if you feel sharp knee pain.", "Do not lock your knees hard at the top.", "Be careful if you have a knee problem."],
    ),
    "standing-calf-raises": (
        ["Stand on the machine with your shoulders under the pads and the balls of your feet on the platform.", "Keep your knees almost straight.", "Let your heels drop below the platform."],
        ["Bouncing at the bottom.", "Bending your knees to move the weight.", "Using a short range of motion."],
        ["Rise up on your toes as high as you can.", "Pause at the top.", "Lower slowly until you feel a stretch."],
        ["Stop if you feel sharp pain in your calf or Achilles tendon.", "Use a weight you can control."],
    ),
    "dumbbell-lunges": (
        ["Stand tall with a dumbbell in each hand at your sides.", "Keep your chest up and your stomach braced."],
        ["Taking too short a step.", "Letting your front knee cave in.", "Leaning forward."],
        ["Step forward and lower until both knees are bent to about 90 degrees.", "Push through your front heel to return.", "Try body weight first."],
        ["Use a wall or rail for balance if needed.", "Stop if you feel sharp knee pain.", "Choose light weights while you learn."],
    ),
    "barbell-glute-bridge": (
        ["Sit on the floor with a loaded barbell over your hips, padded if you like.", "Lie back with your knees bent and your feet flat.", "Hold the bar steady with both hands."],
        ["Pushing through your toes.", "Over-arching your lower back at the top.", "Using a weight that is too heavy."],
        ["Push through your heels and lift your hips until your body forms a straight line.", "Squeeze your glutes at the top.", "Lower slowly.", "Start with body weight only."],
        ["Pad the bar to avoid bruising.", "Stop if you feel pain in your lower back.", "Start with a light weight."],
    ),
    "romanian-deadlift": (
        ["Stand with your feet hip width apart, holding the bar in front of your thighs.", "Hold it with your palms facing down, slightly wider than your hips.", "Soften your knees and keep your back flat."],
        ["Rounding your back.", "Bending the knees like a squat.", "Letting the bar drift away from your legs."],
        ["Push your hips back and lower the bar along your legs.", "Stop when you feel a stretch in your hamstrings.", "Squeeze your glutes to stand.", "Practise with a very light weight."],
        ["Keep your back flat at all times.", "Do not go lower than your flexibility allows.", "Stop if you feel sharp lower back pain."],
    ),
    "barbell-hip-thrust": (
        ["Sit on the floor with your upper back against the edge of a bench.", "Roll a padded barbell over your hips.", "Bend your knees and put your feet flat on the floor."],
        ["Over-arching your back at the top.", "Letting your feet slide.", "Using a weight that is too heavy."],
        ["Drive your hips up until your body is straight from shoulders to knees.", "Squeeze your glutes, then lower under control.", "Keep your chin tucked.", "Start with body weight."],
        ["Pad the bar.", "Stop if you feel pain in your lower back.", "Use a bench that will not slide."],
    ),
    "plank": (
        ["Lie face down.", "Place your forearms on the floor, with your elbows under your shoulders.", "Rise onto your forearms and toes."],
        ["Letting your hips sag.", "Raising your hips too high.", "Holding your breath."],
        ["Make a straight line from your head to your heels.", "Brace your stomach and squeeze your glutes.", "Breathe normally.", "Start with 10 to 20 seconds and build up."],
        ["Stop if you feel pain in your lower back.", "Rest when your form breaks down.", "Do the knee version if the full plank is too hard."],
    ),
    "crunches": (
        ["Lie on your back with your knees bent and your feet flat.", "Place your hands lightly beside your head, with your elbows wide.", "Press your lower back gently into the floor."],
        ["Pulling on your neck with your hands.", "Using momentum to lift.", "Sitting all the way up."],
        ["Lift your shoulders a few inches off the floor.", "Breathe out as you lift and in as you lower.", "Move slowly and keep the contraction for a second."],
        ["Do not pull on your head.", "Stop if you feel neck or back pain."],
    ),
    "hammer-curls": (
        ["Stand with a dumbbell in each hand, arms by your sides.", "Turn your palms to face your body, as if holding a hammer.", "Keep your elbows close to your body."],
        ["Swinging your body to lift the weight.", "Letting your elbows drift forward.", "Dropping the weight quickly."],
        ["Curl the weights up toward your shoulders without turning your wrists.", "Squeeze at the top, then lower slowly.", "Choose a weight you can lift with no swinging."],
        ["Do not arch your back.", "Stop if you feel sharp pain in your elbow or wrist."],
    ),
    "concentration-curls": (
        ["Sit on a bench with your legs apart and a dumbbell in one hand.", "Rest the back of that upper arm against your inner thigh.", "Let the weight hang with your arm straight."],
        ["Swinging your body to lift the weight.", "Lifting your elbow off your thigh.", "Using a weight that is too heavy."],
        ["Curl the dumbbell up toward your shoulder.", "Squeeze at the top, then lower slowly.", "Finish all reps on one arm, then switch."],
        ["Use a light weight while you learn the movement.", "Stop if you feel sharp pain in your elbow or wrist."],
    ),
    "incline-dumbbell-curl": (
        ["Set an incline bench to about 45 degrees and sit back with a dumbbell in each hand.", "Let your arms hang straight down with your palms facing forward.", "Keep your head and back against the bench."],
        ["Swinging the weights up.", "Lifting your shoulders off the bench.", "Not lowering the weights all the way."],
        ["Curl both weights up while keeping your upper arms still.", "Lower slowly until your arms are straight.", "Start light, because this position makes the curl harder."],
        ["Use light weights at first.", "Stop if you feel sharp pain in your shoulder or elbow."],
    ),
    "ez-bar-curl": (
        ["Stand holding an EZ-bar with an underhand grip on the angled parts.", "Keep your arms straight down and your elbows close to your sides.", "Stand tall with your chest up."],
        ["Swinging your body to lift the bar.", "Letting your elbows move forward.", "Dropping the bar quickly."],
        ["Curl the bar up toward your chest.", "Squeeze at the top, then lower slowly.", "The angled bar is easier on your wrists than a straight bar."],
        ["Do not arch your back.", "Stop if you feel sharp pain in your elbow or wrist."],
    ),
    "standing-biceps-cable-curl": (
        ["Attach a straight or EZ bar to a low pulley and hold it with an underhand grip.", "Stand a step back from the machine with your elbows by your sides.", "Stand tall with your chest up."],
        ["Leaning back to lift the weight.", "Letting your elbows move forward.", "Letting the weight stack drop at the bottom."],
        ["Curl the bar toward your chest.", "Squeeze at the top, then lower slowly.", "The cable keeps tension on your arms through the whole movement."],
        ["Choose a weight you can control for every rep.", "Stop if you feel sharp pain in your elbow or wrist."],
    ),
    "machine-bicep-curl": (
        ["Adjust the seat so your upper arms rest flat on the pad.", "Hold the handles with your palms facing up.", "Choose a light weight to start."],
        ["Lifting your shoulders or elbows off the pad.", "Using momentum to lift.", "Letting the weight drop fast."],
        ["Curl the handles toward your shoulders.", "Squeeze at the top, then lower slowly.", "Ask gym staff to help you set up the machine the first time."],
        ["Stop if you feel sharp pain in your elbow or wrist.", "Do not lift more than you can control."],
    ),
    "seated-dumbbell-palms-up-wrist-curl": (
        ["Sit on a bench holding a dumbbell with your palm facing up.", "Rest your forearm along your thigh so your wrist hangs past your knee.", "Keep your forearm still."],
        ["Lifting your forearm off your thigh.", "Using a weight that is too heavy.", "Moving fast instead of slowly."],
        ["Lower the weight by opening your hand, then curl it back up with your wrist.", "Move slowly through the full range.", "Start with a very light weight."],
        ["Use a light weight, because the wrist is a small joint.", "Stop if you feel pain in your wrist or forearm."],
    ),
    "seated-dumbbell-palms-down-wrist-curl": (
        ["Sit on a bench holding a dumbbell with your palm facing down.", "Rest your forearm along your thigh so your wrist hangs past your knee.", "Keep your forearm still."],
        ["Lifting your forearm off your thigh.", "Using a weight that is too heavy.", "Moving fast instead of slowly."],
        ["Lower the weight by bending your wrist down, then lift it back up.", "Move slowly through the full range.", "Start with a very light weight."],
        ["Use a light weight, because the wrist is a small joint.", "Stop if you feel pain in your wrist or forearm."],
    ),
}

EXECUTION_EXTRA = {
    "concentration-curls": [
        "Sit down on a flat bench with one dumbbell in front of you between your legs. Your legs should be spread with your knees bent and feet on the floor.",
        "Use your right arm to pick the dumbbell up. Place the back of your right upper arm on the top of your inner right thigh. Rotate the palm of your hand until it is facing forward away from your thigh. Your arm should be extended and the dumbbell should be above the floor. This is your starting position.",
        "While holding the upper arm still, curl the weight forward and breathe out. Only the forearm should move. Continue until the dumbbell is at shoulder level. At the top, keep your little finger higher than your thumb for a good contraction. Hold for a second as you squeeze the biceps.",
        "Slowly bring the dumbbell back to the starting position as you breathe in. Avoid swinging motions at any time.",
        "Repeat for the recommended number of repetitions, then repeat with the left arm.",
    ],
    "face-pull": [
        "Facing a high pulley with a rope attachment, hold one end in each hand and step back so your arms are straight.",
        "Pull the rope toward your face, spreading your hands apart as you pull. Keep your upper arms about parallel to the floor.",
        "Squeeze your shoulder blades together, then return slowly to the start.",
    ],
    "plank": [
        "Get into a prone position on the floor, supporting your weight on your toes and your forearms. Your arms are bent and directly below the shoulder.",
        "Keep your body straight from head to heels at all times, and hold this position as long as you can with good form.",
        "To increase difficulty, an arm or leg can be raised.",
    ],
}


def bullets(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


def main() -> None:
    with SessionLocal() as db:
        for slug, (setup, mistakes, tips, safety) in DATA.items():
            e = db.scalar(select(Exercise).where(Exercise.slug == slug))
            if not e:
                print(f"! {slug} missing")
                continue
            e.setup, e.common_mistakes, e.technique_tips, e.safety_notes = map(bullets, (setup, mistakes, tips, safety))
            filled = list(SECTIONS)
            if slug in EXECUTION_EXTRA:
                e.execution = "\n".join(f"{i}. {s}" for i, s in enumerate(EXECUTION_EXTRA[slug], 1))
                filled.append("execution")
            e.ai_filled_sections = filled
            text = "\n\n".join([e.setup, e.common_mistakes, e.technique_tips, e.safety_notes, e.execution])
            checks = content.check_text(text, max_grade=12)
            e.check_report = {"checks": checks, "critic": {"ok": None, "issues": []},
                              "written_by": "assistant (manual sections, no LLM critic)", "passed": not checks["issues"]}
            print(f"~ {slug}: grade {checks['grade']} issues {checks['issues']}")
        db.commit()


if __name__ == "__main__":
    main()
