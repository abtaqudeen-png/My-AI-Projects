from agents.content_agent import generate_content

content = generate_content(
    content_type="منشور إنستغرام",
    campaign_goal="زيادة الوعي بالمطعم وجذب العملاء",
    audience="الشباب والعائلات في الرياض"
)

print("\n--- المحتوى التسويقي ---\n")
print(content)