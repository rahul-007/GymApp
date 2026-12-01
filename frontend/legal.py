import os

SUPPORT_EMAIL = os.environ.get("SUPPORT_EMAIL", "")

SUPPORT = (
    f"Questions or problems? Email {SUPPORT_EMAIL} or use Report a problem in the sidebar."
    if SUPPORT_EMAIL else "Questions or problems? Use Report a problem in the sidebar."
)

TERMS = f"""
**Draft terms and disclaimer. Have this reviewed before launch.**

**Educational use only**
- This app gives general fitness, exercise and nutrition information for beginners. It is not medical advice,
  diagnosis or treatment, and it does not replace a doctor, physiotherapist or registered dietitian.
- Talk to a qualified professional before starting or changing an exercise or diet plan, especially if you have a
  health condition, injury, or are pregnant. Stop and seek help if you feel pain, dizziness or unwell.

**Accuracy**
- Library articles and exercise pages are reviewed before publishing, with sources shown. AI answers outside the
  library are labelled and are not reviewed, and may be wrong.
- Nutrition values are estimates. Database values are typical, and AI estimates are not from a verified database.
  Check amounts and edit anything that looks wrong.

**Your use**
- You are responsible for how you use the information and for exercising safely.
- Do not use the app to get advice on eating disorders, injuries, medication or medical conditions.
- To the extent the law allows, the app is provided as is, without warranties.

**Sources and licences**
- Exercise data, images and food data come from open sources. The source and licence are shown on each page.

{SUPPORT}
"""
