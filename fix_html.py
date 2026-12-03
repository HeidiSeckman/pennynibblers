import os

path = os.path.join("templates", "index.html")
if os.path.exists(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    if "[LT]" in text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace("[LT]", chr(60)))
