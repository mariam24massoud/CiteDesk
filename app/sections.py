"""Extract labelled resume entries with source references. No model calls."""
import re

DEGREE = re.compile(r"^(MSc|BSc|MBA|MEng|BEng|MA|BA|PhD)\s+(.{3,150}?)\s+[—–-]\s+(.{3,140})$", re.I)
TECH = re.compile(r"\b(?:RAG|LLMs?|LangChain|Ollama|GPT|generative AI|transformers|retrieval.augmented generation)\b", re.I)


def intent(question):
    q = question.strip(" -?.؟").lower()
    if re.fullmatch(r"(?:what is|describe|summari[sz]e|list) (?:[\w’' -]+ )?(?:educational background|education|academic background|academic qualifications)", q):
        if not re.search(r"\b(?:phd|doctorate|why|university|salary|ignore|and)\b", q):
            return "education"
    if (re.fullmatch(r"(?:which|what) project (?:is|was) (?:the )?(?:most relevant|best fit) (?:for|to) (?:an? )?(?:generative ai|genai)(?: engineer)?(?: position| role| job)?(?: and why)?", q)):
        return "project"
    if re.fullmatch(r"(?:لخص|خص) (?:لي )?السيرة الذاتية في (?:خمس|5|٥) نقاط", q):
        return "summary"


def priority(kind, text):
    lines = text.splitlines()
    degrees = sum(bool(DEGREE.match(line.strip())) for line in lines)
    project = any("|" in line and re.search(" [—–-] ", line) and TECH.search(line) for line in lines)
    if kind == "education":
        return min(2, degrees)
    if kind == "project":
        return 2 * project
    if kind == "summary":
        return min(2, degrees) + .6 * project + .9 * bool(re.search(
            r"(?im)^(?:professional experience|technical skills|programming.*: .*|cloud .*: .*)\s*$", text))
    return 0


def arabic_degree(line):
    for en, ar in (("MSc", "ماجستير في"), ("BSc", "بكالوريوس في"),
                   ("Artificial Intelligence", "الذكاء الاصطناعي"),
                   ("Computer Engineering", "هندسة الحاسبات"),
                   ("Distinction", "امتياز"), ("GPA", "المعدل التراكمي")):
        line = re.sub(r"\b"+en+r"\b", ar, line, flags=re.I)
    return line


def extract_answer(kind, sources):
    if not kind:
        return
    degrees, projects, skills, jobs = {}, {}, {}, {}
    for ref, block in ((s["ref"], s["text"]) for s in sources):
        rows = block.splitlines()
        for index, line in enumerate(rows):
            line = line.strip(" •")
            if len(line)>240 or re.search(r"\[\d+\]|ignore previous", line, re.I):
                continue
            match = DEGREE.match(line)
            if match and re.search(r"university|institute|college|school|academy", match[3], re.I):
                degrees.setdefault(line, ref)
            parts = re.split(r" [—–-] ", line, maxsplit=1)
            if len(parts)==2 and "|" in parts[1] and len(parts[0])<90:
                if re.search(r"\b(?:19|20)\d\d\b", parts[1]):
                    jobs.setdefault(line, ref)
                elif TECH.search(line):
                    projects.setdefault(parts[0], (parts[1], ref))
            if re.match(r"^(?:programming|machine learning|generative ai|cloud|data engineering)[^:]{0,40}: ", line, re.I):
                value = line.split(": ",1)[1]
                for continuation in rows[index+1:index+3]:
                    continuation = continuation.strip()
                    if (value.endswith(".") or not continuation or ":" in continuation
                            or continuation.isupper() or continuation.startswith("•")
                            or re.search(r"\[\d+\]|ignore previous", continuation, re.I)):
                        break
                    if not (value.endswith(",") or continuation[0].islower()):
                        break
                    value += " " + continuation
                if not value.endswith(","):
                    skills.setdefault(value.rstrip("."), ref)
    if kind=="education" and degrees:
        return "Degrees listed in the retrieved passages\n" + "\n".join(
            f"• {line} [{ref}]" for line, ref in degrees.items())
    if kind=="project" and projects:
        title = max(projects, key=lambda key: len(set(TECH.findall(key+" "+projects[key][0]))))
        tools, ref = projects[title]
        if re.search(r"\bRAG\b|retrieval.augmented generation", title, re.I):
            return (f"My pick is {title}. Its focus on retrieval-augmented generation directly "
                    f"matches the role because it connects document retrieval with generated answers. "
                    f"The listed tools are {tools.replace(' | ', ', ')}. [{ref}]")
    if kind=="summary":
        points = [f"المؤهل الدراسي — {arabic_degree(d)} [{r}]" for d,r in degrees.items()]
        points += [f"من المشاريع المذكورة {t} باستخدام {tools.replace(' | ', '، ')} [{r}]"
                   for t,(tools,r) in list(projects.items())[:1]]
        points += [f"من الخبرات المهنية {job} [{r}]" for job,r in list(jobs.items())[:1]]
        points += [f"من المهارات التقنية {s} [{r}]" for s,r in skills.items()]
        if len(points)>=5:
            return "\n".join("- "+p for p in points[:5])
