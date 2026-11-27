from research.competitors_data import get_competitors, DATA_SOURCE

print("مصدر البيانات:", DATA_SOURCE)
print("\nقائمة المنافسين المؤقتة:\n")

for competitor in get_competitors():
    print("الاسم:", competitor["name"])
    print("النشاط:", competitor["category"])
    print("الموقع:", competitor["location"])
    print("الحالة:", competitor["status"])
    print("-" * 40)