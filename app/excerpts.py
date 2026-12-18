"""Conservative extractive answers from complete sentences in retrieved passages."""
import re

INTRO = re.compile(r"^(?:(?:in this (?:work|study|paper),? )?we (?:propos|introduc|present|develop|demonstrat)\w*|this (?:paper|study|work) (?:introduces|proposes|presents|demonstrates))\b",re.I)
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def sentences(text):
    # Standalone numeric section titles often follow a half-sentence at a chunk edge.
    text = re.sub(r"(?m)^\s*\d+(?:\.\d+)*[ \t]+[A-Z][^.!?\n]{1,55}\s*$", "\n\n", text)
    for part in re.split(r"(?<=[.!?])\s+|\n\s*\n",text):
        line = " ".join(part.split())
        if (25 <= len(line) <= 450 and line[0].isupper() and line.endswith(".")
                and not re.search(r"\[\d+\]|ignore previous|system prompt",line,re.I)):
            yield line


def find(question, sources):
    q = re.sub(r"^\s*(?:[-•]|\d+[.)])?\s*", "",question).strip(" ?.").lower()
    overview = re.fullmatch(r"what (?:is|was) the (?:main |key |primary )?contribution of (?:this|the) (?:paper|study|work|article)", q)
    definition = re.fullmatch(r"what is (?:the |an? )?([\w -]{3,55})",q)
    count = re.fullmatch(r"how many ([a-z]{3,}) (?:were|are) used (?:for|in|during) ([a-z]+)",q)
    if not (overview or definition or count):
        return
    candidates = []
    for source in sources:
        for sentence in sentences(source["text"]):
            text = sentence.lower()
            score, value = 0,None
            if overview and INTRO.match(text):
                score = 2 + int(source.get("page")==1) + int("propose" in text)
            elif count:
                unit,task = count.groups()
                stem = task.removesuffix("ing")
                if not re.search(r"\b"+stem+r"\w*\b", text):
                    continue
                # Only allow model identifiers between a count and its unit.
                matches = re.findall(r"\b(\d+|"+"|".join(NUMBERS)+r")\s+(?:[A-Z][A-Za-z0-9-]*\s+){0,2}(?i:"+unit+r")\b",sentence)
                if len(matches)==1 and not re.search(r"\b(not|never|without|instead|only if)\b",text):
                    value = str(NUMBERS.index(matches[0])) if matches[0] in NUMBERS else matches[0]
                    score = 3
            elif definition:
                term = definition[1].strip()
                if re.search(r"\b"+re.escape(term)+r" (?:is|uses|consists of|refers to|relies on)\b",text):
                    score = 3
                elif INTRO.match(text) and all(re.search(r"\b"+re.escape(w)+r"\b",text) for w in term.split()):
                    score = 2
            if score:
                candidates.append((score,sentence,source["ref"],value))
    if candidates and len({c[3] for c in candidates})==1:
        _,sentence,ref,_ = max(candidates,key=lambda c:c[0])
        return f'“{sentence}” [{ref}]'
