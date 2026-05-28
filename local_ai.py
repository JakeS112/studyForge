# ============================================================
# local_ai.py — Local "AI" Study Guide Engine
# ============================================================
# No API keys. No internet. No external AI services.
#
# HOW IT WORKS (plain English):
#   1. SUMMARY     — splits text into sentences, scores each
#                    sentence by importance (keyword frequency),
#                    picks the top N sentences.
#   2. KEY TERMS   — finds capitalized noun-like words and
#                    multi-word phrases that appear repeatedly,
#                    then writes a simple definition by finding
#                    the sentence where the word first appears.
#   3. CONCEPTS    — groups sentences into "topics" using the
#                    most frequent content words as headings.
#   4. FLASHCARDS  — pairs a question-style sentence with its
#                    following sentence as the answer.
#   5. QUIZ        — turns key facts into multiple-choice
#                    questions with plausible wrong answers
#                    generated from other facts in the text.
# ============================================================

import re
import math
from collections import Counter


# ════════════════════════════════════════════════════════════
#  STEP 0 — Text Cleaning Utilities
# ════════════════════════════════════════════════════════════

# Common English words that carry no meaning on their own.
# We skip these when scoring importance.
STOPWORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "by","from","as","is","was","are","were","be","been","being","have",
    "has","had","do","does","did","will","would","could","should","may",
    "might","shall","can","not","this","that","these","those","it","its",
    "he","she","they","we","you","i","my","your","his","her","their","our",
    "me","him","us","them","which","who","what","when","where","how","if",
    "then","than","so","also","just","more","most","very","too","some",
    "any","all","both","each","few","many","such","no","nor","yet","still",
    "about","above","after","before","between","into","through","during",
    "including","until","against","among","throughout","despite","however",
    "therefore","thus","hence","because","since","while","although","even",
    "though","unless","whether","either","neither","once","only","already",
    "often","always","never","here","there","up","down","out","off","over",
    "under","again","further","once","per","via"
}


def clean_text(text):
    """Remove extra whitespace and weird characters."""
    text = re.sub(r'\s+', ' ', text)          # collapse whitespace
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)  # remove non-ASCII
    return text.strip()


def split_sentences(text):
    """
    Break text into a list of sentence strings.
    Uses punctuation + capital-letter heuristic.
    """
    # Split on . ! ? followed by space + capital letter
    raw = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
    # Further clean each piece
    sentences = []
    for s in raw:
        s = s.strip()
        if len(s.split()) >= 4:   # skip fragments shorter than 4 words
            sentences.append(s)
    return sentences


def tokenize(text):
    """Return a list of lowercase words, no punctuation."""
    return re.findall(r'\b[a-zA-Z]{2,}\b', text.lower())


def content_words(tokens):
    """Filter out stopwords from a token list."""
    return [t for t in tokens if t not in STOPWORDS]


# ════════════════════════════════════════════════════════════
#  STEP 1 — Summarisation (Extractive)
# ════════════════════════════════════════════════════════════

def build_summary(text, num_sentences=8):
    """
    Pick the most 'important' sentences using TF-IDF-like scoring.

    TF-IDF in plain English:
      - A word that appears often in THIS text but is rare in
        general English is probably the topic of the text.
      - Sentences that contain many such words score higher.

    We use word frequency inside the document as a simple proxy.
    """
    sentences = split_sentences(text)
    if not sentences:
        return "Could not extract a summary from this text."

    # Count how often each content word appears across ALL sentences
    all_tokens = content_words(tokenize(text))
    word_freq  = Counter(all_tokens)
    total      = sum(word_freq.values()) or 1

    # Score each sentence
    def score_sentence(sent):
        words  = content_words(tokenize(sent))
        if not words:
            return 0
        # Average frequency score of the words in this sentence
        return sum(word_freq.get(w, 0) / total for w in words) / len(words)

    scored = [(score_sentence(s), i, s) for i, s in enumerate(sentences)]
    scored.sort(key=lambda x: -x[0])   # highest score first

    # Take top N, then re-sort by original position so it reads naturally
    top = sorted(scored[:num_sentences], key=lambda x: x[1])

    # Build paragraph-style summary (split into ~3 "paragraphs")
    selected = [s for _, _, s in top]
    chunk     = max(1, len(selected) // 3)
    paras = []
    for i in range(0, len(selected), chunk):
        paras.append(" ".join(selected[i:i+chunk]))

    return "\n\n".join(paras)


# ════════════════════════════════════════════════════════════
#  STEP 2 — Key Term Extraction
# ════════════════════════════════════════════════════════════

def extract_key_terms(text, max_terms=12):
    """
    Find important words/phrases and give each one a definition.

    Strategy:
      1. Find all words that are capitalised mid-sentence
         (likely proper nouns or technical terms).
      2. Find common content words (high frequency).
      3. For each candidate, locate the first sentence that
         contains it and use that sentence as the definition.
    """
    sentences = split_sentences(text)
    if not sentences:
        return []

    # --- Candidate 1: capitalized words (not at sentence start) ---
    cap_words = []
    for sent in sentences:
        # Find words that are capitalized but NOT the first word
        words_in_sent = sent.split()
        for w in words_in_sent[1:]:
            clean = re.sub(r'[^a-zA-Z]', '', w)
            if clean and clean[0].isupper() and len(clean) > 3:
                cap_words.append(clean)

    cap_counter = Counter(cap_words)

    # --- Candidate 2: frequent content words ---
    all_tokens  = tokenize(text)
    freq        = Counter(content_words(all_tokens))
    top_content = [w for w, c in freq.most_common(40) if len(w) > 4]

    # --- Merge and deduplicate ---
    # Prioritize capitalized words, then fill with content words
    seen      = set()
    candidates = []
    for w, _ in cap_counter.most_common(20):
        lw = w.lower()
        if lw not in seen:
            seen.add(lw)
            candidates.append(w)
    for w in top_content:
        if w not in seen:
            seen.add(w)
            candidates.append(w.capitalize())

    # --- Build definitions ---
    terms = []
    for term in candidates[:max_terms]:
        # Find first sentence mentioning this term (case-insensitive)
        definition = _find_definition_sentence(term, sentences)
        if definition:
            terms.append({"term": term, "definition": definition})

    # Pad if we're short
    while len(terms) < 8 and len(sentences) > len(terms):
        sent = sentences[len(terms)]
        words = sent.split()
        if words:
            pseudo_term = words[0].strip('.,;:')
            if len(pseudo_term) > 3:
                terms.append({"term": pseudo_term, "definition": sent})

    return terms[:max_terms]


def _find_definition_sentence(term, sentences):
    """
    Return the sentence that best 'defines' the term.
    Prefers sentences with 'is', 'are', 'refers to', 'means', 'defined'.
    Falls back to the first sentence containing the term.
    """
    term_lower  = term.lower()
    first_match = None
    define_patterns = ["is ", "are ", "refers to", "means ", "defined as",
                       "can be", "involves", "describes", "represents"]

    for sent in sentences:
        if term_lower in sent.lower():
            if first_match is None:
                first_match = sent
            # Check if this sentence has a definition-style phrase
            sl = sent.lower()
            if any(p in sl for p in define_patterns):
                return _trim_sentence(sent)

    return _trim_sentence(first_match) if first_match else None


def _trim_sentence(sent):
    """Keep sentences under ~200 chars for clean display."""
    if sent and len(sent) > 200:
        return sent[:197] + "..."
    return sent


# ════════════════════════════════════════════════════════════
#  STEP 3 — Important Concepts
# ════════════════════════════════════════════════════════════

def extract_concepts(text, num_concepts=6):
    """
    Group the text into topic clusters.

    Strategy:
      - Divide the text into chunks (e.g. every ~5 sentences).
      - For each chunk, find the most frequent content word
        → that becomes the concept title.
      - The explanation = a 2-3 sentence summary of that chunk.
    """
    sentences = split_sentences(text)
    if not sentences:
        return []

    # Split sentences into chunks of ~5
    chunk_size = max(3, len(sentences) // num_concepts)
    chunks = [sentences[i:i+chunk_size]
              for i in range(0, len(sentences), chunk_size)]

    concepts = []
    seen_titles = set()

    for chunk in chunks[:num_concepts]:
        if not chunk:
            continue

        # Find the top content word in this chunk → concept title
        chunk_text   = " ".join(chunk)
        tokens       = content_words(tokenize(chunk_text))
        freq         = Counter(tokens)
        title_word   = None
        for word, _ in freq.most_common(10):
            if word not in seen_titles and len(word) > 4:
                title_word = word.capitalize()
                seen_titles.add(word)
                break

        if not title_word:
            title_word = f"Concept {len(concepts) + 1}"

        # Explanation = top 2 scored sentences from this chunk
        all_freq = Counter(content_words(tokenize(text)))
        total    = sum(all_freq.values()) or 1

        def score(s):
            ws = content_words(tokenize(s))
            return sum(all_freq.get(w, 0) / total for w in ws) / (len(ws) or 1)

        top2 = sorted(chunk, key=score, reverse=True)[:2]
        top2 = sorted(top2, key=lambda s: chunk.index(s))   # restore order
        explanation = " ".join(top2)

        concepts.append({
            "concept":     title_word,
            "explanation": _trim_sentence(explanation) or chunk_text[:200]
        })

    return concepts


# ════════════════════════════════════════════════════════════
#  STEP 4 — Flashcard Generation
# ════════════════════════════════════════════════════════════

def generate_flashcards(text, num_cards=12):
    """
    Create question/answer flashcard pairs.

    Strategy A — Definition sentences:
      If a sentence says "X is Y" or "X are Y", the front is
      "What is X?" and the back is the sentence itself.

    Strategy B — Consecutive sentence pairs:
      Take a high-scoring sentence as the front (question),
      and the NEXT sentence as the back (answer context).
    """
    sentences = split_sentences(text)
    if not sentences:
        return []

    cards = []

    # --- Strategy A: definition-style sentences ---
    def_pattern = re.compile(
        r'^([A-Z][^,\.]{2,40}?)\s+(?:is|are|was|were|refers to|means)\s+(.+)',
        re.IGNORECASE
    )
    for sent in sentences:
        m = def_pattern.match(sent.strip())
        if m:
            subject = m.group(1).strip()
            # Avoid trivially short or stopword-only subjects
            if len(subject.split()) <= 6 and subject.lower() not in STOPWORDS:
                cards.append({
                    "front": f"What is {subject}?",
                    "back":  sent.strip()
                })
        if len(cards) >= num_cards // 2:
            break

    # --- Strategy B: important-sentence pairs ---
    all_freq = Counter(content_words(tokenize(text)))
    total    = sum(all_freq.values()) or 1

    def score(s):
        ws = content_words(tokenize(s))
        return sum(all_freq.get(w, 0) / total for w in ws) / (len(ws) or 1)

    scored = sorted(range(len(sentences)), key=lambda i: score(sentences[i]), reverse=True)

    for idx in scored:
        if len(cards) >= num_cards:
            break
        if idx + 1 >= len(sentences):
            continue
        front = sentences[idx].strip()
        back  = sentences[idx + 1].strip()
        # Make the front look like a question
        front_q = _make_question(front)
        if front_q and back:
            # Avoid duplicates
            if not any(c["front"] == front_q for c in cards):
                cards.append({"front": front_q, "back": back})

    # Fallback: plain sentence pairs
    if len(cards) < 8:
        for i in range(0, len(sentences) - 1, 2):
            if len(cards) >= num_cards:
                break
            front_q = _make_question(sentences[i])
            back    = sentences[i + 1] if i + 1 < len(sentences) else sentences[i]
            if front_q:
                cards.append({"front": front_q, "back": back})

    return cards[:num_cards]


def _make_question(sentence):
    """
    Convert a statement into a question.
    E.g. "Photosynthesis converts light into energy."
      → "What does photosynthesis convert light into?"
    Simple heuristic: prepend "What is described by:" or
    rephrase "X is Y" → "What is X?"
    """
    s = sentence.strip().rstrip('.')

    # Pattern: "X is/are Y" → "What is X?"
    m = re.match(r'^([A-Z][^,\.]{2,40}?)\s+(is|are|was|were)\s+', s)
    if m:
        return f"What {m.group(2)} {m.group(1)}?"

    # Pattern: sentence starts with a noun phrase → "What is known about X?"
    words = s.split()
    if len(words) >= 5:
        subject = " ".join(words[:3])
        return f"What do you know about: {subject}...?"

    return None


# ════════════════════════════════════════════════════════════
#  STEP 5 — Quiz Generation
# ════════════════════════════════════════════════════════════

def generate_quiz(text, key_terms, num_questions=8):
    """
    Build multiple-choice questions.

    Sources:
      1. Key-term definitions → "What is [term]?" with the correct
         definition as answer A and 3 other definitions as distractors.
      2. Important sentences → fill-in-the-blank style.

    Distractors (wrong answers) are pulled from OTHER key-term
    definitions so they're plausible but wrong.
    """
    questions = []

    # --- Source 1: Key term questions ---
    if len(key_terms) >= 4:
        for i, term_obj in enumerate(key_terms):
            if len(questions) >= num_questions:
                break

            term       = term_obj["term"]
            correct_def = term_obj["definition"]

            # Distractors: definitions of other terms
            distractors = [
                t["definition"] for t in key_terms
                if t["term"] != term and t["definition"] != correct_def
            ][:3]

            if len(distractors) < 3:
                continue   # not enough other terms yet

            # Trim long options for readability
            def trim(s, n=120):
                return s[:n] + "..." if len(s) > n else s

            options = [trim(correct_def)] + [trim(d) for d in distractors[:3]]

            # Shuffle options (simple deterministic shuffle using index)
            correct_pos = i % 4   # cycles 0,1,2,3
            opts        = options[1:correct_pos + 1] + [options[0]] + options[correct_pos + 1:]

            questions.append({
                "question":    f"Which of the following best describes '{term}'?",
                "options":     opts,
                "correct":     correct_pos,
                "explanation": f"The term '{term}' refers to: {trim(correct_def, 160)}"
            })

    # --- Source 2: Sentence-based fill-in questions ---
    sentences   = split_sentences(text)
    all_freq    = Counter(content_words(tokenize(text)))
    total_freq  = sum(all_freq.values()) or 1

    def score(s):
        ws = content_words(tokenize(s))
        return sum(all_freq.get(w, 0) / total_freq for w in ws) / (len(ws) or 1)

    top_sents = sorted(sentences, key=score, reverse=True)[:20]

    # Collect noun-like words from across the text for distractors
    all_cap_words = list({
        re.sub(r'[^a-zA-Z]', '', w)
        for s in sentences for w in s.split()[1:]
        if w and w[0].isupper() and len(re.sub(r'[^a-zA-Z]', '', w)) > 3
    })

    for sent in top_sents:
        if len(questions) >= num_questions:
            break

        # Find a key noun to blank out
        words  = sent.split()
        blanks = [
            w for w in words[1:]
            if w[0].isupper() and len(re.sub(r'[^a-zA-Z]', '', w)) > 4
        ]
        if not blanks:
            blanks = [
                w for w in content_words(tokenize(sent))
                if len(w) > 5
            ]
            if blanks:
                blanks = [blanks[0].capitalize()]

        if not blanks:
            continue

        blank_word = re.sub(r'[^a-zA-Z]', '', blanks[0])
        blanked    = sent.replace(blanks[0], "______", 1)

        # Distractors: other capitalized words from the text
        distract_pool = [w for w in all_cap_words if w != blank_word][:10]
        if len(distract_pool) < 3:
            distract_pool = ["None of the above", "All of the above", "Not mentioned"]

        correct_pos  = len(questions) % 4
        distractors3 = distract_pool[:3]
        opts         = distractors3[:correct_pos] + [blank_word] + distractors3[correct_pos:]

        questions.append({
            "question":    f"Fill in the blank: \"{blanked}\"",
            "options":     opts[:4],
            "correct":     correct_pos,
            "explanation": f"The complete statement is: \"{sent}\""
        })

    return questions[:num_questions]


# ════════════════════════════════════════════════════════════
#  MAIN ENTRY POINT
# ════════════════════════════════════════════════════════════

def generate_study_guide(text):
    """
    Master function. Takes raw text, returns a study guide dict
    in exactly the same format the frontend expects.
    """
    text = clean_text(text)

    if len(text.split()) < 30:
        return None, "Text is too short. Please provide at least 50 words."

    key_terms = extract_key_terms(text)

    guide = {
        "summary":            build_summary(text),
        "key_terms":          key_terms,
        "important_concepts": extract_concepts(text),
        "flashcards":         generate_flashcards(text),
        "quiz":               generate_quiz(text, key_terms),
    }

    return guide, None
