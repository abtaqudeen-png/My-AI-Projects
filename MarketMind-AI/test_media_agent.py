from agents.media_agent import generate_media

result = generate_media(
    content_idea="التعريف بمنتجات مطعم شفزار",
    media_type="صورة إعلانية",
    platform="Instagram"
)

print("\n--- وصف التصميم ---\n")
print(result)