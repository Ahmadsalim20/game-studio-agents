# Game Studio Agents · استوديو ألعاب بالوكلاء

A lightweight multi-agent game studio built with [Google ADK](https://google.github.io/adk-docs/) and Gemini. Give it a game idea and its agents design it, balance it with real simulations, and write a playable prototype.

نظام وكلاء ذكاء اصطناعي مبني على Google ADK يصمم الألعاب، ويوازن أرقامها بمحاكاة حقيقية، ويكتب نموذجًا أوليًا قابلًا للتشغيل.

## الوكلاء

| الوكيل | المهمة | الأدوات |
|---|---|---|
| `studio_director` | المنسق: يوجّه كل طلب إلى الوكيل المناسب | — |
| `creative_designer` | فكرة اللعبة، الآليات، المستويات، القصة والشخصيات | `save_file` |
| `balance_lab` | تحليل التوازن ومحاكاة المعارك والاقتصاد | `analyze_unit_balance`، `simulate_battle`، `simulate_economy`، `roll_dice` |
| `dev_qa` | كتابة نموذج أولي بـ Python وفحصه | `check_python_code`، `save_file` |
| `quick_production` | خط إنتاج: تصميم ← موازنة ← كود | الوكلاء الثلاثة بالترتيب |

```
studio_director
├── creative_designer
├── balance_lab
├── dev_qa
└── quick_production  (SequentialAgent)
    ├── pipe_creative_designer
    ├── pipe_balance_lab
    └── pipe_dev_qa
```

المحاكاة تتم بكود Python حقيقي (Monte Carlo) داخل `game_studio/tools.py`، فالنموذج لا يخمّن الأرقام. وكل الملفات التي يكتبها الوكلاء تُحفظ في مجلد `game_output/` فقط، ولا يمكنها الكتابة خارجه.

## التشغيل

المتطلبات: Python 3.10 أو أحدث (جُرّب على 3.13)، ومفتاح Gemini API من [Google AI Studio](https://aistudio.google.com/apikey).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy game_studio\.env.example game_studio\.env
```

افتح `game_studio\.env` وضع مفتاحك مكان `your_key_here`.

**واجهة الويب** (ثم افتح http://localhost:8000):

```powershell
adk web game_studio
```

**من الطرفية:**

```powershell
python run_studio.py
```

## أمثلة على الطلبات

- «صمّم لعبة استراتيجية صحراوية فيها 4 وحدات»
- «حاكِ معركة بين فارس (200 حياة، 25 ضرر) ورامي (70 حياة، 12 ضرر) واقترح توازنًا»
- «اصنع لي لعبة كاملة عن قراصنة الخليج»

## استهلاك الحصة

النموذج الافتراضي `gemini-3.5-flash-lite`، لأن حدوده في الخطة المجانية أعلى. الطلب العادي يستهلك من 2 إلى 4 طلبات للنموذج، والإنتاج الكامل نحو 6 إلى 8. عند تجاوز حد الطلبات (429) ينتظر البرنامج ويعيد المحاولة تلقائيًا. لتغيير النموذج عدّل `GAME_STUDIO_MODEL` في ملف `.env`.

## هيكل المشروع

```
game_studio/
├── __init__.py
├── agent.py        # تعريف الوكلاء والمنسق
├── tools.py        # أدوات المحاكاة والتحليل والملفات
└── .env.example    # قالب الإعدادات (انسخه إلى .env)
run_studio.py       # تشغيل من الطرفية
requirements.txt
```

> لا ترفع ملف `.env` أبدًا: فيه مفتاحك. ملف `.gitignore` يستبعده تلقائيًا.
