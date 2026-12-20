# Ліцензія даних каталогу AutoWise

Файли `cars.json` і `models.json` у цій теці — база даних, що містить дані з проєкту
[vehicle-makes-models](https://github.com/gor3a/vehicle-makes-models) (дані autoevolution.com),
поширюваного під Open Database License (ODbL) 1.0.

Ця база даних AutoWise доступна під **Open Database License (ODbL) 1.0**:
https://opendatacommons.org/licenses/odbl/1-0/ .
Окремий вміст бази (значення полів) — під Database Contents License (DbCL) 1.0:
https://opendatacommons.org/licenses/dbcl/1-0/ .

Атрибуція при використанні чи поширенні:

> Дані каталогу AutoWise містять інформацію з vehicle-makes-models (github.com/gor3a/vehicle-makes-models),
> зібрану з autoevolution.com, і доступні під ODbL 1.0.

Модифікації з цього джерела позначені в полі `source` текстом «Характеристики: vehicle-makes-models (ODbL)…».
Оцінки (надійність, комфорт, ліквідність), ціни й витрати на утримання — демонстраційні розрахунки AutoWise.
Змінені версії бази, поширені публічно, мають бути доступні під тією ж ліцензією (share-alike).

## OpenEV Data

Модифікації з позначкою «Характеристики: OpenEV Data…» у полі `source` взято з
[OpenEV Data](https://github.com/open-ev-data/open-ev-data-dataset) (специфікації виробників),
поширюваного під Community Data License Agreement – Permissive 2.0 (CDLA-Permissive-2.0):
https://cdla.dev/permissive-2-0/ . Ця ліцензія дозволяє використання й поширення даних без обмежень share-alike.

## Таблиці кодів VIN (`vin_vds.json`)

Таблиці, за якими декодер VIN визначає модель, покоління, двигун, кузов і привід (символи 4–9 VIN), зібрані
скриптом `backend/scripts/vin/build_vds.py` з вікікниги
[Vehicle Identification Numbers (VIN codes)](https://en.wikibooks.org/wiki/Vehicle_Identification_Numbers_(VIN_codes))
(Wikibooks, автори сторінок за історією правок), поширюваної під
[Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/), а також власних
таблиць AutoWise для європейських форматів (`backend/scripts/vin/manual.py`). Файл `vin_vds.json` — похідний твір і
поширюється під тією ж ліцензією CC BY-SA 4.0.

## Звірка каталогу (грудень 2026)

Повноту довідника звірено з двома відкритими наборами:
[us-car-models-data](https://github.com/abhionlyone/us-car-models-data) (моделі ринку США 1992–2026, CC BY 4.0) і
дампом autoevolution.com [automobile-models-and-specs](https://github.com/ilyasozkurt/automobile-models-and-specs)
(124 марки, 7207 поколінь, ~30 тис. двигунів станом на жовтень 2024; ліцензію в репозиторії не вказано).
З першого взято лише список назв для пошуку прогалин. З другого, крім звірки, перенесено фактичні характеристики
63 модифікацій; у полі `source` вони позначені «Характеристики: autoevolution.com (дамп automobile-models-and-specs…)».

Для 2024–2027 модельних років список моделей додатково звірено з NHTSA vPIC (vpic.nhtsa.dot.gov, державні дані
США, суспільне надбання) і зі свіжою версією OpenEV Data (грудень 2025).

## Маса і коди двигунів (грудень 2026)

Споряджену масу (поле `weight`, кг) заповнено для 13 939 із 20 375 модифікацій:
- 12 305 — з того самого дампу autoevolution.com (поле «Unladen Weight»). Двигун мав збігтися з нашою модифікацією за
  моделлю, роками, потужністю (±3 %), об'ємом і довжиною кузова (±40 мм). Значення, що явно хибні в джерелі (фунти
  замість кілограмів, маса, неможлива для таких габаритів), відкинуто;
- 228 електромобілів — з OpenEV Data (`curb_weight_kg`);
- 1 406 — від сусідньої версії того самого покоління з тим самим паливом, приводом і двигуном (інша КПП чи
  комплектація), округлено до 5 кг.

Коди двигунів (поле `engine_code`) для ~5,3 тис. модифікацій проставлено за таблицею відомих родин двигунів
(`backend/scripts/catalog/engine_families.py`): марка, паливо, об'єм, потужність, рік і наддув. Код ставиться лише тоді,
коли підходить рівно одна родина, і означає родину («EA888», «B48», «K9K»), а не літерний код конкретної версії.
Вручну заповнені коди не змінюються. Обидва поля — довідкові, не перевірені вручну.
