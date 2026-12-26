import re
import subprocess
import sys
from pathlib import Path

print("بدأ فحص الواجب")

# نجيب الملفات اللي تغيرت في طلب التسليم هذا بس
result = subprocess.run(
    ["git", "diff", "--name-only", "HEAD^1", "HEAD"],
    capture_output=True,
    text=True,
)
changed = [line.strip() for line in result.stdout.splitlines() if line.strip()]
print("الملفات المتغيرة في هذا الطلب:", changed)

student_files = [f for f in changed if re.fullmatch(r"[0-9][0-9][0-9]/index\.html", f)]

if not student_files:
    print("خطأ: ما لقينا ملف طالب في هذا الطلب. لازم الملف يكون داخل مجلد برقمك واسمه index.html")
    sys.exit(1)

if len(student_files) > 1:
    print("خطأ: فيه أكثر من ملف طالب في نفس الطلب:", student_files)
    sys.exit(1)

file = Path(student_files[0])
student_number = file.parent.name
html = file.read_text(encoding="utf-8", errors="ignore")
print("رقم الطالب من اسم المجلد:", student_number)

# حذف التعليقات عشان العناصر المخفية ما تنحسب
clean = re.sub(r"<!--.*?-->", "", html, flags=re.S)

def fail(message):
    print("خطأ:", message)
    sys.exit(1)

def text_of(fragment):
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", text).strip()

def words_of(text):
    return re.findall(r"[A-Za-z\u0600-\u06FF]+", text)

def find_all(tag, source):
    pattern = r"<" + tag + r"\b[^>]*>(.*?)</" + tag + r"\s*>"
    return re.findall(pattern, source, flags=re.I | re.S)

# المعيار الثابت ١: رقم الطالب
number_pattern = r"<h2[^>]*>\s*رقم الطالب\s*:\s*" + student_number + r"\s*</h2>"
if not re.search(number_pattern, clean, flags=re.I):
    fail("رقم الطالب ناقص أو ما يطابق رقم المجلد. لازم يكون في h2 بهذا الشكل: رقم الطالب: " + student_number)
print("رقم الطالب صحيح:", student_number)

# المعيار الثابت ٧: العناصر الظاهرة
if re.search(r"display\s*:\s*none|visibility\s*:\s*hidden", clean, flags=re.I):
    fail("فيه عناصر مخفية. العناصر المحسوبة لازم تكون ظاهرة في الصفحة")

# المعيار الثابت ٨: هيكل الصفحة
if not re.search(r"<!DOCTYPE\s+html\s*>", clean, flags=re.I):
    fail("الصفحة لازم تبدأ بـ <!DOCTYPE html>")

for tag in ["html", "head", "body", "title"]:
    if not re.search(r"<" + tag + r"\b[^>]*>", clean, flags=re.I):
        fail("ناقص وسم الفتح: " + tag)
    if not re.search(r"</" + tag + r"\s*>", clean, flags=re.I):
        fail("ناقص وسم الإغلاق: /" + tag)

titles = find_all("title", clean)
if not titles or not text_of(titles[0]):
    fail("وسم title فاضي")

if not re.search(r"<meta[^>]+charset\s*=\s*[\"']?utf-8", clean, flags=re.I):
    fail('ناقص meta charset="UTF-8" داخل head')

for tag in ["h1", "h2", "p", "ul", "li", "a"]:
    opens = len(re.findall(r"<" + tag + r"\b[^>]*>", clean, flags=re.I))
    closes = len(re.findall(r"</" + tag + r"\s*>", clean, flags=re.I))
    if opens != closes:
        fail("عدد وسوم الفتح والإغلاق مو متساوي للوسم: " + tag)

bodies = find_all("body", clean)
body = bodies[0] if bodies else ""
if not text_of(body):
    fail("جسم الصفحة body فاضي")

# المعيار الثابت ٤: الصور المحلية ممنوعة
for src in re.findall(r"<img[^>]+src\s*=\s*[\"']([^\"']+)[\"']", clean, flags=re.I):
    if not src.lower().startswith("https://"):
        fail("ممنوع الصور المحلية. الصورة لازم تكون برابط https:// وهي: " + src)

# المعيار الثابت ٥: الخصوصية
if re.search(r"\b05\d{8}\b", clean):
    fail("ممنوع كتابة رقم الجوال في الصفحة")

print("المعايير الثابتة: ناجحة")
print("--------------------------------")

score = 0

# مهارة ١: العنوان الرئيسي، درجتان
h1_list = find_all("h1", body)
h1_text = text_of(h1_list[0]) if h1_list else ""
if len(h1_list) == 1:
    score += 1
    print("العنوان الرئيسي: موجود واحد فقط، درجة")
    if len(words_of(h1_text)) >= 3:
        score += 1
        print("العنوان الرئيسي: ثلاث كلمات أو أكثر، درجة")
    else:
        print("العنوان الرئيسي: أقل من ثلاث كلمات، نقص درجة")
else:
    print("العنوان الرئيسي: لازم h1 واحد فقط، والموجود:", len(h1_list))

# مهارة ٢: الفقرة، ٣ درجات
p_list = find_all("p", body)
best_words = []
for p in p_list:
    w = words_of(text_of(p))
    if len(w) > len(best_words):
        best_words = w
unique_words = set(best_words)
if len(best_words) >= 15 and len(unique_words) >= 10:
    score += 3
    print("الفقرة: كاملة، ٣ درجات. الكلمات:", len(best_words), "المختلفة:", len(unique_words))
elif len(best_words) >= 8:
    score += 2
    print("الفقرة: موجودة بس قصيرة أو مكررة، درجتان. الكلمات:", len(best_words), "المختلفة:", len(unique_words))
elif p_list:
    score += 1
    print("الفقرة: موجودة بس قصيرة جدًا، درجة. الكلمات:", len(best_words))
else:
    print("الفقرة: ما فيه وسم p")

# مهارة ٣: القائمة، ٣ درجات
ul_list = find_all("ul", body)
items = []
if ul_list:
    items = [text_of(li) for li in find_all("li", ul_list[0])]
good_items = [i for i in items if len(words_of(i)) >= 2]
if len(items) >= 3 and len(good_items) >= 3 and len(set(items)) == len(items):
    score += 3
    print("القائمة: كاملة، ٣ درجات. النقاط:", len(items))
elif len(items) >= 2:
    score += 2
    print("القائمة: ناقصة أو فيها تكرار، درجتان. النقاط:", len(items))
elif items:
    score += 1
    print("القائمة: نقطة وحدة بس، درجة")
else:
    print("القائمة: ما فيه ul أو ما داخلها li")

# مهارة ٤: الرابط، درجتان
links = re.findall(r"<a\b[^>]*href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a\s*>", body, flags=re.I | re.S)
link_score = 0
for href, link_text in links:
    if href.lower().startswith("https://") and "example.com" not in href.lower():
        link_score = max(link_score, 1)
        if len(words_of(text_of(link_text))) >= 2:
            link_score = 2
score += link_score
print("الرابط: درجته", link_score, "من درجتين")

print("--------------------------------")
print("الدرجة النهائية:", score, "من 10")
