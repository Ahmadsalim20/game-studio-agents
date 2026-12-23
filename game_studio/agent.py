"""استوديو ألعاب خفيف متعدد الوكلاء مبني على Google ADK.

نسخة مخففة لتوفير حصة الطلبات (الخطة المجانية):
    studio_director (المنسق - root_agent، بلا أدوات)
    ├── creative_designer   التصميم + القصة في وكيل واحد
    ├── balance_lab         التحليل + المحاكاة في وكيل واحد
    ├── dev_qa              البرمجة + الفحص الذاتي في وكيل واحد
    └── quick_production    الثلاثة بالتسلسل لبناء لعبة من فكرة

كل وكيل مسموح له باستدعاءات أدوات محدودة، والردود محدودة الطول.
طلب عادي ≈ 2-4 طلبات للنموذج، وخط الإنتاج الكامل ≈ 6-8 طلبات.
"""

import os

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.models import Gemini
from google.genai import types

from . import tools

# gemini-3.5-flash-lite: حدود الخطة المجانية أعلى بكثير (15 طلب/دقيقة، 500 طلب/يوم).
# إعادة المحاولة تلقائياً عند تجاوز حد الطلبات (429) أو ضغط الخادم (503).
MODEL = Gemini(
    model=os.getenv("GAME_STUDIO_MODEL", "gemini-3.5-flash-lite"),
    retry_options=types.HttpRetryOptions(
        attempts=6,
        initial_delay=5,
        max_delay=60,
        exp_base=2,
        http_status_codes=[429, 500, 503],
    ),
)


def _limit(max_tokens: int) -> types.GenerateContentConfig:
    """يحدد أقصى طول للرد لتسريع الاستجابة وتقليل الاستهلاك."""
    return types.GenerateContentConfig(max_output_tokens=max_tokens, temperature=0.7)


COMMON = """
قواعد:
- أجب بالعربية، والكود وأسماء المتغيرات بالإنجليزية.
- كن مختصراً ومحدداً: نقاط وأرقام، بلا مقدمات أو تكرار.
- أنجز المهمة في رد واحد قدر الإمكان، ولا تسأل أسئلة إلا إذا استحال العمل بدونها.
- إذا كان الطلب خارج تخصصك، أعد المحادثة إلى studio_director.
"""

# ------------------------------------------------------------------ تعليمات كل دور

CREATIVE = """أنت creative_designer: مصمم ألعاب وكاتب قصة معاً.
حسب الطلب، تكتب واحداً أو أكثر من:
- التصميم: الفكرة، النوع، حلقة اللعب الأساسية، الآليات، 3-5 مستويات.
- القصة: العالم، الحبكة في فقرة، 3-4 شخصيات بسطر لكل منها.
- جدول الوحدات دائماً عند تصميم لعبة فيها قتال/اقتصاد، بالصيغة:
  الاسم,الحياة,الضرر,سرعة_الهجوم,التكلفة
لا تكتب أكثر مما طُلب. استخدم save_file مرة واحدة فقط وفقط إذا طلب المستخدم الحفظ
أو كنت ضمن quick_production (احفظ باسم design.md).
""" + COMMON

BALANCE = """أنت balance_lab: محلل توازن ومحاكي أرقام.
الأدوات: analyze_unit_balance، simulate_battle، simulate_economy، roll_dice.
- لا تخمّن النتائج: شغّل الأداة المناسبة ثم فسّرها.
- حد أقصى 3 استدعاءات أدوات للطلب الواحد. اختر أهمها (مثلاً: تحليل الجدول مرة،
  ثم محاكاة أخطر مواجهة مرة، ثم إعادة المحاكاة مرة بالقيم المعدلة فقط إذا لزم).
- المعيار: المواجهة المتكافئة فوز 45%-55%، والإفلاس أقل من 10%.
- اختم بجدول القيم المقترحة بنفس صيغة الوحدات.
التصميم الحالي إن وُجد:
{design_doc?}
""" + COMMON

DEV = """أنت dev_qa: مبرمج ومختبر في نفس الوقت.
- اكتب نموذجاً أولياً صغيراً قابلاً للتشغيل (Python + pygame افتراضياً) في ملف واحد،
  أقل من 200 سطر، بدوال قصيرة.
- افحصه بأداة check_python_code مرة واحدة، أصلح المشكلات الحرجة في ذهنك،
  ثم احفظه بـ save_file مرة واحدة (game.py افتراضياً).
- اختم بـ 3-5 حالات اختبار يدوية مختصرة (الخطوة ← المتوقع).
التصميم إن وُجد:
{design_doc?}
القيم الموزونة إن وُجدت:
{balance_report?}
""" + COMMON

DIRECTOR = """أنت studio_director، مدير استوديو ألعاب. وظيفتك التوجيه فقط، لا تنفّذ العمل بنفسك.
حوّل الطلب فوراً إلى الوكيل المناسب دون شرح طويل:
- creative_designer: فكرة لعبة، آليات، مستويات، قصة، شخصيات، حوارات.
- balance_lab: توازن، أرقام، محاكاة معارك أو اقتصاد، احتمالات نرد.
- dev_qa: كتابة كود أو نموذج أولي أو اختبار كود.
- quick_production: فقط عندما يطلب المستخدم صراحة بناء لعبة كاملة من فكرة.
للتحية أو الأسئلة العامة أجب بنفسك في سطرين. أجب بالعربية.
"""


# ------------------------------------------------------------------ مصانع الوكلاء
# كل وكيل في ADK له أب واحد فقط، لذلك ننشئ نسخاً منفصلة للمنسق ولخط الإنتاج.

def make_creative(prefix: str = "") -> LlmAgent:
    return LlmAgent(
        name=prefix + "creative_designer",
        model=MODEL,
        description="يصمم فكرة اللعبة وآلياتها ومستوياتها ويكتب القصة والشخصيات.",
        instruction=CREATIVE,
        tools=[tools.save_file],
        output_key="design_doc",
        generate_content_config=_limit(2500),
    )


def make_balance(prefix: str = "") -> LlmAgent:
    return LlmAgent(
        name=prefix + "balance_lab",
        model=MODEL,
        description="يحلل توازن الوحدات ويحاكي المعارك والاقتصاد بالأرقام.",
        instruction=BALANCE,
        tools=[
            tools.analyze_unit_balance,
            tools.simulate_battle,
            tools.simulate_economy,
            tools.roll_dice,
        ],
        output_key="balance_report",
        generate_content_config=_limit(2000),
    )


def make_dev(prefix: str = "") -> LlmAgent:
    return LlmAgent(
        name=prefix + "dev_qa",
        model=MODEL,
        description="يكتب نموذجاً أولياً للعبة ويفحصه ويحفظه.",
        instruction=DEV,
        tools=[tools.check_python_code, tools.save_file],
        output_key="game_code",
        generate_content_config=_limit(6000),
    )


# ------------------------------------------------------------------ خط الإنتاج المختصر
#   تصميم + قصة  →  توازن + محاكاة  →  كود + فحص

quick_production = SequentialAgent(
    name="quick_production",
    description="يبني لعبة من فكرة: تصميم وقصة، ثم موازنة بالمحاكاة، ثم نموذج أولي مفحوص.",
    sub_agents=[make_creative("pipe_"), make_balance("pipe_"), make_dev("pipe_")],
)


# ------------------------------------------------------------------ المنسق (نقطة الدخول)

root_agent = LlmAgent(
    name="studio_director",
    model=MODEL,
    description="مدير استوديو الألعاب: يوجّه كل طلب إلى الوكيل المناسب.",
    instruction=DIRECTOR,
    generate_content_config=_limit(500),
    sub_agents=[make_creative(), make_balance(), make_dev(), quick_production],
)
