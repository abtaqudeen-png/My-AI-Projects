from agents.competitor_agent import analyze_all_competitors

results = analyze_all_competitors()

for result in results:
    print("\n" + "=" * 50)
    print("المنافس:", result["name"])
    print("\nالتحليل:")
    print(result["analysis"])