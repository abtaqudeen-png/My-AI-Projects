"""Rule-based ticket analysis (explicit system rules, NOT AI).

This module is the analysis seam for ticket creation. Today it is a
deterministic Arabic keyword rule engine: it extracts only what the
customer explicitly mentioned (maintenance type, fault location inside
the apartment, when it started) and assigns severity by conservative
safety rules. It never guesses and never lowers severity: the highest
severity signal found wins, and merging analyses keeps the maximum.

A future AI/ML engine can implement the same ``TicketAnalyzer``
protocol and be returned from ``get_analyzer()`` without changing the
API contract. Nothing here calls a provider or claims to be AI.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Protocol

from app.models.ticket import TicketPriority, TicketSeverity

MAINTENANCE_TYPES = [
    "السباكة",
    "الكهرباء",
    "التكييف",
    "النجارة",
    "الدهانات",
    "المصاعد",
    "الأعمال المدنية والإنشائية",
    "أخرى",
]

SEVERITY_TO_PRIORITY = {
    TicketSeverity.LOW: TicketPriority.LOW,
    TicketSeverity.MEDIUM: TicketPriority.NORMAL,
    TicketSeverity.HIGH: TicketPriority.HIGH,
    TicketSeverity.CRITICAL: TicketPriority.URGENT,
}

_SEVERITY_ORDER = [
    TicketSeverity.LOW,
    TicketSeverity.MEDIUM,
    TicketSeverity.HIGH,
    TicketSeverity.CRITICAL,
]


def max_severity(*values: TicketSeverity) -> TicketSeverity:
    """Highest severity wins; severity is never lowered automatically."""
    return max(values, key=_SEVERITY_ORDER.index)


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"[\u064b-\u0652\u0640]", "", text)  # diacritics/tatweel
    text = (
        text.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")
        .replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و")
        .replace("ئ", "ي")
    )
    return text.lower()


# Keyword sets are matched against normalized text (ة->ه, إ/أ->ا, ى->ي).
_TYPE_KEYWORDS: dict[str, list[str]] = {
    "السباكة": [
        "تسرب", "ماء", "مياه", "سباك", "صنبور", "حنفيه", "مغسله", "مرحاض",
        "سيفون", "مجاري", "صرف", "انسداد", "بالوعه", "سخان", "انبوب",
        "مواسير", "خزان", "دش", "شطاف", "رطوبه",
    ],
    "الكهرباء": [
        "كهرباء", "كهربائي", "قاطع", "فيوز", "مقبس", "لمبه", "اضاءه",
        "انقطاع التيار", "تيار", "اسلاك", "سلك", "شرر", "صعق", "ماس",
        "لوحه الكهرباء", "مفتاح كهرباء",
    ],
    "التكييف": [
        "تكييف", "مكيف", "تبريد", "فريون", "هواء ساخن", "لا يبرد",
        "وحده التكييف",
    ],
    "النجارة": [
        "باب", "نافذه", "شباك", "خزانه", "دولاب", "مفصله", "قفل",
        "مقبض", "خشب", "نجار", "درج",
    ],
    "الدهانات": [
        "دهان", "طلاء", "صبغ", "تقشر", "تشقق الدهان", "لون الجدار",
    ],
    "المصاعد": ["مصعد", "اسانسير"],
    "الأعمال المدنية والإنشائية": [
        "تشقق", "شرخ", "جدار", "سقف", "بلاط", "ارضيه", "خرسانه",
        "انهيار", "هبوط", "تصدع",
    ],
}

# Critical = immediate safety danger: bypass normal assignment, escalate now.
_CRITICAL_SIGNALS: list[tuple[str, list[str]]] = [
    ("gas", ["تسرب غاز", "رايحه غاز", "غاز يتسرب", "انبوبه غاز"]),
    ("fire", ["حريق", "نار مشتعله", "اشتعال", "لهب", "دخان كثيف"]),
    ("electrical", [
        "شرر", "صعق", "صعقه", "كهرباء مكشوفه", "اسلاك مكشوفه",
        "ماس كهربائي", "رايحه احتراق", "احتراق",
    ]),
    ("flood", ["فيضان", "غمر", "مياه تغمر", "اغراق", "سيل ماء"]),
    ("elevator", [
        "مصعد عالق", "عالق في المصعد", "محتجز", "احتجاز", "اشخاص داخل المصعد",
    ]),
    ("structural", ["انهيار", "سقوط السقف", "تصدع خطير", "هبوط الارضيه"]),
]

_HIGH_KEYWORDS = [
    "انقطاع الكهرباء", "لا توجد كهرباء", "انقطاع الماء", "لا يوجد ماء",
    "تسرب شديد", "تسرب كبير", "تسرب قوي", "يتدفق", "مصعد متوقف",
    "المصعد لا يعمل", "دخان", "سخونه شديده", "رايحه حرق",
]

_LOW_KEYWORDS = [
    "خدش", "تقشر بسيط", "صوت خفيف", "لمبه واحده", "دهان", "طلاء",
    "تجميل", "بسيط", "خفيف",
]

_LOCATIONS = [
    "غرفه النوم", "غرفه الاطفال", "غرفه المعيشه", "الحمام", "المطبخ",
    "الصاله", "المجلس", "المدخل", "السطح", "الممر", "الشرفه", "البلكونه",
    "المخزن", "غرفه الغسيل", "المصعد", "الموقف", "الحديقه",
]
_LOCATION_LABELS = {
    "غرفه النوم": "غرفة النوم", "غرفه الاطفال": "غرفة الأطفال",
    "غرفه المعيشه": "غرفة المعيشة", "الحمام": "الحمام",
    "المطبخ": "المطبخ", "الصاله": "الصالة", "المجلس": "المجلس",
    "المدخل": "المدخل", "السطح": "السطح", "الممر": "الممر",
    "الشرفه": "الشرفة", "البلكونه": "الشرفة", "المخزن": "المخزن",
    "غرفه الغسيل": "غرفة الغسيل", "المصعد": "المصعد",
    "الموقف": "الموقف", "الحديقه": "الحديقة",
}

_STARTED_PATTERNS = [
    r"منذ الصباح", r"منذ المساء", r"منذ امس", r"منذ اليوم",
    r"منذ اسبوع", r"منذ شهر", r"منذ ساعه", r"منذ ساعتين",
    r"منذ \d+ (?:ساعه|ساعات|يوم|ايام|اسبوع|اسابيع)",
    r"قبل ساعه", r"قبل ساعتين", r"قبل \d+ (?:ساعه|ساعات|يوم|ايام)",
    r"اليوم صباحا", r"صباح اليوم", r"مساء اليوم", r"الليله الماضيه",
]

# Pre-approved fixed safety instructions (never generated at runtime).
SAFETY_INSTRUCTIONS: dict[str, list[str]] = {
    "gas": [
        "ابتعد عن المكان فورًا ولا تشغّل أو تطفئ أي مفتاح كهرباء.",
        "لا تستخدم اللهب أو الولاعات، وافتح النوافذ إن كان ذلك آمنًا.",
        "اتصل بالدفاع المدني (998) من مكان آمن خارج الشقة.",
    ],
    "fire": [
        "غادر الشقة فورًا وأغلق الباب خلفك، ولا تستخدم المصعد.",
        "اتصل بالدفاع المدني (998) فورًا.",
        "لا تعد إلى الداخل لأخذ أي أغراض.",
    ],
    "electrical": [
        "لا تلمس الأسلاك أو الأجهزة المتضررة، وابتعد عن أي ماء قريب منها.",
        "افصل القاطع الرئيسي من لوحة الكهرباء فقط إن كان الوصول إليه آمنًا وجافًا.",
        "إذا استمر الشرر أو الدخان فغادر المكان واتصل بالدفاع المدني (998).",
    ],
    "flood": [
        "افصل الكهرباء عن المنطقة المتضررة من القاطع إن كان ذلك آمنًا وجافًا.",
        "أغلق محبس الماء الرئيسي إن عرفت مكانه وكان الوصول إليه آمنًا.",
        "ابتعد عن الماء إذا كان قريبًا من مقابس أو أجهزة كهربائية.",
    ],
    "elevator": [
        "ابقَ هادئًا ولا تحاول فتح باب المصعد أو الخروج منه بنفسك.",
        "استخدم زر الإنذار أو الاتصال داخل المصعد لطلب المساعدة.",
        "إذا صعب التنفس أو ساءت الحالة اتصل بالدفاع المدني (998).",
    ],
    "structural": [
        "ابتعد فورًا عن المنطقة المتضررة ولا تقف تحتها.",
        "غادر المكان إذا لاحظت اتساع الشروخ أو سقوط أجزاء.",
        "اتصل بالدفاع المدني (998) عند وجود خطر مباشر.",
    ],
    "general": [
        "ابتعد عن مصدر الخطر ولا تحاول إصلاحه بنفسك.",
        "عند وجود خطر مباشر على السلامة اتصل بالدفاع المدني (998).",
    ],
}

CLARIFYING_QUESTION = (
    "حتى نصنّف الطلب بدقة: ما نوع المشكلة الأقرب؟ "
    "سباكة، كهرباء، تكييف، نجارة، دهانات، مصاعد، "
    "أعمال مدنية وإنشائية، أم شيء آخر؟ اكتب ما حدث بكلماتك."
)


@dataclass
class AnalysisResult:
    description: str
    maintenance_type: str
    severity: TicketSeverity
    priority: TicketPriority
    fault_location: str | None = None
    started_since: str | None = None
    is_emergency: bool = False
    safety_category: str | None = None
    safety_instructions: list[str] = field(default_factory=list)
    clarifying_question: str | None = None
    engine: str = "system_rules"  # honest label: rules, not AI

    @property
    def needs_clarification(self) -> bool:
        return self.clarifying_question is not None and not self.is_emergency


class TicketAnalyzer(Protocol):
    """Contract a future AI engine must implement to replace the rules."""

    def analyze(self, description: str) -> AnalysisResult: ...


class RuleBasedAnalyzer:
    """Deterministic keyword rules over the customer's own words."""

    def analyze(self, description: str) -> AnalysisResult:
        text = _normalize(description)

        safety_category = None
        for category, keywords in _CRITICAL_SIGNALS:
            if any(keyword in text for keyword in keywords):
                safety_category = category
                break
        is_emergency = safety_category is not None

        maintenance_type = self._detect_type(text, safety_category)

        if is_emergency:
            severity = TicketSeverity.CRITICAL
        elif any(keyword in text for keyword in _HIGH_KEYWORDS):
            severity = TicketSeverity.HIGH
        elif maintenance_type in ("الدهانات",) or any(
            keyword in text for keyword in _LOW_KEYWORDS
        ):
            severity = TicketSeverity.LOW
        else:
            severity = TicketSeverity.MEDIUM

        return AnalysisResult(
            description=description.strip(),
            maintenance_type=maintenance_type,
            severity=severity,
            priority=SEVERITY_TO_PRIORITY[severity],
            fault_location=self._extract_location(text),
            started_since=self._extract_started(text),
            is_emergency=is_emergency,
            safety_category=safety_category,
            safety_instructions=(
                SAFETY_INSTRUCTIONS.get(safety_category, [])
                if safety_category
                else []
            ),
            clarifying_question=(
                CLARIFYING_QUESTION
                if maintenance_type == "أخرى" and not is_emergency
                else None
            ),
        )

    @staticmethod
    def _detect_type(text: str, safety_category: str | None) -> str:
        scores: dict[str, int] = {}
        for type_name, keywords in _TYPE_KEYWORDS.items():
            hits = sum(1 for keyword in keywords if keyword in text)
            if hits:
                scores[type_name] = hits
        if scores:
            # Deterministic: most keyword hits, approved order breaks ties.
            return max(
                MAINTENANCE_TYPES,
                key=lambda name: (scores.get(name, 0), -MAINTENANCE_TYPES.index(name)),
            )
        if safety_category == "gas":
            return "السباكة"
        if safety_category in ("fire", "electrical"):
            return "الكهرباء"
        if safety_category == "flood":
            return "السباكة"
        if safety_category == "elevator":
            return "المصاعد"
        if safety_category == "structural":
            return "الأعمال المدنية والإنشائية"
        return "أخرى"

    @staticmethod
    def _extract_location(text: str) -> str | None:
        for location in _LOCATIONS:
            if location in text:
                return _LOCATION_LABELS[location]
        return None

    @staticmethod
    def _extract_started(text: str) -> str | None:
        for pattern in _STARTED_PATTERNS:
            match = re.search(pattern, text)
            if match:
                return match.group(0).replace("امس", "أمس").replace(
                    "اسبوع", "أسبوع"
                )
        return None


def get_analyzer() -> TicketAnalyzer:
    """AI phase: return the AI implementation here, same contract."""
    return RuleBasedAnalyzer()


def analyze_description(description: str) -> AnalysisResult:
    return get_analyzer().analyze(description)


def merge_analyses(
    earlier: AnalysisResult, later: AnalysisResult
) -> AnalysisResult:
    """Combine conversation turns; severity only ever rises."""
    severity = max_severity(earlier.severity, later.severity)
    maintenance_type = (
        later.maintenance_type
        if later.maintenance_type != "أخرى"
        else earlier.maintenance_type
    )
    is_emergency = earlier.is_emergency or later.is_emergency
    safety_category = later.safety_category or earlier.safety_category
    return AnalysisResult(
        description=later.description,
        maintenance_type=maintenance_type,
        severity=severity,
        priority=SEVERITY_TO_PRIORITY[severity],
        fault_location=later.fault_location or earlier.fault_location,
        started_since=later.started_since or earlier.started_since,
        is_emergency=is_emergency,
        safety_category=safety_category,
        safety_instructions=(
            SAFETY_INSTRUCTIONS.get(safety_category, [])
            if safety_category
            else []
        ),
        clarifying_question=(
            CLARIFYING_QUESTION
            if maintenance_type == "أخرى" and not is_emergency
            else None
        ),
    )
