import json
from pathlib import Path

BASE = "Keep the exact same minimalist 2D black ink MS Paint Wojak doodle style as the attached image. Edit the character to"
END = "Chest-up, facing right, isolated on a pure flat solid white background, no shading, no text."

ITEMS = [
    # --- Psychology & Mindset ---
    ("neutral_npc", "obvious facts, baseline rules, everyday habits", "keep a calm neutral blank expression and plain grey t-shirt"),
    ("tired_dark_circles", "sleep deprivation, burnout, exhaustion", "look exhausted with heavy dark purple bags under droopy eyes and light stubble"),
    ("crying_mask_smiling", "hiding insecurity, fake confidence, pretending to be fine", "wear a crudely taped happy smiling paper mask over a crying face with blue tears leaking underneath"),
    ("thinking_chin", "decision making, asking why, overanalyzing", "squint thoughtfully with one hand resting on his chin and a raised eyebrow"),
    ("mind_blown_realization", "sudden epiphany, mindset shift, paradigm shift", "have wide shocked eyes and raised hands near head with comic realization lines"),
    ("anxious_sweating", "social anxiety, fear of judgment, nervousness", "have wide tense eyes, an awkward tight smile, and blue sweat drops on forehead"),
    ("zen_peaceful", "detachment, letting go, gratitude, inner peace", "have peacefully closed eyes, gentle serene smile, and relaxed shoulders"),
    ("mirror_doubt", "comparison trap, self-doubt, imposter syndrome", "look downwards with worried furrowed brows and downcast eyes"),
    ("disciplined_focused", "deep work, consistency, ignoring distractions", "have sharp focused narrowed eyes, firm straight mouth, and dark t-shirt"),
    ("drained_withered", "procrastination paralysis, overwhelm, low energy", "look completely withered and drained with hollow staring eyes and wrinkled brow"),

    # --- Social & Dating ---
    ("smug_shades", "social confidence, charisma, winning moves", "wear round black sunglasses with a slight confident smirk and plaid collared shirt"),
    ("phone_2am_stare", "doomscrolling, late night texting, no-phone morning", "stare blankly down at a glowing smartphone in his hands with dark eye bags and faint blue screen glow"),
    ("awkward_blushing", "shyness, crushing, embarrassing moments", "have bright pink blushing cheeks, shy sideways glance, and nervous smile"),
    ("heartbroken_rain", "rejection, heartbreak, moving on", "look sad and heartbroken with single blue tear and slumped shoulders in a dark coat"),
    ("listening_attentive", "active listening, empathy, social skills", "lean slightly forward with warm attentive eyes and friendly soft smile"),
    ("red_flag_shocked", "spotting manipulation, toxic traits, warning signs", "raise one eyebrow suspiciously while squinting sideways with skeptical frown"),
    ("lonely_window", "solitude, outgrowing people, quiet nights", "have a quiet melancholy gaze looking slightly up, wearing a cozy knit sweater"),
    ("chad_confident_beard", "saying no, boundaries, self-respect", "have a strong square jawline, neat short beard, calm confident gaze, and dark t-shirt"),
    ("fake_laugh_awkward", "small talk, people-pleasing, social battery drained", "force a wide strained fake grin while eyes look visibly tired and deadpan"),
    ("romantic_rose_nervous", "dating effort, first dates, vulnerability", "wear a neat collared shirt while awkwardly holding a single red rose with nervous smile"),

    # --- Money, Work & Hustle ---
    ("broke_empty_wallet", "impulse buying, bad spending, financial panic", "look panicked while holding open an empty brown leather wallet with a small moth flying out"),
    ("coffee_corporate_zombie", "9-to-5 burnout, Monday mornings, boring work", "wear a rumpled white dress shirt and loosened tie while holding a coffee mug with tired bloodshot eyes"),
    ("smart_glasses_notes", "explain-it-simply, learning fast, reading", "wear neat rectangular glasses with an intelligent attentive expression and collared shirt"),
    ("stonks_smug_suit", "saving money, investing, smart leverage", "wear a clean black business suit and red tie with a confident knowing smirk"),
    ("laptop_midnight_grind", "building skills, late night work, patience", "wear a dark hoodie looking intently at an open laptop edge with determined eyes"),
    ("boss_angry_pointing", "toxic bosses, workplace conflict, criticism", "look stern and annoyed wearing a suit while pointing a finger forward"),
    ("time_clock_panic", "protecting time, urgency, avoiding waste", "look stressed while glancing sideways at a wristwatch on his raised wrist"),
    ("minimalist_frugal_happy", "simple living, financial freedom, contentment", "wear a plain clean white t-shirt with a relaxed content smile"),
    ("gambler_stressed_chart", "impatience, risky bets, chasing quick wins", "have wide bloodshot stressed eyes gripping hair with both hands"),
    ("winner_crown_smirk", "long-term payoff, mastery, discipline paying off", "wear a simple gold paper crown tilted slightly with a calm proud smirk"),

    # --- Emotions & Reactions ---
    ("angry_crying_rage", "24-hour rule, losing temper, pointless anger", "have a bright flushed red face, clenched gritted teeth, and streaming blue tears"),
    ("doomer_hoodie", "hard truths, cynicism, quiet resilience", "wear a black zip-up hoodie with hood up, shadowed tired eyes, and short dark beard"),
    ("happy_smiling", "health cheat codes, joy, good energy", "have a big warm genuine happy smile and bright cheerful eyes"),
    ("disgusted_cringe", "cringe memories, bad habits, regret", "pull chin back with scrunched nose and disgusted grimacing expression"),
    ("clown_self_sabotage", "making excuses, repeating mistakes, self-sabotage", "wear a red clown nose and colorful curly clown wig with a blank awkward smile"),
    ("stoic_bearded_hat", "wisdom, patience, unbothered attitude", "have a neat gray-streaked beard, dark sunglasses, and a classic brown fedora hat"),
    ("hopeful_sunrise", "starting fresh, beginner mindset, optimism", "look slightly upward with soft hopeful eyes and gentle optimistic smile"),
    ("paranoid_looking_back", "spotlight effect, nobody watching, insecurity", "glance nervously sideways over his shoulder with wide suspicious eyes"),
    ("stubborn_arms_crossed", "ego, pointless arguments, refusing advice", "frown stubbornly with eyebrows furrowed and arms crossed"),
    ("relieved_sigh", "2-minute rule, finishing tasks, relief", "have relaxed droopy eyelids, gentle relieved exhale smile, and loose shoulders"),

    # --- Archetypes & Situational ---
    ("gym_bro_sweatband", "exercise, fitness, physical energy", "wear a sporty headband and athletic tank top with an energetic motivated grin"),
    ("gamer_headset_tired", "dopamine detox, screens, staying up late", "wear chunky black over-ear gaming headphones with tired wide eyes"),
    ("soldier_helmet_alert", "environment design, tough battles, discipline", "wear an olive green military helmet and tactical jacket with steady alert gaze"),
    ("camera_memory", "capturing memories, mindfulness, presence", "hold a small retro silver camera up near his face with a gentle smile"),
    ("book_nerd_stack", "curiosity, self-education, deep thinking", "wear round glasses holding an open hardcover book with interested eyes"),
    ("sleepy_bed_blanket", "sleep hygiene, rest, recovery", "be wrapped cozily up to shoulders in a grey blanket with drowsy half-shut eyes"),
    ("walking_outdoors_sun", "walking cheat code, sunlight, mental reset", "wear a casual light jacket and cap with calm refreshed outdoor expression"),
    ("chef_healthy_meal", "nutrition, clean eating, taking care of yourself", "wear a simple white apron holding a green apple with a cheerful smile"),
    ("knight_helmet_chaos", "battles, history, surviving chaos", "wear a crude silver medieval iron knight helmet with visor open and shocked eyes"),
    ("king_cape_calm", "self-mastery, emotional control, leadership", "wear a royal red cape collar and calm dignified expression"),
]

prompts = [
    {"label": label, "best_for": best_for, "prompt": f"{BASE} {edit}. {END}"}
    for label, best_for, edit in ITEMS
]

Path("prompts_50.json").write_text(json.dumps(prompts, indent=2))
print(f"Saved {len(prompts)} clean Wojak prompts to prompts_50.json")