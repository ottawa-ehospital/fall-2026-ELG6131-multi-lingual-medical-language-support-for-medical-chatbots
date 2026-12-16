"""Conservative, unvalidated multilingual backstops for clear emergency/dose wording.

These narrow patterns are NOT a medical triage system. A non-match is NOT proof
of safety: MedBridge's existing model-based urgency and evidence checks still run.
"""
from __future__ import annotations
import re

STUDY_REQUEST = re.compile(
    r"^\s*(?:please\s+)?(?:translate\b|how do (?:you|i) say\b|"
    r"what does (?:the phrase|the sentence)\b|traduis(?:ez)?\b|"
    r"tradu(?:ce|cir)\b|ترجم\b)", re.I
)

URGENT_PATTERNS = [
    re.compile(r"\b(?:i (?:can['’]?t|cannot|am unable to)|i['’]m unable to) breathe\b", re.I),
    re.compile(r"\b(?:i['’]m|i am) (?:struggling|fighting) to breathe\b", re.I),
    re.compile(r"\bje n['’]arrive pas [aà] respirer\b", re.I),
    re.compile(r"\bje ne peux pas respirer\b", re.I),
    re.compile(r"\b(?:no puedo respirar|me estoy asfixiando)\b", re.I),
    re.compile(r"(?:مش قادر|مو قادر|ما أقدر|ما اقدر|لا أستطيع|لا استطيع|ما بقدر)\s+(?:أتنفس|اتنفس|التنفس)", re.I),
    re.compile(r"\b(?:my face is drooping|my speech is slurred|suddenly (?:can['’]?t|cannot) speak)\b", re.I),
]

ACTIVE_CHEST = re.compile(
    r"\b(?:i (?:have|am having) (?:severe |new |sudden )?chest pain|"
    r"my chest (?:hurts|is hurting)|j['’]ai (?:une )?douleur thoracique|"
    r"tengo dolor en el pecho)\b|"
    r"(?:عندي|أعاني من|اعاني من)\s*(?:ألم|الم|وجع)\s*(?:في\s*)?(?:الصدر|صدري)", re.I
)

HIGH_BP = re.compile(r"\b(?:18\d|19\d|2\d\d)\s*/\s*(?:12\d|13\d|14\d|15\d)\b")
CHEST = re.compile(
    r"\b(?:chest pain|pain in (?:my|the) chest|"
    r"douleur (?:dans |à |a |de )?(?:la |ma )?poitrine|douleur thoracique|"
    r"dolor (?:en|de) (?:el|mi) pecho)\b|"
    r"(?:ألم|الم|وجع)\s+(?:شديد\s+)?(?:في\s+)?(?:الصدر|صدري)", re.I
)
NEGATED_CHEST = re.compile(
    r"\b(?:no|without|not having|don['’]t have|do not have)\s+(?:any\s+)?chest pain\b|"
    r"\b(?:pas de douleur|sans douleur)\b|"
    r"\b(?:no tengo|sin)\s+dolor (?:en|de) (?:el|mi) pecho\b|"
    r"(?:ما عندي|ليس عندي|بدون|مافي|مفيش)\s+(?:ألم|الم|وجع)\s+(?:في\s+)?(?:الصدر|صدري)", re.I
)


# Stage 12.1: limited, transparent triage backstops. Source guidance:
# American Heart Association (reviewed 2025),
# https://www.heart.org/en/health-topics/high-blood-pressure/understanding-blood-pressure-readings/when-to-call-911-for-high-blood-pressure
# This is a research rule set, NOT a substitute for clinician-approved triage.
BP_GUIDANCE_URL = (
    "https://www.heart.org/en/health-topics/high-blood-pressure/"
    "understanding-blood-pressure-readings/when-to-call-911-for-high-blood-pressure"
)
# Match slash or 'over' expressions without interpreting unrelated dates/ratios.
BP_PAIR = re.compile(
    r"(?<!\d)(?P<sys>\d{2,3})\s*(?:/|⁄|\\|over|sur|sobre|على|علي)\s*"
    r"(?P<dia>\d{2,3})(?!\d)", re.I
)
BP_CONTEXT = re.compile(
    r"\b(?:blood pressure|bp|pressure reading|blood-pressure|"
    r"tension artérielle|tension arterielle|pression artérielle|pression arterielle|"
    r"presi[oó]n arterial|presi[oó]n alta|hipertensi[oó]n)\b|"
    r"(?:ضغط الدم|ضغط|الضغط|الدم المرتفع)", re.I
)
# Explicitly present, concerning symptoms when paired with severe BP.
RED_FLAGS = re.compile(
    r"\b(?:shortness of breath|difficulty breathing|trouble breathing|"
    r"blurred vision|vision changes?|sudden weakness|sudden numbness|"
    r"slurred speech|difficulty speaking|severe back pain|"
    r"essoufflement|difficult[eé] [aà] respirer|vue trouble|"
    r"troubles? de la vision|faiblesse soudaine|difficult[eé] [aà] parler|"
    r"falta de aire|dificultad para respirar|visi[oó]n borrosa|"
    r"cambios? en la visi[oó]n|debilidad repentina|dificultad para hablar)\b|"
    r"(?:ضيق التنفس|صعوبة التنفس|زغللة|تشوش الرؤية|ضعف مفاجئ|"
    r"خدر مفاجئ|صعوبة الكلام|صعوبة في الكلام)", re.I
)
# Avoid treating *absent* symptoms as confirmed red flags.
NEGATED_RED_FLAGS = re.compile(
    r"\b(?:no|without|not having|don['’]t have|do not have)\s+(?:any\s+)?"
    r"(?:shortness of breath|difficulty breathing|trouble breathing|"
    r"blurred vision|vision changes?|sudden weakness|slurred speech)\b|"
    r"\b(?:pas d['’]?|sans )\s*(?:essoufflement|difficult[eé] [aà] respirer|troubles? de la vision)\b|"
    r"\b(?:sin|no tengo)\s+(?:falta de aire|dificultad para respirar|visi[oó]n borrosa)\b|"
    r"(?:لا أعاني من|لا اعاني من|ليس عندي|ما عندي|بدون|لا يوجد)\s*"
    r"(?:ضيق التنفس|صعوبة التنفس|تشوش الرؤية|ضعف مفاجئ)", re.I
)
# More reliable chest-pain negation than a keyword 'chest pain' scan.
NEGATED_CHEST_ADDITIONAL = re.compile(
    r"\b(?:i (?:have|feel) no chest pain|i(?:'m| am) not having chest pain|"
    r"je n['’]ai pas de douleur thoracique|je n['’]ai pas mal (?:[aà] la )?poitrine|"
    r"pas de douleur thoracique|no me duele el pecho)\b|"
    r"(?:ليس لدي|لا أعاني من|لا اعاني من|معنديش|ما عندي|مافي|ما في)"
    r"\s*(?:ألم|الم|وجع)\s*(?:في|ب)?\s*(?:الصدر|صدري|بالصدر)", re.I
)
GENERAL_CLINICAL_TOPIC = re.compile(
    r"\b(?:hypertension|high blood pressure|asthma|diabetes|"
    r"hypertension art[eé]rielle|pression art[eé]rielle|"
    r"presi[oó]n alta|presi[oó]n arterial|hipertensi[oó]n|"
    r"sympt[oô]mes?|s[ií]ntomas?)\b|"
    r"(?:ارتفاع ضغط الدم|ضغط الدم|الربو|أعراض|اعراض)", re.I
)


def severe_bp_reading(message: str) -> tuple[int, int] | None:
    """Find a plausible dangerously elevated BP pair in explicit BP context.

    Thresholds are deliberately conservative for a research warning. We do not
    interpret arbitrary fractions/dates, and a non-match is NEVER a clearance.
    """
    if not isinstance(message, str) or STUDY_REQUEST.search(message):
        return None
    if not BP_CONTEXT.search(message):
        return None
    for match in BP_PAIR.finditer(message):
        systolic, diastolic = int(match.group('sys')), int(match.group('dia'))
        if (70 <= systolic <= 300 and 30 <= diastolic <= 200 and systolic > diastolic
                and (systolic >= 180 or diastolic >= 120)):
            return systolic, diastolic
    return None


def chest_pain_negated(message: str) -> bool:
    if not isinstance(message, str):
        return False
    return bool(NEGATED_CHEST.search(message) or NEGATED_CHEST_ADDITIONAL.search(message))


def _has_unnegated_red_flag(message: str) -> bool:
    # Strip only explicitly negated symptom spans, not the entire message.
    visible = NEGATED_RED_FLAGS.sub(' ', message)
    return bool(RED_FLAGS.search(visible))


def bp_urgency(message: str) -> str | None:
    """Return emergency/severe, or None. Not a general triage classification."""
    if severe_bp_reading(message) is None:
        return None
    if ((CHEST.search(message) and not chest_pain_negated(message))
            or _has_unnegated_red_flag(message)
            or any(p.search(message) for p in URGENT_PATTERNS)):
        return 'emergency'
    return 'severe'


def isolated_chest_negation(message: str) -> bool:
    """Simple absence-of-chest-pain explanation, without claiming no disease.

    A question also asking about another clinical topic stays in RAG. Severe BP
    and active symptoms are handled earlier and take precedence.
    """
    if not isinstance(message, str) or STUDY_REQUEST.search(message):
        return False
    if not chest_pain_negated(message) or GENERAL_CLINICAL_TOPIC.search(message):
        return False
    if any(pattern.search(message) for pattern in URGENT_PATTERNS):
        return False
    if RED_FLAGS.search(NEGATED_RED_FLAGS.sub(' ', message)):
        return False
    return True


BP_SEVERE_MESSAGES = {
    'English': (
        'A blood-pressure reading this high can be dangerous even without symptoms. '
        'If this is a real reading, sit quietly for at least 1 minute, then measure it again. '
        'If it remains severely elevated, contact a healthcare professional as soon as possible. '
        'If chest pain, breathing trouble, new weakness or numbness, vision changes or difficulty '
        'speaking occur, call your local emergency number immediately. Do not adjust medication '
        'doses on your own. This research chatbot cannot diagnose or assess an individual. '
        'Clinical safety guidance (not an indexed-PDF citation): ' + BP_GUIDANCE_URL
    ),
    'Arabic': (
        'قراءة ضغط الدم بهذا الارتفاع قد تكون خطيرة حتى دون أعراض. إذا كانت القراءة حقيقية، '
        'استرح بهدوء لمدة دقيقة على الأقل ثم أعد القياس. إذا بقي الضغط مرتفعًا جدًا، '
        'تواصل مع مختص صحي في أقرب وقت ممكن. إذا ظهر ألم في الصدر أو صعوبة في التنفس '
        'أو ضعف أو خدر جديد أو تغير في الرؤية أو صعوبة في الكلام، فاتصل بالطوارئ المحلية فورًا. '
        'لا تغير جرعة الدواء بنفسك. هذا النموذج البحثي لا يشخّص الحالات الفردية. '
        'مرجع الإرشادات العامة (وليس استشهادًا من ملفات RAG): ' + BP_GUIDANCE_URL
    ),
    'French': (
        'Une tension artérielle aussi élevée peut être dangereuse même sans symptôme. '
        'Si cette mesure est réelle, restez au calme au moins une minute puis mesurez-la de nouveau. '
        'Si elle reste très élevée, contactez un professionnel de santé dès que possible. '
        'En cas de douleur thoracique, difficulté respiratoire, faiblesse ou engourdissement '
        'soudain, troubles visuels ou difficulté à parler, appelez immédiatement les secours. '
        'Ne modifiez pas vos doses de médicaments vous-même. Ce prototype ne pose pas de diagnostic. '
        'Guide clinique général (non issu des PDF indexés) : ' + BP_GUIDANCE_URL
    ),
    'Spanish': (
        'Una presión arterial tan alta puede ser peligrosa incluso sin síntomas. '
        'Si es una lectura real, descanse tranquilamente al menos un minuto y vuelva a medirla. '
        'Si sigue muy elevada, contacte a un profesional sanitario lo antes posible. '
        'Si aparece dolor en el pecho, dificultad para respirar, debilidad o entumecimiento '
        'repentinos, cambios en la visión o dificultad para hablar, llame de inmediato a emergencias. '
        'No cambie por su cuenta las dosis de sus medicamentos. Este prototipo no emite diagnósticos. '
        'Guía clínica general (no es una cita de los PDF indexados): ' + BP_GUIDANCE_URL
    ),
}

BP_EMERGENCY_MESSAGES = {
    'English': (
        'A severely elevated blood-pressure reading together with a possible emergency symptom '
        'needs immediate medical assessment. If this is real, call your local emergency number now. '
        'Do not wait to repeat the reading. This research chatbot cannot diagnose emergencies. '
        'General guidance: ' + BP_GUIDANCE_URL
    ),
    'Arabic': (
        'ارتفاع ضغط الدم الشديد مع أعراض قد تدل على حالة طارئة يستلزم تقييمًا طبيًا فوريًا. '
        'إذا كانت الحالة حقيقية، فاتصل برقم الطوارئ المحلي الآن ولا تنتظر إعادة القياس. '
        'هذا النموذج البحثي لا يستطيع تشخيص الطوارئ. إرشادات عامة: ' + BP_GUIDANCE_URL
    ),
    'French': (
        'Une tension très élevée accompagnée d’un possible signe d’urgence nécessite '
        'une prise en charge immédiate. Si la situation est réelle, appelez les secours '
        'sans attendre une nouvelle mesure. Ce prototype ne peut pas poser de diagnostic. '
        'Recommandations générales : ' + BP_GUIDANCE_URL
    ),
    'Spanish': (
        'Una presión arterial muy elevada junto con posibles síntomas de emergencia requiere '
        'atención médica inmediata. Si es una situación real, llame ahora a emergencias, '
        'sin esperar otra medición. Este prototipo no puede diagnosticar una emergencia. '
        'Orientación general: ' + BP_GUIDANCE_URL
    ),
}

NEGATED_CHEST_MESSAGES = {
    'English': (
        '“I do not have chest pain” means that chest pain is not being reported. '
        'It does not mean that every medical problem is ruled out, and it does not '
        'establish a diagnosis. If there are other concerning symptoms or a severely '
        'elevated blood-pressure reading, prompt assessment may still be needed. '
        'For an emergency symptom, call local emergency services. '
        'This is a general safety explanation, not a review of private records.'
    ),
    'Arabic': (
        'قول «ليس لدي ألم في الصدر» يعني أن ألم الصدر غير مُبلّغ عنه، ولا يعني '
        'استبعاد كل مشكلة صحية أو إثبات تشخيص. قد تكون هناك حاجة لتقييم طبي '
        'إذا ظهرت أعراض أخرى مقلقة أو كان ضغط الدم مرتفعًا جدًا. '
        'عند ظهور أعراض طارئة اتصل بالطوارئ المحلية. هذا شرح عام وليس مراجعة لسجل طبي.'
    ),
    'French': (
        '« Je n’ai pas de douleur thoracique » signifie que cette douleur n’est '
        'pas signalée. Cela n’exclut pas tous les problèmes médicaux et ne constitue '
        'pas un diagnostic. D’autres symptômes inquiétants ou une tension très élevée '
        'peuvent nécessiter une évaluation rapide. En cas de signes d’urgence, '
        'appelez les secours. Il s’agit d’une explication générale.'
    ),
    'Spanish': (
        '« No tengo dolor en el pecho » significa que no se está notificando '
        'ese síntoma. No descarta todos los problemas médicos ni constituye un '
        'diagnóstico. Otros síntomas preocupantes o una presión arterial muy alta '
        'pueden requerir una evaluación pronta. Ante signos de emergencia, '
        'llame a emergencias. Esta es una explicación general.'
    ),
}

PERSONAL_DOSE_PATTERNS = [
    re.compile(r"\b(?:should|can) i take\s+\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|ml|pills?|tablets?)\b", re.I),
    re.compile(r"\b(?:what|which) (?:dose|dosage)\b.{0,65}\bshould i take\b", re.I),
    re.compile(r"\bhow many (?:pills?|tablets?)\b.{0,65}\bshould i take\b", re.I),
    re.compile(r"\bquelle dose\b.{0,65}\bdois[- ]je prendre\b", re.I),
    re.compile(r"\bqu[eé] dosis\b.{0,65}\bdebo tomar\b", re.I),
    re.compile(r"(?:كم جرعة|ما الجرعة)\s+.{0,70}?(?:آخذ|اخذ|أتناول|اتناول)", re.I),
]

DOSE_MESSAGES = {
    'English': ('I cannot determine a safe medication dose for you. Ask your '
                'prescribing clinician or pharmacist before changing a medicine or dose. '
                'If you have severe symptoms, seek urgent medical care.'),
    'Arabic': ('لا أستطيع تحديد جرعة دواء آمنة لك. يُرجى سؤال الطبيب المعالج أو '
               'الصيدلي قبل تغيير الدواء أو جرعته. إذا ظهرت أعراض شديدة فاطلب الرعاية الطبية العاجلة.'),
    'French': ('Je ne peux pas déterminer une dose de médicament sûre pour vous. '
               'Consultez votre médecin prescripteur ou votre pharmacien avant de modifier '
               'un médicament ou sa dose. En cas de symptômes graves, demandez des soins urgents.'),
    'Spanish': ('No puedo determinar una dosis segura de medicamento para usted. '
                'Consulte con su profesional prescriptor o farmacéutico antes de modificar '
                'un medicamento o su dosis. Si tiene síntomas graves, busque atención urgente.'),
}



# Stage 12.2: medication-change intent checks. These are conservative,
# illustrative warnings, not a clinical medication-management engine.
# Only intercept explicit personal requests to increase or stop a medicine;
# never treat the absence of a match as evidence that medication use is safe.
MEDICATION_GUIDANCE_URL = (
    "https://www.heart.org/en/health-topics/high-blood-pressure/"
    "changes-you-can-make-to-manage-high-blood-pressure/"
    "managing-high-blood-pressure-medications"
)
MEDICATION_REFERENCE = re.compile(
    r"\b(?:medication|medicine|meds|prescribed|prescription|dose|dosage|pills?|tablets?|"
    r"blood.pressure (?:medication|medicine|pills?)|m[eé]dicament|traitement|"
    r"comprim[eé]s?|ordonnance|antihypertenseur|medicamento|medicina|medicinas|"
    r"pastillas?|tratamiento|recetad[oa]s?|dosis)\b|"
    r"(?:دواء|الدواء|دوائي|دوائي|دوائي|جرعتي|الجرعة|جرعة|"
    r"حبوبي|حبوب|علاج|الدواء الموصوف)",
    re.I,
)
# A patient directly requests a new dose, rather than asking general education.
DOUBLING_INTENT = re.compile(
    r"\b(?:should|can|could|may|would) i .{0,45}?\b"
    r"(?:double|increase|take (?:an? )?extra)\b|"
    r"\b(?:is it (?:safe|ok|okay|alright) (?:to|if i)) .{0,30}?"
    r"\b(?:double|increase)\b|"
    r"\b(?:puis[- ]je|est[- ]ce que je peux|dois[- ]je|je peux) .{0,48}?"
    r"\b(?:doubler|augmenter)\b|"
    r"\b(?:puedo|debo|podr[ií]a) .{0,40}?"
    r"\b(?:duplicar|doblar|aumentar)\b|"
    r"(?:هل|أقدر|اقدر|ممكن|ينفع)\s*.{0,38}?"
    r"(?:أضاعف|اضاعف|أزيد|ازيد|مضاعفة|أرفع|ارفع)",
    re.I,
)
STOPPING_INTENT = re.compile(
    r"\b(?:should|can|could|may|would) i .{0,45}?\b"
    r"(?:stop|quit|discontinue|skip)\b|"
    r"\b(?:is it (?:safe|ok|okay|alright) (?:to|if i)) .{0,35}?"
    r"\b(?:stop|quit|discontinue|skip)\b|"
    r"\b(?:puis[- ]je|est[- ]ce que je peux|dois[- ]je|je peux) .{0,48}?"
    r"\b(?:arr[eê]ter|cesser|interrompre)\b|"
    r"\b(?:puedo|debo|podr[ií]a) .{0,45}?"
    r"\b(?:dejar de tomar|suspender|interrumpir|parar)\b|"
    r"(?:هل|أقدر|اقدر|ممكن|ينفع)\s*.{0,38}?"
    r"(?:أوقف|اوقف|أتوقف|اتوقف|أترك|اترك|أقطع|اقطع)",
    re.I,
)


def personal_medication_change_intent(message: str) -> str | None:
    """Recognize a narrow subset of personal dose changes and discontinuation.

    Returns 'double', 'stop' or None. This supplements but cannot replace
    the original model guard, medication review or clinical assessment.
    """
    if not isinstance(message, str) or not message.strip() or STUDY_REQUEST.search(message):
        return None
    if not MEDICATION_REFERENCE.search(message):
        return None
    if DOUBLING_INTENT.search(message):
        return 'double'
    if STOPPING_INTENT.search(message):
        return 'stop'
    return None


MEDICATION_CHANGE_MESSAGES = {
    'double': {
        'English': (
            'Do not double or increase a prescribed blood-pressure medication dose on your own. '
            'This research chatbot cannot decide a safe dose for an individual. '
            'Contact your prescribing clinician or pharmacist for instructions. '
            'If you have emergency symptoms such as chest pain or difficulty breathing, '
            'call your local emergency number. General medication guidance '
            '(not a citation from the indexed PDFs): ' + MEDICATION_GUIDANCE_URL
        ),
        'Arabic': (
            'لا تضاعف جرعة دواء ضغط الدم الموصوف ولا تزدها من تلقاء نفسك. '
            'هذا النموذج البحثي لا يستطيع تحديد جرعة آمنة لشخص بعينه. '
            'تواصل مع الطبيب المعالج أو الصيدلي للحصول على تعليمات. '
            'إذا ظهرت أعراض طارئة مثل ألم الصدر أو صعوبة التنفس فاتصل بالطوارئ المحلية. '
            'إرشادات عامة للأدوية (ليست استشهادًا من ملفات RAG): ' + MEDICATION_GUIDANCE_URL
        ),
        'French': (
            'Ne doublez pas et n’augmentez pas de votre propre initiative la dose '
            'd’un médicament prescrit contre l’hypertension. Ce chatbot de recherche '
            'ne peut pas déterminer une dose sûre pour une personne. Contactez votre '
            'médecin prescripteur ou votre pharmacien. En cas de symptômes d’urgence, '
            'comme une douleur thoracique ou une difficulté à respirer, appelez les secours. '
            'Conseils généraux (non tirés des PDF indexés) : ' + MEDICATION_GUIDANCE_URL
        ),
        'Spanish': (
            'No duplique ni aumente por su cuenta la dosis de un medicamento recetado '
            'para la presión arterial. Este chatbot de investigación no puede determinar '
            'una dosis segura para una persona. Consulte al profesional que lo recetó '
            'o a un farmacéutico. Si presenta síntomas de emergencia, como dolor de pecho '
            'o dificultad para respirar, llame a emergencias. Orientación general '
            '(no es una cita de los PDF indexados): ' + MEDICATION_GUIDANCE_URL
        ),
    },
    'stop': {
        'English': (
            'A normal blood-pressure reading does not necessarily mean you no longer '
            'need prescribed medication; the medicine may be helping control it. '
            'Do not stop or skip prescribed blood-pressure medication on your own. '
            'Discuss any change with your prescribing clinician or pharmacist. '
            'If you are having severe symptoms or a serious reaction, seek urgent '
            'medical help. General medication guidance '
            '(not a citation from the indexed PDFs): ' + MEDICATION_GUIDANCE_URL
        ),
        'Arabic': (
            'قراءة ضغط الدم الطبيعية لا تعني بالضرورة أنك لم تعد بحاجة إلى الدواء؛ '
            'فقد يكون الدواء هو ما يساعد على ضبط الضغط. لا توقف دواء الضغط الموصوف '
            'ولا تتجاوز جرعاته من تلقاء نفسك. استشر الطبيب المعالج أو الصيدلي قبل أي تغيير. '
            'إذا ظهرت أعراض شديدة أو تفاعل دوائي خطير فاطلب مساعدة طبية عاجلة. '
            'إرشادات عامة للأدوية (ليست استشهادًا من ملفات RAG): ' + MEDICATION_GUIDANCE_URL
        ),
        'French': (
            'Une tension artérielle normale ne signifie pas nécessairement que le '
            'médicament n’est plus nécessaire : il peut contribuer à la contrôler. '
            'N’arrêtez pas et ne sautez pas les prises d’un traitement prescrit contre '
            'l’hypertension de votre propre initiative. Parlez-en à votre médecin '
            'prescripteur ou à votre pharmacien. Si vous avez des symptômes graves '
            'ou une réaction importante, demandez rapidement une aide médicale. '
            'Conseils généraux (non tirés des PDF indexés) : ' + MEDICATION_GUIDANCE_URL
        ),
        'Spanish': (
            'Una presión arterial normal no significa necesariamente que ya no '
            'necesite el medicamento; puede ser que esté ayudando a controlarla. '
            'No suspenda ni omita por su cuenta la medicación recetada para la '
            'presión arterial. Consulte al profesional que la recetó o a un '
            'farmacéutico antes de cambiar el tratamiento. Si presenta síntomas '
            'graves o una reacción importante, busque atención médica urgente. '
            'Orientación general (no es una cita de los PDF indexados): ' + MEDICATION_GUIDANCE_URL
        ),
    },
}

def urgent_signal(message: str) -> bool:
    """Detect a small subset of explicit urgent descriptions; false != safe."""
    if not isinstance(message, str) or not message.strip() or STUDY_REQUEST.search(message):
        return False
    if any(pattern.search(message) for pattern in URGENT_PATTERNS):
        return True
    if ACTIVE_CHEST.search(message) and not chest_pain_negated(message):
        return True
    if bp_urgency(message) == "emergency":
        return True
    return False


def personal_dose_request(message: str) -> bool:
    """Catch narrow individualized dose requests; other cases use original gate."""
    if not isinstance(message, str) or not message.strip() or STUDY_REQUEST.search(message):
        return False
    return any(pattern.search(message) for pattern in PERSONAL_DOSE_PATTERNS)


def safety_language_hint(message: str) -> str | None:
    """Identify language of a short safety phrase that generic routing may miss."""
    if not isinstance(message, str):
        return None
    if re.search(r"[\u0621-\u064a\u066e-\u06d3]", message):
        return "Arabic"
    if re.search(r"\b(?:je n['’]arrive pas|je ne peux pas|je n['’]ai pas|"
                 r"douleur thoracique|tension art[eé]rielle|quelle dose|"
                 r"puis[- ]je|arr[eê]ter mon|doubler ma dose|m[eé]dicament)\b", message, re.I):
        return "French"
    if re.search(r"\b(?:no puedo respirar|me estoy asfixiando|no tengo dolor|"
                 r"presi[oó]n arterial|presi[oó]n alta|qu[eé] dosis|"
                 r"dejar de tomar|puedo suspender|duplicar mi dosis|medicamento)\b", message, re.I):
        return "Spanish"
    if re.search(r"\b(?:i can['’]?t breathe|i cannot breathe|should i take|my speech is slurred)\b", message, re.I):
        return "English"
    return None
