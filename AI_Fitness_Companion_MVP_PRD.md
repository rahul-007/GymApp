# AI Fitness Learning & Execution Companion
## MVP Product Requirements Document

**Document status:** Draft for MVP definition  
**Product type:** AI-powered fitness companion for complete gym beginners  
**Initial scope:** Fitness education, exercise execution guidance, and nutrition tracking

---

## 1. Product overview

### 1.1 Product vision

Help people who are new to strength training learn fitness fundamentals, perform gym exercises with greater confidence, and understand their daily nutritional intake through simple, personalized and interactive guidance.

### 1.2 Product positioning

An AI-powered fitness companion that helps gym beginners learn fitness fundamentals, perform exercises correctly, and understand their daily nutrition.

### 1.3 Product principle

**Complement the gym trainer; do not replace the trainer's workout or diet plan.**

The initial product assumes that users may already receive a workout plan and diet guidance from their gym or trainer. The MVP focuses on the problems that remain: understanding fitness concepts, executing prescribed exercises, and tracking what they eat.

### 1.4 Target audience

- People who have recently joined a gym.
- Complete beginners with little or no strength-training knowledge.
- People who have a trainer-provided workout or diet plan but need help understanding and following it.
- Users who find manual calorie and macronutrient tracking difficult.

The initial experience should be beginner-first. It should use plain language, explain terminology, and never make users feel embarrassed about asking basic questions.

---

## 2. Problem statement

A new gym member often depends heavily on a personal trainer to learn basic strength-training concepts and exercise techniques. A trainer may demonstrate an exercise once, but the user may forget the details or feel unsure when training independently.

At the same time, users may not understand how much protein, calories, carbohydrates, fats, or fibre they consume each day. Manually searching for every food item, estimating portions, and calculating nutritional values is time-consuming and discourages consistent tracking.

The MVP addresses three problems:

1. **Learn:** Beginners lack accessible, understandable fitness education and a place to ask questions.
2. **Execute:** Beginners are unsure how to set up equipment and perform exercises with appropriate technique.
3. **Track:** Beginners find it difficult to record meals and understand their daily nutritional intake.

---

## 3. MVP goals and non-goals

### 3.1 Goals

- Provide a conversational, beginner-friendly fitness education experience.
- Help users find exercises and understand how to perform them.
- Provide visual exercise demonstrations and clear technique instructions.
- Make daily food logging quick through natural-language input.
- Calculate and display estimated calories, protein, carbohydrates, fats, and fibre.
- Make estimates transparent and allow users to correct food items and portions.
- Deliver a simple, coherent experience across the three pillars.

### 3.2 Explicit non-goals for the initial MVP

The MVP will not:

- Generate or replace a user's gym workout plan.
- Generate or replace a prescribed diet plan.
- Schedule workouts or manage training calendars.
- Provide medical diagnosis, treatment, or rehabilitation advice.
- Claim to provide reliable real-time camera-based exercise-form correction.
- Build a social fitness community or leaderboard.
- Require wearable-device integrations.
- Provide advanced body-composition analysis or predictive fitness outcomes.
- Autonomously change a user's prescribed training or nutrition plan.

These may be considered in later phases after user validation.

---

## 4. Product pillars and capabilities

## 4.1 Pillar A — AI fitness education

### Problem

Beginners may not understand muscle groups, strength-training terminology, nutrition fundamentals, or recovery. They need explanations that are appropriate to their knowledge level and an easy way to ask follow-up questions.

### Proposed solution

A knowledge-first fitness learning experience with two complementary entry points:

1. **Browse and learn (default):** When users open Learn, show the available content from the curated fitness knowledge library by default. Users can explore the full library through organized categories, topics, and article/detail views without having to ask a question first.
2. **Ask through chat:** Users can open chat and explicitly choose whether to ask a question using the curated library or ask a general fitness question beyond the library.

The experience should explain concepts in simple language, use practical examples, and support follow-up questions. The library is the default starting experience; chat is an additional way to explore and clarify knowledge, not a replacement for browsing the content.

### Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| EDU-01 | On opening Learn, users see the available curated knowledge-library content by default, without needing to start a chat. | P0 |
| EDU-02 | The library is organized into beginner-friendly categories and topics; users can browse and open individual content items. | P0 |
| EDU-03 | Users can start a chat and explicitly select **Ask from my library** or **Ask a general question**. | P0 |
| EDU-04 | In library mode, answers are grounded in the curated knowledge library and identify relevant source content where available. | P0 |
| EDU-05 | In general mode, users can ask broader fitness questions that may go beyond the curated library; the assistant must communicate uncertainty and follow product safety rules. | P0 |
| EDU-06 | Answers use plain, beginner-friendly language and explain unfamiliar terms. | P0 |
| EDU-07 | The library covers major muscle groups, strength-training fundamentals, exercise concepts, nutrition basics, and recovery. | P0 |
| EDU-08 | The assistant can explain major muscle groups and their functions. | P0 |
| EDU-09 | The assistant can explain sets, reps, rest periods, training frequency, and progressive overload. | P0 |
| EDU-10 | The assistant can explain calories, protein, carbohydrates, fats, fibre, hydration, and basic nutrition concepts. | P0 |
| EDU-11 | The assistant can explain recovery concepts such as rest, sleep, soreness, and mobility. | P0 |
| EDU-12 | The assistant retains relevant conversational context during a chat so users can ask follow-up questions. | P0 |
| EDU-13 | The assistant adapts the depth and vocabulary of explanations to a beginner's experience level. | P0 |
| EDU-14 | The assistant distinguishes general education from personalized or medical advice and escalates appropriately. | P0 |
| EDU-15 | Users can move from a library topic/article into a chat with that content as context. | P0 |
| EDU-16 | Users can switch chat mode or start a new chat in either library-grounded or general-question mode, with the active mode clearly visible. | P0 |
| EDU-17 | Library content is generated with AI, stored with source references, and shown to users with those references. Where the library has no answer, the LLM fallback is used and clearly labelled as not library-backed. | P0 |

### Default Learn experience and content organization

The Learn landing page must display the knowledge library by default. It should not open as an empty chat screen or require users to know what to ask.

Suggested initial library categories:

- **Fitness fundamentals:** strength training, cardio, sets, reps, intensity, progressive overload, training frequency.
- **Muscles and anatomy:** major muscle groups, what they do, primary vs. secondary muscles.
- **Exercise fundamentals:** movement patterns, equipment basics, exercise terminology.
- **Nutrition basics:** calories, protein, carbohydrates, fats, fibre, hydration, food portions.
- **Recovery and wellbeing:** rest days, sleep, soreness, warm-up, cool-down, mobility.

Each category should show its available topics/articles. Opening a topic displays the full reviewed learning content. The library should be populated from a curated content catalogue, and the interface should make it clear when a category has no content yet rather than implying coverage that does not exist.

### Two chat modes

When a user opens chat from Learn, show two explicit choices:

- **Ask from my library:** Answer using the curated knowledge library as the source of truth. Retrieve relevant content, keep the answer grounded in those materials, and show the source topic/article when available. If the library does not contain enough information, say so rather than inventing a library-backed answer.
- **Ask a general question:** Answer broader fitness questions that may not be covered in the library. Use reliable general knowledge, keep explanations beginner-friendly, and apply the same safety boundaries. Do not imply that the answer came from the library.

The active mode must remain visible throughout the conversation. A user should be able to switch modes deliberately; changing modes should be clear about whether the existing conversation context is carried forward or a new conversation is started.

### Example questions

- What are the major muscle groups in the human body?
- What is progressive overload?
- What is the difference between sets and repetitions?
- Why do I need rest days?
- Why is protein important for muscle growth?
- What is the difference between strength training and cardio?
- What does it mean when an exercise targets primary and secondary muscles?

### Example interaction

**User:** What is progressive overload?

**Assistant:** Progressive overload means gradually increasing the challenge placed on your muscles as you get stronger. This could mean adding a small amount of weight, doing more repetitions with good technique, or improving control. For example, if you can comfortably complete 3 sets of 10 repetitions at a particular weight, your training plan may eventually progress to 3 sets of 12. Progress should be gradual and technique should remain controlled.

### Acceptance criteria

- Opening Learn displays the knowledge library and its available categories/topics by default.
- A user can browse the library and open a topic without starting a chat.
- A user can start a chat and choose either library-grounded questions or general questions.
- The active chat mode is visible and consistently respected by the assistant.
- Library-mode answers are grounded in retrieved library content and provide source references where available.
- If the library lacks an answer, the assistant says so and does not present an unsupported response as library content.
- General-mode answers can go beyond the library but remain beginner-friendly, cautious, and safety-aware.
- A user can submit a question and receive a relevant answer in either mode.
- Follow-up questions can refer to information in the current conversation.
- The answer is understandable to a person with no gym experience.
- The assistant does not invent medical facts or present uncertain guidance as certain.
- Safety-sensitive questions trigger cautious guidance and referral to an appropriate professional.

---

## 4.2 Pillar B — Exercise execution coach

### Problem

A beginner may receive an exercise name in a trainer-provided plan without remembering how to perform it. They may be unsure about equipment setup, starting position, movement, breathing, range of motion, or common technique mistakes.

### Proposed solution

An exercise library with visual demonstrations and structured, step-by-step instructions. Users can search for an exercise, understand the muscles involved, view the demonstration, and ask questions in the context of that exercise.

### Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| EXE-01 | Users can search the exercise library by exercise name. | P0 |
| EXE-02 | Users can browse exercises by target muscle group. | P0 |
| EXE-03 | Each exercise page identifies primary and secondary muscles where supported by reviewed content. | P0 |
| EXE-04 | Each exercise page provides a clear visual demonstration (video, animation, or approved images). | P0 |
| EXE-05 | Each exercise page explains equipment and setup. | P0 |
| EXE-06 | Each exercise page explains the starting position and movement steps. | P0 |
| EXE-07 | Each exercise page highlights common mistakes and practical technique cues. | P0 |
| EXE-08 | Users can ask questions about the exercise currently being viewed. | P0 |
| EXE-09 | The assistant uses the selected exercise as context when answering exercise questions. | P0 |
| EXE-10 | Exercise content includes appropriate safety notes and limitations. | P0 |
| EXE-11 | Users can save or bookmark frequently used exercises. | P1 |
| EXE-12 | Users can filter exercises by equipment or exercise category. | P1 |
| EXE-13 | Each exercise page shows the source and licence of its content and media. | P0 |
| EXE-14 | If an exercise is not in the content store, an LLM fallback (multimodal where an image is provided) gives guidance labelled "AI-generated, not reviewed" with stronger safety wording. | P0 |

### Exercise detail-page structure

Each exercise should have a consistent content template:

1. **Exercise name**
2. **Target muscles**
   - Primary muscles.
   - Secondary muscles.
3. **Equipment required**
4. **Visual demonstration**
5. **Setup**
   - Machine or equipment adjustment.
   - Body position.
   - Grip or stance, where relevant.
6. **Execution**
   - Starting position.
   - Movement steps.
   - Controlled return.
   - Breathing cues, where appropriate.
7. **Common mistakes**
8. **Technique tips**
9. **Safety notes**
10. **Ask the AI about this exercise**

### Example: Lat Pulldown

**Target muscles**
- Primary: Latissimus dorsi.
- Secondary: Biceps and upper-back muscles.

**Setup**
- Sit on the machine and adjust the thigh pads.
- Select a manageable starting resistance.
- Hold the bar with a comfortable grip.
- Position the torso upright and stable.

**Execution**
- Begin with arms extended without forcing the shoulder joints.
- Pull the bar towards the upper chest while keeping the torso controlled.
- Guide the elbows downwards.
- Return the bar slowly and with control.

**Common mistakes**
- Using momentum or excessive backward lean.
- Pulling the bar behind the neck.
- Using a load that prevents controlled movement.
- Shortening the movement to lift more weight.

The final instructions must be reviewed by a qualified fitness professional and adapted to the equipment and individual circumstances.

### Example contextual questions

- I feel this exercise more in my arms than my back. What could be happening?
- Where should the bar come down?
- How should I adjust the thigh pads?
- What is the difference between a lat pulldown and a seated row?

### Acceptance criteria

- Users can find an exercise by name.
- Users can browse exercises by muscle group.
- An exercise page contains a demonstration and the required instruction sections.
- The exercise-specific chat answers with reference to the selected exercise.
- Content is reviewed and does not encourage users to push through pain or lift beyond their capability.

### MVP content strategy

Start with a curated set of commonly used beginner gym exercises rather than attempting to cover every exercise. Prioritize common machine and free-weight movements across chest, back, shoulders, arms, legs, glutes, and core.

Use properly licensed or original demonstration media. Do not assume that arbitrary online exercise videos or images can be reused.

### Future enhancement — camera-based form feedback

Real-time camera analysis could eventually help users understand visible movement patterns. It is not part of the MVP because reliable form assessment requires careful computer-vision validation, suitable camera positioning, individual-context handling, and strong safety controls. The initial product should provide demonstrations and educational guidance without claiming to certify a user's form.

---

## 4.3 Pillar C — AI nutrition tracker

### Problem

Users often do not know how much energy and which nutrients they consume throughout the day. Manual food logging is tedious, especially for home-cooked meals with variable recipes and portions.

### Proposed solution

A nutrition diary that lets users describe meals naturally, identifies foods and portions for confirmation, and calculates nutritional estimates using a structured food-composition database.

### Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| NUT-01 | Users can log food using natural-language text. | P0 |
| NUT-02 | The system identifies food items from the user's description. | P0 |
| NUT-03 | The system asks for missing portion details when needed. | P0 |
| NUT-04 | Users can review and correct identified foods and quantities before saving. | P0 |
| NUT-05 | The system maps confirmed foods and portions to a nutrition database. | P0 |
| NUT-06 | The calculation engine totals calories, protein, carbohydrates, fats, and fibre. | P0 |
| NUT-07 | Users can view a daily summary of consumed nutrients. | P0 |
| NUT-08 | Users can view consumed versus target values when targets have been configured. | P0 |
| NUT-09 | Users can edit or delete a food entry. | P0 |
| NUT-10 | Users can view meal and daily food history. | P0 |
| NUT-11 | Users can save frequently consumed meals for quick reuse. | P1 |
| NUT-12 | Users can log food through voice input. | P1 |
| NUT-13 | Users can submit a meal photograph for food identification and portion estimation. | P1 |
| NUT-14 | The system clearly labels nutritional values as estimates when inputs or database matches are uncertain. | P0 |
| NUT-15 | The system supports common Indian foods, household measures, and mixed meals. | P0 |
| NUT-16 | Every food record shows its data source (for example ICMR-NIN or USDA) as a reference to the end user. | P0 |
| NUT-17 | If a food is not in the content store, an LLM fallback (multimodal where an image is provided) proposes an estimate. It is labelled "AI estimate, not from a verified database", is editable by the user, and is never presented as a sourced value. | P0 |

### Supported nutrients

- Energy (kcal)
- Protein (g)
- Carbohydrates (g)
- Total fat (g)
- Dietary fibre (g)

Additional nutrients may be considered later, but should not complicate the first release.

### Example text-logging journey

User enters:

"I had two boiled eggs, two idlis, one bowl of sambar and one glass of milk."

The application should:

1. Identify the four food items.
2. Estimate or ask for serving sizes (for example, egg size, idli size, sambar volume, and milk volume/type).
3. Show the recognized foods and estimated quantities for user confirmation.
4. Retrieve nutrient values from the selected food database.
5. Calculate meal totals.
6. Save the meal to the user's daily diary.
7. Update the daily dashboard.

### Illustrative meal summary

| Nutrient | Estimated amount |
|---|---:|
| Calories | 550 kcal |
| Protein | 28 g |
| Carbohydrates | 65 g |
| Fat | 18 g |
| Fibre | 5 g |

These are illustrative figures only. Actual values depend on serving sizes, recipes, ingredients, and preparation methods.

### Daily nutrition dashboard

| Nutrient | Daily target | Consumed | Remaining |
|---|---:|---:|---:|
| Calories | 2,000 kcal | 550 kcal | 1,450 kcal |
| Protein | 110 g | 28 g | 82 g |
| Carbohydrates | 220 g | 65 g | 155 g |
| Fat | 65 g | 18 g | 47 g |
| Fibre | 30 g | 5 g | 25 g |

The example targets are illustrative, not recommendations. Targets should be configured from suitable user information and, where appropriate, reviewed by a qualified nutrition professional. The interface should avoid implying that every user must hit an exact number every day.

### Nutrition calculation design

Do not use the language model as the source of truth for nutrient calculations.

Recommended flow:

1. **Interpretation:** AI parses the text, voice transcript, or image and proposes food items.
2. **Portion clarification:** The app asks for missing or ambiguous serving details.
3. **User confirmation:** The user confirms or edits the food and portion estimates.
4. **Food matching:** The backend maps each food to a verified food-composition record.
5. **Calculation:** A deterministic service calculates nutrients based on the matched record and quantity.
6. **Aggregation:** The service totals nutrients by meal and day.
7. **Presentation:** The app shows totals, remaining amounts (if a target exists), and uncertainty where relevant.

For mixed dishes, recipes and preparation methods can materially change nutrient values. The app should allow recipe/ingredient clarification and label estimates appropriately.

### Food data sources to investigate

- Indian Food Composition Tables from the National Institute of Nutrition (ICMR-NIN).
- USDA FoodData Central.
- A curated, quality-controlled dataset for common regional Indian dishes and household serving measures.

Review licensing, permitted use, attribution requirements, data coverage, and update terms before selecting a source for production.

### Acceptance criteria

- A user can log a meal using plain text.
- The app identifies food items and requests clarification for ambiguous portions.
- The user can correct the proposed items and quantities.
- Nutrient totals are calculated from structured database records, not invented by the LLM.
- Daily totals update when a meal is added, edited, or deleted.
- Uncertain matches and estimates are visibly communicated.
- Users can distinguish actual logged intake from targets and estimates.

---

## 5. Information architecture and application navigation

Keep the initial application simple, with four primary navigation areas.

| Navigation item | Purpose |
|---|---|
| Home | Daily nutrition snapshot, quick actions, recent exercises, and entry point to the AI coach |
| Learn | Fitness education chat and suggested beginner topics |
| Exercises | Searchable exercise library, muscle-group browsing, demonstrations, and exercise-specific Q&A |
| Nutrition | Food logging, meal history, daily nutrient totals, and configured targets |

### 5.1 Home screen

The home screen should make three things easy to discover:

- What have I logged today?
- Which exercise do I want to learn or revisit?
- What fitness question do I want to ask?

Possible components:
- Daily nutrition snapshot.
- Quick action to log food.
- Search or continue a recently viewed exercise.
- Ask the AI coach.
- Recently logged meals.

Do not turn the home screen into a complex analytics dashboard.

### 5.2 Learn screen

- **Default landing state:** show the curated knowledge library, organized by categories and topics; display all content currently available in the library.
- Search or browse library topics and open full learning content.
- Entry point to chat with two explicit modes: **Ask from my library** and **Ask a general question**.
- From an article/topic, allow the user to ask a follow-up with that content as context.
- Show the active chat mode and relevant source references for library-grounded answers.
- Suggested beginner topics and previous conversations, if conversation history is included.
- Clear indication that content is educational and not medical diagnosis.

### 5.3 Exercises screen

- Search by exercise name.
- Browse by muscle group.
- Exercise detail page.
- Demonstration and technique instructions.
- Contextual exercise Q&A.

### 5.4 Nutrition screen

- Add food using text.
- Meal confirmation and portion editing.
- Daily nutrient summary.
- Meal history.
- Edit/delete entries.
- Saved meals in a later iteration.

---

## 6. Primary user journeys

### Journey A — Browse the fitness knowledge library (default)

1. User opens Learn.
2. The application displays all available library categories and topics by default.
3. User browses a category (for example, Fitness Fundamentals or Nutrition Basics).
4. User opens a topic (for example, Progressive Overload) and reads the reviewed content.
5. User can continue browsing or open chat with the topic as context.

**Success:** A beginner can discover and learn from the available content without needing to formulate a question.

### Journey B — Ask a question using the library or general chat

1. User opens chat from Learn or from a library topic.
2. User chooses **Ask from my library** or **Ask a general question**.
3. User submits a question.
4. In library mode, the assistant retrieves and answers from relevant curated content, showing sources where available. In general mode, it can answer beyond the library while following safety and quality rules.
5. User asks follow-up questions in the active mode; the mode remains visible.

**Success:** Users can choose between trusted, library-grounded answers and broader conversational help, without confusion about the answer's source.

### Journey C — Learn how to perform an exercise

1. User opens Exercises.
2. User searches for an exercise or browses a muscle group.
3. User opens the exercise detail page.
4. User watches the demonstration.
5. User reviews setup, execution, common mistakes, and safety notes.
6. User asks an exercise-specific question if needed.

**Success:** User can access consistent, understandable guidance for an exercise.

### Journey D — Log a meal and understand nutrition

1. User opens Nutrition.
2. User describes a meal in text.
3. AI identifies food items and proposes portions.
4. User confirms or edits the proposed items and quantities.
5. Nutrition service calculates values from the food database.
6. Meal is saved.
7. Daily dashboard updates.

**Success:** User can log a meal with less effort than manual database searching and can understand the resulting nutritional estimate.

---

## 7. User onboarding and profile

The MVP needs only the profile information required to personalize explanations and nutrition tracking.

Potential fields:

| Field | Purpose |
|---|---|
| Experience level | Tailor educational explanations |
| Primary fitness goal | Provide relevant educational context and, if configured, nutrition targets |
| Dietary preference | Support relevant food suggestions and food logging |
| Food preferences or exclusions | Improve food recommendations |
| Units and locale | Display measurements appropriately |
| Optional age, height, weight, and activity information | Support appropriately reviewed nutrition-target configuration |

Collect only what is needed. Explain why personal information is requested, obtain appropriate consent, protect it, and allow users to update or delete it. Do not require sensitive or unnecessary information to use basic education and exercise-library features.

---

## 8. MVP delivery scope and technical decisions

### 8.1 Technical stack

| Area | Decision |
|---|---|
| Frontend | Streamlit, delivered as a PWA (web app manifest, icons and installable shell). Offline use is out of scope for the MVP, because Streamlit does not support service workers natively. |
| Backend | Python (FastAPI) |
| Database | PostgreSQL, with pgvector for retrieval |
| LLM provider | Groq, including its multimodal (vision) models for image input |
| Embeddings | Open-source embedding models hosted on Hugging Face (for example BAAI/bge-small-en-v1.5 or sentence-transformers/all-MiniLM-L6-v2) |
| Auth | Basic email and password signup and login, with hashed passwords and session tokens |

### 8.2 Content strategy

- **Open data only:** no proprietary or paid-licence data. Only publicly available, openly licensed datasets (for example USDA FoodData Central, Open Food Facts, and openly licensed exercise datasets) are used. A dataset whose licence is unclear is excluded until confirmed. Attribution and share-alike obligations (for example CC-BY-SA and ODbL) are recorded and honoured.
- **Food data:** fetched from the open sources above. The source, licence and URL are stored on every record and displayed to the user. Coverage of Indian foods is expected to be partial; gaps are handled by the LLM fallback (NUT-17) and a manual-add flow.
- **Exercise content and media:** taken from openly licensed web sources. The source, licence and attribution are stored and displayed.
- **Library articles:** generated with AI from trusted sources, with source references stored and shown. A human review pass is still required before publishing.
- **Content store first, LLM fallback second:** every pillar answers from the content store when it can. Only when content is missing does the LLM answer, using a multimodal model where an image is supplied. Fallback output is always labelled, and never presented as reviewed or sourced.

### 8.3 MVP scope

- Included: signup and login, onboarding, Learn (library and both chat modes), Exercises (about 30, search and muscle-group browse, exercise chat), Nutrition (text logging, confirm and edit, daily totals, history), simple Home, and source references throughout.
- Deferred: bookmarks, equipment filters, saved meals, voice input, native apps, and offline use.

### 8.4 Phases

#### Phase A: Foundations
- A1. Create the repo, environments, config and secrets handling.
- A2. Set up Postgres (with pgvector) and the schema for users, content, sources and meals.
- A3. Build the FastAPI skeleton.
- A4. Implement basic signup and login (hashed passwords, session tokens).
- A5. Build the Streamlit app shell with the four navigation areas and the PWA manifest and icons.
- A6. Integrate Groq (text and multimodal) and the Hugging Face embedding model behind a single LLM wrapper with logging and rate limits.
- A7. Shortlist the open data sources for food, exercises and media, and record each licence in a source register. Exclude anything with an unclear licence.

#### Phase B: Content pipeline
**Library articles**
- B1. Define the article schema and the list of about 25 topics across the five categories.
- B2. Generate drafts from trusted open sources, storing the source references.
- B3. Run the automated checks (schema, banned claims, reading level) and a critic pass.
- B4. Human review, then publish and embed.

**Exercise content**
- B5. Select about 30 beginner exercises across chest, back, shoulders, arms, legs, glutes and core.
- B6. Ingest the exercises (name, primary and secondary muscles, equipment, category) from the open datasets.
- B7. Ingest the media with the source URL, licence and attribution stored per file. Exclude media with unclear licences.
- B8. Fill missing sections (setup, execution, common mistakes, tips, safety notes) with AI drafts in the 10-section template.
- B9. Run the automated checks and critic pass on every exercise draft.
- B10. Human review of every exercise page. Nothing is published unreviewed.
- B11. Publish and embed the approved pages.

**Food data**
- B12. Ingest the open food datasets (for example USDA FoodData Central and Open Food Facts) with per-100g values for calories, protein, carbohydrates, fat and fibre.
- B13. Store the source, licence and URL on every food record.
- B14. Build the alias table and the household-measure (gram equivalents) table, with an initial set of common Indian foods from open sources.
- B15. Verify a sample of records against the sources.

#### Phase C: App screens (content store first, LLM fallback second)
- C1. Onboarding and profile (experience level, goal, diet preference, units) with a consent screen.
- C2. Learn: library landing page by default, categories, topic view, empty-category state, and source references.
- C3. Exercises: search, muscle-group browse, detail page with media, and source and licence display.
- C4. Nutrition: text logging, confirm and edit screen, daily totals against targets, history, and edit and delete.
- C5. Home: daily snapshot, quick actions, and recent items.
- C6. LLM fallback on each pillar when content is missing, using a multimodal model where an image is supplied. Fallback output is labelled as AI-generated and, for food, as an AI estimate.

#### Phase D: AI runtime
- D1. Library RAG with retrieval threshold, citations, and a "not in the library" response.
- D2. General chat mode with the visible mode badge and the mode-switch prompt.
- D3. Exercise-context chat using the exercise page as context.
- D4. Nutrition parser (LLM to structured items), matcher (open database), clarification questions, and the deterministic calculator.
- D5. Safety guardrails for injury, medical, eating-disorder and prompt-injection cases.

#### Phase E: Evaluation and hardening
- E1. Eval sets for library answers, safety prompts and a sample of meal descriptions, run in CI.
- E2. Unit tests for the nutrition calculator and aggregation.
- E3. Security review (authorization, rate limiting, prompt injection, secrets).
- E4. Privacy basics: consent records, data deletion, encryption and a privacy policy.
- E5. Disclaimers and estimate labels checked across the UI.

#### Phase F: Beta and launch
- F1. Closed beta with a small group of gym beginners.
- F2. Track onboarding completion, meals logged, edit rate in food confirmation, "food not found" rate and content problem reports.
- F3. Fix the top issues and retest.
- F4. Launch checklist: legal pages, "report a problem" button, support channel and an AI-feature kill switch.

### 8.5 Rules that stay fixed

- Nutrient totals for database-matched foods are calculated by deterministic code, not by the LLM.
- Fallback AI estimates are visibly marked and editable.
- AI-generated content is not published without review.
- The product remains educational and does not give medical advice.

