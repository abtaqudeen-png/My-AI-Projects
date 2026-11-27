from agents.trend_agent import analyze_all_trends

results = analyze_all_trends(
    audience="الشباب والعائلات في السعودية المهتمون بالمطاعم"
)

for result in results:
    print("\n" + "=" * 50)
    print("الترند:", result["hashtag"])
    print("المشاهدات:", result["views"])
    print("المنشورات:", result["posts"])
    print("\nالتحليل:")
    print(result["analysis"])