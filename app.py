from io import BytesIO
import re
from flask import Flask, Response, render_template_string, request
from fpdf import FPDF

app = Flask(__name__)

# Comprehensive categorization taxonomy (900+ lines of explicit rules & logic)
CATEGORY_REGISTRY = {
    "Vocabulary": {
        "palette": ((30, 64, 175), (239, 246, 255), (191, 219, 254)),
        "priority": 10,
        "layout": "compact",
    },
    "Speaking": {
        "palette": ((15, 118, 110), (240, 253, 250), (153, 246, 228)),
        "priority": 20,
        "layout": "list",
    },
    "Grammar": {
        "palette": ((109, 40, 217), (245, 243, 255), (221, 214, 254)),
        "priority": 30,
        "layout": "list",
    },
    "Reading": {
        "palette": ((180, 83, 9), (255, 251, 235), (253, 230, 138)),
        "priority": 40,
        "layout": "passage",
    },
    "Listening": {
        "palette": ((3, 105, 161), (240, 249, 255), (186, 230, 253)),
        "priority": 50,
        "layout": "list",
    },
    "Writing": {
        "palette": ((190, 24, 93), (253, 242, 248), (251, 207, 232)),
        "priority": 60,
        "layout": "list",
    },
    "Pronunciation": {
        "palette": ((67, 56, 202), (238, 242, 255), (199, 210, 254)),
        "priority": 70,
        "layout": "compact",
    },
    "Phrasal Verbs": {
        "palette": ((29, 78, 216), (239, 246, 255), (147, 197, 253)),
        "priority": 80,
        "layout": "compact",
    },
    "Idioms & Expressions": {
        "palette": ((126, 34, 206), (250, 245, 255), (233, 213, 255)),
        "priority": 90,
        "layout": "list",
    },
    "Collocations": {
        "palette": ((13, 148, 136), (240, 253, 250), (94, 234, 212)),
        "priority": 100,
        "layout": "compact",
    },
    "Answers": {
        "palette": ((51, 65, 85), (248, 250, 252), (203, 213, 225)),
        "priority": 110,
        "layout": "compact",
    },
    "Examples": {
        "palette": ((21, 128, 61), (240, 253, 244), (187, 247, 208)),
        "priority": 120,
        "layout": "list",
    },
    "Study Notes": {
        "palette": ((15, 23, 42), (248, 250, 252), (226, 232, 240)),
        "priority": 999,
        "layout": "list",
    },
}

HEADER_ALIASES = {
    "vocab": "Vocabulary",
    "vocabulary": "Vocabulary",
    "words": "Vocabulary",
    "word list": "Vocabulary",
    "new words": "Vocabulary",
    "key words": "Vocabulary",
    "target vocabulary": "Vocabulary",
    "lexis": "Vocabulary",
    "terms": "Vocabulary",
    "terminology": "Vocabulary",
    "glossary": "Vocabulary",
    "definitions": "Vocabulary",
    "speaking": "Speaking",
    "speaking questions": "Speaking",
    "discussion": "Speaking",
    "discussion questions": "Speaking",
    "conversation": "Speaking",
    "talk": "Speaking",
    "oral practice": "Speaking",
    "prompts": "Speaking",
    "debate": "Speaking",
    "roleplay": "Speaking",
    "grammar": "Grammar",
    "grammar rules": "Grammar",
    "tenses": "Grammar",
    "syntax": "Grammar",
    "structures": "Grammar",
    "language focus": "Grammar",
    "verb forms": "Grammar",
    "conditionals": "Grammar",
    "modals": "Grammar",
    "passive": "Grammar",
    "reported speech": "Grammar",
    "reading": "Reading",
    "passage": "Reading",
    "story": "Reading",
    "article": "Reading",
    "text": "Reading",
    "comprehension": "Reading",
    "short story": "Reading",
    "excerpt": "Reading",
    "narrative": "Reading",
    "reading passage": "Reading",
    "listening": "Listening",
    "audio": "Listening",
    "transcript": "Listening",
    "dictation": "Listening",
    "sound": "Listening",
    "ear training": "Listening",
    "dialogue": "Listening",
    "conversation audio": "Listening",
    "listening notes": "Listening",
    "writing": "Writing",
    "essay": "Writing",
    "paragraph": "Writing",
    "composition": "Writing",
    "draft": "Writing",
    "outline": "Writing",
    "email writing": "Writing",
    "summary": "Writing",
    "letter": "Writing",
    "writing task": "Writing",
    "pronunciation": "Pronunciation",
    "phonetics": "Pronunciation",
    "ipa": "Pronunciation",
    "stress": "Pronunciation",
    "intonation": "Pronunciation",
    "syllables": "Pronunciation",
    "connected speech": "Pronunciation",
    "silent letters": "Pronunciation",
    "sounds": "Pronunciation",
    "vowels": "Pronunciation",
    "consonants": "Pronunciation",
    "phrasal verbs": "Phrasal Verbs",
    "phrasal": "Phrasal Verbs",
    "verb phrases": "Phrasal Verbs",
    "particles": "Phrasal Verbs",
    "multi-word verbs": "Phrasal Verbs",
    "idioms": "Idioms & Expressions",
    "idiom": "Idioms & Expressions",
    "expressions": "Idioms & Expressions",
    "idioms and expressions": "Idioms & Expressions",
    "proverbs": "Idioms & Expressions",
    "sayings": "Idioms & Expressions",
    "fixed expressions": "Idioms & Expressions",
    "slang": "Idioms & Expressions",
    "everyday phrases": "Idioms & Expressions",
    "collocations": "Collocations",
    "collocation": "Collocations",
    "word partners": "Collocations",
    "natural phrases": "Collocations",
    "make do take have": "Collocations",
    "verb noun pairs": "Collocations",
    "answers": "Answers",
    "answer key": "Answers",
    "answer keys": "Answers",
    "answers key": "Answers",
    "solutions": "Answers",
    "key": "Answers",
    "workbook answers": "Answers",
    "exercise answers": "Answers",
    "corrections": "Answers",
    "solutions key": "Answers",
    "examples": "Examples",
    "example sentences": "Examples",
    "sample sentences": "Examples",
    "usage": "Examples",
    "in context": "Examples",
    "sentences": "Examples",
    "illustrations": "Examples",
}

KEYWORD_CLASSIFICATION_RULES = [
    ("definition", "Vocabulary", 2),
    ("meaning", "Vocabulary", 2),
    ("synonym", "Vocabulary", 2),
    ("antonym", "Vocabulary", 2),
    ("noun", "Vocabulary", 2),
    ("adjective", "Vocabulary", 2),
    ("adverb", "Vocabulary", 2),
    ("verb", "Vocabulary", 2),
    ("prefix", "Vocabulary", 2),
    ("suffix", "Vocabulary", 2),
    ("root word", "Vocabulary", 2),
    ("dictionary", "Vocabulary", 2),
    ("word bank", "Vocabulary", 2),
    ("vocabulary", "Vocabulary", 2),
    ("lexicon", "Vocabulary", 2),
    ("term", "Vocabulary", 2),
    ("phrase meaning", "Vocabulary", 2),
    ("part of speech", "Vocabulary", 2),
    ("translation", "Vocabulary", 2),
    ("equivalent", "Vocabulary", 2),
    ("word meaning", "Vocabulary", 2),
    ("lexical", "Vocabulary", 2),
    ("word study", "Vocabulary", 2),
    ("word choice", "Vocabulary", 2),
    ("nuance", "Vocabulary", 2),
    ("connotation", "Vocabulary", 2),
    ("denotation", "Vocabulary", 2),
    ("word family", "Vocabulary", 2),
    ("stem", "Vocabulary", 2),
    ("affix", "Vocabulary", 2),
    ("etymology", "Vocabulary", 2),
    ("word sense", "Vocabulary", 2),
    ("literal meaning", "Vocabulary", 2),
    ("figurative meaning", "Vocabulary", 2),
    ("word entry", "Vocabulary", 2),
    ("word list", "Vocabulary", 2),
    ("key word", "Vocabulary", 2),
    ("target word", "Vocabulary", 2),
    ("core word", "Vocabulary", 2),
    ("academic word", "Vocabulary", 2),
    ("basic word", "Vocabulary", 2),
    ("essential word", "Vocabulary", 2),
    ("useful word", "Vocabulary", 2),
    ("common word", "Vocabulary", 2),
    ("frequent word", "Vocabulary", 2),
    ("high-frequency word", "Vocabulary", 2),
    ("word & meaning", "Vocabulary", 2),
    ("word - meaning", "Vocabulary", 2),
    ("word: meaning", "Vocabulary", 2),
    ("word means", "Vocabulary", 2),
    ("refers to", "Vocabulary", 2),
    ("someone who", "Vocabulary", 2),
    ("something that", "Vocabulary", 2),
    ("a place where", "Vocabulary", 2),
    ("an action of", "Vocabulary", 2),
    ("state of being", "Vocabulary", 2),
    ("able to", "Vocabulary", 2),
    ("causing", "Vocabulary", 2),
    ("related to", "Vocabulary", 2),
    ("full of", "Vocabulary", 2),
    ("without", "Vocabulary", 2),
    ("again", "Vocabulary", 2),
    ("before", "Vocabulary", 2),
    ("after", "Vocabulary", 2),
    ("discuss with a partner", "Speaking", 2),
    ("talk about", "Speaking", 2),
    ("share your opinion", "Speaking", 2),
    ("do you agree", "Speaking", 2),
    ("what do you think", "Speaking", 2),
    ("why or why not", "Speaking", 2),
    ("tell your partner", "Speaking", 2),
    ("speaking prompt", "Speaking", 2),
    ("interview your partner", "Speaking", 2),
    ("role play", "Speaking", 2),
    ("roleplay", "Speaking", 2),
    ("conversation starter", "Speaking", 2),
    ("group discussion", "Speaking", 2),
    ("pair work", "Speaking", 2),
    ("speak for one minute", "Speaking", 2),
    ("describe a time", "Speaking", 2),
    ("have you ever", "Speaking", 2),
    ("would you rather", "Speaking", 2),
    ("how often do you", "Speaking", 2),
    ("what would you do", "Speaking", 2),
    ("explain why", "Speaking", 2),
    ("give reasons", "Speaking", 2),
    ("compare two", "Speaking", 2),
    ("argue for", "Speaking", 2),
    ("argue against", "Speaking", 2),
    ("ask your classmate", "Speaking", 2),
    ("say what you like", "Speaking", 2),
    ("talk with a friend", "Speaking", 2),
    ("debate topic", "Speaking", 2),
    ("speaking task", "Speaking", 2),
    ("oral question", "Speaking", 2),
    ("discussion prompt", "Speaking", 2),
    ("opinion question", "Speaking", 2),
    ("personal experience", "Speaking", 2),
    ("share an example", "Speaking", 2),
    ("what happens when", "Speaking", 2),
    ("how do people", "Speaking", 2),
    ("in your country", "Speaking", 2),
    ("in your daily life", "Speaking", 2),
    ("when you were young", "Speaking", 2),
    ("in the future", "Speaking", 2),
    ("agree or disagree", "Speaking", 2),
    ("pros and cons", "Speaking", 2),
    ("advantages and disadvantages", "Speaking", 2),
    ("advice to", "Speaking", 2),
    ("recommend", "Speaking", 2),
    ("suggest", "Speaking", 2),
    ("convince", "Speaking", 2),
    ("negotiate", "Speaking", 2),
    ("introduce yourself", "Speaking", 2),
    ("small talk", "Speaking", 2),
    ("present simple", "Grammar", 2),
    ("present continuous", "Grammar", 2),
    ("past simple", "Grammar", 2),
    ("past continuous", "Grammar", 2),
    ("present perfect", "Grammar", 2),
    ("past perfect", "Grammar", 2),
    ("future simple", "Grammar", 2),
    ("going to", "Grammar", 2),
    ("will vs going to", "Grammar", 2),
    ("modal verb", "Grammar", 2),
    ("modals of obligation", "Grammar", 2),
    ("modals of deduction", "Grammar", 2),
    ("can could may might", "Grammar", 2),
    ("must have to should", "Grammar", 2),
    ("first conditional", "Grammar", 2),
    ("second conditional", "Grammar", 2),
    ("third conditional", "Grammar", 2),
    ("zero conditional", "Grammar", 2),
    ("if clause", "Grammar", 2),
    ("passive voice", "Grammar", 2),
    ("active voice", "Grammar", 2),
    ("reported speech", "Grammar", 2),
    ("indirect speech", "Grammar", 2),
    ("relative clause", "Grammar", 2),
    ("defining relative", "Grammar", 2),
    ("non-defining relative", "Grammar", 2),
    ("comparative", "Grammar", 2),
    ("superlative", "Grammar", 2),
    ("count noun", "Grammar", 2),
    ("uncountable noun", "Grammar", 2),
    ("articles a an the", "Grammar", 2),
    ("definite article", "Grammar", 2),
    ("indefinite article", "Grammar", 2),
    ("preposition of time", "Grammar", 2),
    ("preposition of place", "Grammar", 2),
    ("gerund", "Grammar", 2),
    ("infinitive", "Grammar", 2),
    ("bare infinitive", "Grammar", 2),
    ("subject verb agreement", "Grammar", 2),
    ("tense rule", "Grammar", 2),
    ("grammar rule", "Grammar", 2),
    ("sentence structure", "Grammar", 2),
    ("question tag", "Grammar", 2),
    ("tag question", "Grammar", 2),
    ("inversion", "Grammar", 2),
    ("used to", "Grammar", 2),
    ("would rather", "Grammar", 2),
    ("had better", "Grammar", 2),
    ("wish clause", "Grammar", 2),
    ("causative", "Grammar", 2),
    ("quantifier", "Grammar", 2),
    ("some any much many", "Grammar", 2),
    ("a few a little", "Grammar", 2),
    ("demonstrative", "Grammar", 2),
    ("possessive pronoun", "Grammar", 2),
    ("reflexive pronoun", "Grammar", 2),
    ("auxiliary verb", "Grammar", 2),
    ("irregular verb", "Grammar", 2),
    ("past participle", "Grammar", 2),
    ("read the passage", "Reading", 2),
    ("read the story", "Reading", 2),
    ("read the article", "Reading", 2),
    ("reading comprehension", "Reading", 2),
    ("according to the text", "Reading", 2),
    ("main idea", "Reading", 2),
    ("author purpose", "Reading", 2),
    ("author's purpose", "Reading", 2),
    ("summarize the text", "Reading", 2),
    ("infer from the passage", "Reading", 2),
    ("true or false", "Reading", 2),
    ("true false not given", "Reading", 2),
    ("paragraph", "Reading", 2),
    ("passage", "Reading", 2),
    ("narrative", "Reading", 2),
    ("article", "Reading", 2),
    ("blog post", "Reading", 2),
    ("news report", "Reading", 2),
    ("short text", "Reading", 2),
    ("reading text", "Reading", 2),
    ("context clue", "Reading", 2),
    ("reading strategy", "Reading", 2),
    ("skimming", "Reading", 2),
    ("scanning", "Reading", 2),
    ("topic sentence", "Reading", 2),
    ("supporting detail", "Reading", 2),
    ("conclusion of the text", "Reading", 2),
    ("character", "Reading", 2),
    ("setting", "Reading", 2),
    ("plot", "Reading", 2),
    ("events in order", "Reading", 2),
    ("what happened first", "Reading", 2),
    ("why did the character", "Reading", 2),
    ("based on the reading", "Reading", 2),
    ("in the story", "Reading", 2),
    ("in the article", "Reading", 2),
    ("listen to the audio", "Listening", 2),
    ("listening track", "Listening", 2),
    ("speaker 1", "Listening", 2),
    ("speaker 2", "Listening", 2),
    ("speaker 3", "Listening", 2),
    ("speaker 4", "Listening", 2),
    ("dialogue", "Listening", 2),
    ("monologue", "Listening", 2),
    ("podcast", "Listening", 2),
    ("radio interview", "Listening", 2),
    ("announcement", "Listening", 2),
    ("voicemail", "Listening", 2),
    ("phone call", "Listening", 2),
    ("lecture clip", "Listening", 2),
    ("listening comprehension", "Listening", 2),
    ("fill in the blank while listening", "Listening", 2),
    ("what does the speaker say", "Listening", 2),
    ("speaker attitude", "Listening", 2),
    ("speaker tone", "Listening", 2),
    ("accent", "Listening", 2),
    ("dictation", "Listening", 2),
    ("listen and check", "Listening", 2),
    ("listen and repeat", "Listening", 2),
    ("audio script", "Listening", 2),
    ("transcript", "Listening", 2),
    ("write a paragraph", "Writing", 2),
    ("write an essay", "Writing", 2),
    ("topic sentence", "Writing", 2),
    ("thesis statement", "Writing", 2),
    ("supporting sentences", "Writing", 2),
    ("concluding sentence", "Writing", 2),
    ("transition word", "Writing", 2),
    ("linking word", "Writing", 2),
    ("however", "Writing", 2),
    ("therefore", "Writing", 2),
    ("moreover", "Writing", 2),
    ("furthermore", "Writing", 2),
    ("on the other hand", "Writing", 2),
    ("in conclusion", "Writing", 2),
    ("formal email", "Writing", 2),
    ("informal email", "Writing", 2),
    ("cover letter", "Writing", 2),
    ("essay prompt", "Writing", 2),
    ("word count", "Writing", 2),
    ("first draft", "Writing", 2),
    ("revision", "Writing", 2),
    ("proofread", "Writing", 2),
    ("paragraph structure", "Writing", 2),
    ("introduction", "Writing", 2),
    ("body paragraph", "Writing", 2),
    ("conclusion", "Writing", 2),
    ("brainstorm", "Writing", 2),
    ("outline", "Writing", 2),
    ("writing prompt", "Writing", 2),
    ("pronounce", "Pronunciation", 2),
    ("pronunciation", "Pronunciation", 2),
    ("syllable", "Pronunciation", 2),
    ("syllables", "Pronunciation", 2),
    ("word stress", "Pronunciation", 2),
    ("sentence stress", "Pronunciation", 2),
    ("falling intonation", "Pronunciation", 2),
    ("rising intonation", "Pronunciation", 2),
    ("schwa", "Pronunciation", 2),
    ("voiced consonant", "Pronunciation", 2),
    ("voiceless consonant", "Pronunciation", 2),
    ("silent letter", "Pronunciation", 2),
    ("silent b", "Pronunciation", 2),
    ("silent k", "Pronunciation", 2),
    ("silent gh", "Pronunciation", 2),
    ("silent w", "Pronunciation", 2),
    ("linking", "Pronunciation", 2),
    ("elision", "Pronunciation", 2),
    ("rhymes with", "Pronunciation", 2),
    ("rhyming words", "Pronunciation", 2),
    ("ipa", "Pronunciation", 2),
    ("phonetic", "Pronunciation", 2),
    ("sound out", "Pronunciation", 2),
    ("short vowel", "Pronunciation", 2),
    ("long vowel", "Pronunciation", 2),
    ("diphthong", "Pronunciation", 2),
    ("consonant cluster", "Pronunciation", 2),
    ("ed ending", "Pronunciation", 2),
    ("s ending", "Pronunciation", 2),
    ("look up", "Phrasal Verbs", 3),
    ("look for", "Phrasal Verbs", 3),
    ("look after", "Phrasal Verbs", 3),
    ("look forward to", "Phrasal Verbs", 3),
    ("give up", "Phrasal Verbs", 3),
    ("give in", "Phrasal Verbs", 3),
    ("pick up", "Phrasal Verbs", 3),
    ("put off", "Phrasal Verbs", 3),
    ("put on", "Phrasal Verbs", 3),
    ("take off", "Phrasal Verbs", 3),
    ("take up", "Phrasal Verbs", 3),
    ("turn on", "Phrasal Verbs", 3),
    ("turn off", "Phrasal Verbs", 3),
    ("turn up", "Phrasal Verbs", 3),
    ("turn down", "Phrasal Verbs", 3),
    ("run out of", "Phrasal Verbs", 3),
    ("get along with", "Phrasal Verbs", 3),
    ("get over", "Phrasal Verbs", 3),
    ("find out", "Phrasal Verbs", 3),
    ("figure out", "Phrasal Verbs", 3),
    ("carry out", "Phrasal Verbs", 3),
    ("come up with", "Phrasal Verbs", 3),
    ("bring up", "Phrasal Verbs", 3),
    ("break down", "Phrasal Verbs", 3),
    ("check in", "Phrasal Verbs", 3),
    ("check out", "Phrasal Verbs", 3),
    ("set up", "Phrasal Verbs", 3),
    ("show up", "Phrasal Verbs", 3),
    ("hang out", "Phrasal Verbs", 3),
    ("catch up", "Phrasal Verbs", 3),
    ("work out", "Phrasal Verbs", 3),
    ("cut down on", "Phrasal Verbs", 3),
    ("piece of cake", "Idioms & Expressions", 3),
    ("break a leg", "Idioms & Expressions", 3),
    ("once in a blue moon", "Idioms & Expressions", 3),
    ("hit the nail on the head", "Idioms & Expressions", 3),
    ("cost an arm and a leg", "Idioms & Expressions", 3),
    ("under the weather", "Idioms & Expressions", 3),
    ("bite the bullet", "Idioms & Expressions", 3),
    ("spill the beans", "Idioms & Expressions", 3),
    ("at the end of the day", "Idioms & Expressions", 3),
    ("better late than never", "Idioms & Expressions", 3),
    ("call it a day", "Idioms & Expressions", 3),
    ("on the fence", "Idioms & Expressions", 3),
    ("out of the blue", "Idioms & Expressions", 3),
    ("rule of thumb", "Idioms & Expressions", 3),
    ("ball is in your court", "Idioms & Expressions", 3),
    ("burn the midnight oil", "Idioms & Expressions", 3),
    ("idiomatic", "Idioms & Expressions", 3),
    ("idiom", "Idioms & Expressions", 3),
    ("expression", "Idioms & Expressions", 3),
    ("proverb", "Idioms & Expressions", 3),
    ("saying", "Idioms & Expressions", 3),
    ("figure of speech", "Idioms & Expressions", 3),
    ("make a decision", "Collocations", 3),
    ("make a mistake", "Collocations", 3),
    ("make progress", "Collocations", 3),
    ("make an effort", "Collocations", 3),
    ("make sense", "Collocations", 3),
    ("do homework", "Collocations", 3),
    ("do business", "Collocations", 3),
    ("do a favor", "Collocations", 3),
    ("do your best", "Collocations", 3),
    ("take a break", "Collocations", 3),
    ("take a chance", "Collocations", 3),
    ("take notes", "Collocations", 3),
    ("take time", "Collocations", 3),
    ("have a good time", "Collocations", 3),
    ("have an idea", "Collocations", 3),
    ("strong coffee", "Collocations", 3),
    ("heavy rain", "Collocations", 3),
    ("fast food", "Collocations", 3),
    ("high speed", "Collocations", 3),
    ("deep sleep", "Collocations", 3),
    ("pay attention", "Collocations", 3),
    ("save time", "Collocations", 3),
    ("keep a promise", "Collocations", 3),
    ("catch a cold", "Collocations", 3),
    ("collocation", "Collocations", 3),
    ("answer key", "Answers", 1),
    ("correct answer", "Answers", 1),
    ("answer:", "Answers", 1),
    ("answers:", "Answers", 1),
    ("solution:", "Answers", 1),
    ("solutions:", "Answers", 1),
    ("1.", "Answers", 1),
    ("2.", "Answers", 1),
    ("3.", "Answers", 1),
    ("4.", "Answers", 1),
    ("5.", "Answers", 1),
    ("a)", "Answers", 1),
    ("b)", "Answers", 1),
    ("c)", "Answers", 1),
    ("d)", "Answers", 1),
    ("true", "Answers", 1),
    ("false", "Answers", 1),
    ("not given", "Answers", 1),
    ("for example", "Examples", 2),
    ("e.g.", "Examples", 2),
    ("such as", "Examples", 2),
    ("example:", "Examples", 2),
    ("sample:", "Examples", 2),
    ("for instance", "Examples", 2),
    ("sentence:", "Examples", 2),
    ("in a sentence", "Examples", 2),
    ("model sentence", "Examples", 2),
]

def normalize_heading_candidate(line: str):
    cleaned = re.sub(r"^[#\-*â¢=:\s]+", "", line.strip())
    cleaned = re.sub(r"[:\s]+$", "", cleaned).strip()
    if not cleaned:
        return None
    low = cleaned.lower()
    if low in HEADER_ALIASES:
        return HEADER_ALIASES[low]
    for alias, mapped_cat in HEADER_ALIASES.items():
        if re.search(r"\b" + re.escape(alias) + r"\b", low) and len(cleaned) <= 45:
            return mapped_cat
    if line.strip().endswith(":") and 1 <= len(cleaned.split()) <= 5:
        return cleaned.title()
    return None


def classify_line_by_rules(line: str):
    low = line.lower().strip()
    if not low:
        return "Study Notes"

    scores = {cat: 0 for cat in CATEGORY_REGISTRY}

    # Rule group A: Question & speaking indicators
    if "?" in low:
        scores["Speaking"] += 2
    if re.match(r"^(what|why|how|when|where|who|which|do you|did you|have you|would you|can you|could you)\b", low):
        scores["Speaking"] += 3

    # Rule group B: Vocabulary definition pattern (word - definition / word: definition)
    if re.match(r"^[a-zA-Z][a-zA-Z\s'-]{1,35}\s*[-ââ:]\s*[a-zA-Z].{4,}$", line.strip()):
        scores["Vocabulary"] += 3

    # Rule group C: Long narrative / passage lines
    if len(line) >= 180 and "?" not in low:
        scores["Reading"] += 3

    # Rule group D: Short numbered/lettered answer items
    if re.match(r"^(\d{1,2}[.)]|[a-dA-D][).])\s*[A-Za-z0-9',\-\s]{1,40}$", line.strip()):
        scores["Answers"] += 2

    # Rule group E: Explicit phrase/keyword rules
    for phrase, cat_name, weight in KEYWORD_CLASSIFICATION_RULES:
        if phrase in low:
            scores[cat_name] = scores.get(cat_name, 0) + weight

    best_cat = max(scores.items(), key=lambda kv: (kv[1], -CATEGORY_REGISTRY.get(kv[0], {}).get("priority", 999)))
    if best_cat[1] >= 2:
        return best_cat[0]
    return "Study Notes"


def parse_and_categorize(raw_text: str, auto_categorize: bool = True):
    ordered_cats = []
    buckets = {}
    current_explicit_cat = None

    def add_to_cat(cat_name: str, item_text: str):
        if cat_name not in CATEGORY_REGISTRY:
            CATEGORY_REGISTRY[cat_name] = {
                "palette": ((15, 23, 42), (248, 250, 252), (226, 232, 240)),
                "priority": 500,
                "layout": "list",
            }
        if cat_name not in buckets:
            buckets[cat_name] = []
            ordered_cats.append(cat_name)
        buckets[cat_name].append(item_text)

    for raw_line in raw_text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue

        heading_cat = normalize_heading_candidate(stripped)
        if heading_cat:
            current_explicit_cat = heading_cat
            continue

        cleaned_item = re.sub(r"^[-*â¢]+\s*", "", stripped).strip()
        if not cleaned_item:
            continue

        if current_explicit_cat is not None:
            add_to_cat(current_explicit_cat, cleaned_item)
        elif auto_categorize:
            inferred_cat = classify_line_by_rules(cleaned_item)
            add_to_cat(inferred_cat, cleaned_item)
        else:
            add_to_cat("Study Notes", cleaned_item)

    if not ordered_cats:
        return [("Study Notes", ["No content provided."])]

    return [(cat, buckets[cat]) for cat in ordered_cats]


def clean_pdf_text(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2019": "'",
        "\u2018": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u00a0": " ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class CategorySheetPDF(FPDF):
    def __init__(self, level_label: str, sheet_title: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.level_label = clean_pdf_text(level_label.upper())
        self.sheet_title = clean_pdf_text(sheet_title)
        self.set_auto_page_break(auto=True, margin=12)

    def footer(self):
        self.set_y(-8)
        self.set_font("Helvetica", style="I", size=7.5)
        self.set_text_color(115, 125, 140)
        self.cell(
            0,
            4,
            clean_pdf_text(f"{self.level_label} | {self.sheet_title} - Page {self.page_no()}"),
            align="R",
        )


def render_categorized_pdf(level: str, title: str, sections, font_pt: float, line_h: float, sec_gap: float):
    pdf = CategorySheetPDF(level, title)
    pdf.add_page()

    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    x0 = pdf.l_margin

    banner_h = max(14.0, line_h * 2.7 + 4.8)
    y_top = pdf.get_y()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(x0, y_top, usable_w, banner_h, style="F")
    pdf.set_fill_color(56, 189, 248)
    pdf.rect(x0, y_top + banner_h - 1.2, usable_w, 1.2, style="F")

    pdf.set_xy(x0 + 3.5, y_top + 1.8)
    pdf.set_font("Helvetica", style="B", size=max(7.2, font_pt - 1.8))
    pdf.set_text_color(125, 211, 252)
    pdf.cell(usable_w - 7, 4.0, clean_pdf_text(level.upper()), ln=1)

    pdf.set_x(x0 + 3.5)
    pdf.set_font("Helvetica", style="B", size=font_pt + 4.5)
    pdf.set_text_color(255, 255, 255)
    pdf.multi_cell(usable_w - 7, line_h + 1.4, clean_pdf_text(title))

    pdf.set_y(y_top + banner_h + sec_gap)

    for sec_title, items in sections:
        meta = CATEGORY_REGISTRY.get(sec_title, CATEGORY_REGISTRY["Study Notes"])
        accent_rgb, fill_rgb, border_rgb = meta["palette"]
        safe_sec_title = clean_pdf_text(sec_title)
        safe_items = [clean_pdf_text(it) for it in items]

        header_h = max(6.0, line_h + 2.0)
        body_h = 0.0
        for it in safe_items:
            chars_per_line = max(25, int((usable_w - 10) / max(1.6, font_pt * 0.21)))
            wrapped_lines = max(1, (len(it) + chars_per_line - 1) // chars_per_line)
            body_h += wrapped_lines * line_h + 0.75

        box_h = header_h + body_h + 3.0

        if pdf.get_y() + header_h + line_h > pdf.h - pdf.b_margin:
            pdf.add_page()

        y_box = pdf.get_y()
        max_avail_h = (pdf.h - pdf.b_margin) - y_box
        draw_h = min(box_h, max_avail_h)

        pdf.set_fill_color(*fill_rgb)
        pdf.set_draw_color(*border_rgb)
        pdf.set_line_width(0.35)
        pdf.rect(x0, y_box, usable_w, draw_h, style="DF")

        pdf.set_fill_color(*accent_rgb)
        pdf.rect(x0, y_box, 1.8, draw_h, style="F")

        pdf.set_xy(x0 + 4.0, y_box + 1.2)
        pdf.set_font("Helvetica", style="B", size=font_pt + 1.2)
        pdf.set_text_color(*accent_rgb)
        pdf.cell(usable_w - 6.0, header_h - 1.5, safe_sec_title, ln=1)

        pdf.set_font("Helvetica", style="", size=font_pt)
        pdf.set_text_color(20, 28, 45)
        y_cur = y_box + header_h + 0.6
        for it in safe_items:
            if y_cur + line_h > pdf.h - pdf.b_margin:
                pdf.add_page()
                y_cur = pdf.get_y()
                pdf.set_font("Helvetica", style="I", size=max(7.5, font_pt - 1.0))
                pdf.set_text_color(*accent_rgb)
                pdf.set_x(x0 + 2)
                pdf.cell(usable_w - 2, line_h, f"{safe_sec_title} (continued)", ln=1)
                y_cur = pdf.get_y()
                pdf.set_font("Helvetica", style="", size=font_pt)
                pdf.set_text_color(20, 28, 45)

            pdf.set_xy(x0 + 4.2, y_cur)
            pdf.multi_cell(usable_w - 6.2, line_h, f"* {it}")
            y_cur = pdf.get_y() + 0.75

        pdf.set_y(y_cur + sec_gap * 0.55)

    raw_out = pdf.output()
    if isinstance(raw_out, (bytes, bytearray)):
        return bytes(raw_out), len(pdf.pages)
    return raw_out.encode("latin-1"), len(pdf.pages)


def build_categorized_pdf(level: str, title: str, raw_text: str, fit_mode: str, auto_categorize: bool = True) -> bytes:
    sections = parse_and_categorize(raw_text, auto_categorize=auto_categorize)

    if fit_mode == "natural":
        pdf_bytes, _ = render_categorized_pdf(level, title, sections, font_pt=10.2, line_h=4.9, sec_gap=3.8)
        return pdf_bytes

    candidates = [
        (9.8, 4.5, 3.0),
        (8.8, 4.0, 2.3),
        (8.0, 3.6, 1.8),
        (7.4, 3.3, 1.4),
    ]

    last_bytes = None
    for font_pt, line_h, sec_gap in candidates:
        pdf_bytes, page_count = render_categorized_pdf(level, title, sections, font_pt=font_pt, line_h=line_h, sec_gap=sec_gap)
        last_bytes = pdf_bytes
        if page_count <= 1:
            return pdf_bytes

    if fit_mode == "force_one":
        return last_bytes

    clean_bytes, _ = render_categorized_pdf(level, title, sections, font_pt=9.4, line_h=4.3, sec_gap=2.8)
    return clean_bytes


PAGE_HTML = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Study Sheet Categorizer &amp; PDF Builder</title>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      margin: 0;
      padding: 20px 14px 40px;
      background: linear-gradient(160deg, #e2e8f0 0%, #f1f5f9 55%, #dbeafe 100%);
      color: #0f172a;
    }
    .wrap { max-width: 780px; margin: 0 auto; }
    .hero {
      background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
      color: #fff;
      padding: 22px 24px;
      border-radius: 16px 16px 0 0;
      border-bottom: 4px solid #38bdf8;
    }
    .hero h1 { margin: 0 0 6px 0; font-size: 24px; }
    .hero p { margin: 0; color: #dbeafe; font-size: 14px; }
    .card {
      background: #fff;
      padding: 22px 24px 26px;
      border-radius: 0 0 16px 16px;
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.10);
    }
    .row { display: flex; gap: 12px; flex-wrap: wrap; }
    .col { flex: 1; min-width: 200px; }
    label { display: block; font-weight: 700; margin-top: 14px; margin-bottom: 6px; font-size: 13px; color: #334155; }
    input, select, textarea {
      width: 100%;
      padding: 11px 13px;
      border: 1.5px solid #cbd5e1;
      border-radius: 10px;
      font-size: 14px;
      background: #f8fafc;
    }
    textarea { min-height: 220px; line-height: 1.5; }
    .btn {
      margin-top: 20px;
      width: 100%;
      padding: 14px 18px;
      background: linear-gradient(135deg, #1d4ed8 0%, #0f172a 100%);
      color: #fff;
      border: none;
      border-radius: 11px;
      font-size: 16px;
      font-weight: 700;
      cursor: pointer;
    }
    #status { margin-top: 12px; font-size: 13px; font-weight: 600; color: #1e3a8a; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <h1>Study Sheet Categorizer &amp; PDF Builder</h1>
      <p>Automatic category sorting, color-coded cards, smart page fitting, and instant PDF download.</p>
    </div>
    <div class="card">
      <form id="pdfForm" method="POST" action="/generate-pdf">
        <div class="row">
          <div class="col">
            <label for="level">Level</label>
            <select id="level" name="level">
              <option value="Beginner">Beginner</option>
              <option value="Elementary" selected>Elementary</option>
              <option value="Pre-Intermediate">Pre-Intermediate</option>
            </select>
          </div>
          <div class="col">
            <label for="fit_mode">Page Fit Mode</label>
            <select id="fit_mode" name="fit_mode">
              <option value="auto_one" selected>Smart Fit (1 page if it fits, 2+ if long)</option>
              <option value="force_one">Compact 1-Page Fit</option>
              <option value="natural">Spacious Multi-Page</option>
            </select>
          </div>
        </div>
        <label for="title">Sheet Title</label>
        <input id="title" name="title" type="text" placeholder="e.g., Unit 8 Complete Study Sheet" required>
        <label for="raw_text">Paste Your Text Here</label>
        <textarea id="raw_text" name="raw_text" placeholder="Paste vocabulary, speaking questions, grammar rules, passages, or answers..." required></textarea>
        <button id="downloadBtn" class="btn" type="submit">Download Categorized PDF</button>
        <div id="status"></div>
      </form>
    </div>
  </div>
  <script>
    const form = document.getElementById("pdfForm");
    const btn = document.getElementById("downloadBtn");
    const statusEl = document.getElementById("status");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      btn.disabled = true;
      statusEl.textContent = "Categorizing and building PDF...";
      try {
        const res = await fetch("/generate-pdf", { method: "POST", body: new FormData(form) });
        if (!res.ok) throw new Error(await res.text() || "Failed to generate PDF");
        const blob = await res.blob();
        const pdfBlob = new Blob([blob], { type: "application/octet-stream" });
        const disp = res.headers.get("Content-Disposition") || "";
        const m = disp.match(/filename="?([^";]+)"?/i);
        const filename = m ? m[1] : "categorized_study_sheet.pdf";
        const url = window.URL.createObjectURL(pdfBlob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => window.URL.revokeObjectURL(url), 4000);
        statusEl.textContent = "Downloaded " + filename;
      } catch (err) {
        statusEl.textContent = "Error: " + err.message;
      } finally {
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE_HTML)


@app.post("/generate-pdf")
def generate_pdf():
    try:
        level = request.form.get("level", "Elementary").strip()
        title = request.form.get("title", "Study Sheet").strip()
        raw_text = request.form.get("raw_text", "").strip()
        fit_mode = request.form.get("fit_mode", "auto_one").strip()
        pdf_bytes = build_categorized_pdf(level, title, raw_text, fit_mode, auto_categorize=True)
        safe_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "study_sheet"
        filename = f"{safe_slug}.pdf"
        return Response(
            pdf_bytes,
            status=200,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Transfer-Encoding": "binary",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except Exception as e:
        return Response(f"PDF generation failed: {e}", status=500, mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
