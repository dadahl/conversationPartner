"""Rule-based European Portuguese verb conjugator and grammar-question detection.

The tables produced here are injected into the model prompt so the conversation
partner quotes verified forms instead of guessing them.
"""
import re

PERSONS = ["eu", "tu", "ele/ela/você", "nós", "vós", "eles/elas/vocês"]

TENSE_NAMES = [
    ("pres", "Presente do indicativo"),
    ("pret", "Pretérito perfeito simples"),
    ("imperf", "Pretérito imperfeito do indicativo"),
    ("fut", "Futuro do indicativo"),
    ("cond", "Condicional"),
    ("subj", "Presente do conjuntivo"),
    ("ips", "Pretérito imperfeito do conjuntivo"),
    ("fsubj", "Futuro do conjuntivo"),
    ("infp", "Infinitivo pessoal"),
]

ENDINGS = {
    "ar": {
        "pres": ["o", "as", "a", "amos", "ais", "am"],
        "pret": ["ei", "aste", "ou", "ámos", "astes", "aram"],
        "imperf": ["ava", "avas", "ava", "ávamos", "áveis", "avam"],
        "subj": ["e", "es", "e", "emos", "eis", "em"],
    },
    "er": {
        "pres": ["o", "es", "e", "emos", "eis", "em"],
        "pret": ["i", "este", "eu", "emos", "estes", "eram"],
        "imperf": ["ia", "ias", "ia", "íamos", "íeis", "iam"],
        "subj": ["a", "as", "a", "amos", "ais", "am"],
    },
    "ir": {
        "pres": ["o", "es", "e", "imos", "is", "em"],
        "pret": ["i", "iste", "iu", "imos", "istes", "iram"],
        "imperf": ["ia", "ias", "ia", "íamos", "íeis", "iam"],
        "subj": ["a", "as", "a", "amos", "ais", "am"],
    },
}
FUT = ["ei", "ás", "á", "emos", "eis", "ão"]
COND = ["ia", "ias", "ia", "íamos", "íeis", "iam"]

# Verbs whose strong preterite gives é (not ê) in nós/vós of the imperfect subjunctive.
STRONG = {"ter", "estar", "haver", "fazer", "dizer", "poder", "querer", "saber",
          "vir", "pôr", "trazer", "caber", "dar"}

IRREG = {
    "ser": {
        "pres": ["sou", "és", "é", "somos", "sois", "são"],
        "pret": ["fui", "foste", "foi", "fomos", "fostes", "foram"],
        "imperf": ["era", "eras", "era", "éramos", "éreis", "eram"],
        "subj": ["seja", "sejas", "seja", "sejamos", "sejais", "sejam"],
        "imp_tu": "sê", "imp_vos": "sede", "part": "sido",
    },
    "estar": {
        "pres": ["estou", "estás", "está", "estamos", "estais", "estão"],
        "pret": ["estive", "estiveste", "esteve", "estivemos", "estivestes", "estiveram"],
        "subj": ["esteja", "estejas", "esteja", "estejamos", "estejais", "estejam"],
    },
    "ter": {
        "pres": ["tenho", "tens", "tem", "temos", "tendes", "têm"],
        "pret": ["tive", "tiveste", "teve", "tivemos", "tivestes", "tiveram"],
        "imperf": ["tinha", "tinhas", "tinha", "tínhamos", "tínheis", "tinham"],
        "imp_tu": "tem",
    },
    "haver": {
        "pres": ["hei", "hás", "há", "havemos", "haveis", "hão"],
        "pret": ["houve", "houveste", "houve", "houvemos", "houvestes", "houveram"],
        "subj": ["haja", "hajas", "haja", "hajamos", "hajais", "hajam"],
        "imp_tu": "há",
    },
    "ir": {
        "pres": ["vou", "vais", "vai", "vamos", "ides", "vão"],
        "pret": ["fui", "foste", "foi", "fomos", "fostes", "foram"],
        "imperf": ["ia", "ias", "ia", "íamos", "íeis", "iam"],
        "subj": ["vá", "vás", "vá", "vamos", "vades", "vão"],
    },
    "vir": {
        "pres": ["venho", "vens", "vem", "vimos", "vindes", "vêm"],
        "pret": ["vim", "vieste", "veio", "viemos", "viestes", "vieram"],
        "imperf": ["vinha", "vinhas", "vinha", "vínhamos", "vínheis", "vinham"],
        "imp_tu": "vem", "part": "vindo", "ger": "vindo",
    },
    "fazer": {
        "pres": ["faço", "fazes", "faz", "fazemos", "fazeis", "fazem"],
        "pret": ["fiz", "fizeste", "fez", "fizemos", "fizestes", "fizeram"],
        "fut_stem": "far", "imp_tu": "faz", "part": "feito",
    },
    "dizer": {
        "pres": ["digo", "dizes", "diz", "dizemos", "dizeis", "dizem"],
        "pret": ["disse", "disseste", "disse", "dissemos", "dissestes", "disseram"],
        "fut_stem": "dir", "imp_tu": "diz", "part": "dito",
    },
    "trazer": {
        "pres": ["trago", "trazes", "traz", "trazemos", "trazeis", "trazem"],
        "pret": ["trouxe", "trouxeste", "trouxe", "trouxemos", "trouxestes", "trouxeram"],
        "fut_stem": "trar", "imp_tu": "traz",
    },
    "poder": {
        "pres": ["posso", "podes", "pode", "podemos", "podeis", "podem"],
        "pret": ["pude", "pudeste", "pôde", "pudemos", "pudestes", "puderam"],
        "no_imperative": True,
    },
    "querer": {
        "pres": ["quero", "queres", "quer", "queremos", "quereis", "querem"],
        "pret": ["quis", "quiseste", "quis", "quisemos", "quisestes", "quiseram"],
        "subj": ["queira", "queiras", "queira", "queiramos", "queirais", "queiram"],
        "imp_tu": "quer",
    },
    "saber": {
        "pres": ["sei", "sabes", "sabe", "sabemos", "sabeis", "sabem"],
        "pret": ["soube", "soubeste", "soube", "soubemos", "soubestes", "souberam"],
        "subj": ["saiba", "saibas", "saiba", "saibamos", "saibais", "saibam"],
    },
    "caber": {
        "pres": ["caibo", "cabes", "cabe", "cabemos", "cabeis", "cabem"],
        "pret": ["coube", "coubeste", "coube", "coubemos", "coubestes", "couberam"],
    },
    "ver": {
        "pres": ["vejo", "vês", "vê", "vemos", "vedes", "veem"],
        "pret": ["vi", "viste", "viu", "vimos", "vistes", "viram"],
        "part": "visto",
    },
    "dar": {
        "pres": ["dou", "dás", "dá", "damos", "dais", "dão"],
        "pret": ["dei", "deste", "deu", "demos", "destes", "deram"],
        "subj": ["dê", "dês", "dê", "demos", "deis", "deem"],
    },
    "pôr": {
        "pres": ["ponho", "pões", "põe", "pomos", "pondes", "põem"],
        "pret": ["pus", "puseste", "pôs", "pusemos", "pusestes", "puseram"],
        "imperf": ["punha", "punhas", "punha", "púnhamos", "púnheis", "punham"],
        "fut_stem": "por", "imp_tu": "põe", "part": "posto", "ger": "pondo",
        "infp": ["pôr", "pores", "pôr", "pormos", "pordes", "porem"],
    },
    "ler": {
        "pres": ["leio", "lês", "lê", "lemos", "ledes", "leem"],
        "pret": ["li", "leste", "leu", "lemos", "lestes", "leram"],
    },
    "crer": {
        "pres": ["creio", "crês", "crê", "cremos", "credes", "creem"],
        "pret": ["cri", "creste", "creu", "cremos", "crestes", "creram"],
    },
    "rir": {
        "pres": ["rio", "ris", "ri", "rimos", "rides", "riem"],
        "pret": ["ri", "riste", "riu", "rimos", "ristes", "riram"],
        "subj": ["ria", "rias", "ria", "riamos", "riais", "riam"],
    },
    "ouvir": {"eu": "ouço"},
    "pedir": {"eu": "peço"},
    "medir": {"eu": "meço"},
    "perder": {"eu": "perco"},
    "valer": {"eu": "valho"},
}

# e -> i in "eu" (and the whole present subjunctive)
E_TO_I = {"sentir", "mentir", "preferir", "sugerir", "ferir", "servir", "vestir", "despir",
          "repetir", "seguir", "conseguir", "perseguir", "divertir", "advertir", "competir",
          "refletir", "digerir", "investir", "conferir", "inferir", "interferir",
          "transferir", "referir", "aderir", "consentir", "ressentir", "pressentir"}
# o -> u in "eu"
O_TO_U = {"dormir", "cobrir", "descobrir", "encobrir", "tossir", "engolir"}
# u -> o in tu, ele, eles of the present indicative
U_TO_O = {"subir", "fugir", "sacudir", "acudir", "consumir", "cuspir", "sumir", "bulir"}
# -iar verbs conjugated like -ear (odeio, odeias...)
IAR_LIKE_EAR = {"odiar", "ansiar", "remediar", "incendiar", "mediar", "intermediar"}

COMPOUNDS = {
    "manter": ("man", "ter"), "conter": ("con", "ter"), "obter": ("ob", "ter"),
    "deter": ("de", "ter"), "reter": ("re", "ter"), "entreter": ("entre", "ter"),
    "suster": ("sus", "ter"),
    "convir": ("con", "vir"), "intervir": ("inter", "vir"), "provir": ("pro", "vir"),
    "compor": ("com", "pôr"), "propor": ("pro", "pôr"), "dispor": ("dis", "pôr"),
    "supor": ("su", "pôr"), "impor": ("im", "pôr"), "expor": ("ex", "pôr"),
    "opor": ("o", "pôr"), "repor": ("re", "pôr"), "decompor": ("decom", "pôr"),
    "desfazer": ("des", "fazer"), "satisfazer": ("satis", "fazer"), "refazer": ("re", "fazer"),
    "prever": ("pre", "ver"), "rever": ("re", "ver"),
    "contradizer": ("contra", "dizer"), "desdizer": ("des", "dizer"),
    "sorrir": ("sor", "rir"),
}

PARTICIPLES = {
    "abrir": "aberto", "escrever": "escrito", "descrever": "descrito", "cobrir": "coberto",
    "descobrir": "descoberto", "ganhar": "ganho", "gastar": "gasto", "pagar": "pago",
    "aceitar": "aceite (aceitado com ter/haver também se usa)",
    "entregar": "entregue", "morrer": "morto", "imprimir": "impresso",
    "eleger": "eleito (elegido com ter/haver)", "acender": "aceso (acendido com ter/haver)",
    "prender": "preso (prendido com ter/haver)", "salvar": "salvo (salvado com ter/haver)",
    "limpar": "limpo (limpado com ter/haver)", "soltar": "solto (soltado com ter/haver)",
    "matar": "morto (matado com ter/haver)",
}

STOPWORDS = {
    # Portuguese non-verbs ending in -ar/-er/-ir/-or
    "lugar", "mulher", "colher", "talher", "mar", "bar", "par", "ar", "lar", "qualquer",
    "quaisquer", "açúcar", "devagar", "militar", "familiar", "particular", "popular",
    "regular", "similar", "singular", "polar", "solar", "altar", "celular", "escolar",
    "nuclear", "por", "favor", "melhor", "pior", "maior", "menor", "senhor", "amor",
    "cor", "dor", "flor", "calor", "valor", "professor", "doutor", "interior", "exterior",
    "anterior", "posterior", "superior", "inferior", "sabor", "motor", "autor", "ator",
    "elixir", "faquir", "nadir", "talvez", "ser?",
    # English words that look like infinitives
    "her", "per", "after", "other", "another", "ever", "never", "over", "under", "either",
    "neither", "rather", "whether", "answer", "order", "number", "water", "together",
    "remember", "consider", "offer", "enter", "wonder", "better", "letter", "paper",
    "sister", "brother", "mother", "father", "teacher", "speaker", "user", "later",
    "easier", "river", "fair", "hair", "air", "chair", "pair", "stair", "their", "sir",
    "stir", "fir", "year", "clear", "near", "dear", "hear", "fear", "bear", "wear",
    "car", "far", "star", "war", "bar", "dollar", "grammar", "calendar", "similar",
    "simpler", "harder", "faster", "slower", "longer", "shorter", "newer", "older",
    "power", "tower", "flower", "computer", "partner", "member", "matter", "differ",
    "prefer", "refer", "transfer", "deliver", "discover", "cover", "gather", "bother",
    "whatever", "whenever", "wherever", "however", "proper", "super", "dinner", "summer",
    "winter", "corner", "manner", "banner", "theater", "center", "chapter", "character",
    "cancer", "danger", "finger", "hunger", "ginger", "player", "layer", "prayer",
}

GRAMMAR_TRIGGERS = [
    "conjug", "tense", "tempo verbal", "tempos verbais", "verb", "verbo", "forms of",
    "formas d", "subjunct", "conjuntivo", "subjuntivo", "preterit", "pretérito",
    "imperfect", "imperfeito", "future", "futuro", "conditional", "condicional",
    "imperative", "imperativo", "participle", "particípio", "gerund", "gerúndio",
    "grammar", "gramática", "rule", "regra", "infinitiv", "pronoun", "pronome",
    "how do you say", "como se diz", "como se conjuga", "plural", "agreement",
    "concordância", "ser or estar", "ser vs estar", "por or para", "clitic",
    "mesocl", "ênclise", "próclise", "enclis", "proclis",
]


def _attach(stem, ending, cls):
    """Join stem and ending, applying spelling changes (ficar -> fique, conhecer -> conheço)."""
    if not ending:
        return stem
    first = ending[0]
    if cls == "ar" and first in "eé":
        if stem.endswith("c"):
            stem = stem[:-1] + "qu"
        elif stem.endswith("g"):
            stem = stem[:-1] + "gu"
        elif stem.endswith("ç"):
            stem = stem[:-1] + "c"
    elif cls in ("er", "ir") and first in "aoá":
        if stem.endswith("gu"):
            stem = stem[:-1]          # seguir -> sigo, distinguir -> distingo
        elif stem.endswith("c"):
            stem = stem[:-1] + "ç"
        elif stem.endswith("g"):
            stem = stem[:-1] + "j"
    return stem + ending


def _replace_last(text, old, new):
    i = text.rfind(old)
    return text if i < 0 else text[:i] + new + text[i + len(old):]


def _accent_last_vowel(stem, strong):
    table = {"a": "á", "e": "é" if strong else "ê", "i": "í", "o": "ô", "u": "ú"}
    if stem and stem[-1] in table:
        return stem[:-1] + table[stem[-1]]
    return stem


def _strip_final_i_accent(stem):
    return stem[:-1] + "i" if stem.endswith("í") else stem


def _hiatus_verb(inf):
    return (inf.endswith("air") or (inf.endswith("uir") and not inf.endswith(("guir", "quir"))))


def _base_conjugate(inf):
    data = IRREG.get(inf, {})
    if inf == "pôr":
        cls, stem = "er", "p"
    else:
        cls, stem = inf[-2:], inf[:-2]
    E = ENDINGS[cls]
    forms = {}

    # --- Present indicative ---------------------------------------------
    if "pres" in data:
        pres = list(data["pres"])
    elif inf.endswith("air"):
        s = inf[:-3]
        pres = [s + e for e in ["aio", "ais", "ai", "aímos", "aís", "aem"]]
    elif _hiatus_verb(inf):
        s = inf[:-3]
        if inf.endswith("struir"):   # construir, destruir
            pres = [s + e for e in ["uo", "óis", "ói", "uímos", "uís", "oem"]]
        else:
            pres = [s + e for e in ["uo", "uis", "ui", "uímos", "uís", "uem"]]
    else:
        pres = [_attach(stem, e, cls) for e in E["pres"]]
        stressed = None
        if inf.endswith("ear"):
            stressed = stem + "i"
        elif inf in IAR_LIKE_EAR:
            stressed = stem[:-1] + "ei"
        if stressed:
            for i in (0, 1, 2, 5):
                pres[i] = stressed + E["pres"][i]
        if inf in E_TO_I:
            pres[0] = _attach(_replace_last(stem, "e", "i"), "o", cls)
        if inf in O_TO_U:
            pres[0] = _attach(_replace_last(stem, "o", "u"), "o", cls)
        if inf in U_TO_O:
            for i in (1, 2, 5):
                pres[i] = _replace_last(stem, "u", "o") + E["pres"][i]
        if inf.endswith("uzir"):
            pres[2] = stem
        if "eu" in data:
            pres[0] = data["eu"]
    forms["pres"] = pres

    # --- Preterite ----------------------------------------------------------
    if "pret" in data:
        pret = list(data["pret"])
    elif inf.endswith("air"):
        s = inf[:-3]
        pret = [s + e for e in ["aí", "aíste", "aiu", "aímos", "aístes", "aíram"]]
    elif _hiatus_verb(inf):
        s = inf[:-3]
        pret = [s + e for e in ["uí", "uíste", "uiu", "uímos", "uístes", "uíram"]]
    else:
        pret = [_attach(stem, e, cls) for e in E["pret"]]
    forms["pret"] = pret

    # --- Imperfect indicative ----------------------------------------------
    if "imperf" in data:
        imperf = list(data["imperf"])
    elif _hiatus_verb(inf):
        s = inf[:-1]   # sai / constru(i)
        s = s[:-1] + "í"
        imperf = [s + e[1:] if e.startswith(("i", "í")) else s + e for e in E["imperf"]]
    else:
        imperf = [stem + e for e in E["imperf"]]
    forms["imperf"] = imperf

    # --- Future / conditional -------------------------------------------------
    fut_stem = data.get("fut_stem", inf)
    forms["fut"] = [fut_stem + e for e in FUT]
    forms["cond"] = [fut_stem + e for e in COND]

    # --- Present subjunctive ----------------------------------------------------
    if "subj" in data:
        subj = list(data["subj"])
    elif inf.endswith("ear") or inf in IAR_LIKE_EAR:
        stressed = stem + "i" if inf.endswith("ear") else stem[:-1] + "ei"
        subj = [(stressed if i in (0, 1, 2, 5) else stem) + e
                for i, e in enumerate(ENDINGS["ar"]["subj"])]
    else:
        eu = pres[0]
        eu_stem = eu[:-1] if eu.endswith("o") else eu
        if cls == "ar":
            subj = [_attach(eu_stem, e, "ar") for e in E["subj"]]
        else:
            subj = [eu_stem + e for e in E["subj"]]
    forms["subj"] = subj

    # --- Imperfect & future subjunctive (from 3pl preterite) -------------------
    s = pret[5][:-3]   # drop "ram"
    strong = inf in STRONG
    acc = _accent_last_vowel(s, strong)
    forms["ips"] = [s + "sse", s + "sses", s + "sse", acc + "ssemos", acc + "sseis", s + "ssem"]
    plain = _strip_final_i_accent(s)
    forms["fsubj"] = [plain + "r", s + "res", plain + "r", plain + "rmos", plain + "rdes", s + "rem"]

    # --- Personal infinitive ------------------------------------------------------
    if "infp" in data:
        forms["infp"] = list(data["infp"])
    elif _hiatus_verb(inf):
        a = inf[:-2] + "í"
        forms["infp"] = [inf, a + "res", inf, inf + "mos", inf + "des", a + "rem"]
    else:
        forms["infp"] = [inf, inf + "es", inf, inf + "mos", inf + "des", inf + "em"]

    # --- Imperative -----------------------------------------------------------------
    if data.get("no_imperative"):
        forms["imp"] = None
    else:
        tu = data.get("imp_tu")
        if not tu:
            tu = pres[1][:-1] if pres[1].endswith("s") else pres[1]
            if inf.endswith("uzir"):
                tu = stem
        vos = data.get("imp_vos") or (pres[4][:-1] if pres[4].endswith("s") else pres[4])
        forms["imp"] = {"tu": tu, "você": subj[2], "nós": subj[3], "vós": vos, "vocês": subj[5],
                        "negative": ["não " + f for f in subj[1:]]}

    # --- Participle / gerund ------------------------------------------------------
    if "part" in data:
        forms["part"] = data["part"]
    elif inf in PARTICIPLES:
        forms["part"] = PARTICIPLES[inf]
    elif _hiatus_verb(inf):
        forms["part"] = inf[:-2] + "ído"
    else:
        forms["part"] = stem + ("ado" if cls == "ar" else "ido")
    forms["ger"] = data.get("ger", inf[:-1] + "ndo")
    return forms


def _prefix_forms(forms, prefix, base):
    accent_fix = {}
    if base == "ter":
        accent_fix = {"tens": "téns", "tem": "tém"}
    elif base == "vir":
        accent_fix = {"vens": "véns", "vem": "vém"}

    def fix(form):
        if form.startswith("não "):
            return "não " + fix(form[4:])
        form = accent_fix.get(form, form)
        if base == "pôr" and form.startswith("pôr"):
            form = "por" + form[3:]
        return prefix + form

    out = {}
    for key, value in forms.items():
        if value is None:
            out[key] = None
        elif isinstance(value, list):
            out[key] = [fix(v) for v in value]
        elif isinstance(value, dict):
            out[key] = {k: ([fix(x) for x in v] if isinstance(v, list) else fix(v))
                        for k, v in value.items()}
        else:
            out[key] = fix(value)
    if base == "vir":
        out["part"] = prefix + "vindo"
    return out


def is_known_verb(word):
    w = word.lower()
    if w in IRREG or w in COMPOUNDS:
        return True
    if w in STOPWORDS or len(w) < 4:
        return False
    return bool(re.fullmatch(r"[a-zçáâãéêíóôõú]+(ar|er|ir)", w))


def conjugate(inf):
    inf = inf.lower().strip()
    if inf == "por":
        return None
    if inf in COMPOUNDS:
        prefix, base = COMPOUNDS[inf]
        return _prefix_forms(_base_conjugate(base), prefix, base)
    if not is_known_verb(inf):
        return None
    return _base_conjugate(inf)


def format_table(inf):
    forms = conjugate(inf)
    if not forms:
        return None
    lines = [f"Verb: {inf}  (particípio: {forms['part']}; gerúndio: {forms['ger']})"]
    for key, name in TENSE_NAMES:
        lines.append(f"{name}: " + ", ".join(f"{p} {f}" for p, f in zip(PERSONS, forms[key])))
    imp = forms["imp"]
    if imp:
        lines.append("Imperativo afirmativo: " + ", ".join(
            f"{v} ({k})" for k, v in imp.items() if k != "negative"))
        lines.append("Imperativo negativo: " + ", ".join(imp["negative"]))
    else:
        lines.append("Imperativo: not normally used")
    lines.append(f"Compound tenses use ter + particípio (e.g. tenho {forms['part'].split(' ')[0]}).")
    return "\n".join(lines)


def is_grammar_question(text):
    t = (text or "").lower()
    return any(trigger in t for trigger in GRAMMAR_TRIGGERS)


def find_verbs(text, limit=2):
    """Find Portuguese infinitives mentioned in a grammar question."""
    if not is_grammar_question(text):
        return []
    words = re.findall(r"[A-Za-zÀ-ÿ]+", text or "")
    found = []
    for w in words:
        lw = w.lower()
        if lw not in found and conjugate(lw):
            found.append(lw)
        if len(found) >= limit:
            break
    return found


def reference_for(text):
    """Return a prompt block with verified tables for verbs in the learner's message, or ''."""
    tables = [format_table(v) for v in find_verbs(text)]
    tables = [t for t in tables if t]
    if not tables:
        return ""
    return ("\n\nVERIFIED CONJUGATION REFERENCE (rule-based, European Portuguese, AO90 spelling). "
            "These forms are correct: copy them exactly instead of producing your own. Show only the "
            "tenses the learner asked about (default: presente do indicativo). If a listed word was "
            "not actually used as a verb in the question, ignore it.\n" + "\n\n".join(tables))
