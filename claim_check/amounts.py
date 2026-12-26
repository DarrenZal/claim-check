"""Hide amounts of a substance in titles and quotes. Results such as "12 mg/dL" or "18% with it" stay."""
import re
from collections import Counter

SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER = "|".join(SMALL + TENS[2:] + ["hundred", "thousand", "million", "billion"])

DASH = "[-‐‑‒–—−]"
FORMS = (r"tablets?|capsules?|caplets?|tabs?|caps|pills?|softgels?|lozenges?|sachets?|pouch(?:es)?|scoops?|cloves?|(?:micro)?drops?(?![- ]out)|sprays?|puffs?|"
         r"vials?|ampoules?|ampules?|injections?|infusions?(?! rate)|inhalations?|cartridges?|patch(?:es)?(?! test)|suppositor(?:y|ies)|"
         r"packs?(?![- ]years?)|packets?|pellets?|globules?|(?:tea ?)?bags?|bottles?|chews?|gumm(?:y|ies)|(?:(?<=nicotine )|(?<=chewing )|(?<=caffeine )|(?<=\[amount\] ))gums?(?! (?:user|dose))|gums(?= (?:daily|per|a day)\b)|(?:shots?|cans?|strips?|bars?|portions?|slices?|pieces?|drinks?|glass(?:es)?)(?=\s?/| of\b(?! (?:evidence|information|advice|equipment|research))| per\b| an? (?:day|week)\b| daily\b)")
SPOONS = r"(?:(?:table|tea|dessert)[- ]?)?spoon(?:s|fuls?)?|cups?|mugs?|servings?(?! size)"
# "9900 FCC units", "25,000 lipase units", "7,500 anti-Xa units", "10 Speywood units", but not "arbitrary units"
KIND_OF_UNIT = (r"(?:international|USP|million|FCC|FIP|BP|FDA|mouse|Speywood|Dysport|lipase|amylase|protease|lactase|enzyme|ELISA|D-antigen|antigen|allergy|allergen|protein nitrogen|"
                r"biologic(?:al)?|development|lipasemic|(?:lipoproteino?[- ]?)?lipase[- ]releasing|turbidity[- ]reducing|fibrinolytic|galactosidic|kallikrein (?:inhibitor|inactivator)|"
                r"KI|anti-?(?:factor )?-?Xa|XaI|factor (?:VIII|IX)|transduction|Ph\.? ?Eur\.?|US Pharmacopoeia|\([A-Z]{2,4}\))")
# "Five lozenge studies" is no amount, but "the 2-capsule group" is.
OF_STUDIES = r"(?![ -](?:trial|stud|formulation|product|preparation|brand|type|site|technique|method|regimen))"
UNIT = "|".join((
    r"mgs?|mgr|mcgs?|mug|ug|ng|(?:[µμ]|mu |micro |\{micro\})\s?g|gr|gms?|g(?! protein[- ](?:coupled|linked))",
    r"(?:micro|milli|nano|pico)gm?s?|(?:micro|milli|nano|pico)?(?:grams?|grammes?)|ppm",
    r"IUs?|I\.U\.?|U\.I\.?|UI|IE(?=\s?/| (?:per|daily|a day|vitamin)\b)|MIU|MUI|(?:(?<!-)|(?<=\d\.\d-))MU|mEq|(?-i:U)(?!\.\w)",
    rf"(?:{KIND_OF_UNIT}[ -])*units?(?![ -](?:increase|decrease|reduction|change|difference))",
    r"anti-?(?:factor )?-?Xa (?:IU|U)|LSU|LRU|minimicrospheres|(?-i:MMS(?! score)|FIP|FCC|GDU|G[Aa][Ll]U|k?KIU|Lf|sU|EL\.? ?U\.?)",
    r"mls?|(?:[µμ]|mu|micro)l|cc|(?:micro|milli|deci|centi)?lit(?:er|re)s?|(?-i:[dc][lL]\b)|l(?=\s?/\s?(?:min|d(?:ay)?|wk|mo)\b| d\(-1\)| of\b| per day| daily|,? (?:PEG|polyethylene glycol|mannitol|(?:(?:still|plain|natural|low-mineral|sparkling) ){0,2}water|(?:unfiltered )?coffee|saline|milk|juice|solution)\b)",
    r"(?:[nµμm]|mu|nano|micro|milli)mol(?:es?)?|p(?:ico)?mol(?=\s?(?:/|per|[·.x×])\s?kg)|mCi|[kMG]Bq",
    r"CFUs?|colony[- ]?forming[- ]units?|(?:live|viable) (?:bacteria|cells|organisms)|(?<=illion )(?:bacteria|organisms|spores|cells(?!\s?(?:/|per)))",
    rf"{SPOONS}|tbsp|tsp|serves?|(?:fluid |fl\.? )?(?:ounces?|oz)|pints?|quarts?|gallons?",
    r"glass(?:es)?(?=\s?/| of\b| per\b| a\b| daily)|drinks?(?=\s?/| per\b| a (?:day|week)| daily)",
    rf"(?:{FORMS}){OF_STUDIES}"))
# "39 mg per deciliter" and "0.5 mmol·L-1" are laboratory results.
UNITS = (rf"(?P<unit>(?:{UNIT})(?<=[\w.])(?!(?!kg(?:\b|\s?{DASH})|(?:[bqt]\.?i\.?d|q\.?d|o\.?d)\b)\w))"
         rf"(?!\s?(?:/|per)\s?(?:d?l|(?:deci)?lit(?:er|re)|mole?)\b|\s?[·.x×* ]\s?(?:d?l|lit(?:er|re))\s?\(?{DASH}1)"
         rf"(?:kg\b(?!\s?\(?\s?{DASH}\s?1))?(?:\s?(?:/|per)\s?(?:kg|kilogram|day|week|d|wk|min|minute|hour|h|dose|(?:100 ?)?ml)\b|\s?[·.x×]?\s?(?:kg|d(?:ay)?|h|min)\s?(?:\(\s?{DASH}\s?1\s?\)|{DASH}\s?1(?!\d)))*")
COUNT = (r"(?>(?:\d+[ -]?)?[¼-¾⅐-⅞]|\d+ \d/\d(?!\d)|(?<![A-Za-z]-)\d{1,3}(?:\s\d{3})+(?!\d)|\d+(?:[.,·]\d+)*)"
         r"(?:\s?[x×]\s?10\d{0,2})?(?:\(\d+\)|\^\d+|[⁰¹²³⁴-⁹]+)?+(?:\s?(?:million|billion|trillion)\b)?")
AND = rf"(?:\s?(?:{DASH}|to|or|and|,|/|±|\+|vs\.?|versus)){{1,3}}\s?"
# "5 (n = 52) or 10 (n = 51) mg", "4.2 (1.1) mg", but not "XY-157 (10 mg) injections"
BRACKET = r"(?:\s?[(\[](?![^()\[\]]*\d\s?(?:[mµμ]?g|mcg|ml|IU)\b)[^()\[\]%]{0,40}[)\]])?"
OR_MORE = r"(?: or (?:more|less|fewer)|\+)?"
# "n = 12, 20 mg", "N=4,742, and 1 mg": the first number counts people, and "742" is no amount of its own
PEOPLE = r"(?:(?<=\bn = )|(?<=\bn=)|(?<=\bn =)|(?<=\bn= ))\d+(?:,\d{3})*(?:, ?|,? (?:and|or) )\d|(?<=\d,)\d{3}(?:, ?|,? (?:and|or) )\d"
# "2x500 mg", ".5 mg", "vs.19 mg" and "orally10 mg" too, but not the first number in "p = .002, 6 mg" or "n = 12, 20 mg".
AMOUNT = re.compile(rf"(?:(?<![\w.·])|(?<=vs\.)|(?<=orally))(?!(?<=g/)100 ?ml|(?<=\[)\d,\d-g\]|(?<=\[\d,)\d-g\]|{PEOPLE}|(?:(?<=\bon day )|(?<=\bat day ))\d{{1,3}}(?: and|,) \d)(?:\.\d+(?:\s?(?:{DASH}|to|or)\s?\.\d+)*|(?:\d{{1,2}}\s?[x×]\s?)?{COUNT}{BRACKET}(?:(?:{AND}| compared (?:with|to) ){COUNT}{BRACKET})*){OR_MORE}(?:\s|{DASH}){{0,3}}{UNITS}", re.I)
SPELLED = rf"(?>(?:a (?=hundred|thousand|million|billion))?(?:{NUMBER})\b(?:(?:\s+and)?[\s-]+(?:{NUMBER})\b)*(?: and a half)?)"
HALF = r"(?:(?:(?:one|an?)[ -])?half|(?:one|a|three)[ -]quarters?|(?:one|two)[ -]thirds?|a[ -]third(?= of))(?: of)?(?: an?)?"
SINGLE = (r"a single(?= (?:drop|spray|puff|teaspoon|tablespoon|cup|glass)\b)|"
          r"(?<!in )(?<!of )a single(?= (?:tablet|capsule|pill|lozenge|patch)\b(?! (?:combin|contain|form|regimen|can\b)))")
WRITTEN = re.compile(rf"\b(?:{HALF}|{SINGLE}|{SPELLED}){BRACKET}(?:(?:\s?{DASH}\s?|,? (?:to|or|and) |, )(?:{HALF}|{SPELLED}){BRACKET})*{OR_MORE}[\s-]+{UNITS}", re.I)

# Some amounts are only clear from the subject of the paper.
SUBJECTS = {name: re.compile(words, re.I) for name, words in {
    "bowel": r"\b(?:colonoscop\w*|colonograph\w*|(?:bowel|colon\w*) (?:prep\w*|cleans\w*|lavage))\b", "homeopathy": r"\bhomo?eopath",
    "allergy": r"\b(?:allerg\w*|pollen|mites?|sublingual)\b", "anaesthesia": r"flurane\b|\bhalothane\b|\bana?esth|\b(?:N2O|xenon)\b",
    "carboplatin": r"\b(?:carboplatin|CBDCA)\b", "worms": r"\b(?:Trichuris suis|hookworms?|Necator)\b",
    "cells": r"\b(?:gene therap\w*|vector genomes?|genome copies|viral (?:particles|genomes)|transduc\w+|adenovir\w+|(?:stem|stromal|progenitor|mononuclear|T|CD34\S*) cells?|lymphocytes?|TILs?|MSCs?|\w*virus\w*|vaccin\w+|phages?|parasites?|spor(?:es?|ozoites?)|probiotic\w*|lactobacill\w*|bifidobacteri\w*)\b",
    "drink": r"\b(?:dr[aiu]nk\w*|beverages?|rehydrat\w*|consumed|ingest\w*|solutions?|formulas?|ORSs?|electrolytes?|rins\w*|CHO-MR|MR)\b"}.items()}
# In a paper on bowel preparation every volume in litres was drunk: "PEG 4 L", "the 2-L group"
LITRES = re.compile(rf"(?<![A-Za-z\d.,·±])(?<!± )(?<!\+/-)(?<!\+/- )(?<!5D-)(?<!5D )\d+(?:[.,·]\d+)?(?:(?:\s?{DASH}\s?| (?:to|or) )\d+(?:[.,·]\d+)?)?(?:\s|{DASH})?[lL]\b(?!\s?/(?!\s?\d+\s?[lL]\b)|\s?(?:±|\+/-))")
N = r"(?>\d+(?:[.,·]\d+)*)"
# In "2 or 5%" and "1, 2, or 4%" the first numbers are strengths. In "group 1 and 15%" and "18 to 4% lidocaine" they aren't.
FIRST = (rf"(?<!roups )(?<!roup )(?<!rms )(?<!rm )(?<!eek )(?<!eeks )(?<!ay )(?<!ays )(?<!hase )(?<!tage )(?<!rade )(?<!ype )(?<!ohort )(?<![\d.:,])"
         rf"(?:\d{{1,2}}(?:[.·]\d+)?, ){{0,4}}\d{{1,2}}(?:[.·]\d+)?(?:\s?(?:{DASH}|/)\s?|,? (?:or|and) | to )")
POWER = r"10\s?(?:\(\d+\)|\^\s?\d+|\d{1,2}|[⁰¹²³⁴-⁹]+)"
# "5 x 10(11)", "3e13", "75 million" or "1011" for a lost superscript, but not a plain 75 or 100
LISTED = rf"(?:(?!{PEOPLE}){N}(?:\s?(?:{DASH}|±|\+/-)\s?|,? ?(?:to|or|and) |, ?)){{0,5}}"
HUGE = (rf"(?<![\w.,·:]){LISTED}(?:{N}(?:\s*[x×]\s*{POWER}|\s?(?:million|billion)|e\d+)|"
        r"(?<![x×])(?<![x×] )10(?:\(\d+\)|\^\s?\d+|[⁰¹²³⁴-⁹]+|(?:[6-9]|1[0-4])(?!\d))(?=[ ,]|v[gp]))")
# "4.8 x 10(9) (CFU)", "40 x 10(9) Lactobacillus GG", "5 billion single-strain CFUs", "10 billion cultures"
BACTERIA = re.compile(rf"{HUGE}(?=,?\s?\(CFU|, ?CFU|\s?\(?c\.f\.u|\s(?:[\w-]+ ){{1,2}}(?:CFU|c\.f\.u|colony)|\s(?:[\w-]+ ){{0,2}}(?:cultures?\b|Lactobacill|Bifidobacter|Saccharomyces)|\s[LSB]\. [a-z])", re.I)
# "Lactobacillus counts were 5 x 10(9) CFU/g"
GERMS = re.compile(r"\b(?:(?<!daily )(?<!daily bacterial )counts?\b(?:[^.;()]|\.\d|\(\d+\)){0,40}\(?|log(?:10|\(10\))? )$", re.I)
# "5 x 10(11) vector genomes per kilogram", but not a viral load of 10(5) copies/ml
VIRAL = rf"(?:{HUGE}|(?<![\w.,·])10(?:\(\d\.\d+(?:-\d\.\d+)?\)|\^\s?\d\.\d+|\d\.\d)|(?<![\w.,·])\d[\d,]*(?= (?:\w+ ){{0,3}}sporozoites\b))"
VIRUSES = re.compile(rf"{VIRAL}(?:{AND}{VIRAL})*\s?(?=(?:vector|viral|genome) (?:genomes?|particles?|copies(?!\s?(?:/|per) ?(?:m?l|g|milli|[µμ])))\b|(?-i:v[gp]|IFU|TU|PfSPZ)\b|(?:PFU|FFU|(?:[TC]C|E)ID\W?50)\b|"
                     r"(?:pla(?:q)?ue[- ]forming|(?:fluorescent )?focus(?:[- ]forming)?|infectious|particle) units?\b|(?:tissue|cell) culture infect|(?:\w+ ){0,3}sporozoites\b)", re.I)
# "An injection of 75 million allogeneic MPCs", but not cells counted, collected or measured per litre
CELLS = re.compile(rf"(?<!/)(?<!per ){HUGE}(?:{AND}{HUGE})*(?= (?:[\w+-]+ ){{0,4}}(?:cells|(?-i:MSCs?|MPCs?|CTLs?|TILs?|PBMCs?))\b(?!\s?(?:/|per)\s?(?:[µμm]?l\b|mm|cubic|square|lit|milli|micro|high)))|(?<![\w.,·]){N}\s?[x×]\s?10(?= cells\b)", re.I)
# "Low (1 × 10(7) cells), medium (5 × 10(7))", "cohort 2 received 1 × 1010", but not 5 x 10(9)/L
TIMES_TEN = re.compile(rf"(?<!per )(?<![\w.,·±])(?<!± ){LISTED}{N}\s?[x×]\s?10(?:\s?\(\d+\)|\s?\^\s?\d+|(?:[3-9]|1[0-5])(?!\d)|[⁰¹²³⁴-⁹]+)(?:\s?{DASH}\s?10\s?\(\d+\))?"
                       r"(?!\s?(?:CFU|c\.f\.u|colony|(?-i:M?I?U|UI)\b|units?\b)|\s?(?:[\w+()-]+\s?){0,3}(?:/|per|·)\s?(?:[µμm]?l\b|lit|mm|cubic|cm|high|milli|micro|g\b|gram))", re.I)
CELLS_GIVEN = re.compile(r"\b(?:inject|infus|receiv|administ|dos|transplant|transfus|implant|deliver|given)", re.I)
CELLS_FOUND = re.compile(r"\b(?:collect|yield|mobili[sz]|harvest|aph[ae]?eresis|counts?\b|recovered|contained|tit(?:er|re)s?\b|loads?\b|\w*a?emia\b|densit(?:y|ies)\b|shed|(?:mean|peak|maxim\w+) concentrations?\b|(?<!dose )(?<!dose-)levels?\b|platelets?\b(?!-rich)|leu[ck]ocytes?\b|neutrophils?\b)", re.I)
# "Carboplatin AUC 5", "at an area under the curve of 6", but not "AUC0-24" or "AUC 0.85"
CURVE = re.compile(rf"(\b(?:AUC|area under the (?:[\w-]+[ -]){{0,5}}curve(?:,? ?[(\[]AUC[)\]])?)(?:[ ,:=]|\b(?:of|at|to)\b){{0,4}})"
                   rf"[1-9](?:[.·]\d+)?(?:(?:\s?{DASH}\s?| to | or )[1-9](?:[.·]\d+)?)?(?!\.?\d|\s?(?:%|±|\+/-|h\b|hours?\b|{DASH}\s?(?:\d|inf|∞|t\b|fold)))", re.I)
# "2500 live T suis ova", "20 or 40 Necator americanus third-stage larvae", but not "eggs per gram"
WORMS = re.compile(rf"(?<![\w.,·:]){N}(?:{AND}{N})*(?= (?:(?!per\b)[A-Za-z.-]+ ){{0,4}}(?:ova|eggs|larvae)\b(?!\s?(?:/|per)))", re.I)
# "12 SQ-HDM", "300IR", "10,000 JAU"
ALLERGEN = re.compile(rf"(?<![\w.,·])\d{{1,3}}(?:\s\d{{3}})+(?=\s?(?:(?-i:SQ|JAU|BAU|SU|PNU|IR)|Japanese allergy|standardi[sz]ed))|(?<![\w.,·]){N}(?:{AND}{N})*(?=[\s-]?(?:(?-i:SQ(?:-[A-Z]{{1,3}})?|JAU|BAU|IR|DU|SU|PNU)\b(?!\s?/\s?m?l)|(?:standardi[sz]ed quality|ind(?:ex|ices) of reactivity|bioequivalent allerg|Japanese allergy units?\b|Amb a 1\b)))", re.I)
# "Arnica 30C", "9 CH", "the D30 potency"
POTENCY = re.compile(r"\b\d{1,4}\s?(?-i:CH|cH|C|c|X|x|DH|K|CK|M)\b(?![-=/])|\b[CD]\d{1,4}(?= (?:potency|dilution))|(?<=[a-z]{4} )(?<!vitamin )(?<!until )(?<!from )(?-i:[CD]|LM)\d{1,4}\b", re.I)
# "80% oxygen", "50% N2O/50% oxygen", "a 30% fraction of inspired oxygen", but not "80% oxygen saturation"
GASES = r"(?:oxygen|O2|O\(2\)|O₂|FI?O\(?2\)?|helium|xenon|N2O|N\(2\)O|N₂O|nitrous oxide|nitrogen|carbon dioxide|CO2|hydrogen(?! (?:peroxide|bond|ion|sul))|air(?=\s?/))"
BREATHED_IN = r"(?:(?:end-tidal|inspired|inspiratory|perioperative|supplemental|humidified|normobaric|hyperbaric|medical|fraction(?:al)?|of) ){0,4}"
NO_GAS = r"(?! (?:satur|consum|uptake|desatur|reserve|pulse|extract|deliver|debt|deficit|peak|max|level|tension|production|response|react|excret|balance|retent))"
VAPOUR = r"(?:[a-z]+flurane|halothane)"
MAC = re.compile(rf"(?<![\w.,·]){N}(?:{AND}{N})*(?=[- ](?-i:MAC)\b(?! (?:patients|cases|procedures)))", re.I)
# "65 g/L carbohydrate", "sodium 24 mmol/L", "4 g/L of galacto-oligosaccharides" in a drink or a formula
PER_LITRE = r"\s?(?:[mµμ]?g|mmol|mEq)(?:\s?/\s?l|[ ·.]l\s?(?:\(-1\)|[-−]1))(?![a-z])"
MINERAL = r"(?:sodium|potassium|chloride|calcium|magnesium|citrate|bicarbonate|glucose|sucrose|fructose|(?-i:Na|K|Cl|Mg|Ca|HCO3))"
IN_DRINK = rf"(?:{MINERAL}\b|carbohydrates?\b|CHO\b|dextrose\b|maltodextrin\b|zinc\b|iron\b|copper\b|fluoride\b|caffeine\b|ethanol\b|(?:milk|whey) protein\b|[\w'-]*(?:saccharides?|fucosyllactose|tetraose|resistant starch)\b)"
OF_BODY = re.compile(r"\b(?:serum|plasma|blood|urin\w+|sweat|venous|arterial|h[ae]+moglobin)\b", re.I)


DRUNK_UP = re.compile(r"\b(?:drank|drink\w*|ingest\w*|consum\w*|beverages?)\b", re.I)
LOST = re.compile(r"\b(?:urin\w+|sweat\w*|blood|plasma|volumes?|outputs?|loss(?:es)?|lost|balance|excret\w+|retention|retained|FEV\S*|VO\S*|min(?:ute)?)\b", re.I)


def subjects(s):
    return {name for name, words in SUBJECTS.items() if words.search(s)}


def dosed(m):
    """Whether cells were given, not counted: "injection of 1 × 10(7) MSCs", but not "counts of 5 × 10(6) cells"."""
    before, after = m.string[:m.start()], m.string[m.end():]
    given, found = (max((w.end() for w in words.finditer(before)), default=-1) for words in (CELLS_GIVEN, CELLS_FOUND))
    if given == found:
        given, found = CELLS_GIVEN.search(after), CELLS_FOUND.search(after)
        return bool(given and (not found or given.start() < found.start()))
    return given > found and not re.match(r"(?: [\w+()/-]+){0,5} (?:was|were) (?:collect|harvest|recover|mobili|count|obtain)", after)


def unusual(s, about):
    """Amounts whose units are rare: bacteria, viruses, cells, allergens, homeopathic strengths, gases and drinks."""
    s = CELLS.sub(lambda m: "[amount]" if dosed(m) else m.group(), s)
    s = VIRUSES.sub("[amount] ", BACTERIA.sub(lambda m: m.group() if GERMS.search(s[:m.start()]) else "[amount]", s))
    s = re.sub(r"(?<![\w.])\d{2,3}[- ]proof\b(?= (?:[a-z]+ )?(?:alcohol|vodka|rum|whisk\w+|gin|spirits?|liquor|ethanol)\b)", "[amount]", s, flags=re.I)
    if "cells" in about:
        # "the 50 million dose", "a median dose of 8.2 million (IQR: 5 to 10 million)"
        s = re.sub(rf"{HUGE}(?=[ -]doses?\b)", "[amount]", s, flags=re.I)
        s = re.sub(rf"(\bdoses? (?:of|was|were) ){HUGE} \((?:(?:IQR|range)[:,;]? )?{HUGE}\)", r"\1[amount]", s, flags=re.I)
        # "1 × 10(9) (1B) or 1 × 10(10) (10B) colony-forming units" is left to the rule for units.
        s = TIMES_TEN.sub(lambda m: "[amount]" if dosed(m) and not re.match(r" \(\d+B\)", m.string[m.end():]) else m.group(), s)
    if "carboplatin" in about:
        s = CURVE.sub(r"\1[amount]", s)
    if "worms" in about:
        s = WORMS.sub("[amount]", s)
    # "72,000 lipase units per meal, 36,000 per snack"
    s = re.sub(r"(?<![\w.,])\d{2,3}[, ]?\d{3}(?=\s?(?:/|per )\s?snack\b)", "[amount]", s, flags=re.I)
    # "Creon 40000 MMS"
    s = re.sub(r"(\bCreon\b(?: ?\(?[®R]\)?)? )\d[\d ,.]*\d(?: ?(?-i:MMS)\b)?", r"\1[amount]", s, flags=re.I)
    if "bowel" in about:
        s = LITRES.sub("[amount]", s)
    if "allergy" in about:
        s = ALLERGEN.sub("[amount]", s)
        if re.search(r"\b(?:drops|extracts?|provoked|allergens?)\b", s, re.I):
            s = re.sub(rf"(?<![\w.,·]){N}(?:{AND}{N})*(?= IR\s?/\s?ml\b)", "[amount]", s, flags=re.I)
    if "homeopathy" in about:
        s = POTENCY.sub("[amount]", s)
    if "anaesthesia" in about:
        s = MAC.sub("[amount]", s)
    if re.search(r"%|\bper ?cent\b", s, re.I):
        s = re.sub(rf"(?<![\w.,·]){N}(?:{AND}{N})*\s?vol\s?%", "[amount]", s, flags=re.I)
        s = re.sub(rf"(?:(?<![\w.,·%]){N}(?:{DASH}|/| to | or ))?{PERCENT}(?:{AND}{PERCENT})*(?=[ -]?{BREATHED_IN}{GASES}(?![\w(]|-(?!enriched)){NO_GAS})", "[amount]", s, flags=re.I)
        s = re.sub(r"(\bN\(?2\)?O/O\(?2\)? \(?)\d+%[-/]\d+%", r"\1[amount]", s, flags=re.I)  # "N(2)O/O(2) (65%/35%)"
        # "oxygen 30%", "in oxygen (30%)", "FiO2 80%", but not "oxygen saturation 95%" or "80% oxygen 15.6%"
        s = re.sub(rf"(?<!\[amount\] )(\b(?:oxygen|nitrous oxide|hydrogen|FiO2)(?: at)? \(?){PERCENT}(?=\)? (?:was used|at|by|via|and|or|with|followed|during|after|through|inhaled|inspired|administration|in decreas\w+)\b|\)? \(|\)?[,;.])",
                   r"\1[amount]", s, flags=re.I)
        s = re.sub(rf"(\b(?:{GASES}|{VAPOUR}) \(?)(?:{N}\s?{DASH}\s?)?{PERCENT}(?=\)? (?:in (?:{GASES}|air)|and oxygen|end[- ]tidal|\(?(?:inspired|end[- ]tidal)))", r"\1[amount]", s, flags=re.I)
        if "anaesthesia" in about:
            # "anaesthetised with 1% sevoflurane", "0.5-1.0% halothane in nitrous oxide", but not "it was seen in 8% sevoflurane"
            mixed = rf"(?:{N}\s?{DASH}\s?)?{PERCENT}(?= (?:end[- ]tidal )?{VAPOUR}\b"
            s = re.sub(rf"(\b(?:with|using|either|plus|of|at|or) ){mixed})", lambda m: m.group() if m.string[:m.start()].endswith("difference ") else m[1] + "[amount]", s, flags=re.I)
            s = re.sub(rf"{mixed} (?:with|in|and|plus) (?:\[amount\] )?{GASES})", "[amount]", s, flags=re.I)
        if "anaesthesia" in about and re.search(r"\b(?:maint|induc|end[- ]tidal|inspired|inhal|concentration)", s, re.I) and not re.search(r"\b(?:incidence|nausea|vomit|occurred|delirium|agitation)", s, re.I):
            s = re.sub(rf"(?:{N}\s?{DASH}\s?)?{PERCENT}(?= (?:end[- ]tidal )?{VAPOUR}\b)|(\b{VAPOUR} (?:of |at )?\(?(?:end[- ]tidal )?)(?:{N}\s?{DASH}\s?)?{PERCENT}", lambda m: (m[1] or "") + "[amount]", s, flags=re.I)
    if "drink" in about:
        # "They drank 1 L still water or 1 L of Hépar", but not "urine output was 1.2 L"
        if DRUNK_UP.search(s) and not LOST.search(s):
            s = LITRES.sub("[amount]", s)
        s = re.sub(rf"(?<!\bby ){PERCENT}(?= (?:maltodextrin|maltose|glucose|fructose|sucrose|dextrose|sugar|carbohydrate|CHO|CES|glycerol|alcohol|ethanol|caffeine)\b(?! (?:intake|oxidation|consumption|users?|drinkers?)))", "[amount]", s, flags=re.I)
        s = re.sub(rf"(?<![\w.,·])(?:{N}(?:, | or | and )){{0,5}}{N}{PER_LITRE}(?= (?:of )?(?:\[amount\] |{N}% )?\[?{IN_DRINK})", "[amount]", s, flags=re.I)
        if not OF_BODY.search(s):
            s = re.sub(rf"(\b{MINERAL}(?:\(\+\)|[+⁺−-])?\]?\)?[\s:,=(\[]{{1,3}}){N}{PER_LITRE}", r"\1[amount]", s, flags=re.I)
    return s


# Blood levels, bone density, kidney function, flow and fitness are results too.
RESULT = re.compile(r"[mnµμ]mol\s?(?:/|per|[·.x×])\s?k?g(?:\s?\(?[-−⁻]\s?[1¹]\)?)?[\s·]{0,2}(?:dm|dw|ww|dry|wet|muscle|tissue|protein|freeze|lean)|"
                    r"[a-zµμ]{1,10}\s?(?:/\s?mg\b|[·*×.x]?\s?(?:h(?:r|our)?|min)\s?[/·]\s?(?:m?l|lit(?:er|re))\b)|(?:m|[µμ]|micro)mol (?:Trolox|TE)\b|"
                    r"(?:[np]g|m?IU|U|EL\.? ?U\.?|ELISA units|anti-\S+ (?:IU|U))\s?(?:(?:/|per)\s?(?:ml|millilit(?:er|re))\b|[·.x×]?\s?ml\s?\(?[-−⁻]\s?[1¹])|mg\s?/\s?100 ?ml|gm?\s?/\s?cm|"
                    r"(?:l|lit(?:er|re)s?)\s?(?:/|per)\s?min(?:ute)?\b|"
                    r"(?:m|[µμ]|micro)l(?:\s?(?:/|per)\s?|\s?[·.x×]\s?|\s)(?:(?:kg|kilogram)(?:\s?\(?[-−⁻][1¹]\)?)?(?:\s?(?:/|per)\s?|\s?[·. ]\s?))?(?:min(?:utes?)?|s(?:ec(?:onds?)?)?)\b", re.I)
# The same sentence, also after "S. boulardii", "vs." and "1.5"
ON = r"(?:[^.;]|\b(?:[A-Z]|vs|approx|ca)\.|\.\d)"
TOOK = (r"(?:receiv|g[iao]v|administ|infus|inject|dos|dilut|dr[aiu]nk|consum|ingest|intake|took(?! (?:part|place))|tak[ei](?!ng (?:part|place)|n place)|appl[iy]|instil|irrigat|lavage|bath|wash|contain|mix|"
        r"supplement|treat(?:ed|ment) with|amounts? of \d)")
# "Blood loss was 354 mL" is a result. In "to limit bleeding they received 100 mL" it is an amount.
VOLUME = (r"(?:blood loss|loss of blood|blood volume|[A-Z]{1,2}BL|drain\w*|ha?ematoma|FEV.?1|FVC|vital capacity|urin(?:e|ary) (?:flow|output|volume)|(?:residual|prostate|stroke|matrix|cardiomyocyte|(?:dia|sy)stolic) volumes?)")
# "The weight was 160 ± 12 g" is one too, but not "28.7 ± 8.5 mg/kg" in "patients on VPA 28.7 ± 8.5 mg/kg".
SPREAD = re.compile(r"±|\+\s?/?\s?[-−]|\s\(|\[")
MEASURED = (rf"(?:{VOLUME}|weigh\w*|mass|gain(?:ed|s)?|lost|loss|bleeding|(?:blood|plasma|bleeding|gastric|tumou?r|sweat) volumes?|excret\w+|urin(?:e|ary)|oxidation|oxidi[sz]ed|"
            r"levels?|concentrations?|clearance|area under|AUC\S*|C\(?max\)?|capacity|activity|thromb\w+|[IE]C\(?50\)?|Ki|production|stool|deficit|uptake|exhal\w+|VO\S{1,5})")
def after(words, chars=250):
    return re.compile(rf"\b{words}(?!\w)(?:(?!{TOOK}){ON}){{0,{chars}}}$", re.I | re.S)
VOLUME, MEASURED = after(VOLUME), after(MEASURED)
# "Birth weight of children born to women who received it increased by an average of 153 g"
GAINED = re.compile(rf"\b(?:birth[ -]?weights?|(?<!kg )body[ -]weight|weight (?:gain|loss)|(?:fat|lean|muscle|fat-free) mass)\b(?:(?!\bdos){ON}){{0,200}}"
                    r"\b(?:(?:was|were|averaged|average of|mean of|median of)|(?:increas|decreas|reduc|r[io]se|f[ae]ll|gain|lost|higher|lower|greater|heavier|lighter|less|more)"
                    r"(?:ed|es|ing|s)?(?: [a-z]+)? by(?: an? (?:average|mean|median) of| about| approximately| only)?)\s?[-−+]?$", re.I)
# "160 mL less blood loss", "CO of 6 ppm or less", "a score of 8 units", "(-0.1 g/min", "mean difference -4.9 ml/kg"
LESS = re.compile(r"(?:\s?\([^()]{0,30}\))?\s(?:less|more|lower|higher|greater) (?:[\w-]+ ){0,2}(?:blood|bleeding|drainage|[A-Z]{1,2}BL)\b")
BREATH = re.compile(rf"\b(?:(?-i:CO)|carbon monoxide|exhaled|expired|breath|tissue|serum|plasma|blood|urin(?:e|ary)|saliva(?:ry)?|hair)\b(?:{ON}|;){{0,250}}$", re.I)
SCORE = re.compile(rf"\b(?:scores?|scale|index|severity)\b{ON}{{0,150}}$", re.I)
BELOW_ZERO = re.compile(r"(?:[(\[=,;]|\b(?:difference|change|by|of|was|were))\s?[-−]\s?$", re.I)
DIFFERENCE = re.compile(r"\b(?:ETD|(?:treatment|mean|group) difference)(?: of| was|[:,=])? ?[(\[]?$", re.I)
# "Lower in the group receiving it (727 mL) than in controls (1,208 mL)" compares two results.
TWO = re.compile(r"\([^()]{0,14}\d[^()]{0,40}\)[^()]{0,90}\b(?:than|vs\.?|versus|compared)\b[^()]{0,90}\([^()]{0,14}\d", re.I)
# Results follow "was", "of", "by" or "to". What follows "with" or "after" or stands before "group" was given.
SOME = r"[\d.,·]+(?:\s?±\s?[\d.,·]+)?\s?\S+"
GIVEN_AS = re.compile(rf"\b(?:(?<!compared )(?<!comparison )(?<!associated )with|after|on|using|for|via|receiving|taking|either|(?:total|bolus) of|when|(?:lower|higher|greater|better|smaller|larger|effective|seen|observed|found|even|only) at)"
                      rf"(?: (?:about|only|up to|as little as))?\s(?:{SOME} (?:and|or|vs\.?|versus|to) )?$", re.I)
AS_GROUP = re.compile(rf"[\s-]?(?:(?:and|or|vs\.?|versus|to) {SOME} )?(?:groups?|arms?|dos(?:es?|ages?)|bolus(?:es)?|regimens?|daily|once|twice|nightly)\b", re.I)
LABORATORY = re.compile(rf"\b(?:albumin\w*|creatinine|U?ACR|calprotectin|elastase|protein\w*|fa?ecal|stools?|urin\w+|excret\w+|tissue|biops(?:y|ies)|levels?|contents?|(?:toe|finger)?nails?|hair|liver|serum|plasma)\b{ON}{{0,120}}$|[<>≤≥]\s?$", re.I)
IN_BLOOD = re.compile(rf"\b(?:[DR]NA|HBsAg|IgE|IgG|TSH|anti-\w+|antibod(?:y|ies)|tit(?:er|re)s?|levels?|serum|plasma|fasting|viral load|activity|detect\w*|CA[ -]?\d+)\b{ON}{{0,120}}$|(?:[<>≤≥]|\b(?:was|were|from|reached|averaged))\s?$", re.I)
# "Epinephrine, 1 mg in 20 mL saline", "a saline infusion at 5 ml/min"
MIXED = re.compile(r"\d\s?(?:[mµμ]?g|mcg|mL|IU|units?)(?: of)?(?: (?!compared|versus|vs)[a-z][\w-]*){0,2} (?:in|with|per|(?:up|diluted) to)(?: an?)?(?: (?:total|final|volume|of)){0,4} $|\bsolutions? (?:was|were) used\b[^.;]{0,60}$", re.I)
FLOW = r"(?:clearance|flow|filtration|GFR|output|uptake|consumption|VO\S{1,5}|loss|excretion|secretion)"
POURED = re.compile(rf"\b(?:infus|inject|administ|pump|instil)\w*(?:(?!\b{FLOW}\b){ON}){{0,80}}\b(?:rates? of|at(?: an?(?: (?:constant|fixed|steady|slow))?(?: (?:flow|rate|flow rate) of)?)?)"
                    rf"(?: (?:about|up to|approximately|\d+ (?:to|or)))? $|\binfus(?:ions?|ed)(?: rates?| speeds?)?(?: of|,| was| were)? \(?$", re.I)
# "Oxygen at 12 L/min", but not "an oxygen uptake of 3 L/min" or V̇O2
GAS = r"(?<!\u0307)(?:oxygen|O2|heliox|helium|nitrous oxide|cannula|mask)"
FLOWING = re.compile(rf"\b{GAS}\b(?!\s(?:{FLOW}|consum\w+|deliver\w+))(?:(?!\b{FLOW}\b){ON}){{0,40}}\s\(?$", re.I)
BREATHED = re.compile(r"\b(?:oxygen|O2|medical air)\b", re.I)
BODY = re.compile(r"\b(?:clearance|filtration|GFR|output|uptake|consum\w+|peak|ventilation|perfusion|blood flow)\b|V\W{0,2}O2", re.I)
# "a 25 ml/min intravenous infusion", "received it at 5 ml/min", but not "clearance fell to 5 ml/min"
INFUSED = re.compile(r"\s(?:(?:intravenous|continuous|saline) )?(?:infusion|injection|oxygen)\b", re.I)
GOT = re.compile(r"\b(?:received|given|administered|infused)\b[^.;]*$", re.I)
# "Birth weight below 1500 g", "serum levels of 20 µg/ml", but not "with serum and 5 µg/ml insulin" or "levels in treated cells (5 µg/ml)"
BORN = re.compile(r"\bbirth[ -]?weights?(?: (?:of|from|babies|less than|below|under|over|above))?[\s(]*[<>≤≥]?\s?$", re.I)
IN_SERUM = re.compile(r"\b(?:levels?|(?:serum|plasma|blood)\b[^;,(]{0,40}\bconcentrations?)\b(?:(?!\b(?:cells?|\w*treat\w*|presence)\b)[^;,(]){0,60}[\s(<>≤≥]*$", re.I)
# "Formula fortified with it (26 mg/100 ml)" is an amount.
FORTIFIED = re.compile(rf"\b(?:fortified|enriched|supplemented|formula|containing|drink|milk|solution)\b{ON}{{0,60}}$", re.I)
TAKEN = re.compile(rf"\b(?:dos(?:es?|ed|ages?|ing)|intakes?|consumption)\b{ON}{{0,100}}$|\b{TOOK}\w*(?:(?!\b(?:was|were|had|is|groups?)\b){ON}){{0,40}}$", re.I)
# In "BPC-157 injections" and "TB 500 injections", the number is part of a name. In "NHED 5 drops" it isn't.
NAME = re.compile(r"(?:[A-Za-z]-\d+\s{1,3}|\b[A-Z]{2,}(?:-\d+| \d{3,})[\s-]{1,3})$")

OF_WEIGHT = r"\s?\(?(?:wt|vol|[wv])/(?:wt|vol|[wv])\b\)?"
BARE_SIGN = r"\s?(?:%|per ?cent\b)"
SIGN = rf"{BARE_SIGN}(?:{OF_WEIGHT})?"
PERCENT = rf"(?<![\d.])(?:\.|\d+[.,·])?\d+{SIGN}"
# Strengths above 5% are round: 5.25 and 7.5, but not 18.9.
ROUND_PERCENT = rf"(?<![\d.,·])(?:\.\d+|[0-4](?:[.,·]\d+)?|(?:[5-9]|\d{{2,3}})(?:[.,·](?:0+|[257]?50*))?){SIGN}"
SMALL_PERCENT = (rf"(?<![\d.±≥≤<>=~])(?<![±≥≤<>=~] )(?!0{SIGN}(?!{AND}[.\d]))"
                 rf"(?:\.\d+|[0-4](?:[.,·]\d+)?|(?:[5-9]|1\d|20)(?:[.,·](?:0+|[257]?50*))?){SIGN}")
PRODUCT = (r"(?:creams?|gels?|solutions?|lotions?|foams?|ointments?|serums?|peels?|shampoos?|formulations?|liquids?|patch(?:es)?|"
           r"(?:micro|nano)?(?:emul|suspen)sions?|hydrogels?|sprays?|varnish(?:es)?|(?:mouth ?)?rinses?|mouth ?wash(?:es)?|eye ?drops?|(?:tooth)?pastes?)")
# "A gel (200 mg/g)" is a strength, "albumin over 300 mg/g" is a result.
APPLIED = re.compile(rf"\b(?:topical\w*|{PRODUCT}|{TOOK}\w*)\b{ON}{{0,60}}$", re.I)
KIND = r"(?:(?:high|low|medium)[ -]molecular[ -]weight|(?:very[ -])?(?:low|high|medium|moderate|standard)[ -](?:dose|concentration|strength)|topical|ophthalmic|oral|aqueous|hypotonic|hypertonic|hyperbaric|hypobaric|isobaric|sterile|preservative-free|generic|new|novel|liposomal|encapsulated|buffered|stabili[sz]ed|microni[sz]ed|nano[a-z-]*|pure|purified|commercial|liquid|supramolecular)"
CREAM = re.compile(rf"\b(?:topical(?:ly)?|{PRODUCT})\b", re.I)
# Papers on eye drops often use none of those words.
ABOUT_CREAM = re.compile(rf"{CREAM.pattern}|\b(?:intraocular|ophthalmic|instill\w*|mydria\w*)\b", re.I)
# In "4.2%, placebo 1.4%", "0.5% (0.1 to 0.9)" and "18% of patients" the number is a result.
# In "3% (30%; P = 0.01)", "1% (18.5% reduction)", "0.005% (8 PM)", "2% [-42.0 (95% CI -70 to -14)]" and "0.1% or vehicle (1:1)" it is a strength.
SHARE = (r"(?!\s?[\[(]\s?(?![-−]?\s?\d+(?:[.,·]\d+)?(?: ?(?:mm|D|kg|points?))? \([-−]?\d)(?:\d(?!\d*(?:[.,·]\d+)?(?: (?:and|or|to) \d+(?:[.,·]\d+)?)?[\s-]?(?:%(?:[;),]| (?:reduc|decreas|increas|improv|vs|versus))|m[lg]\b|[µμ]g\b|g\b|micrograms?\b|[ap]\.?m\b|times\b|drops?\b|:\s?\d|±|\+/-))|[-−]|IQR|CI|SD)|"
         r"\)?[,;]? (?:(?:and|or|than|vs\.?|versus) )?(?:with )?(?:placebo|vehicle|controls?)\W{0,2}\d(?!:| ?(?:drops?|times|m[lg]|groups?|arms?)\b)|"
         r" of (?:the )?[a-z])")

LESS_OR_MORE = r"(?! (?:less|more|lower|higher|greater|reductions?)\b)"

# "0.05% tretinoin cream" is the strength of another cream. "58% in the gel group" and "40% better with it" are results.
# SAYS lists the words that follow a result.
SAYS = (r"(?!(?:an?|the|this|that|these|of|in|on|at|to|by|for|from|with|without|and|or|than|as|after|before|during|among|per|versus|vs|"
        r"was|were|is|are|had|have|more|less|fewer|better|worse|higher|lower|greater|patients?|subjects?|participants?|people|users?|women|men|"
        r"reduc\w+|decreas\w+|increas\w+|improve\w+|difference|change|response|relief|clearance|efficacy|success|CI|serum|"
        r"(?:non-?)?inferiority|equivalence|superiority|margins?|significance|power|thresholds?|cut-?offs?|probability|chance|risks?|mortality|survival|rates?|incidence|attrition|drop-?outs?|loss|"
        r"confidence|credible|one-(?:sided|tailed)|two-(?:sided|tailed)|type (?:I|II|1|2) error|absolute (?!alcohol|ethanol)\w+|relative|error|follow-?up|adherence|compliance|"
        r"(?-i:VO|HR)\w*|peak|max(?:im\w+)?(?!-)|heart|intensity)\b)")
OTHER = rf"(?:{SAYS}[a-z][\w-]*[ /]){{1,3}}(?:\([\w-]{{1,8}}\) )?"
# "Treated with 2% chitosan", "at a concentration of 4%"
GIVEN = (r"\b(?:contain(?:s|ed|ing)?|appl(?:y|ied|ying)|application of|us(?:ed|ing)|receiv(?:ed?|ing)|(?:treat(?:ed|ment)|formulated|diluted|combin(?:ed|ation)) with|"
         r"composed of|followed by|plus)(?: (?:an?|the|either|topical|daily))* ")
LEVEL = r"(?:concentrations?|strengths?|dos(?:es?|ages?))"
FORMULA = "NaCl|NaOCl|MgSO4|MgSO₄|NaHCO3|KCl|CaCl2|H2O2|H₂O₂|KNO3|NaF|SnF2|AgNO3|SDF|APF|PVP-?I|IPA"
# Other substances, by the ends of their names or as "HQ": hydroquinone, clindamycin, tretinoin, salicylic acid.
DRUG = (r"(?:(?:normal |physiological |isotonic |hypertonic |plain )?[a-z\d-]{0,40}(?:quinone|sone|olone|prednol|terone|idone|onide|mycin|cycline|cillin|tinoin|palene|rotene|asol|olol|tinol|nthol|thanol|triol|diol|"
        r"inamide|azole|afine|irox|caine|fenac|profen|oxicam|prost|idine|zolamide|idil|limus|imod|uracil|dipine|tiazem|glycerin|trinitrate|"
        r"saicin|astine|adine|tifen|cortison|milast|aborole|inarof|anox|grast|quafosol|carbomer|trehalose|formalin|allantoin|butanol|urea|hexidine|iodine|diazine|methrin|mectin|cysteamine|arbutin|ephrine|carpine|tropine|prostone|fluoride|nitrate|saline|tinib|statin|porine?|xacin|micin|pirocin|steride|picamide|cyclopentolate|butynin|rolac|triptyline|gabapentin|ketamine|propofol|mannitol|"
        r"triclosan|sudil|cromil|cromolyn|naftate|fusidate|docanol|benzoate|crotamiton|anthralin|dithranol|malathion|hexachloride|fluorophosphate|cellulose|hyaluronate|cannabinol|petrolatum|dimethicone|panthenol|dextran|xylitol|moxine|propolis|cannabidiol|curcumin|cyclodextrin|cyprone|hydramine|inulin|lactulose|lavender|nano-?HAP|ophyllin|ofilox|phyllotoxin)|[a-z]+ic acid|(?:[a-z]+ )?(?:peroxide|bicarbonate|hypochlorite)|"
        r"(?:zinc|titanium) (?:di)?oxide|glyceryl trinitrate|sodium hyaluronate|(?:oxy|xylo)metazoline|(?:sodium|potassium|calcium|magnesium|zinc|silver|aluminum|aluminium|benzalkonium|cetylpyridinium|stannous) "
        r"(?:chloride|hydroxide|iodide|ascorbate|[a-z]*phosphate|sul(?:f|ph)ate|gluconate|lactate|nitrate|citrate|fluoride|sulfadiazine)|(?:gluc|dextr|sucr)ose|(?:human |bovine )?(?:serum )?albumin|"
        rf"hydroxyethyl starch|gentian violet|(?-i:{FORMULA})|(?:medical |manuka )?honey|aloe vera|coal tar|(?:propylene|polyethylene) glycol|melaleuca|tea[- ]tree oil|"
        # what an extract contains
        r"(?:poly|total )?phenol(?:ic)?s|(?:pro|proantho)?cyanidins|anthocyanins|catechins|EGCG|flavon(?:oid|e|ol)s|isoflavones|withanolides?(?: glycosides)?|curcuminoids|(?:ginseno|gypeno|baco)sides|saponins|piperine|alliin|allicin|salicin|silymarin|hypericin|"
        r"(?:medium|long|short)[- ]chain (?:triglycerides?|triacylglycerols?|fatty acids)|"
        r"gamma benzene hexachloride|acidulated phosphate fluoride|indigo carmine|(?:di|tri)sodium [a-z]*phosphate)\b")
SALT = (r"(?:(?: etabonate|[ -]A\b)|(?: (?:maleate|tartrate|phosphate|acetate|sul(?:f|ph)ate|sodium|hydrochloride|HCl|(?:di)?propionate|valerate|furoate|fuorate|butyrate|gluconate|citrate|mesylate|"
        r"succinate|(?:di)?fumarate|nitrate|(?:hydro)?bromide|chloride|tromethamine)))?")
# Capitals such as HQ, but not CI or SD
SHORT = r"(?-i:(?!(?:CI|SD|SEM?|IQR|OR|RR|HR|S?AE|TEAE|QOL|BMI|VAS|IGA|EASI|PASI|TEWL|MASI|ACR|DLQI|RSD|CV|BMD|FEV|FVC|USA?|UK|EU|RCT)(?![A-Za-z]))(?:[A-Z]{1,5}/)?(?:[A-Z]{2,5}|(?:[A-Z][a-z]?\d?){2,5})(?![A-Za-z]))"
GROUP = r"(?:[ -](?:users?|patients?|groups?|arms?|recipients?|treated|subjects?|participants?))"


PER_ML = r"\s?(?:I?U|units?)\s?(?:/|per)\s?m(?:l|illilit(?:er|re))\b"


def abbreviations(names, abstract):
    """MTF in "minoxidil topical foam (MTF)"."""
    own = "|".join(re.escape(n) for n in names)
    return re.findall(rf"\b(?i:{own})(?: (?i:topical|oral|{PRODUCT}))* \(([A-Z][A-Za-z]{{1,5}})\)", abstract) if own else []


def compared(m):
    """In "less often than with timolol (2.5%)", "timolol (11% vs 64%)" and "serum arginine (15%)" the number is a result."""
    return (re.search(r"\b(?:than|as compared)\b[^,;()]*$|\b(?:serum|plasma|blood|urinary)\s$", m.string[:m.start()], re.I) or
            re.match(r"\s?(?:vs|versus|compared|;(?! (?:n|once|twice|daily|applied|\w+ times)\b)|\)? \((?:P\b|odds|risk|OR\b|RR\b|HR\b|95)|\)? than\b)", m.string[m.end():], re.I))


def strengths(s, names, cream=False, short=()):
    """Hide strengths such as "5% topical minoxidil", but not results such as "18% with minoxidil"."""
    own = "|".join(re.escape(n) for n in names) or r"(?!)"
    thing = rf"\b(?:{own}|{PRODUCT})\b"
    some = rf"(?:{FIRST})?{SMALL_PERCENT}(?:{AND}{SMALL_PERCENT})*"
    tiny = rf"(?<![\d.])0?[.,·]\d+{SIGN}"
    def cut(m):
        falls = re.match(r"((\d\d(?:[.·]\d+)?) to )(\d+(?:[.·]\d+)?)", m.group())
        return falls[1] + "[amount]" if falls and float(falls[2].replace("·", ".")) > float(falls[3].replace("·", ".")) else "[amount]"
    several = rf"(?:{FIRST})?{ROUND_PERCENT}(?:{AND}{ROUND_PERCENT})*"
    s = re.sub(rf"(?:{FIRST})?(?<![\d.])(?:\.|\d+[.,·])?\d+{BARE_SIGN}{OF_WEIGHT}", "[amount]", s, flags=re.I)
    # "insulin glargine 300 U/mL (Gla-300) versus 100 U/mL", but not "insulin fell from 10 to 8 U/mL"
    strong = rf"(?:\b(?:{own})(?: {PRODUCT})?(?: U-?\d+)?,? ?(?:\((?:[\w-]{{1,10}}; )?|of |containing )?\d[\d,]+|\b(?:insulin(?: \w+)?|strength|solution|formulation)s?,? (?:\(|of |containing )?(?:[48]0|[1-9]00))(?={PER_ML})"
    s = re.sub(rf"{strong}{PER_ML}", lambda m: re.sub(r"\d[\d,]*$", "", re.match(strong, m.group(), re.I).group()) + "[amount]", s, flags=re.I)
    s = re.sub(rf"(?<![\d.,])\d[\d,]+{PER_ML}(?=(?: \([\w-]{{1,10}}\))? (?:{own}|(?:formulation|solution)s?)\b)", "[amount]", s, flags=re.I)
    s = re.sub(rf"(\[amount\](?: \([\w-]{{1,10}}\))?,? (?:and|or|vs\.?|versus|to|than|(?:compared )?with) (?:[a-z]+ )?)\d[\d,]+{PER_ML}", r"\1[amount]", s, flags=re.I)
    s = re.sub(r"\bU-?(?:40|100|200|300|500)\b", "[amount]", s)  # "insulin glargine U100"
    # "1:100,000 epinephrine", "adrenaline (1 in 1000)", but not "a titre of 1:1000"
    thin = r"\b1\s?(?::|∶|/|in\b)\s?\d{1,3}(?:[,. ]?000)+\b"
    s = re.sub(rf"{thin}(?=(?:[ -]| of )(?:{own}|epinephrine|adrenaline|solution|dilution)\b)", "[amount]", s, flags=re.I)
    s = re.sub(rf"(\b(?:{own}|(?:nor)?epinephrine|(?:nor)?adrenaline)(?: {PRODUCT})?,? \(?){thin}", r"\1[amount]", s, flags=re.I)
    # Beside epinephrine every dilution is a strength: "epinephrine (0.5 mg, 1:1,000)", "1:200,000 (5 μg/mL) epinephrine".
    if re.search(r"(?:epinephrine|adrenalin)", s, re.I):
        s = re.sub(thin, lambda m: m.group() if re.search(r"\b(?:tit(?:re|er)|ratio)s? (?:\w+ ){0,2}$", s[:m.start()], re.I) else "[amount]", s, flags=re.I)
    # "5 g/L garlic solution", "a garlic solution of 5 g/L"
    dense = r"(?<![\d.,])\d+(?:[.,·]\d+)?\s?m?g(?:\s?/\s?| per )(?:l|lit(?:er|re))\b"
    s = re.sub(rf"{dense}(?=\)? (?:(?:{own}) )?{PRODUCT}\b)|(\b(?:{PRODUCT}|irrigation)(?: \(| of | containing |,? )){dense}", lambda m: (m[1] or "") + "[amount]", s, flags=re.I)
    if not re.search(BARE_SIGN, s, re.I):
        return s
    # "5% topical minoxidil", "a 5% cream", "4% hydroquinone cream"
    s = re.sub(rf"{several}(?=[\s-]?(?:{KIND} )?{thing}(?!-(?:depend|relat|free|na[iï]ve)| (?:de)?saturation\b))|(?:{FIRST})?{PERCENT}(?:{AND}{PERCENT})*(?=[ -]{OTHER}(?!serum){PRODUCT}\b)", cut, s, flags=re.I)
    # "10 ml of 8.4% sodium bicarbonate"
    s = re.sub(rf"(\d\s?(?:ml|cc)(?:\s?/\s?kg| per kg)? (?:of )?){PERCENT}(?= {SAYS}[a-z]{{3}})", r"\1[amount]", s, flags=re.I)
    # "SMOFlipid 20%", "a 25% mixture of it", "2.5% of benzoyl peroxide gel", "low-fat (2%) milk", "1% low-fat milk"
    s = re.sub(rf"(\b(?:SMOF ?lipid|Intralipid|Omegaven|Lipofundin\w*|ClinOleic|Liposyn)(?: ?\(?®\)?)?,? \(?){PERCENT}", r"\1[amount]", s, flags=re.I)
    s = re.sub(rf"(?<!\bby )(?<!\bin )(?<!\d \()(?:{PERCENT}\s?/\s?)?{PERCENT}(?= (?:mixture|dilution|emulsion|suspension) of\b| of {thing} {PRODUCT}\b(?!{GROUP})|\) milk\b| (?:(?:low|reduced)[- ]fat |fat )?(?:milk|cheese|yogh?urt)\b(?! (?:allerg|intake|consum|group|arm|protein|drink|eat|user)))",
               "[amount]", s, flags=re.I)
    # "3% in a cream", but not "24% in a cream group"
    s = re.sub(rf"{PERCENT}(?= in an? (?:[a-z-]+ )?{PRODUCT}\b(?! (?:groups?|arms?)\b))", "[amount]", s, flags=re.I)
    # "a dose equal to 80% of the daily requirement"
    s = re.sub(rf"(\bdose (?:of|equal to) ){PERCENT}(?= of )", r"\1[amount]", s, flags=re.I)
    # "a 70% oil-in-water base", "a 0.1% loading dose", "dosing 20% below the target dose"
    s = re.sub(rf"{PERCENT}(?= (?:oil-in-water|water-in-oil) base\b| loading dose\b)|(\bdosing [≥≤<>]?\s?){PERCENT}(?= (?:below|above) the target dose\b)",
               lambda m: (m[1] or "") + "[amount]", s, flags=re.I)
    # "in the 5% group"
    s = re.sub(rf"(?<![<>≤≥])(?<![<>≤≥] )(?<!than )(?<!least )(?:{FIRST})?{PERCENT}(?:{AND}{PERCENT})*(?=[ -](?:dose )?(?:groups?|arms?)\b)", cut, s, flags=re.I)
    # "20% mannitol", "3% hypertonic saline", "wine with 13.5% by volume"
    result = re.search(rf"{BARE_SIGN} (?:in |with |for )?(?:the )?(?:placebo|vehicle|control)", s, re.I)  # "16% vehicle, 24% salicylic acid"
    # Tinibs and statins are swallowed, and "70% ethanol" only makes the extract.
    many = rf"{ROUND_PERCENT}(?:, {ROUND_PERCENT})+,? (?:and|or) {ROUND_PERCENT}"
    s = re.sub(rf"(?:(?<!\bby )|(?<=caused by ))(?:{many}|(?:(?:{FIRST})?{ROUND_PERCENT}|(?:7[.,·]2|8[.,·]4\d?|14[.,·]6|23[.,·]4){SIGN})(?:(?:\s?(?:{DASH}|/)\s?| (?:to|or|and) ){ROUND_PERCENT})*)"
               rf"(?=[ -](?:{KIND} )?(?![a-z]+(?:tinib|statin)\b|m?ethanol\b){DRUG}(?!{GROUP}|-| alone\b)| by volume\b)",
               lambda m: m.group() if result else cut(m), s, flags=re.I)
    # "38% SDF alone", "35% HP" where the paper says "hydrogen peroxide (HP)", "the 35% HP group", "7.0% THC"
    letters = "|".join([FORMULA, "arginine", *map(re.escape, short)])
    letters = rf"(?-i:{letters})(?![A-Za-z\d])"
    s = re.sub(rf"(?<!\bby )(?:{several}(?=[ -]?{letters}(?!{GROUP}))|(?<=\bthe ){several}(?=[ -]{letters})|(?:{FIRST})?{PERCENT}(?=[ -](?-i:THC|CBD)\b(?!{GROUP})))",
               lambda m: m.group() if result else cut(m), s, flags=re.I)
    # "standardized to 2.5% withanolides" or "of withanolides", "containing at least 7% ginsenosides", "70% cocoa", "4% ABV", "red wine (12% ethanol)", "60% nitrous oxide"
    s = re.sub(rf"(\bstandardi[sz]ed (?:to|for|at) ){PERCENT}(?= of [a-z])", r"\1[amount]", s, flags=re.I)
    s = re.sub(rf"(\bstandardi[sz]ed (?:to|for|at)(?: contain)?(?: (?:at least|more than|about|a minimum of))? ?[≥>]? ?|\bcontain\w* (?:at least |more than |up to |[≥>] ?)){PERCENT}(?=[ -]{SAYS}\w)|"
               rf"(?:{FIRST})?{PERCENT}(?:{AND}{PERCENT})*(?=[ -](?:cocoa|ABV|alcohol (?:beer|wine|by volume))\b| (?:ethanol|alcohol)\)| nitrous oxide| (?:inspired )?oxygen (?:in|through|via|by)\b)|"
               rf"(?<![\d.])[6-9]\d{SIGN}(?=[ -](?:(?:isopropyl|ethyl) )?(?:alcohol|ethanol|isopropanol)\b(?!{GROUP}|-| (?:use|consum|abstin|intake|reduc|depend|relat|drink)))|"
               rf"{several}(?=[ -](?!(?:using|following|compared|relative|taking|receiving|consuming|given|when|while|but|via)\b){OTHER}(?:oils?|extracts?|juices?)\b)", lambda m: (m[1] or "") + "[amount]", s, flags=re.I)
    # "clindamycin (1%) gel"
    s = re.sub(rf"{some}(?=\) (?:(?!serum){PRODUCT}|injections?(?! site))\b)|{PERCENT}(?=\) peel)", "[amount]", s, flags=re.I)
    # "0.01% of capsaicin"
    s = re.sub(rf"{tiny}(?= of (?:topical )?(?:{own}|{DRUG})\b(?!{GROUP}))", "[amount]", s, flags=re.I)
    # "low-concentration (0.01%) atropine", "dextrose 5% in water", "hypertonic dextrose (20%) injection", "sucrose (33% and 50%)", "lidocaine (2%)", but not "lidocaine (18%)"
    low = rf"(?<![\d.])(?:\.\d+|[0-4](?:[.,·]\d+)?|(?:[5-9]|10)(?:[.,·](?:0+|[257]?50*))?|7[.,·]2|23[.,·]4){SIGN}"
    s = re.sub(rf"(?<!\d )(\(\s?){low}(?:{AND}{low})*(?=\) (?:{own}|{DRUG})\b(?!{GROUP}|-))", r"\1[amount]", s, flags=re.I)
    name_then = r"(?: (?:injections?|solutions?|hydrochloride|HCl))?(?: \([\w-]{1,8}\))?(?: \(| |-)"
    s = re.sub(rf"(\b(?:dextrose|sucrose|mannitol){name_then}){several}{SHARE}|(\b(?:saline|sodium (?:chloride|bicarbonate)|(?-i:NaCl|NaHCO3)|[a-z]+(?<!co)caine){name_then}){low}(?:{AND}{low})*{SHARE}",
               lambda m: m.group() if compared(m) or re.search(r"\bv(?:ersu)?s\b", m.group(), re.I) else (m[1] or m[2]) + "[amount]", s, flags=re.I)
    # "minoxidil 5%", "a topical solution of 0.25%"
    s = re.sub(rf"(\b(?:{own}|topical(?: [a-z]+)?|{PRODUCT})(?: {PRODUCT})?(?: of)?[ -]){some}{SHARE}", r"\1[amount]", s, flags=re.I)
    s = re.sub(rf"({GIVEN}){some}(?=[ -]{SAYS}\w)|{some}(?=[ -](?:topical|aqueous|{LEVEL})\b)|(\b(?:in|(?:at|with)(?: \w+){{0,2}})(?: an?)? {LEVEL} (?:of|at) (?:either )?){some}",
               lambda m: (m[1] or m[2] or "") + "[amount]", s, flags=re.I)
    s = re.sub(rf"{ROUND_PERCENT}(?:{AND}{ROUND_PERCENT})*(?=[ -][a-z]+ic acid\b)", "[amount]", s, flags=re.I)
    # "concentrations of 37.5% and 6%", "in two concentrations (20% and 35%)", but not "haemoglobin concentration (45%)", "low-dose (0.01%)", "a gel with 4% aloe extract", "containing 15% of it", "1.23% F"
    changed = r"\b(?:(?:in|de)creas|reduc|r[io]se|f[ae]ll|change|differ|declin|drop)\w*\b[^,;]{0,60}$"
    s = re.sub(rf"(\b(?:(?:concentrations?|strengths?) of |(?:concentrations|strengths) \()){several}{SHARE}{LESS_OR_MORE}",
               lambda m: m.group() if re.search(changed, m.string[:m.start()], re.I) else m[1] + "[amount]", s, flags=re.I)
    s = re.sub(rf"(\b{PRODUCT} with ){some}(?=[ -]{SAYS}\w)|(\bcontain\w* ){some}(?= of (?!(?:the |total |daily )*(?:energy|calor|patients)))|(\b(?:dose|concentration|strength) \((?=[^()]*\) (?:{own}|{DRUG})\b)){several}|(\b(?:dose|concentration) \(){tiny}(?:{AND}{tiny})*(?=\))|"
               rf"[0-4][.,·]\d+{SIGN}(?= (?-i:F)\b)", lambda m: (m[1] or m[2] or m[3] or m[4] or "") + "[amount]", s, flags=re.I)
    # "They applied minoxidil (5%) daily", "minoxidil, 5%, was applied"
    s = re.sub(rf"(\bappl(?:y|ied|ying|ication of) (?:{own})(?: \(|, )){some}(?=[),])|(\b(?:{own}), ){some}(?=, (?:was|were) applied\b)",
               lambda m: (m[1] or m[2]) + "[amount]", s, flags=re.I)
    # Less than 1% of a drug is a strength, and so are these in a paper about a cream or something like it.
    here = CREAM.search(s)
    cream = cream or here
    little = some if cream else rf"{tiny}(?:{AND}{tiny})*"
    s = re.sub(rf"(?<!\bby ){little}(?=[ -](?:{DRUG}{'|'+SHORT if cream else ''}){'|'+SHORT if cream else ''})", "[amount]", s, flags=re.I)
    s = re.sub(rf"(\b(?:{DRUG}{SALT}{',?' if here or not cream else ''} {'|'+SHORT+' ?' if cream else ''})){little}{SHARE}", r"\1[amount]", s, flags=re.I)
    # "tretinoin, 0.025%"
    s = re.sub(rf"(\b{DRUG}{SALT}, )0?[.,·]0\d+{SIGN}", r"\1[amount]", s, flags=re.I)
    if cream:
        # "high-dose (0.5%-1%)", "low-dose atropine for 24 months (0.01%)", "medium-dose atropine (MDA (0.1% to < 0.5%)"
        s = re.sub(rf"(\b(?:low|medium|moderate|high)[- ]dose(?: (?:{own}|{DRUG}))?(?: for \d+ [a-z]+)? \((?:[A-Z]{{2,5}} \()?[<>≤≥]?\s?){tiny}(?:(?:\s?{DASH}\s?| to [<≤]?\s?)(?:{tiny}|[1-5]{SIGN}))?",
                   r"\1[amount]", s, flags=re.I)
        # "then 0.01% for 18 months", "5% twice daily"
        often = r"(?: applied)? (?:for (?:\d+|a|one|two|three|four|six|eight|twelve) (?:day|week|month|year)|once|twice|three times|nightly|daily|every (?:day|night|other))"
        s = re.sub(rf"{some}(?={often})", lambda m: m.group() if BEFORE_RESULT.search(m.string[:m.start()]) else "[amount]", s, flags=re.I)
        # "hydroquinone (HQ) 4%", "adapalene (0.3%)", "minoxidil, 5%, twice daily", "lidocaine cream, 4%"
        own_or_drug = thing if here else rf"\b(?:{own})\b"
        s = re.sub(rf"(\b{PRODUCT}, ){some}(?=[;,.)]|$| in\b)|(\b(?:{own}|{DRUG}{SALT})(?: [a-z]+)? {PRODUCT}, ){some}(?=[;,.)]| (?:is|was|has|requires?|for|once|twice|three|applied|and|or|versus|vs)\b| \()",
                   lambda m: (m[1] or m[2]) + "[amount]", s, flags=re.I)
        s = re.sub(rf"((?:{own_or_drug}|\b{DRUG}{SALT})(?: {PRODUCT})?(?: \([A-Za-z-]{{1,8}}\) | \(| at |, (?=[\d.,·]+{SIGN}(?:,| \([A-Z])))){some}{SHARE}",
                   lambda m: m.group() if compared(m) else m[1] + "[amount]", s, flags=re.I)
        # "Xalatan 0.005%"
        s = re.sub(rf"((?-i:\b(?!Placebo|Vehicle|Control|Group|Mortality|Incidence|Prevalence|Rate|Total|Overall|With|From|About|Only|Over)[A-Z][a-z]{{3,}})[®™]? )0?[.,·]0\d+{SIGN}{SHARE}", r"\1[amount]", s, flags=re.I)
    # "atropine 0.01%, 0.025% or placebo", "strengths of 0.1% and 0.03%"
    joint = rf"(?: \([^()]{{1,20}}\)| \[[^\[\]]{{1,12}}\])?(?:,? (?:and|or|vs\.?|versus|to) |, |\s?(?:{DASH}|/)\s?)"
    s = re.sub(rf"{tiny}(?={joint}\[amount\])", "[amount]", s, flags=re.I)
    return re.sub(rf"(\[amount\]{joint}){tiny}{SHARE}{LESS_OR_MORE}", r"\1[amount]", s, flags=re.I)


def hider(names, title, abstract):
    """Return the function that hides the amounts in quotes from this paper."""
    cream = bool(ABOUT_CREAM.search(title + " " + abstract))
    # "Hydrogen peroxide (HP)", but "naproxen (NAP)" only in a paper about a cream
    short = {a for name, a in re.findall(rf"\b(?i:({DRUG}){SALT}(?: {PRODUCT})?) \(({SHORT})\)", abstract)
             if cream or re.search(r"(?:saline|chloride|peroxide|bicarbonate|dextrose|sucrose|glucose|mannitol|caine|hexidine|nitrate|fluoride|iodine|hypochlorite|(?:acetic|glycolic|salicylic|lactic|azelaic|mandelic|hyaluronic) acid)$", name, re.I)}

    def numbers(s):
        return Counter(re.sub(r"[^\d.,·]", "", m) for m in re.findall(SMALL_PERCENT, s, flags=re.I))
    # The 5% in "5% minoxidil" is a strength in the other sentences of the same abstract too.
    known = {n for s in (title, *re.split(r"(?<=[.?!]) ", abstract)) for n in numbers(s) - numbers(strengths(s, names, cream, short))}
    about = subjects(" ".join([*names, title, abstract])) - {"drink"}  # that one only holds for its own sentence
    return lambda s: hide(s, names, known, cream, short, about)


BEFORE_RESULT = re.compile(r"(?:\b(?:by|from|was|were|only|over|least|most|about|nearly|approximately|of|\d%? to)|[<>=≥≤±~-])\s?$", re.I)
AFTER_RESULT = re.compile(r"\s?(?:of|in|CI|confidence|higher|lower|greater|more|less|fewer|better|worse|response|relief|clearance|rate|level|significance|(?:non-?)?inferiority|margin|two-sided|type I|"
                          r"change|difference|(?:reduc|increas|decreas|improve)\w*)\b", re.I)


def is_result(m):
    """Is this percentage a result, as in "better by 5%" and "5% of patients"?"""
    return bool(BEFORE_RESULT.search(m.string[:m.start()]) or AFTER_RESULT.match(m.string[m.end():]))


def alone(s, known):
    """Hide known strengths in "better with 5% than with 2%", but not results."""
    def replace(m):
        return m.group() if is_result(m) or m.string[:m.start()].endswith(("(", "( ")) else "[amount]"
    return re.sub(rf"(?<![\d.,·])(?:{'|'.join(map(re.escape, sorted(known, key=len, reverse=True)))}){SIGN}{SHARE}", replace, s, flags=re.I) if known else s


def hide_title(s, names=()):
    """A percentage in a title is nearly always a strength. In "cut it by 20%" it is a result."""
    s = re.sub(rf"(?<!\bby ){PERCENT}(?:{AND}{PERCENT})*|\b(?:[48]0|[1-5]00){PER_ML}", "[amount]", hide(s, names), flags=re.I)
    s = re.sub(rf"(\[amount\]{AND})0[.,·]\d+\b", r"\1[amount]", s)  # "0.01% and 0.03"
    return re.sub(rf"(?<![\w.])0[.,·]\d+(?={AND}\[amount\])", "[amount]", s)


# "2 placebo capsules", "seven EGCG ([amount]) pills" and "12 slow release potassium tablets", but not
# "20 patients on capsules", "week 4 garlic tablets" or "two zinc lozenge trials"
OTHERS = (r"(?:receiv|vomit|t(?:a|oo)k|g[iao]v|got|ate\b|dr[aiu]nk(?!able)|chew(?!able)|complet|start|us(?:ed|ing)|swallow|via|into|through|until|group|arm|week(?!ly)|day|hour|hrs?\b|mins?\b|minute|session|month(?!ly)|year|trial|stud|protocol|time|case|dose(?!-matched)|"
          r"volunteer|child|adult|adolescent|infant|girl|boy|male|female|rats?\b|mice|animal|eyes\b|cent(?:er|re)|hospital|athlete|runner|student|treatments|"
          rf"different|various|types?\b|other|shade|alpha|beta|hydroxy|[cmµ]?m\b|inch|(?:{FORMS})\b)")
# "two large cups", "a heaped teaspoon"
COUNTABLE = rf"(?:{FORMS}|{SPOONS}|(?:(?<=standard )|(?<=alcoholic ))drinks?)"
BETWEEN = rf"(?:\s+(?:{SAYS}(?!{OTHERS})[a-z][\w-]+|more(?=\s+(?:[a-z-]+\s+)?{COUNTABLE}\b)|(?<=vitamin )[a-k]\b|(?-i:[A-Z])\.(?= [a-z])|or|\(?\[amount\]\)?)){{1,5}}"
FEW = (r"(?:(?<!in )(?<!of )a single(?= (?:[\w-]+ ){1,4}(?:tablet|capsule|pill|lozenge|patch|cup|glass|mug|teaspoon|tablespoon)\b)|"
       rf"(?:\d{{1,2}}[ -]?)?[¼-¾⅐-⅞]|(?:\d{{1,2}} )?\d/\d(?!\d)|\d{{1,2}}[.,·]\d{{1,2}}|\d{{1,3}}|{HALF}|{SPELLED})")
SEVERAL = rf"{FEW}(?:(?:\s?(?:{DASH}|±|\+/-)\s?| to | or ){FEW})?{OR_MORE}"
COUNTED = re.compile(rf"(?<![\w.,·/=-])(?<!= ){SEVERAL}(?:(?P<words>{BETWEEN}\s+(?:or|and)\s+){FEW})?"
                     rf"(?=(?:{BETWEEN}| (?:of )?(?:a|one)(?:{BETWEEN})?| [×x])\s+{COUNTABLE}\b(?! group){OF_STUDIES})", re.I)
NUMBERED = re.compile(r"\b(?<!per )(?<!each )(?<!every )(?<!\ba )(?<!one )(?:groups?|arms?|weeks?|days?|months?|years?|phase|type|stage|grade|stud(?:y|ies)|trial|visit|cohorts?|cycles?|parts?|omega|vitamin [a-z]|COVID)[\s-]$|(?-i:\b[A-Z]{2,}) \d{3}$", re.I)


EATEN = re.compile(r"\b(?:consum\w+|dr[aiu]nk(?:s|ing)?|eat(?:s|ing|en)?|ate|ingest\w*|intakes?|equivalent|with or without|with)(?: (?:of|to|either|about|approximately|at least|up to))*\s$", re.I)
DRUNK = re.compile(r"\b(?:t(?:ook|ak(?:e|es|en|ing))|receiv(?:ed?|es|ing)|ha[ds]|have|given|gave|was|after|(?<!one )(?<!each )(?<!either )(?<!any )of|than|or more|least|up to|additional|extra)\s$|[<>≤≥]\s?$", re.I)
OFTEN = r"\s?/\s?d|\s(?:daily|nightly|(?:per|a|each|every) (?:day|d|week|night))\b"
ENDS = r"\s*(?:[.,;:()\[]|$)|\s(?:\d|(?:per|or|and|with|was|were|for|in|on|at|as|to|than|compared|versus|vs|before|after|during|over|between)\b)"
KINDS = rf"(?:\s+more)?(?:\s+{SAYS}(?!{OTHERS})[a-z][\w-]+){{0,2}}\s+"


def counted(names):
    """What follows a number that counts capsules or pieces of food, as in "two green kiwifruits" and "two daily"."""
    own = "|".join(map(re.escape, names)) or "(?!)"
    return rf"(?={KINDS}(?:(?:{own})(?:e?s)?(?:{OFTEN}|{ENDS})|{COUNTABLE}\b(?! group){OF_STUDIES})|{OFTEN})"


# Stands in for the substance's own names with a number, one more "a" for each.
NAMED = "zqname"


# "Proteinuria (>900 mg/d)" and "proteinuria fell in the losartan group from 3 to 1 g/day" are results.
# Any other word between them, as in "proteinuria ... assigned ramipril (10 mg/day)", can bring a dose.
PROTEIN_LOST = re.compile(r"\b(?:proteinuria|urinary protein excretion)\b(?:[\s(),:<>≤≥=±+/–-]|\d[\d.,]*+|m?g\b|24 ?h|h\b|d\b|in (?:the )?[\w-]+ (?:group|arm)\b|"
                          r"\b(?:a|an|the|of|from|to|was|were|is|at|by|below|above|under|over|less|more|than|about|mean|median|average|values?|levels?|decreas\w*|reduc\w*|increas\w*|"
                          r"fell|rose|declin\w*|dropped|chang\w*|range[ds]?|between|and|or|day|months?|weeks?|years?|baseline|significant(?:ly)?|respectively|excretion|proteinuria)\b)*$", re.I)


# "22 μM lacripep", "100 microM-adenosine", "brimonidine (at 0.01-1 microM)", "adenosine doses (100 microM, 1 mM and 2 mM)"
MOLAR = rf"(?<![\w.,·]){N}(?:{AND}{N})*\s?(?:[µμmn]|micro|milli|nano|mu)(?-i:M)\b"
MOLARS = rf"{MOLAR}(?:(?:, |,? (?:and|or|to) ){MOLAR})*"
IN_VIVO_LEVEL = re.compile(r"\b(?:plasma|serum|blood|levels?|peak|C(?:max|min)|concentrations? of|urin\w+)\b[^.;]{0,80}$", re.I)


# Drug levels that were measured: "the mean drug level", "serum concentrations", "Cmax", "GMCs of antibodies"
FOUND_IN_BLOOD = (r"(?:drug|plasma|serum|blood|CSF|aqueous|vitreous|tissue|peak|trough|mean|median|maxim\w+|steady-state|free|total|unbound)(?: [\w-]+){0,2} (?:levels?|concentrations?)|"
                  r"(?:CSF|serum|plasma) peaks?|C(?:max|min|ss|trough|24)|GMCs?|MIC\d*|"
                  r"concentrations? in (?:the )?(?:(?!solution|mixture|gel|cream|spray|syringe|infus|group)[\w-]+(?:, | and | or | )){0,5}(?:cells?|[PM]*NL|tissues?|fluids?|skin|bone|sputum|saliva|milk|hair|muscle|cartilage|mucosa|lung|bile|urine|tears|plasma|serum|blood)")

# What comes before a level that somebody set: "given at a plasma concentration of", "epidural fentanyl at a median concentration of"
AIMED_AT = re.compile(r"\bat\s+(?:an?\s+|the\s+)?(?:[\w-]+\s+)?$|"
                      r"\b(?:target|maintain|keep|kept|aim|achiev|attain|set|titrat|adjust|infused|pump|clamp)\w*\b[^.;,]{0,60}$|"
                      r"\b(?:solutions?|mixtures?|preparations?|gels?|creams?|sprays?|epidural|spinal)\b[^.;,]{0,50}$", re.I)


# What was weighed or collected in a study: the unit, what may follow it, and the word that has to stand before it
FOUND_IN_BODY = [(re.compile(unit, re.I), re.compile(then, re.I), noun) for unit, then, noun in (
    # "BMC was 289.5 ± 45.8 g", "LV mass increased from 383 to 434 g"
    (r"g(?:m|rams?)?", r"(?!\s?(?:/|per|·))", r"BMC|bone (?:mineral (?:content|mass)|mass)|(?:LV|left ventricular|ventricular|myocardial|heart|cardiac) mass"),
    # "LV mass index fell from 175 g/m2", "an end-diastolic volume index of 150 ml/m2"
    (r"g(?:m|rams?)?", r"\s?/\s?m\(?[2²]", r"(?:LV|left ventricular|ventricular|myocardial) mass(?: index)?|LVMI?|(?:lean|fat|muscle) mass index"),
    (r"mls?", r"\s?/\s?m\(?[2²]", r"volume ind(?:ex|ices)|(?:diastolic|systolic|stroke|atrial|ventricular) volumes?|(?:[LR]V)?(?:E[DS]|S)VI|[LR]AVI"),
    # "The volume voided per micturition increased by 47.2 mL"
    (r"mls?|cc", r"(?!\s?(?:/|per|·))", r"volumes? voided|voided volumes?|D?Max(?:imum )?VV|MVV|(?:bladder|cystometric|voiding) (?:capacity|volume)|(?:post-?void(?:ing)? )?residual (?:urine|bladder)(?: volume)?|post-?void(?:ing)? residuals?(?: volume)?|PVR"),
    # "Glucose in the urine rose to 80-120 g/day"
    (r"g(?:m|rams?)?", r"(?!\s?(?:/|per|·)\s?(?!d|24))", r"UGE\S*|urinary (?:glucose|(?:glucose|sugar) excretion)|glucose excretion|glu?cosuria"))]
# After these words the number can be an amount again.
BROUGHT = (r"receiv|given|giv(?:es?|ing)\b|administ|infus|inject|instil|ingest|dr[aiu]nk|dos(?!e-depend|e groups?\b)|intake|contain|fortified|treated with|provid|prescri|"
           r"tolerance test|meal|load(?:ed|ing)?\b|preparation|plus")


def measured(number, unit, before, rest, s, named=None):
    """A birth weight, protein in urine, a clearance or a count of bacteria is a result, not an amount that somebody took."""
    def near(words, chars, never):
        return re.search(rf"\b(?:{words})\b(?:(?!\b(?:{never})).){{0,{chars}}}$", before, re.I)

    if re.fullmatch(r"g(?:m|rams?)?", unit, re.I) and not re.match(r"(?:/kg|/day|/d)\b", rest, re.I):
        # "The birth weight rose from 5 g upwards" can be a dose, "a mean difference of 10.9 g" and "805 g" are weights.
        weight = re.search(r"\d{3}|\d[,.]\d{3}", number) or re.search(r"\b(?:by|differen\w+|gain\w*|chang\w+)\b[^.;]{0,40}$", before, re.I)
        if weight and near(r"birth[ -]?weights?|weigh(?:ed|ing)|infants gained|children gained", 90, "receiv|giv|dose|intake|feed|suppl|consum|assign|random|provid|prescri") or re.match(r"/\d+ mo more in weight| birth[ -]?weight", rest, re.I):
            return True
    if re.fullmatch(r"m?gm?", unit, re.I) and re.match(r"\s?(?:/|per )\s?(?:24 ?h|d(?:ay)?)", rest, re.I) and PROTEIN_LOST.search(before):
        return True
    # Urine is collected for 24 hours. Doses are written per day.
    if re.fullmatch(r"m?gm?", unit, re.I) and re.match(r"\s?/\s?24 ?h", rest, re.I) and near("proteinuria|protein excretion", 290, "infus|receiv|given|doses? of|intake|diet|pump|drip|intravenous|provid|prescri"):
        return True
    # "Weight gain was 16.3 g/kg/d in the lower-protein group vs 16.0 g/kg/d", but not "... with 2 g/kg/d of protein"
    if re.fullmatch(r"g(?:rams?)?", unit, re.I) and re.match(r"\s?(?:(?:/|per )\s?(?:kg\s?(?:/|per )\s?)?(?:d(?:ay)?|wk|week)\b| · kg · d(?:ay)?\b)(?!\s(?:of|more|protein|lipid|amino|fat|energy|milk|formula)\b)", rest, re.I):
        if near("weight gain|growth (?:rate|velocity)", 230, "intake|feed|fed|suppl|consum|receiv|dos|giv|administ|achiev|adding|diet|provid|prescri") and not re.search(r"\b(?:with|on|at|plus|using)\s$", before, re.I):
            return True
    # "The mean drug level was 0.84 microgram/ml", but not a target, nor the strength of a solution
    if re.fullmatch(r"microg(?:rams?)?|mcg|[μµu]g", unit, re.I) and re.match(r"\s?(?:/|per )\s?ml\b", rest, re.I):
        found = near(FOUND_IN_BLOOD, 180, "target|maintain|achiev|aim|administ|infus|inject|receiv|treated|given|dos|add(?:ed|ing|ition)|contain|solution|mixture|epidural|spinal|spray|effect.site|TCI|clamp|provid|prescri")
        if found and not AIMED_AT.search(before[:found.start()]) and not re.search(r"\b(?:with|plus|using)\s+(?:(?!and\b|or\b|to\b|vs|versus)[\w-]+\s+){0,2}$", before, re.I):
            return True
    for units, then, noun in FOUND_IN_BODY:
        if not named and units.fullmatch(unit) and then.match(rest) and near(noun, 200, BROUGHT) and not re.search(r"\b(?:with|on|at|plus|using|for|after|(?<!was )(?<!of )an?)\s$", before, re.I):
            return True
    # Pain medicine converted into morphine and compared between two groups
    if unit.lower() == "mg" and re.search(r"\b(?:vs\.?|v|versus)\s", s, re.I):
        if re.search(r"morphine (?:milligram )?equivalents (?:were|was)\b.{0,65}$", before, re.I) or re.match(r" (?:oral |intravenous |IV )?morphine (?:milligram )?equivalents\b", rest, re.I) and re.search(r"\b(?:median|mean)\b", before, re.I):
            return True
    if re.fullmatch(r"ml|liters?", unit, re.I) and near("clearance|volume of distribution", 290, "receiv|giv|infus|treat|administ|assign|random|pump|drip|provid|prescri") and (re.match(r"/(?:h|day)\b", rest, re.I) or unit.lower().startswith("liter") and "distribution" in before):
        return True
    if TAKEN.search(before):
        return False
    return bool(re.match(r"CFU|colony", unit, re.I) and re.search(r"\b(?:bacteriuria|bacterial load|cultures? (?:yielding|had revealed))\b.{0,95}$", before, re.I)
                or unit.lower() == "g" and re.search(r"\bweight (?:gain|loss)\b.{0,95}$", before, re.I) and re.search(r"vs\.? |versus", s, re.I)
                or unit.lower() == "units" and re.search(r"\b(?:rate-pressure product|cognitive performance|(?-i:BIS|NYHA))\b", s, re.I))


def masked(m):
    """What a hidden amount leaves: "week 1, 2 mg" keeps its week, "5 (n = 52) or 10 (n = 51) mg" its group sizes."""
    text, start = m.group(), ""
    week = NUMBERED.search(m.string[:m.start()]) and re.match(rf"(?:\d+|{SPELLED})(?: ?[(\[][^()\[\]]*[)\]])?, (?:and |or )?(?=.*(?:\d|\b(?:{NUMBER})\b))", text, re.I)
    if week:
        start, text = week.group(), text[week.end():]
    # Brackets with a group size or with words stay, and so does a unit after them.
    parts = re.split(r"(\s?[(\[](?:n\s?=\s?\d[\d,]*|(?!%s)[^\d()\[\]]*[A-Za-z]{3}[^\d()\[\]]*)[)\]])" % rf"[^()\[\]]*\b(?:{NUMBER})\b", text, flags=re.I)
    if len(parts) == 1:
        return start + "[amount]"
    return start + "".join(part if k % 2 or not re.search(rf"\d|\b(?:{NUMBER})\b", part, re.I) else re.match(rf"(?:{AND})?", part).group() + "[amount]"
                           for k, part in enumerate(parts))


def hide(s, names=(), known=(), cream=False, short=(), about=()):
    def replace(m):
        before, unit, rest = m.string[:m.start()], m["unit"], m.string[m.end("unit"):]
        if re.fullmatch(FORMS, unit, re.I):
            return m.group() if NAME.search(m.string[max(0, m.start()-20):m.start("unit")]) else masked(m)
        per_gram = re.search(r"g(?:rams?)?$", unit, re.I) and re.match(r"\s?(?:/|per)\s?(?:g(?:Cr)?|gram|mmol)\b(?!\s?/)", rest)  # not CFU/g
        given = GIVEN_AS.search(before) or AS_GROUP.match(rest[per_gram.end():] if per_gram else m.string[m.end():]) and not re.search(r"[<>≤≥]\s?$", before)
        # "With it 20 mL", "with it (20 mL)", but not "blood loss with it (30 vs 65 mL)" or "fat oxidation with it (0.4 ± 0.2 g/min)"
        beside = re.search(rf"\b(?:{every})(\s?\(|\s)$", before, re.I)
        if beside and "(" in beside[1] and (TWO.search(m.string) or re.search(r"±|\bvs\b|versus", m.group())):
            beside = None
        result = RESULT.match(m.string[m.start("unit"):])
        if result:
            then = m.string[m.start("unit") + result.end():]
            flowing = (re.match(r"l", result.group(), re.I) and (FLOWING.search(before) or re.match(rf"\s?(?:of )?{GAS}\b", then, re.I))
                       or beside and re.match(r"\w{0,5}l(?:it(?:er|re)s?)?\s?(?:/|per)\s?min", result.group(), re.I) and not re.match(r"\s?(?:/|per)\s?1[.·]73", then))
            if re.match(r"(?:m?l|lit(?:er|re)s?)\s?(?:/|per)\s?min", result.group(), re.I) and not SPREAD.search(m.group()):
                got = GOT.search(before)
                flowing = (flowing or INFUSED.match(then) or got and re.search(rf"\b(?:{every}|saline|injection|infusion) (?:at |\(?)$", before, re.I)
                           or got and re.match(rf"\sof (?:{every}|saline)\b", then, re.I)
                           or unit[0] in "Ll" and BREATHED.search(m.string) and not BODY.search(m.string))
            # "Peak flow rose by 22 ± 33 L/min"
            if re.fullmatch(r"l\s?/\s?min", result.group(), re.I) and re.search(r"\b(?:PEFR?|peak (?:expiratory )?flow)\b" + ("" if SPREAD.search(m.group()) or re.search(r"\d+ to \d+", m.group()) else r"(?:(?!\b(?:oxygen|given|deliver\w*|receiv\w*|administ\w*)\b)[^,;.]){0,60}$"), before, re.I):
                return m.group()
            # "Hyaluronidase 15 IU/ml" is a strength, "HBV DNA over 100 IU/ml" is a result.
            strong = re.match(r"IU\s?(?:/|per)" + (r"|IU[ .·]?ml" if re.search(r"\bhyaluronidase\b(?:[^.;]|\.\w){0,80}$", before, re.I) else ""), result.group(), re.I if "hyaluronidase" in before.lower() else 0) and not (IN_BLOOD.search(before) or BELOW_ZERO.search(before) or SPREAD.search(m.group()))
            return masked(m) if given or flowing or strong or POURED.search(before) or "100" in result.group() and FORTIFIED.search(before) else m.group()
        named = re.match(rf"\)?\s?(?:of|{every})\b", m.string[m.end():], re.I)
        if not (given or beside) and measured(m.group(), unit, before, rest, m.string, named):
            return m.group()
        if given or beside or named:
            return masked(m)
        millilitres = re.match(r"(?:mls?|cc|millilit\w+)$", unit, re.I)
        if millilitres and (MIXED.search(before) or re.match(rf"\s(?:(?:sterile|distilled|tap) )?(?:water|solutions?|syrup|{DRUG})\b", m.string[m.end():], re.I)):
            return masked(m)
        # Fluid-balance outcomes often list one arm per semicolon.
        if (millilitres or unit.lower() == 'l') and not TAKEN.search(before) and not re.match(r"\s?[/·](?:kg|h|min|s)", rest, re.I):
            context = re.match(r".*\b(?:fluid balance|urin(?:e|ary) (?:volume|output))\b((?:[^.!?]|\.\d){0,300})$", before[-350:], re.I)
            if context and not re.search(rf"\b{TOOK}\w*", context[1].replace("following ingestion was", "was"), re.I):
                if unit.lower() == 'l' and re.match(r"(?:/| per )d(?:ay)?\b", rest, re.I) or millilitres and (re.search(r"±|\d\s?\(\d|SD |[+]/-", m.group()) or re.search(r"; [A-Z]{1,4} [=:] $", before)):
                    return m.group()
        if re.match(r"CFU|c\.f\.u|colony", unit, re.I) and GERMS.search(before):
            return m.group()
        points = unit.lower() in ("unit", "units") and SCORE.search(before) and not TAKEN.search(before)
        differs = DIFFERENCE.search(before) and not re.fullmatch(SPOONS, unit, re.I) and re.match(r"[^.:]{0,15}?[\s,;(]*(?:95 ?%|\[)", rest)
        # "Birth weight below 1500 g", "birthweight (MD 24.9 g, 95% CI ...)"
        born = re.fullmatch(r"g|grams?", unit, re.I) and BORN.search(before) or re.fullmatch(r"g|ml", unit, re.I) and re.search(r"\bW?MD $", before) and re.match(r", 95 ?%", rest)
        if BELOW_ZERO.search(before) or differs or points or born or millilitres and LESS.match(m.string[m.end():]):
            return m.group()
        # "Albumin over 300 mg/g", "0.5 mg/g tissue", but not "a cream with 5 mg/g"
        if per_gram and (LABORATORY.search(before) or re.search(r"\b(?:calprotectin|lactoferrin|elastase|creatinine|U?ACR|albuminuria|proteinuria)\b", m.string, re.I) or re.match(r"Cr|\s(?:creatinine|Cr\b|protein|tissue|dry|wet|stool|fa?eces|biops)", rest[per_gram.end():], re.I)) and not APPLIED.search(before) and not re.search(rf"\b(?:{every})(?: at (?:an? )?{LEVEL} of)?\W{{0,3}}$", before, re.I) and not re.match(
                rf"\W{{0,3}}(?:of )?(?:\w+ )?(?:{PRODUCT}|{every})\b|, ?(?:i\.?[pv]\b|oral|intra|topical)", rest[per_gram.end():], re.I):
            return m.group()
        if TWO.search(m.string) and not re.match(r"\s?(?:/|per|·)\s?(?:kg|d)", rest, re.I):
            before = re.sub(rf"\b(?:receiv\w+|given|(?:treated|treatment) with|taking|took|ingestion of|on) (?:[\w-]+ ){{0,2}}(?:{every}|placebo|saline|controls?)(?= (?:\w+ )?\(|\b[^()]*\([^()]*\))", "", before, flags=re.I)
        if SPREAD.search(m.group()):
            # "19.1 ± 0.5 mg/g", but not "mg/kg" or "mg/day"
            shown = MEASURED.search(before) or re.match(r"\s?(?:/|per|[·.])\s?(?:100 ?)?(?:m?l|lit(?:er|re)|[mµμ]?g|min|m[23²³]|[cm]m)\b", rest, re.I)
            burned = re.match(r"\s?(?:/|per)\s?min", rest) and re.search(rf"\boxidation\b{ON}*$", before, re.I)
            return m.group() if burned or shown and not TAKEN.search(before) else masked(m)
        shown = (millilitres and not rest.startswith("/") and VOLUME.search(before)
                 or re.match(r"(?:g|grams?)$", unit, re.I) and (GAINED.search(before) or re.match(r"\s?/\s?ml", rest) and re.search(r"\bdensity\b[^.;]{0,20}$", before, re.I))
                 or re.fullmatch(r"[µμu]g|microg", unit, re.I) and re.match(r"/ml\b", rest, re.I) and IN_SERUM.search(before) and not TAKEN.search(before) and not re.search(r"\blevels? of [\w-]+ (?:were|was) targeted\b", before, re.I)
                 or unit.lower() == "ppm" and BREATH.search(before) and not TAKEN.search(before))
        return m.group() if shown else masked(m)

    # Numbers in the substance's own names stay, as in "BPC 157, 10 mg". So a word stands in for each of them.
    own = "|".join(re.escape(n) for n in names if re.search(r"\d", n)) or "(?!)"
    every = "|".join([*map(re.escape, names), NAMED + "a*"])
    found = []

    def stand_in(m):
        found.append(m.group())
        return NAMED + "a" * (len(found) - 1)
    s = re.sub(rf"\b(?:{own})\b(?![.,·]\d)", stand_in, alone(strengths(s, names, cream, short), known), flags=re.I)
    # A volume immediately after an ingestion verb, including brand names.
    s = re.sub(r"(\b(?:ingest(?:ed|ing)|drank|consum(?:ed|ing)|consumption of) )\d+(?:[.,]\d+)? ?L\b(?!\s?/)", r"\1[amount]", s, flags=re.I)
    # "a target plasma concentration of 75 ng/ml" is set by the doctor, "a plasma concentration of 75 ng/ml" is measured.
    aim = r"\b(?:target plasma|(?:constant )?effect[- ]site) concentrations?\b"
    if re.search(rf"{aim}|withdrawal by ", s, re.I):
        s = re.sub(r"\b(?:\d+(?:\.\d+)? (?:and|or|to) )?\d+(?:\.\d+)? ng(?:/ml|[. ]ml(?:-1|\(-1\)))",
                   lambda m: "[amount]" if re.search(rf"{aim}.{{0,220}}$|withdrawal by $", s[:m.start()], re.I) else m.group(), s, flags=re.I)
    if re.search(MOLAR, s, re.I):
        s = re.sub(rf"{MOLARS}(?=[\s-](?:of )?(?:{every})\b)", "[amount]", s, flags=re.I)
        s = re.sub(rf"(\b(?:{every}) \((?:at |in concentrations? (?:of |from |ranging from ))?){MOLARS}", lambda m: m.group() if IN_VIVO_LEVEL.search(m.string[:m.start()]) else m[1] + "[amount]", s, flags=re.I)
        s = re.sub(rf"(\bdos(?:es?|ages?) (?:of )?\(?){MOLARS}", r"\1[amount]", s, flags=re.I)
    s = WRITTEN.sub(replace, AMOUNT.sub(replace, unusual(s, {*about, *subjects(s)})))
    # "5 ml of lignocaine 1%", "at most 2 mL/kg and 3 L per 24 h"
    s = re.sub(rf"(\[amount\] of {DRUG}{SALT} ){PERCENT}", r"\1[amount]", s, flags=re.I)
    s = re.sub(r"(\[amount\],? (?:and|or|to) )\d+(?:[.,·]\d+)? ?L(?= (?:per|in|over) 24 ?h)", r"\1[amount]", s)
    s = re.sub(rf"\b(?:{HALF}|{SPELLED}) (?:to|or) \[amount\]", "[amount]", s, flags=re.I)  # "half to 2 tablets"
    s = COUNTED.sub(lambda m: m.group() if NUMBERED.search(s[:m.start()]) or NUMBERED.search(s[:m.end()]) else
                    f"[amount]{m['words']}[amount]" if m["words"] else "[amount]", s)
    # "2 green kiwifruits daily", "drank 3 to 4 small glasses", but not "consumed two garlic extracts"
    def pieces(m):
        before = m.string[:m.start()]
        return m.group() if NUMBERED.search(before) or not (m["often"] or EATEN.search(before) or m["drink"] and DRUNK.search(before)) else "[amount]"
    s = re.sub(rf"(?<![\w.,·/=-])(?<!= ){SEVERAL}(?={KINDS}(?:(?P<drink>glass|can|bottle|pint|drink|beer|portion|slice|piece|clove)|{every})(?:(?:e?s)?(?:(?P<often>{OFTEN})|{ENDS})|e?s\b))", pieces, s, flags=re.I)
    s = re.sub(r"\[amount\](?: \[amount\])+", "[amount]", s)  # "two 60-mg tablets"
    # One end of a range is never shown alone: "from 1 IU/ml to [amount]"
    s = re.sub(rf"{AMOUNT.pattern}(?:\s?/\s?(?:ml|mL|kg|min|day|d|h|g))*(?: to |\s?{DASH}\s?)\[amount\]", "[amount]", s, flags=re.I)
    if "[amount]" in s and re.search(BARE_SIGN, s, re.I):
        # "0.5% to [amount] isoflurane", "(0.3%, [amount])", "[amount] to 30%", but not "to 24% of them"
        more = r"(?! (?:of|in)\b| (?:reduc|increas|decreas|improve|less|more|higher|lower|greater))"
        s = re.sub(rf"{PERCENT}(?:\s?{DASH}\s?| to )(?=\[amount\]{more})", "", s, flags=re.I)
        s = re.sub(rf"(\b(?:concentrations?|strengths?) of ){PERCENT}(?= (?:and|or) \[amount\])", r"\1[amount]", s, flags=re.I)
        s = re.sub(rf"(?<!\b(?:in|by) )(?<!\b(?:than|from) ){PERCENT}(?=(?::| or )\[amount\]{more})", "[amount]", s, flags=re.I)
        s = re.sub(rf"\((?:{PERCENT}(?:,? and |,? or |, ))+\[amount\](?:(?:,? and |,? or |, )\[amount\])*(?=\))", lambda m: re.sub(PERCENT, "[amount]", m.group(), flags=re.I), s, flags=re.I)
        s = re.sub(rf"(\[amount\])(?:\s?{DASH}\s?| to ){PERCENT}(?![\w-]){more}", r"\1", s, flags=re.I)
    return re.sub(rf"{NAMED}(a*)", lambda m: found[len(m[1])], s)
