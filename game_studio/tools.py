"""أدوات (Tools) يستخدمها وكلاء استوديو الألعاب.

كل دالة هنا تتحول تلقائياً إلى أداة في Google ADK: الاسم والوصف (docstring)
وأنواع المعاملات هي ما يراه النموذج، فاكتبها بوضوح.
"""

from __future__ import annotations

import ast
import random
import re
import statistics
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "game_output"


# ---------------------------------------------------------------- الملفات

def save_file(filename: str, content: str) -> dict:
    """يحفظ مستنداً أو كوداً في مجلد game_output داخل المشروع.

    Args:
        filename: اسم الملف مع الامتداد، مثل design_doc.md أو game.py.
            يُسمح بمجلدات فرعية مثل levels/level1.json.
        content: النص الكامل المطلوب حفظه.

    Returns:
        dict فيه status والمسار الذي حُفظ فيه الملف.
    """
    target = (OUTPUT_DIR / filename).resolve()
    if OUTPUT_DIR.resolve() not in target.parents:
        return {"status": "error", "message": "اسم الملف يجب أن يبقى داخل game_output."}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {"status": "success", "path": str(target)}


def read_file(filename: str) -> dict:
    """يقرأ ملفاً سبق حفظه في مجلد game_output.

    Args:
        filename: اسم الملف داخل game_output.
    """
    target = (OUTPUT_DIR / filename).resolve()
    if OUTPUT_DIR.resolve() not in target.parents or not target.is_file():
        return {"status": "error", "message": f"الملف غير موجود: {filename}"}
    return {"status": "success", "content": target.read_text(encoding="utf-8")}


def list_files() -> dict:
    """يعرض كل الملفات المحفوظة في مجلد game_output."""
    if not OUTPUT_DIR.exists():
        return {"status": "success", "files": []}
    files = [str(p.relative_to(OUTPUT_DIR)) for p in OUTPUT_DIR.rglob("*") if p.is_file()]
    return {"status": "success", "files": sorted(files)}


# ---------------------------------------------------------------- الاختبار

def check_python_code(code: str) -> dict:
    """يفحص كود Python فحصاً ثابتاً دون تشغيله: أخطاء الصياغة،
    الدوال الطويلة، الاستيرادات الخطرة، و except الفارغة.

    Args:
        code: كود Python الكامل المطلوب فحصه.

    Returns:
        dict فيه syntax_ok وقائمة issues وإحصاءات بسيطة.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {
            "syntax_ok": False,
            "issues": [f"خطأ صياغة في السطر {exc.lineno}: {exc.msg}"],
        }

    issues: list[str] = []
    functions, classes = 0, 0
    risky = {"os.system", "subprocess", "eval", "exec", "pickle"}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions += 1
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > 60:
                issues.append(f"الدالة {node.name} طويلة ({length} سطر) — يُفضّل تقسيمها.")
            if not ast.get_docstring(node):
                issues.append(f"الدالة {node.name} بلا docstring.")
        elif isinstance(node, ast.ClassDef):
            classes += 1
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(f"except فارغة في السطر {node.lineno} تُخفي الأخطاء.")
        elif isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name in risky:
                issues.append(f"استدعاء خطر: {name} في السطر {node.lineno}.")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
            for m in mods:
                if m.split(".")[0] in {"subprocess", "pickle"}:
                    issues.append(f"استيراد يحتاج مراجعة: {m}.")
    return {
        "syntax_ok": True,
        "issues": issues,
        "stats": {"lines": len(code.splitlines()), "functions": functions, "classes": classes},
    }


# ---------------------------------------------------------------- المحاكاة

def roll_dice(expression: str, times: int = 1) -> dict:
    """يرمي نرداً بصيغة ألعاب الأدوار مثل 2d6+3 أو 1d20.

    Args:
        expression: صيغة النرد NdM+K (مثل 3d6 أو 1d20-1).
        times: عدد مرات تكرار الرمية (حتى 1000).
    """
    m = re.fullmatch(r"\s*(\d+)d(\d+)\s*([+-]\s*\d+)?\s*", expression)
    if not m:
        return {"status": "error", "message": "الصيغة يجب أن تكون مثل 2d6+3"}
    n, sides = int(m.group(1)), int(m.group(2))
    mod = int(m.group(3).replace(" ", "")) if m.group(3) else 0
    if not (1 <= n <= 100 and 2 <= sides <= 1000):
        return {"status": "error", "message": "قيم النرد خارج الحدود المسموحة."}
    times = max(1, min(times, 1000))
    results = [sum(random.randint(1, sides) for _ in range(n)) + mod for _ in range(times)]
    return {
        "status": "success",
        "results": results[:20],
        "mean": round(statistics.mean(results), 2),
        "min": min(results),
        "max": max(results),
    }


def simulate_battle(
    unit_a_name: str,
    unit_a_hp: float,
    unit_a_damage: float,
    unit_a_attack_speed: float,
    unit_a_hit_chance: float,
    unit_b_name: str,
    unit_b_hp: float,
    unit_b_damage: float,
    unit_b_attack_speed: float,
    unit_b_hit_chance: float,
    runs: int = 5000,
) -> dict:
    """يحاكي معركة بين وحدتين (Monte Carlo) لقياس التوازن.

    Args:
        unit_a_name: اسم الوحدة الأولى.
        unit_a_hp: نقاط حياة الوحدة الأولى.
        unit_a_damage: ضرر الضربة الواحدة للوحدة الأولى.
        unit_a_attack_speed: عدد الضربات في الثانية للوحدة الأولى.
        unit_a_hit_chance: احتمال إصابة الضربة بين 0 و 1.
        unit_b_name: اسم الوحدة الثانية.
        unit_b_hp: نقاط حياة الوحدة الثانية.
        unit_b_damage: ضرر الضربة الواحدة للوحدة الثانية.
        unit_b_attack_speed: عدد الضربات في الثانية للوحدة الثانية.
        unit_b_hit_chance: احتمال إصابة الضربة بين 0 و 1.
        runs: عدد مرات المحاكاة (حتى 20000).

    Returns:
        نسبة فوز كل وحدة ومتوسط مدة المعركة بالثواني.
    """
    runs = max(1, min(runs, 20000))
    tick = 0.05
    wins_a = wins_b = draws = 0
    durations: list[float] = []
    for _ in range(runs):
        hp_a, hp_b, t = unit_a_hp, unit_b_hp, 0.0
        next_a, next_b = 1 / max(unit_a_attack_speed, 1e-6), 1 / max(unit_b_attack_speed, 1e-6)
        while hp_a > 0 and hp_b > 0 and t < 600:
            t += tick
            if t >= next_a:
                if random.random() < unit_a_hit_chance:
                    hp_b -= unit_a_damage
                next_a += 1 / max(unit_a_attack_speed, 1e-6)
            if t >= next_b:
                if random.random() < unit_b_hit_chance:
                    hp_a -= unit_b_damage
                next_b += 1 / max(unit_b_attack_speed, 1e-6)
        durations.append(t)
        if hp_a <= 0 and hp_b <= 0 or t >= 600:
            draws += 1
        elif hp_b <= 0:
            wins_a += 1
        else:
            wins_b += 1
    return {
        f"{unit_a_name}_win_rate": round(wins_a / runs, 3),
        f"{unit_b_name}_win_rate": round(wins_b / runs, 3),
        "draw_rate": round(draws / runs, 3),
        "avg_duration_sec": round(statistics.mean(durations), 2),
        "runs": runs,
    }


def simulate_economy(
    starting_gold: float,
    income_per_day: float,
    income_variance: float,
    daily_costs: float,
    item_price: float,
    days: int = 30,
    runs: int = 500,
) -> dict:
    """يحاكي اقتصاد اللاعب داخل اللعبة على عدد من الأيام.

    Args:
        starting_gold: الذهب في بداية اللعب.
        income_per_day: متوسط الدخل اليومي.
        income_variance: نسبة التذبذب في الدخل (0.2 تعني ±20%).
        daily_costs: المصاريف اليومية الثابتة.
        item_price: سعر عنصر مهم يريد اللاعب شراءه (لقياس وقت الوصول إليه).
        days: عدد الأيام المحاكاة (حتى 365).
        runs: عدد مرات المحاكاة (حتى 5000).

    Returns:
        متوسط الرصيد النهائي، نسبة الإفلاس، ومتوسط يوم القدرة على الشراء.
    """
    days = max(1, min(days, 365))
    runs = max(1, min(runs, 5000))
    finals, bankrupt, afford_days = [], 0, []
    for _ in range(runs):
        gold, went_broke, afford = starting_gold, False, None
        for d in range(1, days + 1):
            income = income_per_day * (1 + random.uniform(-income_variance, income_variance))
            gold += income - daily_costs
            if gold < 0:
                went_broke = True
            if afford is None and gold >= item_price:
                afford = d
        finals.append(gold)
        bankrupt += went_broke
        if afford is not None:
            afford_days.append(afford)
    return {
        "avg_final_gold": round(statistics.mean(finals), 1),
        "bankruptcy_rate": round(bankrupt / runs, 3),
        "can_afford_item_rate": round(len(afford_days) / runs, 3),
        "avg_day_to_afford_item": round(statistics.mean(afford_days), 1) if afford_days else None,
    }


# ---------------------------------------------------------------- التحليل

def analyze_unit_balance(units_csv: str) -> dict:
    """يحلل توازن قائمة وحدات/أسلحة من حيث الضرر في الثانية (DPS)
    وكفاءة التكلفة، ويحدد القيم الشاذة.

    Args:
        units_csv: سطر لكل وحدة بالصيغة: الاسم,الحياة,الضرر,سرعة_الهجوم,التكلفة
            مثال:
            محارب,120,15,1.0,100
            رامي,70,12,1.5,90

    Returns:
        جدول بكل وحدة: DPS، القوة الإجمالية، القوة لكل وحدة تكلفة، وتصنيف التوازن.
    """
    rows = []
    for line in units_csv.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 5:
            continue
        try:
            name, hp, dmg, spd, cost = parts[0], *map(float, parts[1:])
        except ValueError:
            continue
        dps = dmg * spd
        power = (hp * dps) ** 0.5
        rows.append({"name": name, "dps": round(dps, 2), "power": round(power, 2),
                     "power_per_cost": round(power / cost, 4) if cost else None})
    valid = [r["power_per_cost"] for r in rows if r["power_per_cost"]]
    if not valid:
        return {"status": "error", "message": "لا توجد بيانات صالحة. راجع صيغة الأسطر."}
    avg = statistics.mean(valid)
    for r in rows:
        if r["power_per_cost"]:
            ratio = r["power_per_cost"] / avg
            r["vs_average"] = round(ratio, 2)
            r["verdict"] = "قوية جداً" if ratio > 1.15 else "ضعيفة" if ratio < 0.85 else "متوازنة"
    return {"status": "success", "average_power_per_cost": round(avg, 4), "units": rows}
