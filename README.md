<div dir="rtl">

# סוכן קליטת חשבוניות: Agentic Engineering (שיעור 8, AIDO)

בשיעור 6 בניתי סוכן שקורא כל בוקר את המיילים בתיבת החשבוניות של עסק קטן, מזהה חשבוניות בעזרת Claude, מחלץ מהן ספק, תאריך, סכום ומע"מ, ושומר אותן ([agents-lesson-6](https://github.com/yigaldf/agents-lesson-6), ב-Make ו-Airtable).

הריפו הזה לוקח את אותו סוכן ומתכנן אותו **כמוצר**: שרץ בשרת, לאנשים אחרים, כל יום. הוא עובר על ארבעת החלקים הראשונים של השיעור. כל חלק נגמר בקובץ בריפו, כי "אם החלטה לא כתובה באחד הקבצים, היא לא התקבלה, היא פשוט קרתה". החלק החמישי, פריסה, הוא שיעור 9.

## חמשת החלקים, והקבצים שכל אחד הפך אליהם

| חלק | מה הוחלט | איפה זה בריפו |
|---|---|---|
| **1. Design** | למי, מה, כמה, כמה מהר. מהירות לכל משימה בנפרד (מתוזמן / עבודת רקע / מיידי). 12 בדיקות "סיום" | [docs/spec.md](docs/spec.md), [docs/architecture.md](docs/architecture.md) §1–5 (רכיבים, זרימות, אחסון, מודל, החלטות עם סיבה) |
| **2. Place** | Railway לשירות, ל-Postgres ול-cron, Anthropic למודל. דף משאבים, שלוש שכבות מגבלות עם מספרים, שמות הסודות | [docs/architecture.md](docs/architecture.md) §6–9, [.env.example](.env.example), [db/schema.sql](db/schema.sql), [invoice_agent/limits.py](invoice_agent/limits.py) |
| **3. Manage** | לוח, טיקטים עם "Done when", milestones, ענף ו-PR לכל שינוי, וחוקי העבודה | [לוח ה-Project](https://github.com/users/yigaldf/projects/2), [practice.md](practice.md), [CLAUDE.md](CLAUDE.md), [Issues](../../issues), [Milestones](../../milestones), [Pull requests](../../pulls?q=is%3Apr), [תבניות](.github) |
| **4. Test / Eval** | טסטים לקוד (אותו קלט, אותו פלט, המודל מדומה), evals לסוכן (אותה שאלה, תשובה טובה מספיק), שער על כל PR | [tests/](tests), [evals/](evals), [.github/workflows/ci.yml](.github/workflows/ci.yml) |
| 5. Deploy | שיעור 9 | Milestone [v4 deploy (lesson 9)](../../milestones) |

## איך הריפו עצמו נבנה
כל חלק נבנה בענף משלו ומוזג ב-PR: #1 Design, #2 Place, #19 Manage, #20 הליבה (סוגר את #3–#9), ואחריו ה-evals והשער. הטיקטים של שיעור 9 (#14–#18) פתוחים ומחכים. כולם על [לוח ה-Project](https://github.com/users/yigaldf/projects/2): Todo / In Progress / Done, וכרטיס עובר ל-Done לבד כש-PR שסוגר אותו ממוזג. התוכנית, הסטטוס והיומן של הבנייה: [docs/build/](docs/build).

## להריץ
```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -q                          # 63 טסטים, בלי רשת ובלי מפתח
ANTHROPIC_API_KEY=... python -m evals.run_evals --runs 3 --set-baseline   # 10 מקרים × 3 ריצות מול המודל
```
בלי `ANTHROPIC_API_KEY` ה-evals מדלגים ואומרים את זה. ב-CI הם רצים רק על PR שמשנה את הסוכן (פרומפטים, מודל, pipeline, אימות, evals), ורק אם מוגדר הסוד בריפו.

## מבנה
```
docs/spec.md            חלק 1: מה, למי, כמה
docs/architecture.md    חלקים 1-2: הציור, ההחלטות, איפה כל דבר רץ, מגבלות, סודות
practice.md, CLAUDE.md  חלק 3: איך עובדים על טיקט
invoice_agent/          הקוד: parsing, validate, dedup, limits, model, pipeline, store
prompts/                הפרומפטים של המסווג והמחלץ (משיעור 6)
tests/                  חלק 4: טסטים, המודל תמיד מדומה
evals/                  חלק 4: cases.yaml, grader.py, run_evals.py, history.csv
db/schema.sql           סכמת Postgres
test-data/invoices/     חשבוניות הדמו משיעור 6 (ספקים בדויים)
```

</div>
